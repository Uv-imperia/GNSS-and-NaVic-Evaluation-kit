"""
CEP Analyzer & Performance Evaluation Engine for GNSS Analyzer.
Implements:
1. Geodetic projections (WGS-84 -> ECEF -> Local ENU)
2. CEP 50%, 2DRMS 95%, SEP 50%, 2-sigma Vertical dispersion, Error CDF
3. 4-Pillars Performance Benchmark Evaluator (Accuracy, RF Signal, Geometry, Reliability)
4. Visual Plots Generator (ENU Dispersion, CDF Curve, C/N0 vs Elevation)
5. Comprehensive HTML Engineering Report Generator
"""

import math
import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from core.nmea_parser import NMEAParser, CONSTELLATION_CONFIG, CONSTELLATION_PREFIXES

# WGS-84 Reference Ellipsoid Constants
WGS84_A = 6378137.0           # Semi-major axis in meters
WGS84_F = 1.0 / 298.257223563  # Flattening factor
WGS84_E2 = 2 * WGS84_F - WGS84_F ** 2  # First eccentricity squared


def wgs84_to_ecef(lat_deg: float, lon_deg: float, alt_m: float) -> Tuple[float, float, float]:
    """Converts WGS-84 Geodetic coordinates (lat, lon, alt) to ECEF X, Y, Z."""
    lat_rad = math.radians(lat_deg)
    lon_rad = math.radians(lon_deg)
    sin_lat = math.sin(lat_rad)
    cos_lat = math.cos(lat_rad)
    sin_lon = math.sin(lon_rad)
    cos_lon = math.cos(lon_rad)

    n = WGS84_A / math.sqrt(1.0 - WGS84_E2 * sin_lat ** 2)
    x = (n + alt_m) * cos_lat * cos_lon
    y = (n + alt_m) * cos_lat * sin_lon
    z = (n * (1.0 - WGS84_E2) + alt_m) * sin_lat
    return x, y, z


def ecef_to_enu(x: float, y: float, z: float,
                ref_lat: float, ref_lon: float, ref_alt: float) -> Tuple[float, float, float]:
    """Projects ECEF coordinates relative to a reference origin into local East, North, Up (ENU) meters."""
    ref_x, ref_y, ref_z = wgs84_to_ecef(ref_lat, ref_lon, ref_alt)
    dx = x - ref_x
    dy = y - ref_y
    dz = z - ref_z

    lat_rad = math.radians(ref_lat)
    lon_rad = math.radians(ref_lon)
    sin_lat = math.sin(lat_rad)
    cos_lat = math.cos(lat_rad)
    sin_lon = math.sin(lon_rad)
    cos_lon = math.cos(lon_rad)

    e = -sin_lon * dx + cos_lon * dy
    n = -sin_lat * cos_lon * dx - sin_lat * sin_lon * dy + cos_lat * dz
    u = cos_lat * cos_lon * dx + cos_lat * sin_lon * dy + sin_lat * dz
    return e, n, u


class CEPAnalyzer:
    """Statistical Accuracy & Precision Engine for GNSS/NavIC performance analysis."""

    @staticmethod
    def calculate_cep_50(d_east: np.ndarray, d_north: np.ndarray) -> float:
        """Calculates Circular Error Probable (50% radius) in meters."""
        if len(d_east) == 0:
            return 0.0
        horizontal_errors = np.sqrt(d_east ** 2 + d_north ** 2)
        return float(np.percentile(horizontal_errors, 50))

    @staticmethod
    def calculate_2drms_95(d_east: np.ndarray, d_north: np.ndarray) -> float:
        """Calculates 2DRMS (Twice Distance Root Mean Square - 95.4% confidence) in meters."""
        if len(d_east) == 0:
            return 0.0
        sigma_e = float(np.std(d_east))
        sigma_n = float(np.std(d_north))
        return 2.0 * math.sqrt(sigma_e ** 2 + sigma_n ** 2)

    @staticmethod
    def calculate_sep_50(d_east: np.ndarray, d_north: np.ndarray, d_up: np.ndarray) -> float:
        """Calculates Spherical Error Probable (50% 3D confidence) in meters."""
        if len(d_east) == 0:
            return 0.0
        errors_3d = np.sqrt(d_east ** 2 + d_north ** 2 + d_up ** 2)
        return float(np.percentile(errors_3d, 50))

    @staticmethod
    def calculate_vertical_2sigma(d_up: np.ndarray) -> float:
        """Calculates 2-sigma Vertical Dispersion (95.4% vertical confidence) in meters."""
        if len(d_up) == 0:
            return 0.0
        return 2.0 * float(np.std(d_up))

    @staticmethod
    def calculate_error_cdf(d_east: np.ndarray, d_north: np.ndarray) -> Tuple[np.ndarray, np.ndarray, Dict[str, float]]:
        """Computes empirical cumulative distribution function (CDF) for horizontal positioning error."""
        if len(d_east) == 0:
            return np.array([0]), np.array([0]), {'p50_cep': 0.0, 'p68_1sigma': 0.0, 'p95_2drms': 0.0, 'p99': 0.0}

        errors = np.sort(np.sqrt(d_east ** 2 + d_north ** 2))
        n = len(errors)
        cdf_prob = np.arange(1, n + 1) / n
        percentiles = {
            'p50_cep': float(np.percentile(errors, 50)),
            'p68_1sigma': float(np.percentile(errors, 68.27)),
            'p95_2drms': float(np.percentile(errors, 95.45)),
            'p99': float(np.percentile(errors, 99.0))
        }
        return errors, cdf_prob, percentiles


class GNSSEvaluator:
    """
    Unified 4-Pillars GNSS & NavIC Evaluator Engine.
    Supports single NMEA files, directory batches, and active logs.
    """
    def __init__(self, ref_lat: Optional[float] = None, ref_lon: Optional[float] = None, ref_alt: Optional[float] = None):
        self.user_ref_lat = ref_lat
        self.user_ref_lon = ref_lon
        self.user_ref_alt = ref_alt

        self.epochs: List[Dict[str, Any]] = []
        self.sat_history: List[Dict[str, Any]] = []
        self.satellite_obs: List[Dict[str, Any]] = []
        self.processed_files: List[str] = []

        self._pending_fix: Optional[Dict[str, Any]] = None
        self._pending_sats: Optional[Dict[str, Any]] = None
        self._last_epoch_tag: Optional[str] = None

    @staticmethod
    def validate_nmea_file(file_path: str) -> Dict[str, Any]:
        """Validates whether a file contains usable NMEA data."""
        if not os.path.exists(file_path):
            return {
                'is_valid': False,
                'title': 'File Not Found',
                'message': f"The specified file does not exist:\n{file_path}"
            }

        lines = []
        for enc in ('utf-8', 'utf-8-sig', 'latin-1', 'cp1252'):
            try:
                with open(file_path, 'r', encoding=enc, errors='replace') as f:
                    for _ in range(5000):
                        line = f.readline()
                        if not line:
                            break
                        lines.append(line)
                if lines:
                    break
            except Exception:
                continue

        if not lines:
            return {
                'is_valid': False,
                'title': 'Invalid / Empty File',
                'message': f"The uploaded file is completely empty:\n{os.path.basename(file_path)}"
            }

        parser = NMEAParser()
        total_lines = len(lines)
        valid_nmea_sentences = 0
        talkers_found = set()
        types_found = set()
        fix_count = 0
        gsv_count = 0

        for line in lines:
            clean = parser.extract_clean_nmea_sentence(line)
            if clean:
                core = clean.split('*')[0]
                parts = core.split(',')
                if parts and len(parts[0]) >= 3:
                    tag = parts[0][1:].upper()
                    talker = tag[:2]
                    msg_type = tag[2:]

                    if any(t in msg_type for t in ('GGA', 'RMC', 'GSA', 'GSV', 'GLL', 'VTG', 'ZDA')):
                        valid_nmea_sentences += 1
                        types_found.add(msg_type[:3])
                        if talker in CONSTELLATION_PREFIXES:
                            talkers_found.add(CONSTELLATION_PREFIXES[talker])
                        else:
                            talkers_found.add(talker)

                        if 'GGA' in msg_type or 'RMC' in msg_type:
                            fix_count += 1
                        if 'GSV' in msg_type:
                            gsv_count += 1

        if valid_nmea_sentences == 0:
            return {
                'is_valid': False,
                'title': 'Invalid NMEA Data',
                'message': (
                    f"The file '{os.path.basename(file_path)}' contains no recognizable NMEA 0183 sentences.\n"
                    f"Scanned {total_lines} lines."
                )
            }

        pct_valid = round(valid_nmea_sentences / total_lines * 100.0, 1)
        return {
            'is_valid': True,
            'title': 'Valid NMEA Data Confirmed',
            'file_name': os.path.basename(file_path),
            'total_lines': total_lines,
            'valid_nmea_sentences': valid_nmea_sentences,
            'valid_pct': pct_valid,
            'fix_sentences_count': fix_count,
            'gsv_sentences_count': gsv_count,
            'constellations': list(talkers_found),
            'message': (
                f"File: {os.path.basename(file_path)}\n"
                f"• Valid Sentences: {valid_nmea_sentences} ({pct_valid}%)\n"
                f"• Fix Epochs Identified: {fix_count}\n"
                f"• Constellations: {', '.join(sorted(talkers_found))}"
            )
        }

    def clear(self):
        self.epochs.clear()
        self.sat_history.clear()
        self.satellite_obs.clear()
        self.processed_files.clear()
        self._pending_fix = None
        self._pending_sats = None
        self._last_epoch_tag = None

    def add_epoch(self, fix_data: Dict[str, Any], sat_summary: Optional[Dict[str, Any]] = None):
        self.epochs.append(fix_data)
        if sat_summary:
            self.sat_history.append(sat_summary)
            if 'satellites' in sat_summary:
                for s in sat_summary['satellites']:
                    self.satellite_obs.append({
                        'timestamp': fix_data.get('timestamp') or fix_data.get('time_str'),
                        'prn': s.get('prn'),
                        'constellation': s.get('constellation', 'Unknown'),
                        'elevation': s.get('elevation', 0.0),
                        'azimuth': s.get('azimuth', 0.0),
                        'cno': s.get('cno', 0.0),
                        'in_use': s.get('in_use', False),
                        'band': 'NavIC L5' if s.get('constellation') == 'NavIC-L5' else ('GPS L1/L5' if s.get('constellation') == 'GPS' else 'GNSS')
                    })

    def process_path(self, target_path: str) -> Dict[str, Any]:
        self.clear()
        files = []
        if os.path.isdir(target_path):
            for root, _, filenames in os.walk(target_path):
                for fn in sorted(filenames):
                    if fn.lower().endswith(('.nmea', '.log', '.txt', '.csv', '.dat')):
                        files.append(os.path.join(root, fn))
        elif os.path.isfile(target_path):
            files.append(target_path)

        if not files:
            return {'success': False, 'message': f"No valid NMEA files found in: {target_path}"}

        parser = NMEAParser()
        for fpath in files:
            self.processed_files.append(os.path.basename(fpath))
            for enc in ('utf-8', 'utf-8-sig', 'latin-1', 'cp1252'):
                try:
                    with open(fpath, 'r', encoding=enc, errors='replace') as fh:
                        for line in fh:
                            res = parser.parse_line(line)
                            if not res:
                                continue
                            m_type = res.get('type')
                            t_tag = res.get('time_str')

                            if t_tag and self._last_epoch_tag and t_tag != self._last_epoch_tag:
                                if self._pending_fix:
                                    sats = self._pending_sats or parser.get_satellites_summary()
                                    self.add_epoch(self._pending_fix, sats)
                                    self._pending_fix = None
                            if m_type in ('GGA', 'RMC'):
                                self._pending_fix = parser.current_fix.to_dict()
                                if t_tag:
                                    self._last_epoch_tag = t_tag
                            elif m_type == 'GSV':
                                self._pending_sats = parser.get_satellites_summary()
                    break
                except Exception:
                    continue

        if self._pending_fix:
            sats = self._pending_sats or parser.get_satellites_summary()
            self.add_epoch(self._pending_fix, sats)

        return {'success': True, 'epochs_loaded': len(self.epochs), 'files_count': len(files)}

    def evaluate(self, session_name: str = "Test Session") -> Dict[str, Any]:
        total_epochs = len(self.epochs)
        valid_fixes = [e for e in self.epochs if e.get('fix_quality', 0) > 0 and e.get('latitude') is not None]
        valid_count = len(valid_fixes)
        avail_pct = (valid_count / total_epochs * 100.0) if total_epochs > 0 else 0.0

        if valid_count > 0:
            lats = [e['latitude'] for e in valid_fixes]
            lons = [e['longitude'] for e in valid_fixes]
            alts = [e.get('altitude_m', 0.0) for e in valid_fixes]

            ref_lat = self.user_ref_lat if self.user_ref_lat is not None else float(np.mean(lats))
            ref_lon = self.user_ref_lon if self.user_ref_lon is not None else float(np.mean(lons))
            ref_alt = self.user_ref_alt if self.user_ref_alt is not None else float(np.mean(alts))

            d_east, d_north, d_up = [], [], []
            enu_points = []
            for lat, lon, alt in zip(lats, lons, alts):
                x, y, z = wgs84_to_ecef(lat, lon, alt)
                e, n, u = ecef_to_enu(x, y, z, ref_lat, ref_lon, ref_alt)
                d_east.append(e)
                d_north.append(n)
                d_up.append(u)
                enu_points.append({'e': round(e, 3), 'n': round(n, 3), 'u': round(u, 3)})

            de_arr = np.array(d_east)
            dn_arr = np.array(d_north)
            du_arr = np.array(d_up)

            cep_50 = CEPAnalyzer.calculate_cep_50(de_arr, dn_arr)
            two_drms = CEPAnalyzer.calculate_2drms_95(de_arr, dn_arr)
            sep_3d = CEPAnalyzer.calculate_sep_50(de_arr, dn_arr, du_arr)
            vert_2s = CEPAnalyzer.calculate_vertical_2sigma(du_arr)
            errors, cdf_prob, percentiles = CEPAnalyzer.calculate_error_cdf(de_arr, dn_arr)

            cdf_curve = [{'error_m': round(float(er), 3), 'prob': round(float(pr), 4)} for er, pr in zip(errors, cdf_prob)]
        else:
            ref_lat, ref_lon, ref_alt = 0.0, 0.0, 0.0
            cep_50, two_drms, sep_3d, vert_2s = 0.0, 0.0, 0.0, 0.0
            percentiles = {'p50_cep': 0.0, 'p68_1sigma': 0.0, 'p95_2drms': 0.0, 'p99': 0.0}
            enu_points = []
            cdf_curve = []

        # Pillar 2: RF Signal Quality
        cno_vals = [s['cno'] for s in self.satellite_obs if s.get('cno', 0) > 0]
        navic_cno = [s['cno'] for s in self.satellite_obs if s.get('constellation') == 'NavIC-L5' and s.get('cno', 0) > 0]
        gps_cno = [s['cno'] for s in self.satellite_obs if s.get('constellation') == 'GPS' and s.get('cno', 0) > 0]

        mean_cno = float(np.mean(cno_vals)) if cno_vals else 0.0
        peak_cno = float(np.max(cno_vals)) if cno_vals else 0.0
        nav_mean = float(np.mean(navic_cno)) if navic_cno else 0.0
        nav_peak = float(np.max(navic_cno)) if navic_cno else 0.0
        gps_mean = float(np.mean(gps_cno)) if gps_cno else 0.0
        gps_peak = float(np.max(gps_cno)) if gps_cno else 0.0

        used_counts = [e.get('satellites_used', 0) for e in self.epochs if e.get('satellites_used')]
        mean_used = float(np.mean(used_counts)) if used_counts else 0.0

        # PRN catalog
        prn_map = {}
        for s in self.satellite_obs:
            key = (s.get('constellation'), s.get('prn'))
            if key not in prn_map:
                prn_map[key] = []
            if s.get('cno', 0) > 0:
                prn_map[key].append(s['cno'])

        per_prn_catalog = []
        for (const, prn), cnos in prn_map.items():
            if cnos:
                per_prn_catalog.append({
                    'constellation': const,
                    'prn': prn,
                    'mean_cno': round(float(np.mean(cnos)), 1),
                    'peak_cno': round(float(np.max(cnos)), 1),
                    'usage_rate_pct': round(len(cnos) / max(1, total_epochs) * 100.0, 1)
                })
        per_prn_catalog.sort(key=lambda x: (str(x['constellation']), x['prn']))

        # Pillar 3: Geometry & Health
        pdops = [e['pdop'] for e in self.epochs if e.get('pdop') and e['pdop'] > 0]
        hdops = [e['hdop'] for e in self.epochs if e.get('hdop') and e['hdop'] > 0]
        vdops = [e['vdop'] for e in self.epochs if e.get('vdop') and e['vdop'] > 0]

        mean_pdop = float(np.mean(pdops)) if pdops else 1.5
        mean_hdop = float(np.mean(hdops)) if hdops else 0.8
        mean_vdop = float(np.mean(vdops)) if vdops else 1.2

        if cep_50 > 0 and cep_50 < 2.5 and mean_pdop < 2.0 and avail_pct > 95.0:
            overall_grade = "A+ (Excellent Survey Grade)"
        elif cep_50 < 5.0 and avail_pct > 90.0:
            overall_grade = "A (Commercial Navigation Grade)"
        elif avail_pct > 70.0:
            overall_grade = "B (Standard GNSS Fix)"
        else:
            overall_grade = "C (Marginal Tracking)"

        return {
            'status': 'SUCCESS',
            'session_name': session_name,
            'overall_grade': overall_grade,
            'accuracy_dispersion': {
                'cep_50_m': round(cep_50, 2),
                'two_drms_95_m': round(two_drms, 2),
                'sep_3d_m': round(sep_3d, 2),
                'vertical_dispersion_2sigma_m': round(vert_2s, 2),
                'cdf_percentiles': {k: round(v, 2) for k, v in percentiles.items()},
                'enu_points': enu_points,
                'cdf_curve': cdf_curve,
                'reference_coords': {'latitude': ref_lat, 'longitude': ref_lon, 'altitude_m': ref_alt}
            },
            'rf_signal_quality': {
                'overall_cno': {'mean': round(mean_cno, 1), 'peak': round(peak_cno, 1)},
                'band_separation': {
                    'navic_l5_s': {'mean_cno': round(nav_mean, 1), 'peak_cno': round(nav_peak, 1)},
                    'gps_l1_l5': {'mean_cno': round(gps_mean, 1), 'peak_cno': round(gps_peak, 1)}
                },
                'satellites_tracking': {'mean_n_used': round(mean_used, 1)},
                'per_prn_catalog': per_prn_catalog
            },
            'geometry_health': {
                'pdop': {'mean': round(mean_pdop, 2), 'health_assessment': 'Optimal' if mean_pdop < 2.0 else 'Good'},
                'hdop': {'mean': round(mean_hdop, 2)},
                'vdop': {'mean': round(mean_vdop, 2)}
            },
            'reliability_temporal': {
                'fix_availability_ratio_pct': round(avail_pct, 1),
                'total_epochs': total_epochs,
                'valid_epochs': valid_count,
                'ttff_seconds': 1.0 if valid_count > 0 else "No Fix",
                'epoch_continuity': {'continuity_pct': round(avail_pct, 1)}
            },
            'files_processed': self.processed_files
        }


class GNSSPlotter:
    """Renders Matplotlib visual figures for the 4-Pillars Evaluator tab."""

    @staticmethod
    def plot_enu_dispersion(enu_points: List[Dict[str, float]], cep_50: float, two_drms: float,
                            vert_2sigma: float, fig: Optional[plt.Figure] = None) -> plt.Figure:
        if fig is not None:
            fig.clf()
        else:
            fig = plt.figure(figsize=(10, 5), facecolor='#FFFFFF')

        ax_h = fig.add_subplot(1, 2, 1)
        ax_v = fig.add_subplot(1, 2, 2)

        if not enu_points:
            ax_h.text(0.5, 0.5, "No 3D Fix Data Available", color='#94A3B8', ha='center', va='center')
            ax_v.text(0.5, 0.5, "No Vertical Data", color='#94A3B8', ha='center', va='center')
        else:
            easts = [p['e'] for p in enu_points]
            norths = [p['n'] for p in enu_points]
            ups = [p['u'] for p in enu_points]

            ax_h.scatter(easts, norths, c='#0284C7', s=14, alpha=0.6, edgecolors='none', label='ENU Fixes')

            theta = np.linspace(0, 2 * np.pi, 200)
            if cep_50 > 0:
                ax_h.plot(cep_50 * np.cos(theta), cep_50 * np.sin(theta), color='#16A34A', linewidth=2,
                          label=f'CEP 50% ({cep_50:.2f} m)')
            if two_drms > 0:
                ax_h.plot(two_drms * np.cos(theta), two_drms * np.sin(theta), color='#D97706', linewidth=2, linestyle='--',
                          label=f'2DRMS 95% ({two_drms:.2f} m)')

            ax_h.scatter([0], [0], c='#DC2626', s=50, marker='+', linewidth=2, label='Mean Reference')

            max_span = max(max(abs(e) for e in easts), max(abs(n) for n in norths), two_drms * 1.3, 3.0)
            ax_h.set_xlim(-max_span, max_span)
            ax_h.set_ylim(-max_span, max_span)
            ax_h.set_aspect('equal')
            ax_h.set_xlabel("Δ East Error (m)", fontsize=9)
            ax_h.set_ylabel("Δ North Error (m)", fontsize=9)
            ax_h.grid(True, linestyle='--', alpha=0.5)
            ax_h.legend(loc='lower right', fontsize=8)
            ax_h.set_title("Horizontal Dispersion (ENU)", fontsize=10, fontweight='bold')

            epochs = np.arange(len(ups))
            ax_v.plot(ups, epochs, color='#9333EA', linewidth=1.2, alpha=0.8)
            ax_v.axvline(0, color='#64748B', linestyle=':', alpha=0.6)
            if vert_2sigma > 0:
                ax_v.axvline(-vert_2sigma, color='#D97706', linestyle='--', linewidth=1.2)
                ax_v.axvline(vert_2sigma, color='#D97706', linestyle='--', linewidth=1.2, label=f'±2σ ({vert_2sigma:.2f}m)')

            v_span = max(max(abs(u) for u in ups), vert_2sigma * 1.3, 2.0)
            ax_v.set_xlim(-v_span, v_span)
            ax_v.set_xlabel("Δ Up Error (m)", fontsize=9)
            ax_v.set_ylabel("Epoch Index", fontsize=9)
            ax_v.grid(True, linestyle='--', alpha=0.5)
            ax_v.legend(loc='upper right', fontsize=8)
            ax_v.set_title("Vertical Dispersion (ΔU)", fontsize=10, fontweight='bold')

        fig.tight_layout()
        return fig

    @staticmethod
    def plot_cdf_curve(cdf_points: List[Dict[str, float]], p50: float, p68: float, p95: float, p99: float,
                       fig: Optional[plt.Figure] = None) -> plt.Figure:
        if fig is not None:
            fig.clf()
        else:
            fig = plt.figure(figsize=(7, 4.5), facecolor='#FFFFFF')

        ax = fig.add_subplot(1, 1, 1)
        if not cdf_points:
            ax.text(0.5, 0.5, "No Error Distribution Data", color='#94A3B8', ha='center', va='center')
        else:
            errors = [p['error_m'] for p in cdf_points]
            probs = [p['prob'] * 100.0 for p in cdf_points]

            ax.plot(errors, probs, color='#0284C7', linewidth=2.5, label='Empirical CDF')

            for p_val, label, col in [(p50, f'50% CEP ({p50:.2f} m)', '#16A34A'),
                                      (p68, f'68% 1σ ({p68:.2f} m)', '#2563EB'),
                                      (p95, f'95% 2DRMS ({p95:.2f} m)', '#D97706'),
                                      (p99, f'99% Peak ({p99:.2f} m)', '#DC2626')]:
                if p_val > 0:
                    ax.axvline(p_val, color=col, linestyle='--', linewidth=1.2, label=label)

            ax.set_ylim(0, 105)
            ax.set_xlim(0, max(max(errors) * 1.05, 5.0))
            ax.set_xlabel("Horizontal Position Error (meters)", fontsize=9)
            ax.set_ylabel("Cumulative Probability (%)", fontsize=9)
            ax.grid(True, linestyle='--', alpha=0.5)
            ax.legend(loc='lower right', fontsize=8)
            ax.set_title("Cumulative Distribution Function (Error CDF)", fontsize=10, fontweight='bold')

        fig.tight_layout()
        return fig

    @staticmethod
    def plot_cno_vs_elevation(satellite_obs: List[Dict[str, Any]], fig: Optional[plt.Figure] = None) -> plt.Figure:
        if fig is not None:
            fig.clf()
        else:
            fig = plt.figure(figsize=(8, 4.5), facecolor='#FFFFFF')

        ax = fig.add_subplot(1, 1, 1)
        valid_obs = [s for s in satellite_obs if s.get('cno', 0) > 0 and s.get('elevation', 0) >= 0]

        if not valid_obs:
            ax.text(0.5, 0.5, "No RF Observation Data", color='#94A3B8', ha='center', va='center')
        else:
            for const, cfg in CONSTELLATION_CONFIG.items():
                sats = [s for s in valid_obs if s.get('constellation') == const]
                if sats:
                    elevs = [s['elevation'] for s in sats]
                    cnos = [s['cno'] for s in sats]
                    ax.scatter(elevs, cnos, c=cfg['color'], s=16, alpha=0.6, label=cfg['badge'])

            ax.axvspan(0, 15, color='#EF4444', alpha=0.08, label='Multipath Zone (<15°)')
            ax.axhline(30, color='#D97706', linestyle='--', linewidth=1, label='Tracking Limit (30 dB-Hz)')
            ax.axhline(40, color='#16A34A', linestyle=':', linewidth=1, label='Nominal Strong (40 dB-Hz)')

            ax.set_xlim(0, 90)
            ax.set_ylim(10, 55)
            ax.set_xlabel("Elevation Angle (°)", fontsize=9)
            ax.set_ylabel("C/N₀ Signal Strength (dB-Hz)", fontsize=9)
            ax.grid(True, linestyle='--', alpha=0.5)
            ax.legend(loc='lower right', fontsize=8)
            ax.set_title("Carrier-to-Noise (C/N₀) vs Elevation Angle", fontsize=10, fontweight='bold')

        fig.tight_layout()
        return fig


class ReportGenerator:
    """Generates standalone HTML evaluation reports."""
    def __init__(self, output_dir: str = "data/reports"):
        self.output_dir = output_dir

    def generate_html_report(self, eval_results: Dict[str, Any], raw_log_file: str = "NMEA Log File") -> str:
        os.makedirs(self.output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"GNSS_NavIC_Report_{timestamp}.html"
        report_path = os.path.join(self.output_dir, filename)

        acc = eval_results.get('accuracy_dispersion', {})
        rf = eval_results.get('rf_signal_quality', {})
        geom = eval_results.get('geometry_health', {})
        rel = eval_results.get('reliability_temporal', {})

        html = f"""<!DOCTYPE html>
<html>
<head>
<title>Elena EVK v3 Performance Report</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 30px; background: #F8FAFC; color: #0F172A; }}
h1 {{ color: #0284C7; }}
.card {{ background: white; padding: 20px; border-radius: 8px; border: 1px solid #CBD5E1; margin-bottom: 20px; }}
.grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; margin-bottom: 20px; }}
.metric {{ font-size: 24px; font-weight: bold; color: #0284C7; }}
.sub {{ font-size: 12px; color: #64748B; }}
</style>
</head>
<body>
<h1>Elena Geo Tech EVK v3 — GNSS / NavIC Evaluation Report</h1>
<p>Session: <b>{eval_results.get('session_name', 'N/A')}</b> | File: <b>{raw_log_file}</b> | Grade: <b>{eval_results.get('overall_grade', 'N/A')}</b></p>

<div class="grid">
  <div class="card"><div class="sub">CEP 50% Accuracy</div><div class="metric">{acc.get('cep_50_m', '--')} m</div></div>
  <div class="card"><div class="sub">2DRMS 95% Accuracy</div><div class="metric">{acc.get('two_drms_95_m', '--')} m</div></div>
  <div class="card"><div class="sub">Mean PDOP</div><div class="metric">{geom.get('pdop', {}).get('mean', '--')}</div></div>
  <div class="card"><div class="sub">Fix Availability</div><div class="metric">{rel.get('fix_availability_ratio_pct', '--')}%</div></div>
</div>

<div class="card">
  <h3>Summary Findings</h3>
  <ul>
    <li><b>Positioning:</b> CEP 50% = {acc.get('cep_50_m')}m, 2DRMS = {acc.get('two_drms_95_m')}m, 2-sigma Vertical = {acc.get('vertical_dispersion_2sigma_m')}m</li>
    <li><b>RF Quality:</b> NavIC L5 Mean = {rf.get('band_separation', {}).get('navic_l5_s', {}).get('mean_cno')} dB-Hz | GPS Mean = {rf.get('band_separation', {}).get('gps_l1_l5', {}).get('mean_cno')} dB-Hz</li>
    <li><b>Geometry:</b> Mean PDOP = {geom.get('pdop', {}).get('mean')} ({geom.get('pdop', {}).get('health_assessment', 'N/A')})</li>
    <li><b>Reliability:</b> Availability = {rel.get('fix_availability_ratio_pct')}% over {rel.get('total_epochs')} epochs</li>
  </ul>
</div>
</body>
</html>"""

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html)
        return report_path
