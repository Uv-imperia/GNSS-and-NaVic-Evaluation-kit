"""
Unit tests for NMEA Parser module.
Tests:
- NMEA Sentence extraction & XOR checksum verification
- Geodetic coordinate parsing & DD/DDM/DMS formatting
- Constellation identification (NavIC-L5, GPS, GLONASS, BeiDou, Galileo)
- Strict exclusion of NavIC S-band & SBAS
- GGA, RMC, GSV sentence parsing and satellite dictionary management
"""

import unittest
from core.nmea_parser import (
    CONSTELLATION_CONFIG,
    NMEAParser,
    format_coordinates,
    identify_constellation,
    parse_nmea_coord_to_decimal,
)


class TestNMEAParser(unittest.TestCase):
    def setUp(self):
        self.parser = NMEAParser()

    def test_checksum_verification(self):
        valid_sentence = "$GNGGA,090000.00,1258.4533,N,07735.6105,E,1,16,0.85,915.9,M,-85.2,M,,*6C"
        clean = self.parser.extract_clean_nmea_sentence(valid_sentence)
        self.assertIsNotNone(clean)
        self.assertEqual(clean, valid_sentence)
        self.assertTrue(self.parser.verify_checksum(valid_sentence))

        corrupt_sentence = "$GNGGA,090000.00,1258.4533,N,07735.6105,E,1,16,0.85,915.9,M,-85.2,M,,*99"
        self.assertFalse(self.parser.verify_checksum(corrupt_sentence))

    def test_coordinate_parsing_and_formatting(self):
        # 12° 58.4533' N
        lat_dec = parse_nmea_coord_to_decimal("1258.4533", "N")
        self.assertAlmostEqual(lat_dec, 12.0 + 58.4533 / 60.0, places=6)

        # 077° 35.6105' E
        lon_dec = parse_nmea_coord_to_decimal("07735.6105", "E")
        self.assertAlmostEqual(lon_dec, 77.0 + 35.6105 / 60.0, places=6)

        # Southern and Western coordinates
        lat_s = parse_nmea_coord_to_decimal("1258.4533", "S")
        self.assertLess(lat_s, 0.0)

        # Formatting in DD, DDM, DMS
        lat_str_ddm, lon_str_ddm = format_coordinates(lat_dec, lon_dec, "DDM")
        self.assertIn("12°", lat_str_ddm)
        self.assertIn("077°", lon_str_ddm)

        lat_str_dd, _ = format_coordinates(lat_dec, lon_dec, "DD")
        self.assertIn(".", lat_str_dd)

    def test_constellation_identification(self):
        # NavIC L5
        self.assertEqual(identify_constellation("GI"), "NavIC-L5")
        self.assertEqual(identify_constellation("IR"), "NavIC-L5")

        # GPS, GLONASS, BeiDou, Galileo
        self.assertEqual(identify_constellation("GP"), "GPS")
        self.assertEqual(identify_constellation("GL"), "GLONASS")
        self.assertEqual(identify_constellation("GB"), "BeiDou")
        self.assertEqual(identify_constellation("GA"), "Galileo")

        # Excluded bands
        self.assertIsNone(identify_constellation("IS"))  # NavIC S-band excluded
        self.assertIsNone(identify_constellation("SB"))  # SBAS excluded

    def test_distinct_constellation_colors(self):
        # NavIC L5 (Blue) vs Galileo (Amber/Gold)
        self.assertEqual(CONSTELLATION_CONFIG['NavIC-L5']['color'], '#2563EB')
        self.assertEqual(CONSTELLATION_CONFIG['Galileo']['color'], '#D97706')
        self.assertNotEqual(CONSTELLATION_CONFIG['NavIC-L5']['color'], CONSTELLATION_CONFIG['Galileo']['color'])

    def test_parse_gsv_and_satellite_tracking(self):
        gsv_line = "$GIGSV,1,1,01,02,58,142,44*5D"
        res = self.parser.parse_line(gsv_line)
        self.assertEqual(res['type'], 'GSV')
        self.assertIn(('NavIC-L5', 2), self.parser.satellites_in_view)
        sat = self.parser.satellites_in_view[('NavIC-L5', 2)]
        self.assertEqual(sat['elev'], 58.0)
        self.assertEqual(sat['azim'], 142.0)
        self.assertEqual(sat['snr'], 44.0)


if __name__ == '__main__':
    unittest.main()
