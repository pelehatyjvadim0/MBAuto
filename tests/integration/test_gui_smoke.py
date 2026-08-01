from mbauto.gui.main_window import MainWindow


def test_main_window_exposes_public_workflows_and_keeps_notes_local(monkeypatch, tmp_path):
    from PySide6.QtWidgets import QApplication, QPushButton, QTextEdit

    repository = tmp_path / "repository"
    data_directory = tmp_path / "user-data"
    repository.mkdir()
    monkeypatch.chdir(repository)
    monkeypatch.setenv("MBAUTO_DATA_DIR", str(data_directory))

    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    application.processEvents()

    navigation_labels = {
        button.text()
        for button in window.findChildren(QPushButton)
        if button.property("workspace-navigation")
    }
    assert navigation_labels == {
        "AI Catalog Builder",
        "Marking Data Preparation",
        "Product Summary",
        "QR / DataMatrix Documents",
        "Settings and exports",
        "IP table",
        "Notes",
    }

    notes_button = next(
        button for button in window.findChildren(QPushButton) if button.text() == "Notes"
    )
    notes_button.click()
    editor = window.findChild(QTextEdit, "notes-editor")
    save_button = window.findChild(QPushButton, "notes-save")
    assert editor is not None
    assert save_button is not None
    editor.setPlainText("Call the synthetic supplier on Monday.")
    save_button.click()
    application.processEvents()

    assert (data_directory / "notes.txt").read_text(encoding="utf-8") == (
        "Call the synthetic supplier on Monday."
    )
    assert not (repository / "notes.txt").exists()

    window.close()


def test_ip_table_saves_only_to_runtime_user_data(monkeypatch, tmp_path):
    import json

    from PySide6.QtWidgets import QApplication, QPushButton, QTableWidget, QTableWidgetItem

    repository = tmp_path / "repository"
    data_directory = tmp_path / "user-data"
    repository.mkdir()
    monkeypatch.chdir(repository)
    monkeypatch.setenv("MBAUTO_DATA_DIR", str(data_directory))

    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    ip_button = next(
        button for button in window.findChildren(QPushButton) if button.text() == "IP table"
    )
    ip_button.click()
    add_button = next(
        button for button in window.findChildren(QPushButton) if button.text() == "Add row"
    )
    save_button = next(
        button for button in window.findChildren(QPushButton) if button.text() == "Save local table"
    )
    table = window.findChild(QTableWidget, "ip-table")
    assert table is not None

    add_button.click()
    assert table.rowCount() == 1
    table.setItem(0, 0, QTableWidgetItem("Demo workstation"))
    table.setItem(0, 1, QTableWidgetItem("192.0.2.10"))
    save_button.click()
    application.processEvents()

    assert json.loads((data_directory / "ip_table.json").read_text(encoding="utf-8")) == [
        {"address": "192.0.2.10", "label": "Demo workstation"}
    ]
    assert not (repository / "ip_table.json").exists()
    window.close()

    reloaded_window = MainWindow()
    reloaded_table = reloaded_window.findChild(QTableWidget, "ip-table")
    assert reloaded_table is not None
    assert reloaded_table.rowCount() == 1
    label_item = reloaded_table.item(0, 0)
    address_item = reloaded_table.item(0, 1)
    assert label_item is not None
    assert address_item is not None
    assert label_item.text() == "Demo workstation"
    assert address_item.text() == "192.0.2.10"
    reloaded_window.close()


def test_documents_workspace_selects_folder_indexes_and_reports_file_failures(
    monkeypatch, tmp_path
):
    from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QLineEdit, QPushButton

    from mbauto.domain.documents.models import DecodedCode
    from mbauto.infrastructure.qr_index import open_index, search_index

    selected = tmp_path / "selected"
    selected.mkdir()
    good_file = selected / "good.pdf"
    bad_file = selected / "bad.pdf"
    good_file.write_text("synthetic PDF placeholder", encoding="utf-8")
    bad_file.write_text("synthetic PDF placeholder", encoding="utf-8")
    data_directory = tmp_path / "user-data"
    monkeypatch.setenv("MBAUTO_DATA_DIR", str(data_directory))
    monkeypatch.setattr(
        QFileDialog,
        "getExistingDirectory",
        lambda *args, **kwargs: str(selected),
    )

    def decode(path):
        if path == bad_file:
            raise ValueError("synthetic decode failure")
        return [
            DecodedCode(
                decoded_data="synthetic-code",
                artikul="DEMO-GUI",
                gtin="04600000000001",
                serial="SERIAL-GUI",
            )
        ]

    monkeypatch.setattr("mbauto.gui.screens.decode_pdf_codes", decode)

    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    documents_button = next(
        button
        for button in window.findChildren(QPushButton)
        if button.text() == "QR / DataMatrix Documents"
    )
    documents_button.click()
    browse_button = window.findChild(QPushButton, "documents-browse")
    index_button = window.findChild(QPushButton, "documents-index")
    folder = window.findChild(QLineEdit, "documents-folder")
    status = window.findChild(QLabel, "documents-status")
    assert browse_button is not None
    assert index_button is not None
    assert folder is not None
    assert status is not None

    browse_button.click()
    assert folder.text() == str(selected)
    index_button.click()
    application.processEvents()

    with open_index(data_directory / "documents.sqlite3") as index:
        indexed_rows = search_index(index, "DEMO-GUI")
    assert [row["file_path"] for row in indexed_rows] == [str(good_file)]
    assert "Indexed 1 code(s)" in status.text()
    assert "1 file(s) failed" in status.text()
    assert "bad.pdf: synthetic decode failure" in status.text()
    assert status.property("status") == "error"
    window.close()
