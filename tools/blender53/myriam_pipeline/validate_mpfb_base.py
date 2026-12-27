"""Reopen validation for the generated MPFB-backed Myriam base."""
from pathlib import Path
import sys

PACKAGE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PACKAGE_DIR))

from mpfb_base import validate_base_scene


if __name__ == "__main__":
    report = validate_base_scene()
    print("MYRIAM_MPFB_BASE_VALIDATION_PASSED", report)
