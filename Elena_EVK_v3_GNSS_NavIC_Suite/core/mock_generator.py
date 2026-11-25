"""
Mock Generator module for GNSS Analyzer.
Generates realistic multi-constellation NMEA 0183 simulation bursts for Elena EVK v3.
"""

from datetime import datetime, timezone
from typing import List


class MockGenerator:
    """Generates synthetic, physically consistent NMEA 0183 sentences for offline simulation."""

    @staticmethod
    def generate_burst(lat: float = 13.0416, lon: float = 77.5671, alt: float = 860.21) -> List[str]:
        now = datetime.now(timezone.utc)
        now_t = now.strftime('%H%M%S.00')
        now_d = now.strftime('%d%m%y')

        lat_deg = int(lat)
        lat_min = (lat - lat_deg) * 60.0
        lat_nmea = f"{lat_deg:02d}{lat_min:07.4f}"

        lon_deg = int(lon)
        lon_min = (lon - lon_deg) * 60.0
        lon_nmea = f"{lon_deg:03d}{lon_min:07.4f}"

        return [
            f"$GNGGA,{now_t},{lat_nmea},N,{lon_nmea},E,1,19,0.59,{alt:.2f},M,-87.0,M,,*41",
            f"$GNGSA,A,3,06,11,14,17,19,20,21,22,24,01,02,05,,,1.11,0.59,0.94*22",
            f"$GNRMC,{now_t},A,{lat_nmea},N,{lon_nmea},E,0.034,346.94,{now_d},,,A*77",
            # GPS Satellites (Good signal > 35 dB-Hz)
            "$GPGSV,3,1,09,06,71,021,51,11,64,224,48,14,39,094,46,17,21,038,42*7A",
            "$GPGSV,3,2,09,19,38,005,48,20,10,225,42,21,19,178,43,22,48,070,48*78",
            "$GPGSV,3,3,09,24,30,301,42*79",
            # NavIC L5 Satellites (IRNSS GEO/GSO)
            "$GIGSV,2,1,05,01,62,140,46,02,40,230,50,05,25,080,46,07,75,320,47*7A",
            "$GIGSV,2,2,05,09,48,110,48,10,35,015,48*7B",
            # GLONASS (Russia) Satellites
            "$GLGSV,2,1,07,09,55,045,50,10,32,150,39,15,40,210,40,16,65,300,53*6D",
            "$GLGSV,2,2,07,19,48,120,48,20,51,080,51,21,46,270,46*6C",
            # BeiDou Satellites
            "$GBGSV,1,1,04,03,50,060,44,07,38,135,42,11,62,305,45,14,35,210,41*77",
            # Galileo (Europe) Satellites (Distinct from NavIC L5!)
            "$GAGSV,1,1,03,02,45,090,43,08,55,270,46,12,30,180,41*72"
        ]
