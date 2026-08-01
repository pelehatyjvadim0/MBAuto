"""Maintained public GUI workspaces built from reviewed application APIs."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from mbauto.application.catalog import build_catalog_rows
from mbauto.application.documents import index_documents
from mbauto.application.marking import normalize_source_dataframe, prepare_marking
from mbauto.application.summary import compute_summary
from mbauto.infrastructure.ai import AIError, OpenAICompatibleAI
from mbauto.infrastructure.excel import write_catalog
from mbauto.infrastructure.local_data import load_json, load_text, save_json, save_text
from mbauto.infrastructure.pdf_codes import decode_pdf_codes
from mbauto.infrastructure.qr_index import open_index, search_index
from mbauto.infrastructure.settings import load_settings, save_settings, user_data_directory


class WorkspaceScreen(QWidget):
    def __init__(self, title: str, description: str) -> None:
        super().__init__()
        self.content_layout = QVBoxLayout(self)
        self.content_layout.setContentsMargins(28, 24, 28, 24)
        self.content_layout.setSpacing(14)
        title_label = QLabel(title)
        title_label.setObjectName("workspace-title")
        description_label = QLabel(description)
        description_label.setObjectName("workspace-description")
        description_label.setWordWrap(True)
        self.content_layout.addWidget(title_label)
        self.content_layout.addWidget(description_label)

    def add_card(self, layout: QVBoxLayout | QFormLayout) -> QFrame:
        card = QFrame()
        card.setObjectName("content-card")
        layout.setContentsMargins(18, 18, 18, 18)
        card.setLayout(layout)
        self.content_layout.addWidget(card)
        return card


def _secondary_button(text: str) -> QPushButton:
    button = QPushButton(text)
    button.setProperty("secondary", True)
    return button


def _status_label() -> QLabel:
    label = QLabel("")
    label.setWordWrap(True)
    return label


def _show_status(label: QLabel, text: str, *, error: bool = False) -> None:
    label.setText(text)
    label.setProperty("status", "error" if error else "success")
    label.style().unpolish(label)
    label.style().polish(label)


class CatalogScreen(WorkspaceScreen):
    COLUMNS = ("Артикул", "Описание", "Размеры", "Цена", "Бренд")

    def __init__(self) -> None:
        super().__init__(
            "AI Catalog Builder",
            "Create editable synthetic product cards, optionally draft text with AI, "
            "then export Excel.",
        )
        actions = QHBoxLayout()
        import_button = _secondary_button("Import images")
        add_button = _secondary_button("Add card")
        ai_button = _secondary_button("Generate AI draft")
        export_button = QPushButton("Export workbook")
        actions.addWidget(import_button)
        actions.addWidget(add_button)
        actions.addWidget(ai_button)
        actions.addStretch()
        actions.addWidget(export_button)

        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.status = _status_label()
        card_layout = QVBoxLayout()
        card_layout.addLayout(actions)
        card_layout.addWidget(self.table)
        card_layout.addWidget(self.status)
        self.add_card(card_layout)
        self.content_layout.addStretch()
        import_button.clicked.connect(self._import_images)
        add_button.clicked.connect(self._add_empty_card)
        ai_button.clicked.connect(self._generate_draft)
        export_button.clicked.connect(self._export)

    def _append_card(self, article: str = "", description: str = "") -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        defaults = (article, description, "M:1", "0", "Demo")
        for column, value in enumerate(defaults):
            self.table.setItem(row, column, QTableWidgetItem(value))
        self.table.setCurrentCell(row, 0)

    def _add_empty_card(self) -> None:
        self._append_card()

    def _import_images(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select product images",
            "",
            "Images (*.png *.jpg *.jpeg *.webp)",
        )
        for value in paths:
            path = Path(value)
            self._append_card(path.stem, f"Product image: {path.name}")
        if paths:
            _show_status(self.status, f"Imported {len(paths)} image(s).")

    def _generate_draft(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            _show_status(self.status, "Select a product card first.", error=True)
            return
        article = self.table.item(row, 0)
        description = self.table.item(row, 1)
        prompt = "Write a concise catalog description for " + " ".join(
            item.text() for item in (article, description) if item is not None
        )
        try:
            draft = OpenAICompatibleAI(load_settings()).generate_draft(prompt)
        except AIError as error:
            _show_status(self.status, str(error), error=True)
            return
        self.table.setItem(row, 1, QTableWidgetItem(draft))
        _show_status(self.status, "AI draft added to the selected card.")

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export catalog", "catalog.xlsx", "Excel (*.xlsx)"
        )
        if not path:
            return
        cards: list[dict[str, object]] = []
        for row in range(self.table.rowCount()):
            values: dict[str, object] = {}
            for column, name in enumerate(self.COLUMNS):
                item = self.table.item(row, column)
                values[name] = item.text() if item is not None else ""
            cards.append(values)
        try:
            write_catalog(build_catalog_rows(cards), path)
        except (OSError, ValueError) as error:
            _show_status(self.status, str(error), error=True)
            return
        _show_status(self.status, f"Saved {path}")


class MarkingScreen(WorkspaceScreen):
    def __init__(self) -> None:
        super().__init__(
            "Marking Data Preparation",
            "Normalize an AI or 1C workbook against a selected synthetic classification reference.",
        )
        form = QFormLayout()
        self.source = QLineEdit()
        self.reference = QLineEdit()
        self.output = QLineEdit()
        self.mode = QComboBox()
        self.mode.addItems(["ai", "1c"])
        self.mapping = QLineEdit()
        self.mapping.setPlaceholderText('{"description":"Описание", "composition":"Состав", ...}')
        form.addRow("Source workbook", self._path_row(self.source, False))
        form.addRow("Reference workbook", self._path_row(self.reference, False))
        form.addRow("Output workbook", self._path_row(self.output, True))
        form.addRow("Source mode", self.mode)
        form.addRow("1C column mapping (JSON)", self.mapping)
        run_button = QPushButton("Prepare marking workbook")
        self.status = _status_label()
        form.addRow("", run_button)
        form.addRow("", self.status)
        self.add_card(form)
        self.content_layout.addStretch()
        run_button.clicked.connect(self._run)

    def _path_row(self, target: QLineEdit, save: bool) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        browse = _secondary_button("Browse")
        layout.addWidget(target)
        layout.addWidget(browse)

        def choose() -> None:
            if save:
                value, _ = QFileDialog.getSaveFileName(
                    self, "Select workbook", "marking.xlsx", "Excel (*.xlsx)"
                )
            else:
                value, _ = QFileDialog.getOpenFileName(
                    self, "Select workbook", "", "Excel (*.xlsx *.xls)"
                )
            if value:
                target.setText(value)

        browse.clicked.connect(choose)
        return widget

    def _run(self) -> None:
        try:
            source = pd.read_excel(self.source.text(), engine="calamine")
            reference = pd.read_excel(self.reference.text(), engine="calamine")
            mapping = json.loads(self.mapping.text()) if self.mapping.text().strip() else None
            normalized = normalize_source_dataframe(source, self.mode.currentText(), mapping)
            prepared = prepare_marking(normalized, reference, {})
            with pd.ExcelWriter(self.output.text(), engine="xlsxwriter") as writer:
                prepared.to_excel(writer, index=False)
        except (OSError, ValueError, json.JSONDecodeError) as error:
            _show_status(self.status, str(error), error=True)
            return
        _show_status(self.status, f"Saved {self.output.text()}")


class SummaryScreen(WorkspaceScreen):
    def __init__(self) -> None:
        super().__init__(
            "Product Summary",
            "Calculate total quantity and price from a compatible local workbook.",
        )
        form = QFormLayout()
        self.path = QLineEdit()
        browse = _secondary_button("Browse")
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.addWidget(self.path)
        row_layout.addWidget(browse)
        calculate = QPushButton("Calculate summary")
        self.result = QLabel("Choose a workbook to begin.")
        self.result.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow("Workbook", row)
        form.addRow("", calculate)
        form.addRow("Result", self.result)
        self.add_card(form)
        self.content_layout.addStretch()
        browse.clicked.connect(self._browse)
        calculate.clicked.connect(self._calculate)

    def _browse(self) -> None:
        value, _ = QFileDialog.getOpenFileName(self, "Select workbook", "", "Excel (*.xlsx *.xls)")
        if value:
            self.path.setText(value)

    def _calculate(self) -> None:
        try:
            result = compute_summary(self.path.text())
        except (OSError, ValueError) as error:
            _show_status(self.result, str(error), error=True)
            return
        _show_status(
            self.result,
            f"Quantity: {int(result['total_qty'])}  ·  Total: {result['total_price']:.2f}",
        )


class DocumentsScreen(WorkspaceScreen):
    def __init__(self) -> None:
        super().__init__(
            "QR / DataMatrix Documents",
            "Index PDF files from a selected folder, then search the local index by article, "
            "GTIN or serial.",
        )
        folder_controls = QHBoxLayout()
        self.folder = QLineEdit()
        self.folder.setObjectName("documents-folder")
        self.folder.setPlaceholderText("Folder containing PDF documents")
        browse_button = _secondary_button("Select PDF folder")
        browse_button.setObjectName("documents-browse")
        index_button = QPushButton("Index selected folder")
        index_button.setObjectName("documents-index")
        folder_controls.addWidget(self.folder)
        folder_controls.addWidget(browse_button)
        folder_controls.addWidget(index_button)

        search_controls = QHBoxLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText("Article, GTIN or serial")
        search_button = QPushButton("Search local index")
        search_controls.addWidget(self.query)
        search_controls.addWidget(search_button)
        self.results = QTableWidget(0, 4)
        self.results.setHorizontalHeaderLabels(("File", "Article", "GTIN", "Serial"))
        self.results.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.status = _status_label()
        self.status.setObjectName("documents-status")
        card_layout = QVBoxLayout()
        card_layout.addLayout(folder_controls)
        card_layout.addLayout(search_controls)
        card_layout.addWidget(self.results)
        card_layout.addWidget(self.status)
        self.add_card(card_layout)
        self.content_layout.addStretch()
        browse_button.clicked.connect(self._select_folder)
        index_button.clicked.connect(self._index_selected_folder)
        search_button.clicked.connect(self._search)
        self.query.returnPressed.connect(self._search)

    def _select_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "Select folder with PDF documents")
        if selected:
            self.folder.setText(selected)

    def _index_selected_folder(self) -> None:
        selected_folder = self.folder.text().strip()
        if not selected_folder:
            _show_status(self.status, "Select a folder to index first.", error=True)
            return

        index_path = user_data_directory() / "documents.sqlite3"
        try:
            connection = open_index(index_path)
            try:
                result = index_documents(connection, selected_folder, decode_pdf_codes)
            finally:
                connection.close()
        except (OSError, sqlite3.Error, ValueError) as error:
            _show_status(self.status, str(error), error=True)
            return

        summary = f"Indexed {len(result.documents)} code(s) from {selected_folder}."
        if result.failures:
            failure_details = "\n".join(
                f"{Path(failure.file_path).name}: {failure.error}"
                for failure in result.failures
            )
            _show_status(
                self.status,
                f"{summary} {len(result.failures)} file(s) failed:\n{failure_details}",
                error=True,
            )
            return
        _show_status(self.status, summary)

    def _search(self) -> None:
        index_path = user_data_directory() / "documents.sqlite3"
        try:
            connection = open_index(index_path)
            try:
                rows = search_index(connection, self.query.text())
            finally:
                connection.close()
        except (OSError, sqlite3.Error) as error:
            _show_status(self.status, str(error), error=True)
            return
        self.results.setRowCount(len(rows))
        for row_number, row in enumerate(rows):
            values = (row["file_path"], row["artikul"], row["gtin"], row["serial"])
            for column, value in enumerate(values):
                self.results.setItem(row_number, column, QTableWidgetItem(str(value or "")))
        _show_status(self.status, f"Found {len(rows)} result(s) in {index_path}")


class SettingsScreen(WorkspaceScreen):
    def __init__(self) -> None:
        super().__init__(
            "Settings and exports",
            "Configure optional AI and export defaults. Settings stay in your user-data directory.",
        )
        current = load_settings()
        form = QFormLayout()
        self.provider = QLineEdit(str(current.get("ai_provider", "openai")))
        self.model = QLineEdit(str(current.get("ai_model", "gpt-4.1-mini")))
        self.base_url = QLineEdit(str(current.get("ai_base_url", "https://api.openai.com/v1")))
        self.api_key = QLineEdit(str(current.get("ai_api_key", "")))
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.export_directory = QLineEdit(str(current.get("export_directory", "")))
        save_button = QPushButton("Save settings")
        self.status = _status_label()
        form.addRow("AI provider", self.provider)
        form.addRow("AI model", self.model)
        form.addRow("Compatible API base URL", self.base_url)
        form.addRow("API key", self.api_key)
        form.addRow("Default export directory", self.export_directory)
        form.addRow("", save_button)
        form.addRow("", self.status)
        self.add_card(form)
        self.content_layout.addStretch()
        save_button.clicked.connect(self._save)

    def _save(self) -> None:
        save_settings(
            {
                "ai_provider": self.provider.text().strip(),
                "ai_model": self.model.text().strip(),
                "ai_base_url": self.base_url.text().strip(),
                "ai_api_key": self.api_key.text().strip(),
                "export_directory": self.export_directory.text().strip(),
            }
        )
        _show_status(self.status, f"Saved to {user_data_directory() / 'settings.json'}")


class IpTableScreen(WorkspaceScreen):
    def __init__(self) -> None:
        super().__init__(
            "IP table",
            "Keep machine labels and addresses as local auxiliary data on this device only.",
        )
        actions = QHBoxLayout()
        add_button = _secondary_button("Add row")
        save_button = QPushButton("Save local table")
        actions.addWidget(add_button)
        actions.addStretch()
        actions.addWidget(save_button)
        self.table = QTableWidget(0, 2)
        self.table.setObjectName("ip-table")
        self.table.setHorizontalHeaderLabels(("Label", "Address"))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.status = _status_label()
        card_layout = QVBoxLayout()
        card_layout.addLayout(actions)
        card_layout.addWidget(self.table)
        card_layout.addWidget(self.status)
        self.add_card(card_layout)
        self.content_layout.addStretch()
        self._load()
        add_button.clicked.connect(self._add_row)
        save_button.clicked.connect(self._save)

    def _load(self) -> None:
        rows = load_json("ip_table.json", [])
        if not isinstance(rows, list):
            return
        for row in rows:
            if isinstance(row, dict):
                self._add_row(str(row.get("label", "")), str(row.get("address", "")))

    def _add_row(self, label: str = "", address: str = "") -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(label))
        self.table.setItem(row, 1, QTableWidgetItem(address))

    def _save(self) -> None:
        rows = []
        for row in range(self.table.rowCount()):
            label = self.table.item(row, 0)
            address = self.table.item(row, 1)
            rows.append(
                {
                    "label": label.text() if label else "",
                    "address": address.text() if address else "",
                }
            )
        save_json("ip_table.json", rows)
        _show_status(self.status, "Saved local IP table.")


class NotesScreen(WorkspaceScreen):
    def __init__(self) -> None:
        super().__init__(
            "Notes",
            "Keep reminders on this device. Notes are never imported from legacy files.",
        )
        self.editor = QTextEdit()
        self.editor.setObjectName("notes-editor")
        self.editor.setPlaceholderText("Write a local reminder…")
        self.editor.setPlainText(load_text("notes.txt"))
        save_button = QPushButton("Save local notes")
        save_button.setObjectName("notes-save")
        self.status = _status_label()
        card_layout = QVBoxLayout()
        card_layout.addWidget(self.editor)
        card_layout.addWidget(save_button, alignment=Qt.AlignmentFlag.AlignRight)
        card_layout.addWidget(self.status)
        self.add_card(card_layout)
        self.content_layout.addStretch()
        save_button.clicked.connect(self._save)

    def _save(self) -> None:
        save_text("notes.txt", self.editor.toPlainText())
        _show_status(self.status, "Saved locally.")


WORKSPACES = (
    ("AI Catalog Builder", CatalogScreen),
    ("Marking Data Preparation", MarkingScreen),
    ("Product Summary", SummaryScreen),
    ("QR / DataMatrix Documents", DocumentsScreen),
    ("Settings and exports", SettingsScreen),
    ("IP table", IpTableScreen),
    ("Notes", NotesScreen),
)
