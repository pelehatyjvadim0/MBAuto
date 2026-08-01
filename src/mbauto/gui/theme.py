APP_STYLESHEET = """
QMainWindow, QWidget#app-shell { background: #F7F9FC; color: #172033; }
QFrame#navigation-rail { background: #172033; border: 0; }
QLabel#brand { color: #FFFFFF; font-size: 24px; font-weight: 700; }
QLabel#brand-caption { color: #A9B7CE; font-size: 12px; }
QPushButton[workspace-navigation="true"] {
    background: transparent; color: #D7E0EE; border: 0; border-radius: 7px;
    padding: 11px 13px; text-align: left; font-weight: 600;
}
QPushButton[workspace-navigation="true"]:hover { background: #24324B; }
QPushButton[workspace-navigation="true"]:checked { background: #276EF1; color: white; }
QLabel#workspace-title { font-size: 24px; font-weight: 700; color: #172033; }
QLabel#workspace-description { color: #52617A; font-size: 13px; }
QFrame#content-card {
    background: #FFFFFF; border: 1px solid #D9E1ED; border-radius: 10px;
}
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QTableWidget {
    background: #FFFFFF; border: 1px solid #C8D2E1; border-radius: 6px; padding: 7px;
    selection-background-color: #276EF1;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus,
QTableWidget:focus { border: 1px solid #276EF1; }
QPushButton { background: #276EF1; color: white; border: 0; border-radius: 6px;
    padding: 8px 14px; font-weight: 600; }
QPushButton:hover { background: #1E5DCE; }
QPushButton[secondary="true"] { background: #E8EEF7; color: #24324B; }
QLabel#status-strip {
    background: #EAF0FA; color: #465671; border: 1px solid #D1DCEC;
    border-radius: 7px; padding: 8px; font-family: monospace;
}
QLabel[status="error"] { color: #A33B20; }
QLabel[status="success"] { color: #24704A; }
"""
