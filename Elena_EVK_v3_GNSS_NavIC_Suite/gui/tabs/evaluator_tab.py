"""
Evaluator Tab Module for GNSS Analyzer.
Implements the 4-Pillars Performance Benchmark Suite:
1. Positioning Accuracy & Dispersion (ENU Scatter & CDF Curve)
2. RF Signal Quality (C/N0 vs Elevation & PRN Usage Table)
3. Satellite Geometry (PDOP, HDOP, VDOP)
4. Fix Reliability & Mission Grade
"""

from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from gui.widgets.kpi_card import KPICard
from gui.theme import THEMES


class EvaluatorTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.app = parent
        self.current_theme = 'light'
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Action Toolbar
        eval_bar = QFrame()
        eval_bar.setObjectName("CardPanel")
        bar_layout = QHBoxLayout(eval_bar)

        self.btn_upload_eval = QPushButton("📤 Upload NMEA File (.txt, .nmea, .log)")
        self.btn_upload_eval.setStyleSheet("background-color: #2563EB; color: white; font-weight: bold; padding: 7px 16px; border-radius: 4px;")
        bar_layout.addWidget(self.btn_upload_eval)

        self.btn_eval_current = QPushButton("⚡ Evaluate Active Recorded Log")
        self.btn_eval_current.setStyleSheet("background-color: #16A34A; color: white; font-weight: bold; padding: 7px 16px; border-radius: 4px;")
        bar_layout.addWidget(self.btn_eval_current)

        self.btn_export_eval_report = QPushButton("📄 Export Full HTML / PDF Report")
        self.btn_export_eval_report.setStyleSheet("background-color: #D97706; color: white; font-weight: bold; padding: 7px 16px; border-radius: 4px;")
        self.btn_export_eval_report.setEnabled(False)
        bar_layout.addWidget(self.btn_export_eval_report)

        bar_layout.addStretch()
        self.lbl_eval_status = QLabel("Status: Ready to Evaluate")
        self.lbl_eval_status.setObjectName("StatusLabel")
        bar_layout.addWidget(self.lbl_eval_status)
        layout.addWidget(eval_bar)

        # 4 Two-Tier KPI Cards
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(8)

        self.card_acc = KPICard("1. POSITIONING ACCURACY", "CEP 50%: -- m", "2DRMS: -- m | 2σ Vert: -- m", "#2563EB")
        self.card_rf = KPICard("2. RF SIGNAL QUALITY", "NavIC L5: -- dB-Hz", "GPS: -- dB-Hz | -- Sats Used", "#D97706")
        self.card_geom = KPICard("3. SATELLITE GEOMETRY", "PDOP: -- (Optimal)", "HDOP: -- | VDOP: --", "#9333EA")
        self.card_rel = KPICard("4. FIX RELIABILITY", "--% Availability", "TTFF: -- s | Grade: --", "#16A34A")

        for c in [self.card_acc, self.card_rf, self.card_geom, self.card_rel]:
            cards_layout.addWidget(c)
        layout.addLayout(cards_layout)

        # 4 Pillar Sub-Tabs
        self.eval_subtabs = QTabWidget()

        # Sub-tab 1: Accuracy & Dispersion
        sub_acc = QWidget()
        sub_acc_layout = QHBoxLayout(sub_acc)
        self.fig_eval_enu = Figure(facecolor="#FFFFFF")
        self.canvas_eval_enu = FigureCanvas(self.fig_eval_enu)
        sub_acc_layout.addWidget(self.canvas_eval_enu)

        self.fig_eval_cdf = Figure(facecolor="#FFFFFF")
        self.canvas_eval_cdf = FigureCanvas(self.fig_eval_cdf)
        sub_acc_layout.addWidget(self.canvas_eval_cdf)
        self.eval_subtabs.addTab(sub_acc, "🎯 Accuracy & Dispersion (ENU & CDF)")

        # Sub-tab 2: RF Signal Quality
        sub_rf = QWidget()
        sub_rf_layout = QHBoxLayout(sub_rf)
        self.fig_eval_rf = Figure(facecolor="#FFFFFF")
        self.canvas_eval_rf = FigureCanvas(self.fig_eval_rf)
        sub_rf_layout.addWidget(self.canvas_eval_rf, stretch=3)

        self.table_eval_prn = QTableWidget(0, 5)
        self.table_eval_prn.setHorizontalHeaderLabels(["Const", "PRN", "Mean C/N₀", "Peak C/N₀", "Usage %"])
        self.table_eval_prn.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_eval_prn.setAlternatingRowColors(True)
        sub_rf_layout.addWidget(self.table_eval_prn, stretch=2)
        self.eval_subtabs.addTab(sub_rf, "📶 RF Signal Quality (C/N₀ vs Elevation)")

        # Sub-tab 3: Geometry & Reliability
        sub_geom = QWidget()
        sub_geom_layout = QVBoxLayout(sub_geom)
        self.txt_eval_summary = QTextEdit()
        self.txt_eval_summary.setReadOnly(True)
        self.txt_eval_summary.setStyleSheet("font-family: 'Consolas', monospace; font-size: 11px;")
        sub_geom_layout.addWidget(self.txt_eval_summary)
        self.eval_subtabs.addTab(sub_geom, "🌐 Geometry & Reliability Analysis")

        layout.addWidget(self.eval_subtabs, stretch=1)

    def set_theme(self, theme_key: str):
        self.current_theme = theme_key
        t = THEMES[theme_key]
        for fig in [self.fig_eval_enu, self.fig_eval_cdf, self.fig_eval_rf]:
            fig.set_facecolor(t['plot_bg'])
        self.canvas_eval_enu.draw_idle()
        self.canvas_eval_cdf.draw_idle()
        self.canvas_eval_rf.draw_idle()

        for card in [self.card_acc, self.card_rf, self.card_geom, self.card_rel]:
            card.apply_theme(theme_key)
