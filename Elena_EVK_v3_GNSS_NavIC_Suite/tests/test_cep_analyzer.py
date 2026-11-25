"""
Unit tests for CEP Analyzer & 4-Pillars Performance Benchmark Suite.
Tests:
- WGS-84 to ECEF and Local ENU projection accuracy
- CEP 50%, 2DRMS 95%, SEP 50%, 2-sigma Vertical dispersion
- Error CDF curve and percentiles
- GNSSEvaluator file loading and 4-pillar benchmark analysis
"""

import os
import unittest
import numpy as np

from core.cep_analyzer import (
    CEPAnalyzer,
    GNSSEvaluator,
    GNSSPlotter,
    ReportGenerator,
    ecef_to_enu,
    wgs84_to_ecef,
)


class TestCEPAnalyzer(unittest.TestCase):
    def setUp(self):
        # Known Bangalore reference coordinates
        self.ref_lat = 13.069630
        self.ref_lon = 77.582140
        self.ref_alt = 860.0

    def test_wgs84_to_ecef_and_enu_origin(self):
        x, y, z = wgs84_to_ecef(self.ref_lat, self.ref_lon, self.ref_alt)
        self.assertGreater(abs(x), 1e5)
        self.assertGreater(abs(y), 1e5)
        self.assertGreater(abs(z), 1e5)

        # Coordinate projected against itself should yield (0, 0, 0)
        e, n, u = ecef_to_enu(x, y, z, self.ref_lat, self.ref_lon, self.ref_alt)
        self.assertAlmostEqual(e, 0.0, places=3)
        self.assertAlmostEqual(n, 0.0, places=3)
        self.assertAlmostEqual(u, 0.0, places=3)

    def test_cep_and_2drms_metrics(self):
        np.random.seed(42)
        de = np.random.normal(0, 1.5, 1000)
        dn = np.random.normal(0, 1.5, 1000)
        du = np.random.normal(0, 2.5, 1000)

        cep = CEPAnalyzer.calculate_cep_50(de, dn)
        drms2 = CEPAnalyzer.calculate_2drms_95(de, dn)
        sep = CEPAnalyzer.calculate_sep_50(de, dn, du)
        v2s = CEPAnalyzer.calculate_vertical_2sigma(du)

        self.assertGreater(cep, 0.0)
        self.assertGreater(drms2, cep)
        self.assertGreater(sep, 0.0)
        self.assertGreater(v2s, 0.0)

    def test_error_cdf(self):
        de = np.array([0.5, 1.0, 1.5, 2.0])
        dn = np.array([0.5, 1.0, 1.5, 2.0])
        errors, cdf_prob, percentiles = CEPAnalyzer.calculate_error_cdf(de, dn)

        self.assertEqual(len(errors), 4)
        self.assertEqual(len(cdf_prob), 4)
        self.assertIn('p50_cep', percentiles)
        self.assertIn('p95_2drms', percentiles)
        self.assertGreater(percentiles['p95_2drms'], percentiles['p50_cep'])

    def test_evaluator_with_mock_nmea(self):
        mock_file = os.path.join(os.path.dirname(__file__), "..", "mock_data", "sample_elena_evk_navic.nmea")
        if os.path.exists(mock_file):
            val = GNSSEvaluator.validate_nmea_file(mock_file)
            self.assertTrue(val['is_valid'])

            ev = GNSSEvaluator()
            load_res = ev.process_path(mock_file)
            self.assertTrue(load_res['success'])
            self.assertGreater(load_res['epochs_loaded'], 0)

            results = ev.evaluate(session_name="UnitTest_Session")
            self.assertEqual(results['status'], 'SUCCESS')
            self.assertIn('accuracy_dispersion', results)
            self.assertIn('rf_signal_quality', results)
            self.assertIn('geometry_health', results)
            self.assertIn('reliability_temporal', results)


if __name__ == '__main__':
    unittest.main()
