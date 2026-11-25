"""
Elena Geo Tech EVK v3 — Standalone GNSS Evaluator Entry Point.
Direct entry point for PyCharm 'Run Evaluator App' configuration.
"""

import sys
from gui.app import launch_suite


if __name__ == "__main__":
    launch_suite(initial_tab=1)
