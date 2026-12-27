"""Validate Myriam's first full-volume 3D blockout after reopening."""
from pathlib import Path
import sys

PACKAGE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PACKAGE_DIR))

from blockout import validate_blockout_scene


if __name__ == "__main__":
    report = validate_blockout_scene()
    print("MYRIAM_3D_BLOCKOUT_VALIDATION_PASSED", report)
