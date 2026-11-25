"""
Elena Geo Tech EVK v3 — Integrated GNSS & NavIC Suite.
Direct entry point for PyCharm 'Run Integrated Suite' configuration.
"""

import sys
from gui.app import IntegratedGNSSApp, launch_suite

__all__ = ["IntegratedGNSSApp", "launch_suite"]


if __name__ == "__main__":
    launch_suite()
