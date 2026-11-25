"""
Data Recorder Tab Module for GNSS Analyzer.
Provides raw NMEA stream logging controls:
- Single compact switch toggle button for Start/Stop Recording
- Automatic 20 MB File Rotator with configurable threshold
- Real-time session metrics (file size, logged sentence count, elapsed timer)
- Export to Decimal Degrees CSV and Direct Hand-off to 4-Pillars Evaluator
"""

import os
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class RecorderTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.app = parent
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Directory & Settings Box
        rec_box = QGroupBox("NMEA Stream Logging Configuration")
        rec_box.setObjectName("CardPanel")
        grid = QGridLayout(rec_box)
        grid.setSpacing(8)

        grid.addWidget(QLabel("Save Directory:"), 0, 0)
        default_dir = os.path.join(os.path.expanduser("~"), "GNSS_Logs")
        self.txt_save_dir = QLineEdit(default_dir)
        grid.addWidget(self.txt_save_dir, 0, 1)

        self.btn_browse = QPushButton("Browse...")
        grid.addWidget(self.btn_browse, 0, 2)

        # File Rotator Options
        rotator_frame = QFrame()
        rotator_layout = QHBoxLayout(rotator_frame)
        rotator_layout.setContentsMargins(0, 0, 0, 0)

        self.chk_file_rotator = QCheckBox("Use File Rotator (Max file size: 20 MB)")
        self.chk_file_rotator.setChecked(True)
        self.chk_file_rotator.setStyleSheet("font-weight: bold; color: #0284C7; font-size: 12px;")
        rotator_layout.addWidget(self.chk_file_rotator)

        rotator_layout.addWidget(QLabel("Rotate Threshold:"))
        self.rotator_size_combo = QComboBox()
        self.rotator_size_combo.addItems(["5 MB", "10 MB", "20 MB (Default)", "50 MB", "100 MB"])
        self.rotator_size_combo.setCurrentText("20 MB (Default)")
        self.rotator_size_combo.setMaximumWidth(160)
        rotator_layout.addWidget(self.rotator_size_combo)
        rotator_layout.addStretch()

        grid.addWidget(rotator_frame, 1, 0, 1, 3)

        # Single Toggle Switch for Recording (compact & simple)
        btn_box = QHBoxLayout()
        self.btn_rec_toggle = QPushButton("⏺ Start Recording NMEA")
        self.btn_rec_toggle.setCheckable(True)
        self.btn_rec_toggle.setStyleSheet(
            "background-color: #16A34A; color: white; font-weight: bold; font-size: 12px; padding: 8px 22px; border-radius: 4px;"
        )
        btn_box.addWidget(self.btn_rec_toggle)

        self.btn_export_csv = QPushButton("📋 Generate Evaluator CSV (Decimal Degrees)")
        self.btn_export_csv.setStyleSheet(
            "background-color: #0284C7; color: white; font-weight: bold; font-size: 12px; padding: 8px 18px; border-radius: 4px;"
        )
        btn_box.addWidget(self.btn_export_csv)

        self.btn_send_evaluator = QPushButton("🚀 Send Active Log to 4-Pillars Evaluator")
        self.btn_send_evaluator.setStyleSheet(
            "background-color: #7C3AED; color: white; font-weight: bold; font-size: 12px; padding: 8px 18px; border-radius: 4px;"
        )
        btn_box.addWidget(self.btn_send_evaluator)

        grid.addLayout(btn_box, 2, 0, 1, 3)
        layout.addWidget(rec_box)

        # Real-time Recording Metrics Card
        metrics_box = QGroupBox("Active Recording Session Statistics")
        metrics_box.setObjectName("CardPanel")
        m_layout = QGridLayout(metrics_box)

        self.lbl_rec_file = QLabel("Active Log File: None (Idle)")
        self.lbl_rec_file.setStyleSheet("color: #475569; font-weight: bold;")
        m_layout.addWidget(self.lbl_rec_file, 0, 0, 1, 2)

        self.lbl_rec_records = QLabel("Sentences Logged: 0")
        self.lbl_rec_records.setStyleSheet("font-size: 12px; font-weight: bold; color: #0284C7;")
        m_layout.addWidget(self.lbl_rec_records, 1, 0)

        self.lbl_rec_size = QLabel("File Size: 0.00 KB (Limit: 20.00 MB)")
        self.lbl_rec_size.setStyleSheet("font-size: 12px; font-weight: bold; color: #16A34A;")
        m_layout.addWidget(self.lbl_rec_size, 1, 1)

        self.lbl_rec_time = QLabel("Elapsed Time: 00:00:00")
        self.lbl_rec_time.setStyleSheet("font-size: 12px; font-weight: bold; color: #D97706;")
        m_layout.addWidget(self.lbl_rec_time, 2, 0)

        self.lbl_rec_rotator_status = QLabel("File Rotator: Part 1 active")
        self.lbl_rec_rotator_status.setStyleSheet("font-size: 12px; font-weight: bold; color: #9333EA;")
        m_layout.addWidget(self.lbl_rec_rotator_status, 2, 1)

        self.prog_rotator = QProgressBar()
        self.prog_rotator.setMaximum(100)
        self.prog_rotator.setValue(0)
        m_layout.addWidget(self.prog_rotator, 3, 0, 1, 2)

        layout.addWidget(metrics_box)
        layout.addStretch()
