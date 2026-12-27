"""Validate a Myriam 3D Blender source project after reopening."""
from pathlib import Path
import sys

PACKAGE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PACKAGE_DIR))

from bootstrap_project import validate_project_scene


if __name__ == "__main__":
    result = validate_project_scene()
    print("MYRIAM_PROJECT_VALIDATION_PASSED", result)
