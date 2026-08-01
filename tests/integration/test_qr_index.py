import sqlite3

import pytest


def test_open_index_migrates_legacy_documents_with_article_column(tmp_path) -> None:
    from mbauto.infrastructure.qr_index import open_index, search_index

    index_path = tmp_path / "legacy-index.sqlite3"
    with sqlite3.connect(index_path) as legacy:
        legacy.execute(
            """
            CREATE TABLE codes (
                id INTEGER PRIMARY KEY,
                file_path TEXT NOT NULL,
                file_key TEXT NOT NULL,
                page INTEGER NOT NULL,
                fmt TEXT NOT NULL,
                dmtx TEXT,
                gtin TEXT,
                serial TEXT,
                page_text TEXT,
                crop_path TEXT,
                indexed_at REAL NOT NULL
            )
            """
        )
        legacy.execute(
            """
            INSERT INTO codes (
                file_path, file_key, page, fmt, dmtx, gtin, serial,
                page_text, crop_path, indexed_at
            )
            VALUES (
                'demo.pdf', '10:1', 1, 'DataMatrix', 'synthetic-code',
                '04600000000001', 'SERIAL-01', 'Артикул DEMO-LEGACY', '', 1.0
            )
            """
        )

    with open_index(index_path) as migrated:
        columns = {
            row[1] for row in migrated.execute("PRAGMA table_info(codes)").fetchall()
        }
        schema_version = migrated.execute("PRAGMA user_version").fetchone()[0]
        legacy_row = migrated.execute(
            "SELECT file_path, gtin, serial FROM codes"
        ).fetchone()
        searchable_fields = {
            query: [row["file_path"] for row in search_index(migrated, query)]
            for query in ("DEMO-LEGACY", "04600000000001", "SERIAL-01")
        }

    assert "artikul" in columns
    assert schema_version == 1
    assert legacy_row == ("demo.pdf", "04600000000001", "SERIAL-01")
    assert searchable_fields == {
        "DEMO-LEGACY": ["demo.pdf"],
        "04600000000001": ["demo.pdf"],
        "SERIAL-01": ["demo.pdf"],
    }

    with open_index(index_path) as reopened:
        article_columns = [
            row[1]
            for row in reopened.execute("PRAGMA table_info(codes)").fetchall()
            if row[1] == "artikul"
        ]

    assert article_columns == ["artikul"]


def test_migrate_index_rolls_back_version_when_schema_change_fails() -> None:
    from mbauto.infrastructure.qr_index import migrate_index

    with sqlite3.connect(":memory:") as index:
        index.execute(
            """
            CREATE TABLE codes (
                id INTEGER PRIMARY KEY,
                file_path TEXT NOT NULL,
                file_key TEXT NOT NULL,
                page INTEGER NOT NULL,
                fmt TEXT NOT NULL,
                dmtx TEXT,
                gtin TEXT,
                serial TEXT,
                page_text TEXT,
                crop_path TEXT,
                indexed_at REAL NOT NULL
            )
            """
        )

        def reject_version_write(action, argument, value, database, trigger):
            del database, trigger
            if (
                action == sqlite3.SQLITE_PRAGMA
                and argument == "user_version"
                and value is not None
            ):
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        index.set_authorizer(reject_version_write)

        with pytest.raises(sqlite3.DatabaseError):
            migrate_index(index)
        index.set_authorizer(None)

        schema_version = index.execute("PRAGMA user_version").fetchone()[0]
        columns = {
            row[1] for row in index.execute("PRAGMA table_info(codes)").fetchall()
        }

    assert schema_version == 0
    assert "artikul" not in columns


@pytest.mark.parametrize(
    ("query", "expected_path"),
    [
        ("DEMO-RED", "selected/red.pdf"),
        ("04600000000001", "selected/red.pdf"),
        ("SERIAL-BLUE", "selected/blue.pdf"),
    ],
)
def test_search_index_finds_article_gtin_and_serial(
    tmp_path, query: str, expected_path: str
) -> None:
    from mbauto.infrastructure.qr_index import open_index, search_index

    with open_index(tmp_path / "index.sqlite3") as index:
        index.executemany(
            """
            INSERT INTO codes (
                file_path, file_key, page, fmt, dmtx, artikul, gtin, serial,
                page_text, crop_path, indexed_at
            )
            VALUES (?, '10:1', 1, 'DataMatrix', ?, ?, ?, ?, '', '', 1.0)
            """,
            [
                (
                    "selected/red.pdf",
                    "synthetic-red",
                    "DEMO-RED",
                    "04600000000001",
                    "SERIAL-RED",
                ),
                (
                    "selected/blue.pdf",
                    "synthetic-blue",
                    "DEMO-BLUE",
                    "04600000000002",
                    "SERIAL-BLUE",
                ),
            ],
        )

        matches = search_index(index, query)

    assert [match["file_path"] for match in matches] == [expected_path]
