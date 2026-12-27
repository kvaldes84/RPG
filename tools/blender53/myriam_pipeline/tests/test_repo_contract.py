import json
import unittest
from pathlib import Path

from contract import validate_manifest, validate_rig

PROJECT_ROOT = Path(__file__).resolve().parents[4]
MYRIAM_ROOT = PROJECT_ROOT / "data" / "characters" / "myriam"


class CheckedInProjectContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((MYRIAM_ROOT / "art-manifest.json").read_text(encoding="utf-8"))
        cls.rig = json.loads((MYRIAM_ROOT / "rig.json").read_text(encoding="utf-8"))

    def test_checked_in_rig_is_valid(self):
        self.assertEqual(validate_rig(self.rig), [])

    def test_checked_in_art_manifest_matches_rig(self):
        self.assertEqual(validate_manifest(self.manifest, self.rig), [])

    def test_current_registered_counts(self):
        self.assertEqual(len(self.rig["bones"]), 38)
        self.assertEqual(len(self.manifest["layers"]), 52)


if __name__ == "__main__":
    unittest.main()
