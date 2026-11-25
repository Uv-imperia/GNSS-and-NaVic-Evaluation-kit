"""
KPI Card widget for GNSS Analyzer Evaluator tab.
"""

from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout
from gui.theme import THEMES


class KPICard(QFrame):
    def __init__(self, title: str, val1: str, val2: str, accent_color: str, parent=None):
        super().__init__(parent)
        self.accent_color = accent_color
        self.setObjectName("CardPanel")

        vbox = QVBoxLayout(self)
        vbox.setContentsMargins(8, 6, 8, 6)
        vbox.setSpacing(2)

        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet("font-size: 10px; font-weight: bold; color: #64748B;")

        self.lbl_val1 = QLabel(val1)
        self.lbl_val1.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {accent_color};")

        self.lbl_val2 = QLabel(val2)
        self.lbl_val2.setStyleSheet("font-size: 10px; color: #475569;")

        vbox.addWidget(self.lbl_title)
        vbox.addWidget(self.lbl_val1)
        vbox.addWidget(self.lbl_val2)

    def update_values(self, val1: str, val2: str):
        self.lbl_val1.setText(val1)
        self.lbl_val2.setText(val2)

    def apply_theme(self, theme_key: str):
        t = THEMES[theme_key]
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {t['bg_panel']};
                border: 1px solid {t['border']};
                border-left: 4px solid {self.accent_color};
                border-radius: 4px;
                padding: 4px;
            }}
            QLabel {{
                background-color: transparent;
                color: {t['text_primary']};
            }}
        """)
