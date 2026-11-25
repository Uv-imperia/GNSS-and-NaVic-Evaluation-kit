"""
Carrier-to-Noise Ratio (SNR / C/N0) Bar Plot Widget for GNSS Analyzer — High-Performance Engine.
Visualizes satellite signal strength with constellation coloring and threshold lines.
Optimized for zero-lag rendering by reusing static plot scaffolding.
"""

from typing import Any, Dict
from PyQt6.QtWidgets import QVBoxLayout, QWidget
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from core.nmea_parser import CONSTELLATION_CONFIG
from gui.theme import THEMES


class SNRPlotWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.fig = Figure(facecolor="#FFFFFF")
        self.canvas = FigureCanvas(self.fig)
        self.ax = self.fig.add_subplot(111)
        layout.addWidget(self.canvas)

        self.current_theme = 'light'
        self.snr_bar_container = None
        self.snr_texts = []
        self._last_snr_fingerprint = None

        self.setup_plot()

    def setup_plot(self):
        """Constructs static axes, limits, grid, and threshold lines once."""
        t = THEMES[self.current_theme]
        self.fig.set_facecolor(t['plot_bg'])
        self.fig.subplots_adjust(top=0.88, bottom=0.22, left=0.10, right=0.96)

        self.ax.clear()
        self.snr_bar_container = None
        self.snr_texts.clear()
        self._last_snr_fingerprint = None

        self.ax.set_facecolor(t['plot_axes'])
        self.ax.set_title("Carrier-to-Noise Ratio (SNR / C/N₀ in dB-Hz)", fontsize=10, fontweight='bold', color=t['text_primary'], pad=10)
        self.ax.set_ylim(0, 55)
        self.ax.set_ylabel("C/N₀ (dB-Hz)", fontsize=8, color=t['text_muted'])
        self.ax.tick_params(axis='x', colors=t['text_muted'])
        self.ax.tick_params(axis='y', colors=t['text_muted'])
        self.ax.axhline(30, color='#D97706', linestyle='--', linewidth=0.8, alpha=0.6, label='Tracking Limit (30)')
        self.ax.axhline(40, color='#16A34A', linestyle=':', linewidth=0.8, alpha=0.6, label='Nominal Strong (40)')
        self.ax.grid(True, axis='y', linestyle=":", alpha=0.4, color=t['plot_grid'])

        for spine in self.ax.spines.values():
            spine.set_color(t['plot_grid'])

    def update_snr(self, satellites: Dict[Any, Dict[str, Any]]):
        """Zero-lag incremental update: only updates dynamic bars without tearing down axes."""
        fingerprint = tuple((k, v['snr']) for k, v in sorted(satellites.items()))
        if fingerprint == self._last_snr_fingerprint:
            return
        self._last_snr_fingerprint = fingerprint

        # Cleanly remove old bars
        if self.snr_bar_container is not None:
            for bar in self.snr_bar_container:
                try:
                    bar.remove()
                except Exception:
                    pass
            self.snr_bar_container = None

        for txt in self.snr_texts:
            try:
                txt.remove()
            except Exception:
                pass
        self.snr_texts.clear()

        if not satellites:
            self.ax.set_xticks([])
            self.canvas.draw_idle()
            return

        labels = [f"{v['constellation'][:3]}-{v['prn']}" for v in satellites.values()]
        snrs = [v['snr'] for v in satellites.values()]
        colors = [CONSTELLATION_CONFIG.get(v['constellation'], {}).get('color', '#0284C7') for v in satellites.values()]

        self.snr_bar_container = self.ax.bar(labels, snrs, color=colors, width=0.55, edgecolor='#CBD5E1', linewidth=0.5)
        self.ax.set_xticks(range(len(labels)))
        self.ax.set_xticklabels(labels, rotation=45, fontsize=7)

        t = THEMES[self.current_theme]
        for bar, snr in zip(self.snr_bar_container, snrs):
            if snr > 0:
                txt = self.ax.text(bar.get_x() + bar.get_width() / 2, snr + 0.8, f"{int(snr)}",
                                   ha='center', va='bottom', fontsize=7, fontweight='bold',
                                   color=t['text_primary'])
                self.snr_texts.append(txt)

        self.canvas.draw_idle()

    def set_theme(self, theme_key: str):
        self.current_theme = theme_key
        self.setup_plot()
        self.canvas.draw_idle()
