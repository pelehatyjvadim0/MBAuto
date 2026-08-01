import sqlite3

import pytest


def test_index_documents_scans_only_the_selected_folder(tmp_path) -> None:
    from mbauto.application.documents import index_documents
    from mbauto.domain.documents.models import DecodedCode
    from mbauto.infrastructure.qr_index import open_index

    selected = tmp_path / "selected"
    selected.mkdir()
    selected_file = selected / "inside.pdf"
    selected_file.write_text("synthetic document", encoding="utf-8")
    nested = selected / "nested"
    nested.mkdir()
    nested_file = nested / "INSIDE.PDF"
    nested_file.write_text("nested synthetic document", encoding="utf-8")
    neighbor_file = tmp_path / "outside.pdf"
    neighbor_file.write_text("must not be scanned", encoding="utf-8")
    decoded_paths = []

    def decode(path):
        decoded_paths.append(path)
        return [DecodedCode(decoded_data="synthetic-code", artikul="DEMO-01")]

    with open_index(tmp_path / "index.sqlite3") as index:
        result = index_documents(index, selected, decode)

    assert decoded_paths == [selected_file, nested_file]
    assert [document.file_path for document in result.documents] == [
        str(selected_file),
        str(nested_file),
    ]


def test_index_documents_returns_each_file_failure_and_continues(tmp_path) -> None:
    from mbauto.application.documents import index_documents
    from mbauto.domain.documents.models import DecodedCode
    from mbauto.infrastructure.qr_index import open_index, search_index

    selected = tmp_path / "selected"
    selected.mkdir()
    bad_file = selected / "bad.pdf"
    bad_file.write_text("invalid synthetic document", encoding="utf-8")
    good_file = selected / "good.pdf"
    good_file.write_text("valid synthetic document", encoding="utf-8")

    def decode(path):
        if path == bad_file:
            raise ValueError("synthetic decode failure")
        return [DecodedCode(decoded_data="synthetic-code", gtin="04600000000001")]

    with open_index(tmp_path / "index.sqlite3") as index:
        result = index_documents(index, selected, decode)
        indexed_rows = search_index(index, "04600000000001")

    assert [(failure.file_path, failure.error) for failure in result.failures] == [
        (str(bad_file), "synthetic decode failure")
    ]
    assert result.complete is False
    assert [row["file_path"] for row in indexed_rows] == [str(good_file)]


def test_reindexing_a_file_replaces_its_previous_codes(tmp_path) -> None:
    from mbauto.application.documents import index_documents
    from mbauto.domain.documents.models import DecodedCode
    from mbauto.infrastructure.qr_index import open_index, search_index

    selected = tmp_path / "selected"
    selected.mkdir()
    document = selected / "one.pdf"
    document.write_text("synthetic document", encoding="utf-8")

    def decode(path):
        return [DecodedCode(decoded_data="synthetic-code", artikul="DEMO-01")]

    with open_index(tmp_path / "index.sqlite3") as index:
        index_documents(index, selected, decode)
        index_documents(index, selected, decode)
        matches = search_index(index, "DEMO-01")

    assert [match["file_path"] for match in matches] == [str(document)]


def test_reindexing_rolls_back_all_file_changes_when_storage_fails(tmp_path) -> None:
    from mbauto.application.documents import index_documents
    from mbauto.domain.documents.models import DecodedCode
    from mbauto.infrastructure.qr_index import open_index, search_index

    selected = tmp_path / "selected"
    selected.mkdir()
    document = selected / "one.pdf"
    document.write_text("synthetic document", encoding="utf-8")

    with open_index(tmp_path / "index.sqlite3") as index:
        index_documents(
            index,
            selected,
            lambda path: [DecodedCode(decoded_data="old-code", artikul="OLD")],
        )
        index.execute(
            """
            CREATE TRIGGER reject_bad_code
            BEFORE INSERT ON codes
            WHEN NEW.dmtx = 'bad-code'
            BEGIN
                SELECT RAISE(ABORT, 'synthetic storage failure');
            END
            """
        )

        with pytest.raises(sqlite3.IntegrityError, match="synthetic storage failure"):
            index_documents(
                index,
                selected,
                lambda path: [
                    DecodedCode(decoded_data="new-code", artikul="NEW"),
                    DecodedCode(decoded_data="bad-code", artikul="BAD"),
                ],
            )

        old_matches = search_index(index, "OLD")
        new_matches = search_index(index, "NEW")

    assert [match["file_path"] for match in old_matches] == [str(document)]
    assert new_matches == []
