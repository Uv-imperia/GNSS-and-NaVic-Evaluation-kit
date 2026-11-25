"""
Theme and styling engine for GNSS Analyzer.
Provides high-contrast Light and Dark mode palettes and CSS stylesheet generators.
"""

import os
from typing import Any, Dict
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPixmap

THEMES: Dict[str, Dict[str, Any]] = {
    'light': {
        'bg_app': '#F8FAFC',
        'bg_panel': '#FFFFFF',
        'bg_sub': '#F1F5F9',
        'border': '#CBD5E1',
        'text_primary': '#0F172A',
        'text_muted': '#475569',
        'plot_bg': '#FFFFFF',
        'plot_axes': '#FFFFFF',
        'plot_grid': '#94A3B8',
        'plot_text': '#0F172A',
        'card_bg': '#E8F0FE',
        'card_title': '#374151',
        'card_val': '#1D4ED8',
        'nmea_bg': '#F0FDF4',
        'nmea_fg': '#166534',
        'btn_active': '#16A34A',
        'btn_inactive': '#E2E8F0',
        'btn_text_inactive': '#475569',
        'groupbox_title': '#1E293B',
        'preview_bg': '#F1F5F9',
        'preview_border': '#CBD5E1',
        'muted_text': '#475569',
    },
    'dark': {
        'bg_app': '#0B1120',
        'bg_panel': '#0F172A',
        'bg_sub': '#1E293B',
        'border': '#334155',
        'text_primary': '#F8FAFC',
        'text_muted': '#94A3B8',
        'plot_bg': '#0F172A',
        'plot_axes': '#0B1120',
        'plot_grid': '#475569',
        'plot_text': '#F8FAFC',
        'card_bg': '#1E293B',
        'card_title': '#94A3B8',
        'card_val': '#38BDF8',
        'nmea_bg': '#0F172A',
        'nmea_fg': '#22C55E',
        'btn_active': '#16A34A',
        'btn_inactive': '#334155',
        'btn_text_inactive': '#CBD5E1',
        'groupbox_title': '#94A3B8',
        'preview_bg': '#1E293B',
        'preview_border': '#334155',
        'muted_text': '#94A3B8',
    }
}


def get_dropdown_arrow_icon_path(theme_key: str) -> str:
    """Returns absolute path to a crisp downward arrow 'v' PNG icon for QComboBox."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    icons_dir = os.path.join(base_dir, "gui", "icons")
    os.makedirs(icons_dir, exist_ok=True)
    filename = f"arrow_down_{theme_key}.png"
    filepath = os.path.join(icons_dir, filename)

    if not os.path.exists(filepath):
        pm = QPixmap(16, 16)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = "#0F172A" if theme_key == "light" else "#F8FAFC"
        pen = QPen(QColor(color), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.drawLine(3, 5, 8, 10)
        p.drawLine(8, 10, 13, 5)
        p.end()
        pm.save(filepath, "PNG")

    return filepath.replace("\\", "/")


def get_theme_stylesheet(theme_key: str) -> str:
    """Generates comprehensive PyQt6 application stylesheet for the given theme."""
    t = THEMES.get(theme_key, THEMES['light'])
    arrow_icon = get_dropdown_arrow_icon_path(theme_key)

    return f"""
        QMainWindow {{
            background-color: {t['bg_app']};
        }}
        QWidget {{
            background-color: {t['bg_app']};
            color: {t['text_primary']};
        }}
        QTabWidget::pane {{
            border: 1px solid {t['border']};
            background-color: {t['bg_panel']};
        }}
        QTabWidget > QWidget {{
            background-color: {t['bg_panel']};
        }}
        QTabBar::tab {{
            font-size: 12px;
            font-weight: bold;
            padding: 7px 20px;
            background-color: {t['bg_sub']};
            color: {t['text_muted']};
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
            margin-right: 2px;
        }}
        QTabBar::tab:selected {{
            background-color: #0284C7;
            color: white;
        }}
        QGroupBox {{
            color: {t['groupbox_title']};
            font-weight: bold;
            font-size: 11px;
            border: 1px solid {t['border']};
            border-radius: 4px;
            margin-top: 8px;
            padding-top: 6px;
            background-color: {t['bg_panel']};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 4px;
            color: {t['groupbox_title']};
        }}
        QFrame#TopToolbar {{
            background-color: {t['bg_panel']};
            border: 1px solid {t['border']};
            border-radius: 4px;
        }}
        QFrame#CardPanel {{
            background-color: {t['bg_panel']};
            border: 1px solid {t['border']};
            border-radius: 4px;
        }}
        QFrame#TelemetryBox {{
            background-color: {t['bg_sub']};
            border: 1px solid {t['border']};
            border-radius: 4px;
        }}
        QLabel {{
            color: {t['text_primary']};
            background-color: transparent;
        }}
        QLabel#BadgeFix {{
            background-color: #16A34A;
            color: white;
            font-size: 11px;
            font-weight: bold;
            padding: 4px 8px;
            border-radius: 3px;
        }}
        QLabel#DopBadge {{
            background-color: {t['card_bg']};
            color: {t['card_val']};
            font-family: 'Consolas', monospace;
            font-size: 12px;
            font-weight: bold;
            padding: 3px 6px;
            border-radius: 3px;
        }}
        QLabel#DopTitle {{
            font-size: 10px;
            font-weight: bold;
            color: {t['muted_text']};
            background-color: transparent;
        }}
        QPushButton {{
            background-color: {t['bg_sub']};
            color: {t['text_primary']};
            border: 1px solid {t['border']};
            border-radius: 3px;
            padding: 3px 8px;
        }}
        QPushButton:hover {{
            background-color: {t['border']};
        }}
        QComboBox {{
            background-color: {t['bg_panel']};
            color: {t['text_primary']};
            border: 1px solid {t['border']};
            padding: 3px 22px 3px 6px;
            border-radius: 4px;
        }}
        QComboBox:editable {{
            background-color: {t['bg_panel']};
        }}
        QComboBox:editable QLineEdit {{
            background-color: {t['bg_panel']};
            color: {t['text_primary']};
            border: none;
            padding: 1px 4px;
        }}
        QComboBox QAbstractItemView {{
            background-color: {t['bg_panel']};
            color: {t['text_primary']};
            selection-background-color: #0284C7;
            selection-color: white;
        }}
        QComboBox::drop-down {{
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 20px;
            border-left: 1px solid {t['border']};
            border-top-right-radius: 4px;
            border-bottom-right-radius: 4px;
            background-color: {t['bg_sub']};
        }}
        QComboBox::down-arrow {{
            image: url("{arrow_icon}");
            width: 10px;
            height: 10px;
        }}
        QLineEdit {{
            background-color: {t['bg_panel']};
            color: {t['text_primary']};
            border: 1px solid {t['border']};
            padding: 3px;
            border-radius: 3px;
        }}
        QCheckBox {{
            color: {t['text_primary']};
            background-color: transparent;
        }}
        QTableWidget {{
            background-color: {t['bg_panel']};
            color: {t['text_primary']};
            gridline-color: {t['border']};
            font-size: 11px;
        }}
        QTableWidget::item {{
            color: {t['text_primary']};
        }}
        QTableWidget::item:alternate {{
            background-color: {t['bg_sub']};
        }}
        QHeaderView::section {{
            background-color: {t['bg_sub']};
            color: {t['text_primary']};
            font-weight: bold;
            padding: 4px;
            border: 1px solid {t['border']};
        }}
        QTextEdit {{
            background-color: {t['bg_panel']};
            color: {t['text_primary']};
            border: 1px solid {t['border']};
            border-radius: 4px;
        }}
        QScrollBar:vertical {{
            background-color: {t['bg_sub']};
            width: 10px;
        }}
        QScrollBar::handle:vertical {{
            background-color: {t['border']};
            border-radius: 4px;
        }}
        QProgressBar {{
            background-color: {t['bg_sub']};
            border: 1px solid {t['border']};
            border-radius: 3px;
            text-align: center;
            color: {t['text_primary']};
        }}
        QProgressBar::chunk {{
            background-color: #0284C7;
            border-radius: 3px;
        }}
        QSplitter::handle {{
            background-color: {t['border']};
        }}
    """
