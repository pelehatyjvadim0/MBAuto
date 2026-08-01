"""The single GUI process entrypoint."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from mbauto.gui.main_window import MainWindow


def main() -> None:
    application = QApplication.instance() or QApplication(sys.argv)
    application.setApplicationName("MBAuto")
    application.setOrganizationName("MBAuto")
    window = MainWindow()
    window.show()
    raise SystemExit(application.exec())
