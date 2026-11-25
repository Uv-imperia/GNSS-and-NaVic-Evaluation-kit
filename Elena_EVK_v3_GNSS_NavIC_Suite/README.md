# GNSS Analyzer — Elena EVK v3 Suite

An end-to-end mission engineering suite developed for the **Elena Geo Tech EVK v3** evaluation kit (Dual-Frequency NavIC L5 + Multi-GNSS Receiver), featuring real-time data acquisition, live satellite tracking, multi-constellation isolation, and comprehensive post-run evaluation across 4 international GNSS benchmark pillars.

---

## 📁 PyCharm Project Directory Structure

```text
gnss-analyzer/
├── core/
│   ├── __init__.py
│   ├── cep_analyzer.py
│   ├── data_recorder.py
│   ├── mock_generator.py
│   ├── nmea_parser.py
│   ├── serial_worker.py
│   └── settings_manager.py
├── gui/
│   ├── dialogs/
│   │   └── __init__.py
│   ├── tabs/
│   │   ├── __init__.py
│   │   ├── evaluator_tab.py
│   │   ├── home_tab.py
│   │   ├── recorder_tab.py
│   │   └── settings_tab.py
│   ├── widgets/
│   │   ├── __init__.py
│   │   ├── kpi_card.py
│   │   ├── sky_plot.py
│   │   └── snr_plot.py
│   ├── __init__.py
│   ├── app.py
│   └── theme.py
├── mock_data/
│   └── sample_elena_evk_navic.nmea
├── tests/
│   ├── test_cep_analyzer.py
│   ├── test_integration_gui.py
│   ├── test_nmea_parser.py
│   └── test_recorder.py
├── config.json
├── main.py
├── README.md
├── reference_ui.jpg
└── requirements.txt
```

---

## 🏛️ Application Header Tabs

The suite features 4 top-level engineering tabs:
1. **`🏠 Home`**: Real-time acquisition dashboard. Top line has COM port, Baud rate (with manual custom baud entry), **Connect Live ON/OFF Buttons**, Auto-scan `⟳`, Simulator, File Streaming, Light/Dark Mode switch, and Fix badge. Divided into a 4-panel layout below.
2. **`📈 Evaluator`**: Complete 4-Pillars benchmark engine with two-tier KPI cards, Local ENU & CDF error plots, RF $C/N_0$ vs elevation, PDOP geometry, and 1-click HTML engineering report export.
3. **`💾 Data Recorder`**: High-speed NMEA recording with **File Rotator (Max file size: 20 MB)**, Part indexing, single switch toggle button, and CSV decimal-degrees exporter.
4. **`⚙️ Settings`**: Dynamic coordinate display format (**DD**, **DDM**, **DMS**), Elevation mask angle filter ($0^\circ, 5^\circ, 10^\circ, 15^\circ$), theme selection, and receiver specifications.

---

## 🪟 Home Page 4-Panel Architecture

| Panel | Location | Component & Features |
| :--- | :--- | :--- |
| **Panel 1** | **Top-Left** | **Constellation Selector & Satellite Table**: Dropdown for All GNSS, NavIC L5, GPS, GLONASS (Russia), BeiDou, Galileo. Table showing PRN, Health, SNR ($C/N_0$), Azimuth, Elevation. |
| **Panel 2** | **Bottom-Left** | **Live Raw NMEA Stream Feed**: High-contrast console with live scrolling, pause/resume, clear, and sentence buffer. |
| **Panel 3** | **Center Column** | **Carrier-to-Noise Density (SNR / $C/N_0$)**: Bar chart per satellite color-coded by constellation with 30 dB-Hz and 40 dB-Hz reference threshold lines. |
| **Panel 4** | **Right Column** | **Polar Sky View (0 - 360°)**: Polar skyplot with Zenith at center, concentric elevation rings (30°, 60°, 90°), crosshairs, bold white PRN markers, dual time (IST & UTC-0), coordinates, altitude, and PDOP/HDOP/VDOP telemetry. |

*Note: NavIC S-band and SBAS have been completely removed per project instructions.*

---

## 🚀 Running the Application

```powershell
# 1. Run the Suite (Default)
python main.py

# 2. Run Headless 4-Pillars Evaluation on any NMEA file
python main.py --evaluate "mock_data/sample_elena_evk_navic.nmea"

# 3. Run Built-in Automated Test Suite
python -m unittest discover tests
```
