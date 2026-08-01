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
