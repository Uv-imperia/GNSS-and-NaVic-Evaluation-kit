"""
Settings Manager module for GNSS Analyzer.
Handles reading, writing, and validating application preferences stored in config.json.
"""

import json
import os
from typing import Any, Dict


class SettingsManager:
    DEFAULT_CONFIG: Dict[str, Any] = {
        "com_port": "",
        "baud_rate": 115200,
        "coordinate_format": "DDM",
        "theme": "light",
        "elevation_mask": 0.0,
        "rotator_enabled": True,
        "rotator_size_mb": 20,
        "save_directory": os.path.join(os.path.expanduser("~"), "GNSS_Logs")
    }

    def __init__(self, config_path: str = "config.json"):
        self.config_path = config_path
        self.settings: Dict[str, Any] = dict(self.DEFAULT_CONFIG)
        self.load()

    def load(self) -> Dict[str, Any]:
        """Loads settings from config.json if present; otherwise uses defaults."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.settings.update(data)
            except Exception as e:
                print(f"[SettingsManager] Error loading config: {e}")
        return self.settings

    def save(self) -> bool:
        """Saves current settings dictionary to config.json."""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
            return True
        except Exception as e:
            print(f"[SettingsManager] Error saving config: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        return self.settings.get(key, default if default is not None else self.DEFAULT_CONFIG.get(key))

    def set(self, key: str, value: Any, auto_save: bool = True):
        self.settings[key] = value
        if auto_save:
            self.save()
