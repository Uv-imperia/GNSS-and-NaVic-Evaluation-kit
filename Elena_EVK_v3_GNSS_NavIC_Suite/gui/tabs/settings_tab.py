"""
Settings Tab Module for GNSS Analyzer.
Provides configuration options with compact dropdown widths:
- Coordinate Display Format (DD, DDM, DMS) with live mathematical preview
- GUI Theme selection (Light Mode / Dark Mode)
- Elevation Mask Filter (0°, 5°, 10°, 15°)
- Hardware Specifications summary (Elena Geo Tech EVK v3)
"""

from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)


class SettingsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.app = parent
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Coordinate Display Settings
        coord_box = QGroupBox("Coordinate Display Format (Controls Home Top-Line Display)")
        coord_box.setObjectName("CardPanel")
        c_layout = QVBoxLayout(coord_box)

        lbl_desc = QLabel("Select how Latitude and Longitude coordinates should be displayed across the dashboard:")
        lbl_desc.setStyleSheet("color: #475569; font-size: 11px;")
        c_layout.addWidget(lbl_desc)

        self.coord_format_combo = QComboBox()
        self.coord_format_combo.addItems([
            "DD — Decimal Degrees",
            "DDM — Degrees Decimal Minutes",
            "DMS — Degrees Minutes Seconds"
        ])
        self.coord_format_combo.setMaximumWidth(280)
        self.coord_format_combo.setCurrentText("DDM — Degrees Decimal Minutes")
        c_layout.addWidget(self.coord_format_combo)

        # Live Coordinate Conversion Preview
        preview_box = QFrame()
        preview_box.setStyleSheet("background-color: #F1F5F9; border: 1px solid #CBD5E1; border-radius: 4px; padding: 8px;")
        p_layout = QVBoxLayout(preview_box)
        self.lbl_preview_dd = QLabel("DD  : 13.069630° N, 077.582140° E")
        self.lbl_preview_ddm = QLabel("DDM : 13° 04.1778' N, 077° 34.9284' E")
        self.lbl_preview_dms = QLabel("DMS : 13° 04' 10.7\" N, 077° 34' 55.7\" E")
        for lbl in [self.lbl_preview_dd, self.lbl_preview_ddm, self.lbl_preview_dms]:
            lbl.setStyleSheet("font-family: 'Consolas', monospace; font-size: 11px; color: #0284C7; font-weight: bold;")
            p_layout.addWidget(lbl)
        c_layout.addWidget(preview_box)
        layout.addWidget(coord_box)

        # Appearance & Theme Settings
        theme_box = QGroupBox("GUI Theme & Appearance")
        theme_box.setObjectName("CardPanel")
        th_layout = QHBoxLayout(theme_box)
        th_layout.addWidget(QLabel("Select Interface Mode:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Light Mode (Clean Executive)", "Dark Mode (Engineering Navy)"])
        self.theme_combo.setMaximumWidth(280)
        th_layout.addWidget(self.theme_combo)
        th_layout.addStretch()
        layout.addWidget(theme_box)

        # Elevation Mask Angle Filter
        mask_box = QGroupBox("Elevation Mask Filter")
        mask_box.setObjectName("CardPanel")
        m_layout = QHBoxLayout(mask_box)
        m_layout.addWidget(QLabel("Ignore satellites below elevation angle:"))
        self.mask_combo = QComboBox()
        self.mask_combo.addItems([
            "0° (No Mask — Track All Satellites)",
            "5° (Standard)",
            "10° (Recommended GNSS Mask)",
            "15° (High Multipath Rejection)"
        ])
        self.mask_combo.setMaximumWidth(280)
        self.mask_combo.setCurrentText("0° (No Mask — Track All Satellites)")
        m_layout.addWidget(self.mask_combo)
        m_layout.addStretch()
        layout.addWidget(mask_box)

        # Hardware Information Card
        hw_box = QGroupBox("Receiver Specifications & Hardware Information")
        hw_box.setObjectName("CardPanel")
        hw_layout = QVBoxLayout(hw_box)
        info_txt = QLabel(
            "• Hardware Kit: Elena Geo Tech EVK v3 (Dual-Frequency NavIC L5 + Multi-GNSS)\n"
            "• Active Constellations: NavIC L5 (IRNSS), GPS L1/L5, GLONASS (Russia), BeiDou, Galileo\n"
            "• Excluded Bands: NavIC S-Band & SBAS (per project instructions)\n"
            "• Recommended Baud Rate: 115200 bps | Output Format: NMEA 0183 v4.10"
        )
        info_txt.setStyleSheet("color: #475569; font-size: 11px; line-height: 1.5;")
        hw_layout.addWidget(info_txt)
        layout.addWidget(hw_box)
        layout.addStretch()
