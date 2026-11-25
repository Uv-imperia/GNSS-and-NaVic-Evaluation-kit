"""
Main Entry Point for GNSS Analyzer — Elena EVK v3 Suite.
"""

import argparse
import os
import sys

from core.cep_analyzer import CEPAnalyzer, GNSSEvaluator, ReportGenerator
from gui.app import launch_suite


def run_cli_evaluation(target_path: str, ref_lat: float = None, ref_lon: float = None, ref_alt: float = None):
    print("\n" + "=" * 70)
    print(f" GNSS Analyzer — 4-Pillars Evaluation: {os.path.basename(target_path.rstrip(os.sep))}")
    print("=" * 70)

    val = GNSSEvaluator.validate_nmea_file(target_path)
    if not val.get('is_valid'):
        print(f"Error: {val.get('message')}")
        sys.exit(1)

    ev = GNSSEvaluator(ref_lat=ref_lat, ref_lon=ref_lon, ref_alt=ref_alt)
    res_load = ev.process_path(target_path)
    if not res_load.get('success'):
        print(f"Error: {res_load.get('message')}")
        sys.exit(1)

    print(f"[OK] Successfully loaded {res_load['epochs_loaded']} epochs from {res_load['files_count']} file(s).")
    res = ev.evaluate(session_name=os.path.basename(target_path.rstrip(os.sep)))

    acc = res['accuracy_dispersion']
    rf = res['rf_signal_quality']
    geom = res['geometry_health']
    rel = res['reliability_temporal']

    print(f"\n1. POSITIONING ACCURACY & DISPERSION:")
    print(f"   • CEP (50% Radius)       : {acc['cep_50_m']} m")
    print(f"   • 2DRMS (95% Confidence) : {acc['two_drms_95_m']} m")
    print(f"   • SEP (50% 3D Sphere)    : {acc['sep_3d_m']} m")
    print(f"   • Vertical Dispersion    : {acc['vertical_dispersion_2sigma_m']} m (2-sigma vertical)")

    print(f"\n2. RF SIGNAL QUALITY & TRACKING:")
    print(f"   • NavIC L5 Mean C/N₀     : {rf['band_separation']['navic_l5_s']['mean_cno']} dB-Hz")
    print(f"   • GPS Mean C/N₀          : {rf['band_separation']['gps_l1_l5']['mean_cno']} dB-Hz")
    print(f"   • Mean Satellites Used   : {rf['satellites_tracking']['mean_n_used']} sats")

    print(f"\n3. SATELLITE GEOMETRY & HEALTH:")
    print(f"   • Mean PDOP              : {geom['pdop']['mean']} ({geom['pdop']['health_assessment']})")
    print(f"   • Mean HDOP / VDOP       : {geom['hdop']['mean']} / {geom['vdop']['mean']}")

    print(f"\n4. FIX RELIABILITY & TEMPORAL:")
    print(f"   • Fix Availability       : {rel['fix_availability_ratio_pct']}% ({rel['valid_epochs']}/{rel['total_epochs']} epochs)")
    print(f"   • TTFF                   : {rel['ttff_seconds']} seconds")
    print(f"   • Overall Grade          : {res['overall_grade']}")

    rep = ReportGenerator(output_dir="data/reports")
    rep_path = rep.generate_html_report(res, raw_log_file=target_path)
    print(f"\n[OK] HTML Report Generated: {rep_path}\n")


def main():
    parser = argparse.ArgumentParser(description="GNSS Analyzer — Elena EVK v3 Suite")
    parser.add_argument("--tab", type=int, default=0, help="Initial tab index: 0=Home, 1=Evaluator, 2=Recorder, 3=Settings")
    parser.add_argument("--evaluate", "-e", type=str, help="Run headless 4-pillars evaluation on NMEA file or folder")
    parser.add_argument("--ref-lat", type=float, help="Reference latitude for absolute accuracy")
    parser.add_argument("--ref-lon", type=float, help="Reference longitude for absolute accuracy")
    parser.add_argument("--ref-alt", type=float, help="Reference altitude (m) for absolute accuracy")
    parser.add_argument("--test", action="store_true", help="Run quick verification on mock NMEA data")

    args = parser.parse_args()

    if args.evaluate:
        run_cli_evaluation(args.evaluate, args.ref_lat, args.ref_lon, args.ref_alt)
        return

    if args.test:
        sample = os.path.join("mock_data", "sample_elena_evk_navic.nmea")
        if os.path.exists(sample):
            print(f"[TEST] Testing evaluation engine on: {sample}")
            run_cli_evaluation(sample, args.ref_lat, args.ref_lon, args.ref_alt)
        else:
            print(f"[TEST] Sample file {sample} not found.")
        return

    # Default: Launch GUI application suite
    launch_suite(initial_tab=args.tab)


if __name__ == "__main__":
    main()
