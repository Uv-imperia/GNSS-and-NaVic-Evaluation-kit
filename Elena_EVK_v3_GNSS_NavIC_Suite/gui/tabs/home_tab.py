"""
Home Tab Module for GNSS Analyzer.
Provides the 4-panel real-time operational dashboard:
1. Satellite Tracking Table (PRN, Health, SNR, AZM, ELV) with Constellation filter
2. Live Raw NMEA Console with Pause, Resume, and Clear
3. Carrier-to-Noise Density (SNR / C/N0) Bar Chart
4. Polar Sky View (0 - 360°) with Dual Time (IST/UTC-0), Coordinates & DOPs
"""

from typing import Any, Dict
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.nmea_parser import CONSTELLATION_CONFIG
from gui.widgets.sky_plot import SkyPlotWidget
from gui.widgets.snr_plot import SNRPlotWidget


class HomeTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.app = parent
        self.maximized_panel: int = 0
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        # ---------------------------------------------------------
        # TOP TOOLBAR: COM, Baud, ON/OFF, Refresh, Mode, Sim
        # ---------------------------------------------------------
        self.top_toolbar = QFrame()
        self.top_toolbar.setObjectName("TopToolbar")
        top_layout = QHBoxLayout(self.top_toolbar)
        top_layout.setContentsMargins(8, 4, 8, 4)
        top_layout.setSpacing(8)

        # COM Port Selector
        lbl_port = QLabel("COM Port:")
        lbl_port.setStyleSheet("font-weight: bold; font-size: 11px;")
        top_layout.addWidget(lbl_port)

        self.port_combo = QComboBox()
        self.port_combo.setEditable(True)
        self.port_combo.setMinimumWidth(135)
        top_layout.addWidget(self.port_combo)

        # Refresh Button ⟳
        self.btn_refresh_ports = QPushButton("⟳")
        self.btn_refresh_ports.setToolTip("Auto-Scan COM Ports")
        top_layout.addWidget(self.btn_refresh_ports)

        # Baud Rate Selector (Standard list + Manual Entry)
        lbl_baud = QLabel("Baud:")
        lbl_baud.setStyleSheet("font-weight: bold; font-size: 11px;")
        top_layout.addWidget(lbl_baud)

        self.baud_combo = QComboBox()
        self.baud_combo.setEditable(True)
        self.baud_combo.addItems([
            "4800", "9600", "19200", "38400", "57600",
            "115200", "230400", "460800", "921600"
        ])
        self.baud_combo.setCurrentText("115200")
        self.baud_combo.setMinimumWidth(115)
        self.baud_combo.setToolTip("Select standard baud rate or type any custom baud rate manually")
        top_layout.addWidget(self.baud_combo)

        # Connect Live ON and OFF Buttons
        lbl_conn = QLabel("Connect:")
        lbl_conn.setStyleSheet("font-weight: bold; font-size: 11px;")
        top_layout.addWidget(lbl_conn)

        self.btn_connect_on = QPushButton("ON")
        self.btn_connect_on.setFixedWidth(42)
        self.btn_connect_on.setToolTip("Connect to Serial Port")
        top_layout.addWidget(self.btn_connect_on)

        self.btn_connect_off = QPushButton("OFF")
        self.btn_connect_off.setFixedWidth(42)
        self.btn_connect_off.setToolTip("Disconnect Serial Port")
        top_layout.addWidget(self.btn_connect_off)

        # Simulator & File Replay Shortcuts
        self.btn_sim = QPushButton("▶ Run Sim")
        self.btn_sim.setCheckable(True)
        top_layout.addWidget(self.btn_sim)

        self.btn_stream_file = QPushButton("📁 Stream File")
        self.btn_stream_file.setCheckable(True)
        top_layout.addWidget(self.btn_stream_file)

        # Theme Switcher (☀️ Light Mode / 🌙 Dark Mode)
        self.btn_theme_toggle = QPushButton("🌙 Dark Mode")
        self.btn_theme_toggle.setToolTip("Switch GUI Theme between Light and Dark")
        top_layout.addWidget(self.btn_theme_toggle)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        top_layout.addWidget(sep)

        self.badge_fix = QLabel("FIX: --")
        self.badge_fix.setObjectName("BadgeFix")
        top_layout.addWidget(self.badge_fix)

        top_layout.addStretch()
        layout.addWidget(self.top_toolbar)

        # ---------------------------------------------------------
        # 4 PANELS WITH MAXIMIZE / RESTORE CAPABILITY
        # ---------------------------------------------------------
        self.main_split_horizontal = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(self.main_split_horizontal, stretch=1)

        # Left Column Splitter: Panel 1 (Sat Table) & Panel 2 (Raw NMEA)
        self.left_split = QSplitter(Qt.Orientation.Vertical)
        self.main_split_horizontal.addWidget(self.left_split)

        # Center Column: Panel 3 (SNR Bar Charts)
        self.center_split = QSplitter(Qt.Orientation.Vertical)
        self.main_split_horizontal.addWidget(self.center_split)

        # Right Column: Panel 4 (Polar Sky View & Telemetry)
        self.right_split = QSplitter(Qt.Orientation.Vertical)
        self.main_split_horizontal.addWidget(self.right_split)

        # =========================================================
        # PANEL 1: SATELLITE TRACKING TABLE (Top-Left)
        # =========================================================
        self.panel_sat_table = QFrame()
        self.panel_sat_table.setObjectName("CardPanel")
        p1_layout = QVBoxLayout(self.panel_sat_table)
        p1_layout.setContentsMargins(6, 6, 6, 6)
        p1_layout.setSpacing(4)

        p1_hdr = QHBoxLayout()
        lbl_p1 = QLabel("🛰️ Satellite Tracking (Good Signal Only)")
        lbl_p1.setStyleSheet("font-weight: bold; font-size: 11px;")
        p1_hdr.addWidget(lbl_p1)
        p1_hdr.addStretch()

        self.btn_max_p1 = QPushButton("🗖")
        self.btn_max_p1.setToolTip("Maximize / Restore Satellite Table")
        self.btn_max_p1.setFixedSize(24, 20)
        self.btn_max_p1.clicked.connect(lambda: self.toggle_maximize_panel(1))
        p1_hdr.addWidget(self.btn_max_p1)
        p1_layout.addLayout(p1_hdr)

        # Constellation Filter Dropdown
        filter_bar = QHBoxLayout()
        lbl_const = QLabel("Constellation: ▾")
        lbl_const.setStyleSheet("font-weight: bold; font-size: 11px;")
        filter_bar.addWidget(lbl_const)

        self.const_filter_combo = QComboBox()
        self.const_filter_combo.addItems([
            "All GNSS", "GPS", "NavIC-L5", "GLONASS", "BeiDou", "Galileo"
        ])
        self.const_filter_combo.setCurrentText("All GNSS")
        self.const_filter_combo.setToolTip("Select GNSS constellation to filter tracking view")
        self.const_filter_combo.setMinimumWidth(110)
        self.const_filter_combo.setMaximumWidth(130)
        filter_bar.addWidget(self.const_filter_combo)
        filter_bar.addStretch()
        p1_layout.addLayout(filter_bar)

        # Satellite Table: PRN, Health, SNR, AZM, ELV
        self.sat_table = QTableWidget(0, 5)
        self.sat_table.setHorizontalHeaderLabels(["PRN", "Health", "SNR (dB-Hz)", "AZM (°)", "ELV (°)"])
        self.sat_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sat_table.horizontalHeader().setStyleSheet("font-size: 10px; font-weight: bold;")
        self.sat_table.verticalHeader().setVisible(False)
        self.sat_table.setAlternatingRowColors(True)
        p1_layout.addWidget(self.sat_table)
        self.left_split.addWidget(self.panel_sat_table)

        # =========================================================
        # PANEL 2: LIVE RAW NMEA STREAM (Bottom-Left)
        # =========================================================
        self.panel_nmea_feed = QFrame()
        self.panel_nmea_feed.setObjectName("CardPanel")
        p2_layout = QVBoxLayout(self.panel_nmea_feed)
        p2_layout.setContentsMargins(6, 6, 6, 6)
        p2_layout.setSpacing(4)

        p2_hdr = QHBoxLayout()
        lbl_p2 = QLabel("NMEA (Live Stream Feed)")
        lbl_p2.setStyleSheet("font-weight: bold; font-size: 11px;")
        p2_hdr.addWidget(lbl_p2)
        p2_hdr.addStretch()

        self.btn_pause_stream = QPushButton("⏸ Pause")
        self.btn_pause_stream.setToolTip("Freeze NMEA text view to inspect and scroll lines")
        p2_hdr.addWidget(self.btn_pause_stream)

        self.btn_resume_stream = QPushButton("▶ Resume")
        self.btn_resume_stream.setEnabled(False)
        self.btn_resume_stream.setToolTip("Resume live streaming NMEA lines")
        p2_hdr.addWidget(self.btn_resume_stream)

        self.btn_clear_stream = QPushButton("Clear")
        self.btn_clear_stream.setToolTip("Clear current console text")
        p2_hdr.addWidget(self.btn_clear_stream)

        self.btn_max_p2 = QPushButton("🗖")
        self.btn_max_p2.setToolTip("Maximize / Restore NMEA Feed")
        self.btn_max_p2.setFixedSize(24, 20)
        self.btn_max_p2.clicked.connect(lambda: self.toggle_maximize_panel(2))
        p2_hdr.addWidget(self.btn_max_p2)
        p2_layout.addLayout(p2_hdr)

        self.txt_raw_terminal = QPlainTextEdit()
        self.txt_raw_terminal.setReadOnly(True)
        self.txt_raw_terminal.setMaximumBlockCount(1000)
        self.txt_raw_terminal.setObjectName("NmeaTerminal")
        p2_layout.addWidget(self.txt_raw_terminal)
        self.left_split.addWidget(self.panel_nmea_feed)

        # =========================================================
        # PANEL 3: SNR BAR CHARTS (Center Column)
        # =========================================================
        self.panel_snr_bars = QFrame()
        self.panel_snr_bars.setObjectName("CardPanel")
        p3_layout = QVBoxLayout(self.panel_snr_bars)
        p3_layout.setContentsMargins(6, 6, 6, 6)
        p3_layout.setSpacing(4)

        p3_hdr = QHBoxLayout()
        lbl_p3 = QLabel("📊 Carrier-to-Noise Density (SNR / C/N₀)")
        lbl_p3.setStyleSheet("font-weight: bold; font-size: 11px;")
        p3_hdr.addWidget(lbl_p3)
        p3_hdr.addStretch()

        self.btn_max_p3 = QPushButton("🗖")
        self.btn_max_p3.setToolTip("Maximize / Restore SNR Bar Chart")
        self.btn_max_p3.setFixedSize(24, 20)
        self.btn_max_p3.clicked.connect(lambda: self.toggle_maximize_panel(3))
        p3_hdr.addWidget(self.btn_max_p3)
        p3_layout.addLayout(p3_hdr)

        self.snr_plot_widget = SNRPlotWidget(self)
        p3_layout.addWidget(self.snr_plot_widget)
        self.center_split.addWidget(self.panel_snr_bars)

        # =========================================================
        # PANEL 4: POLAR SKY VIEW & TELEMETRY (Right Column)
        # =========================================================
        self.panel_sky_view = QFrame()
        self.panel_sky_view.setObjectName("CardPanel")
        p4_layout = QVBoxLayout(self.panel_sky_view)
        p4_layout.setContentsMargins(6, 6, 6, 6)
        p4_layout.setSpacing(4)

        p4_hdr = QHBoxLayout()
        lbl_p4 = QLabel("Sky View (0-360° Degrees & Active Satellites)")
        lbl_p4.setStyleSheet("font-weight: bold; font-size: 11px;")
        p4_hdr.addWidget(lbl_p4)
        p4_hdr.addStretch()

        self.btn_max_p4 = QPushButton("🗖")
        self.btn_max_p4.setToolTip("Maximize / Restore Sky View & Telemetry")
        self.btn_max_p4.setFixedSize(24, 20)
        self.btn_max_p4.clicked.connect(lambda: self.toggle_maximize_panel(4))
        p4_hdr.addWidget(self.btn_max_p4)
        p4_layout.addLayout(p4_hdr)

        # Legend Bar
        legend_row = QHBoxLayout()
        legend_row.setSpacing(8)
        self.legend_labels = {}
        for const, cfg in CONSTELLATION_CONFIG.items():
            lbl = QLabel(f"● {cfg['badge']}: 0")
            lbl.setStyleSheet(f"color: {cfg['color']}; font-weight: bold; font-size: 10px;")
            legend_row.addWidget(lbl)
            self.legend_labels[const] = lbl
        legend_row.addStretch()
        p4_layout.addLayout(legend_row)

        self.sky_plot_widget = SkyPlotWidget(self)
        p4_layout.addWidget(self.sky_plot_widget, stretch=3)

        # Telemetry Details
        self.telemetry_box = QFrame()
        self.telemetry_box.setObjectName("TelemetryBox")
        t_layout = QVBoxLayout(self.telemetry_box)
        t_layout.setContentsMargins(8, 6, 8, 6)
        t_layout.setSpacing(4)

        # Dual Date/Time Display: UTC-0 and IST
        self.lbl_time_ist = QLabel("Date / Time (IST): --")
        self.lbl_time_ist.setStyleSheet("font-weight: bold; font-size: 11px;")
        t_layout.addWidget(self.lbl_time_ist)

        self.lbl_time_utc = QLabel("Date / Time (UTC-0): --")
        self.lbl_time_utc.setStyleSheet("color: #475569; font-size: 10px;")
        t_layout.addWidget(self.lbl_time_utc)

        # Coordinates & Altitude
        self.lbl_tele_lat = QLabel("Latitude: --")
        self.lbl_tele_lat.setStyleSheet("font-size: 11px; font-weight: bold;")
        t_layout.addWidget(self.lbl_tele_lat)

        self.lbl_tele_lon = QLabel("Longitude: --")
        self.lbl_tele_lon.setStyleSheet("font-size: 11px; font-weight: bold;")
        t_layout.addWidget(self.lbl_tele_lon)

        self.lbl_tele_alt = QLabel("Altitude: --")
        self.lbl_tele_alt.setStyleSheet("font-size: 11px; font-weight: bold;")
        t_layout.addWidget(self.lbl_tele_alt)

        # Copy Position Button
        self.btn_copy_pos = QPushButton("Copy Position")
        self.btn_copy_pos.setStyleSheet("background-color: #0284C7; color: white; font-weight: bold; padding: 4px; border-radius: 3px;")
        t_layout.addWidget(self.btn_copy_pos)

        # DOP Cards (PDOP, HDOP, VDOP)
        dop_grid = QGridLayout()
        dop_grid.setSpacing(4)

        lbl_pdop_t = QLabel("PDOP")
        lbl_pdop_t.setObjectName("DopTitle")
        self.val_pdop = QLabel("1.11")
        self.val_pdop.setObjectName("DopBadge")

        lbl_hdop_t = QLabel("HDOP")
        lbl_hdop_t.setObjectName("DopTitle")
        self.val_hdop = QLabel("0.59")
        self.val_hdop.setObjectName("DopBadge")

        lbl_vdop_t = QLabel("VDOP")
        lbl_vdop_t.setObjectName("DopTitle")
        self.val_vdop = QLabel("0.94")
        self.val_vdop.setObjectName("DopBadge")

        dop_grid.addWidget(lbl_pdop_t, 0, 0)
        dop_grid.addWidget(self.val_pdop, 0, 1)
        dop_grid.addWidget(lbl_hdop_t, 1, 0)
        dop_grid.addWidget(self.val_hdop, 1, 1)
        dop_grid.addWidget(lbl_vdop_t, 2, 0)
        dop_grid.addWidget(self.val_vdop, 2, 1)

        t_layout.addLayout(dop_grid)
        p4_layout.addWidget(self.telemetry_box, stretch=2)
        self.right_split.addWidget(self.panel_sky_view)

        # Initial Proportions across columns
        self.left_split.setSizes([350, 450])
        self.main_split_horizontal.setSizes([420, 480, 520])

    def toggle_maximize_panel(self, panel_id: int):
        panels = {
            1: (self.panel_sat_table, self.btn_max_p1),
            2: (self.panel_nmea_feed, self.btn_max_p2),
            3: (self.panel_snr_bars, self.btn_max_p3),
            4: (self.panel_sky_view, self.btn_max_p4),
        }

        if self.maximized_panel == panel_id:
            # Restore all panels
            self.maximized_panel = 0
            for pid, (p_widget, btn) in panels.items():
                p_widget.setVisible(True)
                btn.setText("🗖")
                btn.setToolTip("Maximize Panel")
            self.left_split.setVisible(True)
            self.center_split.setVisible(True)
            self.right_split.setVisible(True)
            self.left_split.setSizes([350, 450])
            self.main_split_horizontal.setSizes([420, 480, 520])
        else:
            # Maximize target panel
            self.maximized_panel = panel_id
            for pid, (p_widget, btn) in panels.items():
                if pid == panel_id:
                    p_widget.setVisible(True)
                    btn.setText("🗗")
                    btn.setToolTip("Restore Panel Layout")
                else:
                    p_widget.setVisible(False)
                    btn.setText("🗖")

            if panel_id in [1, 2]:
                self.left_split.setVisible(True)
                self.center_split.setVisible(False)
                self.right_split.setVisible(False)
            elif panel_id == 3:
                self.left_split.setVisible(False)
                self.center_split.setVisible(True)
                self.right_split.setVisible(False)
            elif panel_id == 4:
                self.left_split.setVisible(False)
                self.center_split.setVisible(False)
                self.right_split.setVisible(True)

    def update_satellite_table(self, filtered_sats: Dict[Any, Dict[str, Any]]):
        self.sat_table.setUpdatesEnabled(False)
        target_count = len(filtered_sats)
        if self.sat_table.rowCount() != target_count:
            self.sat_table.setRowCount(target_count)

        for r, (_, sat) in enumerate(filtered_sats.items()):
            prn_str = f"{sat['constellation'][:3]}-{sat['prn']}"
            health_str = "Good" if sat['snr'] >= 30 else "Track"
            snr_str = f"{sat['snr']:.0f}"
            azm_str = f"{sat['azim']:.0f}°"
            elv_str = f"{sat['elev']:.0f}°"

            vals = [prn_str, health_str, snr_str, azm_str, elv_str]
            cfg = CONSTELLATION_CONFIG.get(sat['constellation'], {'color': '#334155'})

            for col_idx, val in enumerate(vals):
                item = self.sat_table.item(r, col_idx)
                if item is None:
                    item = QTableWidgetItem(val)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    if col_idx == 0:
                        item.setForeground(Qt.GlobalColor.darkBlue if cfg['color'] == '#2563EB' else Qt.GlobalColor.darkGray)
                    self.sat_table.setItem(r, col_idx, item)
                else:
                    if item.text() != val:
                        item.setText(val)
                    if col_idx == 0:
                        item.setForeground(Qt.GlobalColor.darkBlue if cfg['color'] == '#2563EB' else Qt.GlobalColor.darkGray)

        self.sat_table.setUpdatesEnabled(True)

    def set_theme(self, theme_key: str):
        self.sky_plot_widget.set_theme(theme_key)
        self.snr_plot_widget.set_theme(theme_key)
