"""Main MBAuto window and workflow navigation."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from mbauto.gui.screens import WORKSPACES
from mbauto.gui.theme import APP_STYLESHEET
from mbauto.infrastructure.settings import user_data_directory


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("MBAuto · public workbench")
        self.resize(1180, 760)
        self.setMinimumSize(940, 620)
        self.setStyleSheet(APP_STYLESHEET)

        shell = QWidget()
        shell.setObjectName("app-shell")
        shell_layout = QHBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)

        rail = QFrame()
        rail.setObjectName("navigation-rail")
        rail.setFixedWidth(270)
        rail_layout = QVBoxLayout(rail)
        rail_layout.setContentsMargins(18, 24, 18, 20)
        rail_layout.setSpacing(7)
        brand = QLabel("MBAuto")
        brand.setObjectName("brand")
        caption = QLabel("LOCAL PRODUCT WORKBENCH")
        caption.setObjectName("brand-caption")
        rail_layout.addWidget(brand)
        rail_layout.addWidget(caption)
        rail_layout.addSpacing(18)

        self.stack = QStackedWidget()
        self.navigation = QButtonGroup(self)
        self.navigation.setExclusive(True)
        for index, (title, screen_type) in enumerate(WORKSPACES):
            button = QPushButton(title)
            button.setCheckable(True)
            button.setProperty("workspace-navigation", True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda _checked=False, page=index: self.stack.setCurrentIndex(page)
            )
            self.navigation.addButton(button, index)
            rail_layout.addWidget(button)
            self.stack.addWidget(screen_type())
            if index == 0:
                button.setChecked(True)
        rail_layout.addStretch()
        local_label = QLabel("Runtime data\n" + str(user_data_directory()))
        local_label.setObjectName("status-strip")
        local_label.setWordWrap(True)
        local_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        rail_layout.addWidget(local_label)

        shell_layout.addWidget(rail)
        shell_layout.addWidget(self.stack, 1)
        self.setCentralWidget(shell)
