"""
Serial Worker module for GNSS Analyzer.
Provides non-blocking serial port reading, recorded file streaming, and simulation threads.
"""

import os
import random
import threading
import time
from typing import Optional

import serial
import serial.tools.list_ports
from PyQt6.QtCore import QObject, pyqtSignal

from core.mock_generator import MockGenerator


class SerialWorker(QObject):
    """Asynchronous worker for Serial COM reading, file streaming, and simulation."""
    sentence_received = pyqtSignal(str)
    line_received = sentence_received  # Alias for compatibility
    connection_changed = pyqtSignal(bool, str)
    file_progress = pyqtSignal(int, int)

    def __init__(self):
        super().__init__()
        self.running = False
        self.ser: Optional[serial.Serial] = None
        self.file_path: Optional[str] = None
        self.playback_speed = 5.0

    @staticmethod
    def list_available_ports():
        """Returns list of connected hardware serial COM ports."""
        return [p.device for p in serial.tools.list_ports.comports()]

    def start_serial(self, port: str, baud: int):
        self.running = True
        try:
            self.ser = serial.Serial(port, baudrate=baud, timeout=1.0)
            self.connection_changed.emit(True, f"Live COM: {port} @ {baud}")
            threading.Thread(target=self._run_serial, daemon=True).start()
        except Exception as e:
            self.running = False
            self.connection_changed.emit(False, f"COM Error: {e}")

    def start_file_stream(self, filepath: str, speed: float = 5.0):
        self.file_path = filepath
        self.playback_speed = speed
        self.running = True
        self.connection_changed.emit(True, f"Streaming: {os.path.basename(filepath)}")
        threading.Thread(target=self._run_file, daemon=True).start()

    def start_simulator(self):
        self.running = True
        self.connection_changed.emit(True, "Simulator Mode Active")
        threading.Thread(target=self._run_simulator, daemon=True).start()

    def stop(self):
        self.running = False
        if self.ser and self.ser.is_open:
            try:
                self.ser.close()
            except Exception:
                pass
        self.connection_changed.emit(False, "Disconnected / Idle")

    def _run_serial(self):
        while self.running and self.ser and self.ser.is_open:
            try:
                line = self.ser.readline().decode('ascii', errors='replace').strip()
                if line and '$' in line:
                    sentence = line[line.find('$'):]
                    self.sentence_received.emit(sentence)
            except Exception:
                break
        self.stop()

    def _run_file(self):
        if not self.file_path or not os.path.exists(self.file_path):
            self.stop()
            return

        with open(self.file_path, 'r', errors='replace') as f:
            lines = [l.strip() for l in f if l.strip()]

        total = len(lines)
        delay = max(0.005, 0.08 / self.playback_speed)
        idx = 0

        while self.running and idx < total:
            line = lines[idx]
            idx += 1
            if '$' in line:
                sentence = line[line.find('$'):]
                self.sentence_received.emit(sentence)
                time.sleep(delay)

            if idx % 25 == 0:
                self.file_progress.emit(idx, total)
        self.stop()

    def _run_simulator(self):
        base_lat = 13.041600
        base_lon = 77.567100

        while self.running:
            d_lat = (random.random() - 0.5) * 0.00004
            d_lon = (random.random() - 0.5) * 0.00004
            lat = base_lat + d_lat
            lon = base_lon + d_lon

            burst = MockGenerator.generate_burst(lat=lat, lon=lon, alt=860.21)
            for s in burst:
                if not self.running:
                    break
                self.sentence_received.emit(s)
                time.sleep(0.015)
            time.sleep(0.7)
