"""
Unit tests for Data Recorder module.
Tests:
- Start and stop recording sessions
- Sentence writing and byte counting
- 20 MB file rotator mechanism (and custom thresholds)
- Session statistics tracking
"""

import os
import shutil
import tempfile
import unittest

from core.data_recorder import DataRecorder


class TestDataRecorder(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="gnss_rec_test_")
        self.recorder = DataRecorder(save_dir=self.test_dir)

    def tearDown(self):
        self.recorder.stop_recording()
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_start_and_write_recording(self):
        fpath = self.recorder.start_recording()
        self.assertTrue(os.path.exists(fpath))
        self.assertTrue(self.recorder.is_logging)

        sentence = "$GNGGA,090000.00,1258.4533,N,07735.6105,E,1,16,0.85,915.9,M,-85.2,M,,*6C"
        for _ in range(10):
            self.recorder.write_sentence(sentence)

        stats = self.recorder.get_session_stats()
        self.assertEqual(stats['records_count'], 10)
        self.assertGreater(stats['bytes_written'], 0)

        final_stats = self.recorder.stop_recording()
        self.assertFalse(self.recorder.is_logging)
        self.assertEqual(final_stats['records_count'], 10)

    def test_file_rotator(self):
        # Set low rotator threshold: 1 KB
        self.recorder.max_rotator_bytes = 1024
        self.recorder.use_file_rotator = True
        self.recorder.start_recording()

        long_sentence = "$GNGGA," + "A" * 200 + "*00"
        for _ in range(10):
            self.recorder.write_sentence(long_sentence)

        # File part should have rotated to 2 or higher
        self.assertGreaterEqual(self.recorder.log_file_part, 2)
        self.recorder.stop_recording()


if __name__ == '__main__':
    unittest.main()
