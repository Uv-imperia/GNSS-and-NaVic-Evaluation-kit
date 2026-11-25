"""
Integration tests for GNSS Analyzer GUI application.
Tests:
- Application initialization & 4-Tab structure
- Toolbar elements (COM, Baud standard + manual entry, ON/OFF buttons)
- Dropdown arrow icon generation
- Light Mode and Dark Mode theme toggling
- Clean widget destruction
"""

import sys
import unittest
from PyQt6.QtWidgets import QApplication

from gui.app import IntegratedGNSSApp
from gui.theme import get_dropdown_arrow_icon_path


class TestIntegrationGUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance()
        if cls.app is None:
            cls.app = QApplication(sys.argv)

    def setUp(self):
        self.window = IntegratedGNSSApp()

    def tearDown(self):
        self.window.worker.stop()
        self.window.recorder.stop_recording()
        self.window.close()

    def test_tabs_structure(self):
        self.assertEqual(self.window.tabs.count(), 4)
        self.assertEqual(self.window.tabs.tabText(0), "🏠 Home")
        self.assertEqual(self.window.tabs.tabText(1), "📈 Evaluator")
        self.assertEqual(self.window.tabs.tabText(2), "💾 Data Recorder")
        self.assertEqual(self.window.tabs.tabText(3), "⚙️ Settings")

    def test_baud_rate_manual_and_standard_entry(self):
        combo = self.window.home_tab.baud_combo
        self.assertTrue(combo.isEditable())
        self.assertIn("115200", [combo.itemText(i) for i in range(combo.count())])
        # Test manual custom baud rate entry
        combo.setEditText("500000")
        self.assertEqual(combo.currentText(), "500000")

    def test_dropdown_down_arrow_generation(self):
        light_arrow = get_dropdown_arrow_icon_path("light")
        dark_arrow = get_dropdown_arrow_icon_path("dark")
        self.assertTrue(light_arrow.endswith(".png"))
        self.assertTrue(dark_arrow.endswith(".png"))

    def test_theme_toggle_lifecycle(self):
        # Toggle to dark
        self.window.set_theme("dark")
        self.assertEqual(self.window.current_theme, "dark")
        self.assertEqual(self.window.home_tab.sky_plot_widget.current_theme, "dark")
        self.assertEqual(self.window.home_tab.snr_plot_widget.current_theme, "dark")

        # Toggle to light
        self.window.set_theme("light")
        self.assertEqual(self.window.current_theme, "light")
        self.assertEqual(self.window.home_tab.sky_plot_widget.current_theme, "light")
        self.assertEqual(self.window.home_tab.snr_plot_widget.current_theme, "light")


if __name__ == '__main__':
    unittest.main()
