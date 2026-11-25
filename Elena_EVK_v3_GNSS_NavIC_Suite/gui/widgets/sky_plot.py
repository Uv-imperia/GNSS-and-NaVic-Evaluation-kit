"""
Polar Sky Plot Widget for GNSS Analyzer — High-Performance Engine.
Renders satellite azimuth/elevation positions with 0-360 degree perimeter,
concentric elevation rings, crosshairs, and visible bold PRN labels.
Optimized for zero-lag rendering by separating static background elements
from dynamic satellite markers.
"""

from typing import Any, Dict
import numpy as np
from PyQt6.QtWidgets import QVBoxLayout, QWidget
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from core.nmea_parser import CONSTELLATION_CONFIG
from gui.theme import THEMES


class SkyPlotWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.fig = Figure(facecolor="#FFFFFF")
        self.canvas = FigureCanvas(self.fig)
        self.ax = self.fig.add_subplot(111, polar=True)
        layout.addWidget(self.canvas)

        self.current_theme = 'light'
        self.sat_scatters = []
        self.sat_texts = []
        self._last_sat_fingerprint = None

        self.setup_plot()

    def setup_plot(self):
        """Builds the static polar coordinate frame, grid, rings, and title once."""
        t = THEMES[self.current_theme]
        self.fig.set_facecolor(t['plot_bg'])
        # Generous top margin so title is never cut off
        self.fig.subplots_adjust(top=0.82, bottom=0.08, left=0.08, right=0.92)

        self.ax.clear()
        self.sat_scatters.clear()
        self.sat_texts.clear()
        self._last_sat_fingerprint = None

        self.ax.set_facecolor(t['plot_axes'])
        self.ax.set_theta_zero_location('N')
        self.ax.set_theta_direction(-1)
        self.ax.set_ylim(0, 90)
        self.ax.set_yticks([30, 60, 90])
        self.ax.set_yticklabels(['Elev 60°', 'Elev 30°', 'Horizon 0°'], fontsize=7, color=t['text_muted'])
        self.ax.yaxis.set_tick_params(labelcolor=t['text_muted'])

        # 0 - 360° Degrees around perimeter
        angles_deg = [0, 45, 90, 135, 180, 225, 270, 315]
        self.ax.set_xticks(np.deg2rad(angles_deg))
        self.ax.set_xticklabels([f"{d}°" for d in angles_deg], fontsize=8, color='#0284C7', fontweight='bold')
        self.ax.set_title("Polar Sky View (0 - 360°)", fontsize=10, fontweight='bold', color=t['text_primary'], pad=16)

        # High-contrast internal lines
        self.ax.grid(True, linestyle="--", alpha=0.9, color=t['plot_grid'], linewidth=1.0)

        # Concentric elevation rings
        thetas = np.linspace(0, 2 * np.pi, 120)
        for ring_r in [30, 60, 90]:
            self.ax.plot(thetas, [ring_r] * 120, color=t['plot_grid'], linestyle='--', linewidth=1.0, alpha=0.9, zorder=2)

        # Crosshairs
        for angle in [0, np.pi/2, np.pi, 3*np.pi/2]:
            self.ax.plot([angle, angle], [0, 90], color=t['plot_grid'], linestyle='-', linewidth=1.0, alpha=0.85, zorder=2)

    def update_satellites(self, satellites: Dict[Any, Dict[str, Any]]):
        """Zero-lag incremental update: only updates dynamic satellite markers without rebuilding static axes."""
        fingerprint = tuple((k, v['elev'], v['azim'], v['snr']) for k, v in sorted(satellites.items()))
        if fingerprint == self._last_sat_fingerprint:
            return
        self._last_sat_fingerprint = fingerprint

        # Cleanly remove only dynamic artists from previous tick
        for sc in self.sat_scatters:
            try:
                sc.remove()
            except Exception:
                pass
        self.sat_scatters.clear()

        for txt in self.sat_texts:
            try:
                txt.remove()
            except Exception:
                pass
        self.sat_texts.clear()

        if not satellites:
            self.canvas.draw_idle()
            return

        thetas = []
        rs = []
        colors = []
        prns = []

        for k, sat in satellites.items():
            if sat['elev'] > 0:
                thetas.append(np.deg2rad(sat['azim']))
                rs.append(90.0 - sat['elev'])
                cfg = CONSTELLATION_CONFIG.get(sat['constellation'], {'color': '#334155'})
                colors.append(cfg['color'])
                prns.append(str(sat['prn']))

        if thetas:
            # Single batched scatter collection for high performance
            sc = self.ax.scatter(thetas, rs, c=colors, s=260, edgecolors='#0F172A', linewidth=1.5, zorder=5)
            self.sat_scatters.append(sc)

            for theta, r, prn in zip(thetas, rs, prns):
                t = self.ax.text(theta, r, prn, fontsize=8, fontweight='bold', color='white',
                                 ha='center', va='center', zorder=6)
                self.sat_texts.append(t)

        self.canvas.draw_idle()

    def set_theme(self, theme_key: str):
        self.current_theme = theme_key
        self.setup_plot()
        self.canvas.draw_idle()
