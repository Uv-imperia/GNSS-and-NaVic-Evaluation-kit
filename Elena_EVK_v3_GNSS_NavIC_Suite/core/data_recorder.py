"""
Data Recorder module for GNSS Analyzer.
Manages continuous NMEA stream logging, automatic 20 MB file rotator, and CSV export.
"""

import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


class DataRecorder:
    """Handles thread-safe file logging, automatic file splitting, and CSV exports."""

    def __init__(self, save_dir: str = "", max_rotator_bytes: int = 20 * 1024 * 1024):
        self.save_dir = save_dir or os.path.join(os.path.expanduser("~"), "GNSS_Logs")
        self.max_rotator_bytes = max_rotator_bytes
        self.use_file_rotator = True

        self.is_logging = False
        self.log_file = None
        self.log_base_filepath = ""
        self.log_filepath = ""
        self.log_file_part = 1
        self.log_records_count = 0
        self.log_bytes_written = 0
        self.logging_start_time: Optional[float] = None
        self.evaluator_records: List[Dict[str, Any]] = []

    @property
    def active_filepath(self) -> str:
        return self.log_filepath

    def set_save_directory(self, new_dir: str):
        self.save_dir = new_dir

    def set_rotator_threshold_mb(self, mb: int):
        self.max_rotator_bytes = mb * 1024 * 1024

    def start_logging(self, custom_dir: Optional[str] = None) -> Tuple[bool, str]:
        if custom_dir:
            self.save_dir = custom_dir
        os.makedirs(self.save_dir, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.log_base_filepath = os.path.join(self.save_dir, f"Elena_EVK_v3_GNSS_NavIC_{timestamp}")
        self.log_file_part = 1
        self.log_filepath = f"{self.log_base_filepath}_part{self.log_file_part:03d}.nmea"

        try:
            self.log_file = open(self.log_filepath, "w", buffering=65536, encoding="ascii", errors="replace")
            self.is_logging = True
            self.log_records_count = 0
            self.log_bytes_written = 0
            self.logging_start_time = time.time()
            self.evaluator_records.clear()
            return True, self.log_filepath
        except Exception as e:
            self.is_logging = False
            return False, str(e)

    def start_recording(self, custom_dir: Optional[str] = None) -> str:
        ok, path = self.start_logging(custom_dir)
        return path if ok else ""

    def write_sentence(self, sentence: str):
        if not self.is_logging or not self.log_file:
            return

        line_bytes = f"{sentence}\n".encode('ascii', errors='replace')
        self.log_file.write(line_bytes.decode('ascii'))
        self.log_records_count += 1
        self.log_bytes_written += len(line_bytes)

        # Batch disk flushes every 200 lines to prevent UI thread I/O stalls
        if self.log_records_count % 200 == 0:
            try:
                self.log_file.flush()
            except Exception:
                pass

        if self.use_file_rotator and self.log_bytes_written >= self.max_rotator_bytes:
            self.rotate_file()

    def rotate_file(self) -> str:
        try:
            if self.log_file:
                self.log_file.flush()
                self.log_file.close()

            self.log_file_part += 1
            self.log_filepath = f"{self.log_base_filepath}_part{self.log_file_part:03d}.nmea"
            self.log_bytes_written = 0
            self.log_file = open(self.log_filepath, "w", buffering=1, encoding="ascii", errors="replace")
            return self.log_filepath
        except Exception as e:
            print(f"[DataRecorder] Rotator error: {e}")
            return self.log_filepath

    def stop_logging(self) -> Tuple[str, int]:
        self.is_logging = False
        if self.log_file:
            try:
                self.log_file.flush()
                self.log_file.close()
            except Exception:
                pass
            self.log_file = None
        return self.log_filepath, self.log_records_count

    def stop_recording(self) -> Dict[str, Any]:
        path, count = self.stop_logging()
        return self.get_session_stats()

    def get_session_stats(self) -> Dict[str, Any]:
        elapsed = int(time.time() - self.logging_start_time) if self.logging_start_time else 0
        m, s = divmod(elapsed, 60)
        h, m = divmod(m, 60)
        size_mb = self.log_bytes_written / (1024.0 * 1024.0)
        max_mb = self.max_rotator_bytes / (1024.0 * 1024.0)
        pct = min(100, int((self.log_bytes_written / max(1, self.max_rotator_bytes)) * 100)) if self.use_file_rotator else 0

        return {
            'filepath': self.log_filepath,
            'is_logging': self.is_logging,
            'records_count': self.log_records_count,
            'bytes_written': self.log_bytes_written,
            'size_mb': size_mb,
            'max_mb': max_mb,
            'elapsed_sec': elapsed,
            'elapsed_str': f"{h:02d}:{m:02d}:{s:02d}",
            'file_part': self.log_file_part,
            'progress_pct': pct
        }

    def add_evaluator_record(self, record: Dict[str, Any]):
        self.evaluator_records.append(record)

    def export_csv(self, filepath: str) -> bool:
        if not self.evaluator_records:
            return False
        try:
            df = pd.DataFrame(self.evaluator_records)
            df.to_csv(filepath, index=False)
            return True
        except Exception as e:
            print(f"[DataRecorder] Export error: {e}")
            return False
