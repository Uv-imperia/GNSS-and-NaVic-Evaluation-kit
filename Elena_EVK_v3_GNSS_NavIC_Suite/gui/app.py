"""
Integrated GNSS Analyzer Suite — Main Application Window.
Unified PyQt6 Architecture containing:
- 4 Tab Pages: Home, Evaluator, Data Recorder, Settings
- High-Performance Non-blocking Serial / Simulator / File Workers
- Real-Time NMEA Telemetry & Constellation Filtering
- 4-Pillars Benchmark Evaluation & HTML Reporting
"""

import os
import queue
import sys
import time
import webbrowser
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

import serial.tools.list_ports
from PyQt6.QtCore import QObject, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QTabWidget,
    QTableWidgetItem,
)

from core.cep_analyzer import (
    CEPAnalyzer,
    GNSSEvaluator,
    GNSSPlotter,
    ReportGenerator,
)
from core.data_recorder import DataRecorder
from core.nmea_parser import (
    CONSTELLATION_CONFIG,
    NMEAParser,
    format_coordinates,
    parse_nmea_coord_to_decimal,
)
from core.serial_worker import SerialWorker
from core.settings_manager import SettingsManager
from gui.tabs.evaluator_tab import EvaluatorTab
from gui.tabs.home_tab import HomeTab
from gui.tabs.recorder_tab import RecorderTab
from gui.tabs.settings_tab import SettingsTab
from gui.theme import THEMES, get_theme_stylesheet


class IntegratedGNSSApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GNSS Analyzer — Elena EVK v3 Suite")
        self.resize(1380, 880)
        self.setMinimumSize(1100, 700)

        # Core Engines
        self.settings = SettingsManager()
        self.worker = SerialWorker()
        self.recorder = DataRecorder()
        self.reporter = ReportGenerator()
        self.parser = NMEAParser()

        # Telemetry & UI States
        self.current_theme: str = self.settings.get('theme', 'light')
        self.coord_format: str = self.settings.get('format', 'DDM')
        self.elev_mask: float = float(self.settings.get('mask', 0.0))
        self.constellation_filter: str = "All GNSS"
        self.is_connected: bool = False
        self.stream_paused: bool = False
        self.current_eval_results: Optional[Dict[str, Any]] = None
        self._last_sat_sig = None
        self._last_legend_counts = None

        # Thread-safe queue for batched NMEA console flushing
        self.nmea_queue: queue.Queue = queue.Queue(maxsize=10000)

        self.init_ui()
        self.wire_signals()
        self.setup_refresh_timers()
        self.apply_theme()
        self.update_connect_buttons_visual()

    def init_ui(self):
        self.tabs = QTabWidget()
        self.tabs.setObjectName("MainTabs")
        self.setCentralWidget(self.tabs)

        self.home_tab = HomeTab(self)
        self.eval_tab = EvaluatorTab(self)
        self.rec_tab = RecorderTab(self)
        self.sett_tab = SettingsTab(self)

        self.tabs.addTab(self.home_tab, "🏠 Home")
        self.tabs.addTab(self.eval_tab, "📈 Evaluator")
        self.tabs.addTab(self.rec_tab, "💾 Data Recorder")
        self.tabs.addTab(self.sett_tab, "⚙️ Settings")

        self.refresh_serial_ports()

    def wire_signals(self):
        # Home Tab Signals
        self.home_tab.btn_refresh_ports.clicked.connect(self.refresh_serial_ports)
        self.home_tab.btn_connect_on.clicked.connect(self.on_click_connect_on)
        self.home_tab.btn_connect_off.clicked.connect(self.on_click_connect_off)
        self.home_tab.btn_sim.toggled.connect(self.on_toggle_simulator)
        self.home_tab.btn_stream_file.toggled.connect(self.on_toggle_stream_file)
        self.home_tab.btn_theme_toggle.clicked.connect(self.toggle_theme)
        self.home_tab.const_filter_combo.currentTextChanged.connect(self.on_filter_combo_changed)

        self.home_tab.btn_pause_stream.clicked.connect(self.pause_nmea_stream)
        self.home_tab.btn_resume_stream.clicked.connect(self.resume_nmea_stream)
        self.home_tab.btn_clear_stream.clicked.connect(self.clear_nmea_stream)
        self.home_tab.btn_copy_pos.clicked.connect(self.copy_position_to_clipboard)

        # Recorder Tab Signals
        self.rec_tab.btn_browse.clicked.connect(self.browse_save_directory)
        self.rec_tab.chk_file_rotator.toggled.connect(self.on_toggle_rotator)
        self.rec_tab.rotator_size_combo.currentIndexChanged.connect(self.on_rotator_size_changed)
        self.rec_tab.btn_rec_toggle.toggled.connect(self.on_toggle_recording)
        self.rec_tab.btn_export_csv.clicked.connect(self.export_evaluator_csv)
        self.rec_tab.btn_send_evaluator.clicked.connect(self.send_to_evaluator_tab)

        # Evaluator Tab Signals
        self.eval_tab.btn_upload_eval.clicked.connect(self.on_evaluator_upload_file)
        self.eval_tab.btn_eval_current.clicked.connect(self.on_evaluate_current_active_log)
        self.eval_tab.btn_export_eval_report.clicked.connect(self.on_export_evaluation_report)

        # Settings Tab Signals
        self.sett_tab.coord_format_combo.currentIndexChanged.connect(self.on_coordinate_format_changed)
        self.sett_tab.theme_combo.currentIndexChanged.connect(lambda idx: self.set_theme('light' if idx == 0 else 'dark'))
        self.sett_tab.mask_combo.currentIndexChanged.connect(self.on_elevation_mask_changed)

        # Worker Signals
        self.worker.line_received.connect(self.process_nmea_sentence)
        self.worker.connection_changed.connect(self.on_connection_changed)
        self.worker.file_progress.connect(self.on_file_progress)

    def setup_refresh_timers(self):
        # High-speed batch text flushing for lag-free console
        self.terminal_timer = QTimer(self)
        self.terminal_timer.timeout.connect(self.flush_nmea_terminal)
        self.terminal_timer.start(300)

        # Live telemetry & plots refresh timer (500 ms)
        self.ui_timer = QTimer(self)
        self.ui_timer.timeout.connect(self.update_live_ui)
        self.ui_timer.start(500)

    # =========================================================================
    # SERIAL & STREAM CONTROLS
    # =========================================================================
    def refresh_serial_ports(self):
        self.home_tab.port_combo.clear()
        ports = serial.tools.list_ports.comports()
        for p in ports:
            self.home_tab.port_combo.addItem(p.device)
        if not ports:
            self.home_tab.port_combo.addItem("No COM Ports")

    def on_click_connect_on(self):
        port = self.home_tab.port_combo.currentText().strip()
        if port == "No COM Ports" or not port:
            QMessageBox.warning(self, "No COM Port", "No COM port detected. Connect Elena EVK v3 USB cable, click ⟳, or run Simulator.")
            return

        baud_str = self.home_tab.baud_combo.currentText().strip()
        try:
            baud = int(baud_str)
            if baud <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            QMessageBox.warning(self, "Invalid Baud Rate", f"'{baud_str}' is not a valid baud rate. Enter a numeric rate (e.g. 115200, 9600).")
            return

        self.worker.start_serial(port, baud)
        self.home_tab.btn_sim.setChecked(False)
        self.home_tab.btn_stream_file.setChecked(False)

    def on_click_connect_off(self):
        self.worker.stop()
        self.home_tab.btn_sim.setChecked(False)
        self.home_tab.btn_stream_file.setChecked(False)

    def on_toggle_simulator(self, checked: bool):
        if checked:
            self.home_tab.btn_stream_file.setChecked(False)
            self.worker.start_simulator()
        else:
            if not self.home_tab.btn_stream_file.isChecked():
                self.worker.stop()

    def on_toggle_stream_file(self, checked: bool):
        if checked:
            self.home_tab.btn_sim.setChecked(False)
            filepath, _ = QFileDialog.getOpenFileName(
                self, "Select Recorded NMEA File to Stream", "",
                "NMEA Files (*.txt *.nmea *.log *.dat);;All Files (*)"
            )
            if filepath:
                self.worker.start_file_stream(filepath)
            else:
                self.home_tab.btn_stream_file.setChecked(False)
        else:
            if not self.home_tab.btn_sim.isChecked():
                self.worker.stop()

    def on_connection_changed(self, connected: bool, msg: str):
        self.is_connected = connected
        self.update_connect_buttons_visual()
        if connected:
            self.home_tab.badge_fix.setText("FIX: CONNECTED")
            self.home_tab.badge_fix.setStyleSheet("background-color: #16A34A; color: white; font-weight: bold; padding: 2px 8px; border-radius: 4px;")
        else:
            self.home_tab.badge_fix.setText("FIX: DISCONNECTED")
            self.home_tab.badge_fix.setStyleSheet("background-color: #DC2626; color: white; font-weight: bold; padding: 2px 8px; border-radius: 4px;")

    def on_file_progress(self, current: int, total: int):
        pct = int(current / total * 100) if total > 0 else 0
        self.home_tab.badge_fix.setText(f"FILE: {pct}%")

    def update_connect_buttons_visual(self):
        if self.is_connected:
            self.home_tab.btn_connect_on.setStyleSheet(
                "background-color: #16A34A; color: white; font-weight: bold; border: 2px solid #15803D; border-radius: 3px;"
            )
            self.home_tab.btn_connect_off.setStyleSheet(
                "background-color: #E2E8F0; color: #475569; font-weight: normal; border: 1px solid #CBD5E1; border-radius: 3px;"
            )
        else:
            self.home_tab.btn_connect_on.setStyleSheet(
                "background-color: #E2E8F0; color: #475569; font-weight: normal; border: 1px solid #CBD5E1; border-radius: 3px;"
            )
            self.home_tab.btn_connect_off.setStyleSheet(
                "background-color: #DC2626; color: white; font-weight: bold; border: 2px solid #B91C1C; border-radius: 3px;"
            )

    # =========================================================================
    # NMEA STREAM PROCESSING & CONSOLE
    # =========================================================================
    def process_nmea_sentence(self, sentence: str):
        if not sentence:
            return

        self.recorder.write_sentence(sentence)

        if not self.stream_paused:
            try:
                self.nmea_queue.put_nowait(sentence)
            except queue.Full:
                pass

        res = self.parser.parse_line(sentence)
        if res and res.get('type') in ('GGA', 'RMC', 'ZDA'):
            self.update_telemetry_timestamps(res.get('time_str', ''), res.get('date_str', ''))

    def pause_nmea_stream(self):
        self.stream_paused = True
        self.home_tab.btn_pause_stream.setEnabled(False)
        self.home_tab.btn_resume_stream.setEnabled(True)

    def resume_nmea_stream(self):
        self.stream_paused = False
        self.home_tab.btn_pause_stream.setEnabled(True)
        self.home_tab.btn_resume_stream.setEnabled(False)

    def clear_nmea_stream(self):
        self.home_tab.txt_raw_terminal.clear()
        while not self.nmea_queue.empty():
            try:
                self.nmea_queue.get_nowait()
            except queue.Empty:
                break

    def flush_nmea_terminal(self):
        if self.stream_paused or self.nmea_queue.empty():
            return
        lines = []
        while not self.nmea_queue.empty() and len(lines) < 60:
            try:
                lines.append(self.nmea_queue.get_nowait())
            except queue.Empty:
                break
        if lines:
            self.home_tab.txt_raw_terminal.appendPlainText("\n".join(lines))

    def update_telemetry_timestamps(self, t_raw: str, d_raw: str = ""):
        if not t_raw or len(t_raw) < 6:
            return
        try:
            h, m, s = int(t_raw[:2]), int(t_raw[2:4]), int(float(t_raw[4:]))
            today = datetime.now(timezone.utc).date()
            if d_raw and len(d_raw) == 6:
                d_day, d_mon, d_yr = int(d_raw[:2]), int(d_raw[2:4]), 2000 + int(d_raw[4:6])
                utc_dt = datetime(d_yr, d_mon, d_day, h, m, s, tzinfo=timezone.utc)
            else:
                utc_dt = datetime(today.year, today.month, today.day, h, m, s, tzinfo=timezone.utc)

            ist_dt = utc_dt + timedelta(hours=5, minutes=30)
            self.home_tab.lbl_time_ist.setText(f"Date / Time (IST): {ist_dt.strftime('%Y-%m-%d %H:%M:%S IST')}")
            self.home_tab.lbl_time_utc.setText(f"Date / Time (UTC-0): {utc_dt.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        except Exception:
            pass

    # =========================================================================
    # LIVE UI TELEMETRY & PLOTS UPDATE (500 ms)
    # =========================================================================
    def update_live_ui(self):
        sats = self.parser.satellites_in_view
        current_fix = self.parser.current_fix

        # 1. Update Fix Badge & Geodesy Coordinates
        if current_fix.latitude is not None and current_fix.longitude is not None:
            lat_str, lon_str = format_coordinates(current_fix.latitude, current_fix.longitude, self.coord_format)
            self.home_tab.lbl_tele_lat.setText(f"Latitude: {lat_str}")
            self.home_tab.lbl_tele_lon.setText(f"Longitude: {lon_str}")
            self.home_tab.lbl_tele_alt.setText(f"Altitude: {current_fix.altitude_m:.2f} m")

            q_map = {1: "SPS FIX", 2: "DGPS FIX", 4: "RTK FIXED", 5: "RTK FLOAT"}
            q_desc = q_map.get(current_fix.fix_quality, "FIX ACTIVE")
            self.home_tab.badge_fix.setText(f"FIX: {q_desc}")
            self.home_tab.badge_fix.setStyleSheet(
                "background-color: #16A34A; color: white; font-weight: bold; padding: 2px 8px; border-radius: 4px;"
            )

        # Update DOP badges
        self.home_tab.val_pdop.setText(f"{current_fix.pdop:.2f}" if current_fix.pdop > 0 else "--")
        self.home_tab.val_hdop.setText(f"{current_fix.hdop:.2f}" if current_fix.hdop > 0 else "--")
        self.home_tab.val_vdop.setText(f"{current_fix.vdop:.2f}" if current_fix.vdop > 0 else "--")

        # 2. Filter satellites for Good Signal (SNR >= 18 dB-Hz, elevation >= mask)
        filtered_sats = {}
        counts = {k: 0 for k in CONSTELLATION_CONFIG.keys()}
        for k, sat in sats.items():
            const = sat['constellation']
            if const in counts:
                counts[const] += 1

            if sat['snr'] < 18 or sat['elev'] < self.elev_mask:
                continue

            if self.constellation_filter != "All GNSS":
                if sat['constellation'] != self.constellation_filter:
                    continue

            filtered_sats[k] = sat

        # Update Legend Counts only if changed
        if counts != self._last_legend_counts:
            self._last_legend_counts = dict(counts)
            for const, lbl in self.home_tab.legend_labels.items():
                cfg = CONSTELLATION_CONFIG.get(const, {})
                c = counts.get(const, 0)
                lbl.setText(f"● {cfg.get('badge', const)}: {c}")

        # Update Satellite Tracking Table, Polar Sky View, and SNR Bar Chart only when changed
        sat_sig = tuple((k, sat['snr'], sat['elev'], sat['azim']) for k, sat in sorted(filtered_sats.items()))
        if sat_sig != self._last_sat_sig:
            self._last_sat_sig = sat_sig
            self.home_tab.update_satellite_table(filtered_sats)
            self.home_tab.sky_plot_widget.update_satellites(filtered_sats)
            self.home_tab.snr_plot_widget.update_snr(filtered_sats)

        # Update Recorder Tab Metrics
        stats = self.recorder.get_session_stats()
        self.rec_tab.lbl_rec_file.setText(f"Active Log File: {os.path.basename(stats['filepath']) if stats['filepath'] else 'None (Idle)'}")
        self.rec_tab.lbl_rec_records.setText(f"Sentences Logged: {stats['records_count']:,}")
        self.rec_tab.lbl_rec_size.setText(f"File Size: {stats['size_mb']:.2f} MB / {stats['max_mb']:.0f} MB")
        self.rec_tab.lbl_rec_time.setText(f"Elapsed Time: {stats['elapsed_str']}")
        self.rec_tab.lbl_rec_rotator_status.setText(f"File Rotator: Part {stats['file_part']} Active")
        self.rec_tab.prog_rotator.setValue(stats['progress_pct'])

    # =========================================================================
    # RECORDER TAB INTERACTIONS
    # =========================================================================
    def browse_save_directory(self):
        new_dir = QFileDialog.getExistingDirectory(self, "Select Save Directory", self.rec_tab.txt_save_dir.text())
        if new_dir:
            self.rec_tab.txt_save_dir.setText(new_dir)
            self.recorder.set_save_directory(new_dir)

    def on_toggle_rotator(self, checked: bool):
        self.recorder.use_file_rotator = checked

    def on_rotator_size_changed(self, idx: int):
        size_map = {0: 5, 1: 10, 2: 20, 3: 50, 4: 100}
        self.recorder.set_rotator_threshold_mb(size_map.get(idx, 20))

    def on_toggle_recording(self, checked: bool):
        if checked:
            self.recorder.set_save_directory(self.rec_tab.txt_save_dir.text().strip())
            log_path = self.recorder.start_recording()
            self.rec_tab.btn_rec_toggle.setText("⏹ Stop Recording NMEA")
            self.rec_tab.btn_rec_toggle.setStyleSheet(
                "background-color: #DC2626; color: white; font-weight: bold; font-size: 12px; padding: 8px 22px; border-radius: 4px;"
            )
        else:
            stats = self.recorder.stop_recording()
            self.rec_tab.btn_rec_toggle.setText("⏺ Start Recording NMEA")
            self.rec_tab.btn_rec_toggle.setStyleSheet(
                "background-color: #16A34A; color: white; font-weight: bold; font-size: 12px; padding: 8px 22px; border-radius: 4px;"
            )
            if stats.get('filepath'):
                QMessageBox.information(
                    self, "Recording Finished",
                    f"Session saved successfully!\n\nFile: {stats['filepath']}\nSentences: {stats['records_count']:,}\nSize: {stats['size_mb']:.2f} MB"
                )

    def export_evaluator_csv(self):
        active_log = self.recorder.active_filepath
        if not active_log or not os.path.exists(active_log):
            QMessageBox.warning(self, "No Log File", "No active log available to export. Record a session first.")
            return

        csv_path = os.path.splitext(active_log)[0] + "_evaluator_export.csv"
        parser = NMEAParser()
        exported = 0

        with open(active_log, 'r', encoding='utf-8', errors='replace') as infile, \
             open(csv_path, 'w', encoding='utf-8') as outfile:
            outfile.write("UTC_Time,Fix_Quality,Latitude_DecDeg,Longitude_DecDeg,Altitude_Meters,Satellites_Used,HDOP,PDOP\n")
            for line in infile:
                res = parser.parse_line(line)
                if res and res.get('type') == 'GGA':
                    fix = parser.current_fix
                    if fix.latitude is not None and fix.longitude is not None:
                        outfile.write(f"{fix.utc_time},{fix.fix_quality},{fix.latitude:.7f},{fix.longitude:.7f},{fix.altitude_m:.2f},{fix.satellites_used},{fix.hdop:.2f},{fix.pdop:.2f}\n")
                        exported += 1

        QMessageBox.information(self, "CSV Export Completed", f"Successfully exported {exported} fix records to:\n{csv_path}")

    def send_to_evaluator_tab(self):
        active_log = self.recorder.active_filepath
        if active_log and os.path.exists(active_log):
            self.tabs.setCurrentIndex(1)
            self.run_evaluation_on_file(active_log)
        else:
            QMessageBox.information(self, "No Recorded File", "Please start and stop a recording session first, or upload an NMEA file in Evaluator.")

    # =========================================================================
    # EVALUATOR TAB LOGIC
    # =========================================================================
    def on_evaluator_upload_file(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Select NMEA Data File (.txt, .nmea, .log)", "",
            "NMEA Files (*.txt *.nmea *.log *.dat);;All Files (*)"
        )
        if filepath:
            self.run_evaluation_on_file(filepath)

    def on_evaluate_current_active_log(self):
        active_log = self.recorder.active_filepath
        if active_log and os.path.exists(active_log):
            self.run_evaluation_on_file(active_log)
        else:
            QMessageBox.warning(self, "No Active Log", "No active log found. Record a session first or use 'Upload NMEA File'.")

    def run_evaluation_on_file(self, filepath: str):
        val = GNSSEvaluator.validate_nmea_file(filepath)
        if not val.get('is_valid'):
            QMessageBox.critical(self, val.get('title', 'Invalid File'), val.get('message', 'Invalid NMEA data.'))
            self.eval_tab.lbl_eval_status.setText(f"❌ Failed: {os.path.basename(filepath)}")
            return

        self.eval_tab.lbl_eval_status.setText(f"⏳ Evaluating '{os.path.basename(filepath)}' across 4 pillars...")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)

        try:
            ev = GNSSEvaluator()
            res_load = ev.process_path(filepath)
            if not res_load.get('success'):
                QMessageBox.critical(self, "Load Error", res_load.get('message', 'Failed to load file.'))
                return

            session_name = os.path.splitext(os.path.basename(filepath))[0]
            res = ev.evaluate(session_name=session_name)
            self.current_eval_results = res
            self.eval_tab.btn_export_eval_report.setEnabled(True)
            self.eval_tab.lbl_eval_status.setText(f"✅ Evaluated: {os.path.basename(filepath)} | Grade: {res.get('overall_grade')}")

            # Update KPI Cards
            acc = res['accuracy_dispersion']
            rf = res['rf_signal_quality']
            geom = res['geometry_health']
            rel = res['reliability_temporal']

            self.eval_tab.card_acc.update_values(
                f"CEP 50%: {acc['cep_50_m']} m",
                f"2DRMS: {acc['two_drms_95_m']} m | 2σ Vert: {acc['vertical_dispersion_2sigma_m']} m"
            )

            nav_cno = rf.get('band_separation', {}).get('navic_l5_s', {}).get('mean_cno', 0.0)
            gps_cno = rf.get('band_separation', {}).get('gps_l1_l5', {}).get('mean_cno', 0.0)
            used_sats = rf.get('satellites_tracking', {}).get('mean_n_used', 0.0)
            self.eval_tab.card_rf.update_values(
                f"NavIC L5: {nav_cno} dB-Hz",
                f"GPS: {gps_cno} dB-Hz | {used_sats} Sats Used"
            )

            pdop_m = geom.get('pdop', {}).get('mean', 0.0)
            hdop_m = geom.get('hdop', {}).get('mean', 0.0)
            vdop_m = geom.get('vdop', {}).get('mean', 0.0)
            self.eval_tab.card_geom.update_values(
                f"PDOP: {pdop_m} ({'Optimal' if pdop_m < 2.0 else 'Good'})",
                f"HDOP: {hdop_m} | VDOP: {vdop_m}"
            )

            avail = rel.get('fix_availability_ratio_pct', 0.0)
            ttff = rel.get('ttff_seconds', 0.0)
            grade = res.get('overall_grade', 'N/A')
            self.eval_tab.card_rel.update_values(
                f"{avail}% Availability",
                f"TTFF: {ttff}s | Grade: {grade.split()[0]}"
            )

            # Render Plots in Evaluator
            GNSSPlotter.plot_enu_dispersion(
                acc.get('enu_points', []),
                acc['cep_50_m'],
                acc['two_drms_95_m'],
                acc['vertical_dispersion_2sigma_m'],
                fig=self.eval_tab.fig_eval_enu
            )
            self.eval_tab.canvas_eval_enu.draw_idle()

            p = acc.get('cdf_percentiles', {})
            GNSSPlotter.plot_cdf_curve(
                acc.get('cdf_curve', []),
                p.get('p50_cep', 0.0),
                p.get('p68_1sigma', 0.0),
                p.get('p95_2drms', 0.0),
                p.get('p99', 0.0),
                fig=self.eval_tab.fig_eval_cdf
            )
            self.eval_tab.canvas_eval_cdf.draw_idle()

            GNSSPlotter.plot_cno_vs_elevation(ev.satellite_obs, fig=self.eval_tab.fig_eval_rf)
            self.eval_tab.canvas_eval_rf.draw_idle()

            # Populate PRN table
            prn_list = rf.get('per_prn_catalog', [])
            self.eval_tab.table_eval_prn.setRowCount(len(prn_list))
            for r_idx, prn_data in enumerate(prn_list):
                self.eval_tab.table_eval_prn.setItem(r_idx, 0, QTableWidgetItem(str(prn_data.get('constellation'))))
                self.eval_tab.table_eval_prn.setItem(r_idx, 1, QTableWidgetItem(str(prn_data.get('prn'))))
                self.eval_tab.table_eval_prn.setItem(r_idx, 2, QTableWidgetItem(f"{prn_data.get('mean_cno'):.1f}"))
                self.eval_tab.table_eval_prn.setItem(r_idx, 3, QTableWidgetItem(f"{prn_data.get('peak_cno'):.1f}"))
                self.eval_tab.table_eval_prn.setItem(r_idx, 4, QTableWidgetItem(f"{prn_data.get('usage_rate_pct'):.1f}%"))

            summary_txt = (
                f"======================================================================\n"
                f"ELENA GEO TECH EVK v3 — 4-PILLARS PERFORMANCE EVALUATION REPORT\n"
                f"Session: {session_name} | Grade: {grade}\n"
                f"======================================================================\n\n"
                f"1. POSITIONING ACCURACY & DISPERSION:\n"
                f"   • CEP (50% Radius)       : {acc['cep_50_m']} m\n"
                f"   • 2DRMS (95% Confidence) : {acc['two_drms_95_m']} m\n"
                f"   • SEP (3D Sphere)        : {acc['sep_3d_m']} m\n"
                f"   • Vertical Dispersion    : {acc['vertical_dispersion_2sigma_m']} m (2-sigma up)\n"
                f"   • CDF Percentiles        : P50={p.get('p50_cep')}m, P68={p.get('p68_1sigma')}m, P95={p.get('p95_2drms')}m, P99={p.get('p99')}m\n\n"
                f"2. RF SIGNAL QUALITY & TRACKING:\n"
                f"   • NavIC L5 Mean C/N₀     : {nav_cno} dB-Hz\n"
                f"   • GPS Mean C/N₀          : {gps_cno} dB-Hz\n"
                f"   • Mean Satellites Used   : {used_sats} sats\n\n"
                f"3. SATELLITE GEOMETRY & HEALTH:\n"
                f"   • Mean PDOP              : {pdop_m} ({geom.get('pdop',{}).get('health_assessment')})\n"
                f"   • Mean HDOP / VDOP       : {hdop_m} / {vdop_m}\n\n"
                f"4. FIX RELIABILITY & TEMPORAL:\n"
                f"   • Fix Availability       : {avail}%\n"
                f"   • TTFF                   : {ttff} seconds\n"
            )
            self.eval_tab.txt_eval_summary.setText(summary_txt)

        finally:
            QApplication.restoreOverrideCursor()

    def on_export_evaluation_report(self):
        if not self.current_eval_results:
            return
        report_path = self.reporter.generate_html_report(self.current_eval_results)
        abs_url = "file:///" + os.path.abspath(report_path).replace("\\", "/")
        webbrowser.open(abs_url)
        QMessageBox.information(self, "Report Generated", f"Publication-grade Engineering Report generated!\n\nSaved to:\n{report_path}")

    # =========================================================================
    # SETTINGS & THEME ENGINE
    # =========================================================================
    def on_filter_combo_changed(self, text: str):
        self.constellation_filter = text

    def on_coordinate_format_changed(self, idx: int):
        formats = ["DD", "DDM", "DMS"]
        self.coord_format = formats[idx] if idx < len(formats) else "DDM"
        self.settings.set('format', self.coord_format)

    def on_elevation_mask_changed(self, idx: int):
        masks = [0.0, 5.0, 10.0, 15.0]
        self.elev_mask = masks[idx] if idx < len(masks) else 0.0
        self.settings.set('mask', self.elev_mask)

    def copy_position_to_clipboard(self):
        fix = self.parser.current_fix
        if fix.latitude is not None and fix.longitude is not None:
            lat_str, lon_str = format_coordinates(fix.latitude, fix.longitude, self.coord_format)
            text = f"{lat_str}, {lon_str} (Alt: {fix.altitude_m:.2f} m)"
            QApplication.clipboard().setText(text)
            QMessageBox.information(self, "Copied", f"Coordinates copied to clipboard:\n{text}")
        else:
            QMessageBox.warning(self, "No Fix", "No valid position fix available to copy.")

    def toggle_theme(self):
        new_theme = 'dark' if self.current_theme == 'light' else 'light'
        self.set_theme(new_theme)

    def set_theme(self, theme_key: str):
        self.current_theme = theme_key
        self.settings.set('theme', theme_key)
        self.apply_theme()

    def apply_theme(self):
        stylesheet = get_theme_stylesheet(self.current_theme)
        self.setStyleSheet(stylesheet)
        self.home_tab.set_theme(self.current_theme)
        self.eval_tab.set_theme(self.current_theme)

        btn_text = "☀️ Light Mode" if self.current_theme == 'dark' else "🌙 Dark Mode"
        self.home_tab.btn_theme_toggle.setText(btn_text)

        # Sync settings tab combo without triggering recursive signal
        self.sett_tab.theme_combo.blockSignals(True)
        self.sett_tab.theme_combo.setCurrentIndex(0 if self.current_theme == 'light' else 1)
        self.sett_tab.theme_combo.blockSignals(False)

    def closeEvent(self, event):
        self.worker.stop()
        self.recorder.stop_recording()
        event.accept()


def launch_suite(initial_tab: int = 0):
    app = QApplication(sys.argv)
    window = IntegratedGNSSApp()
    if 0 <= initial_tab < window.tabs.count():
        window.tabs.setCurrentIndex(initial_tab)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    launch_suite()
