import unittest
from pathlib import Path

from contract import load_character_contract

PROJECT_ROOT = Path(__file__).resolve().parents[4]


class CheckedInCharacter3DContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = load_character_contract(PROJECT_ROOT)

    def test_repository_contract_targets_real_3d(self):
        self.assertEqual(self.contract["productionTarget"], "full-3d")
        self.assertEqual(self.contract["authoring"]["requiredVersion"], "5.3.x")
        self.assertEqual(self.contract["authoring"]["upAxis"], "+Z")
        self.assertEqual(self.contract["authoring"]["frontAxis"], "-Y")
        self.assertTrue(self.contract["export"]["exportYUp"])

    def test_runtime_export_contract(self):
        runtime = self.contract["runtime"]
        self.assertEqual(runtime["format"], "glb")
        self.assertEqual(runtime["threeJsVersion"], "0.180.0")
        self.assertEqual(runtime["upAxis"], "+Y")
        self.assertEqual(runtime["forwardAxis"], "+Z")

    def test_source_and_runtime_paths_are_separate(self):
        self.assertTrue(self.contract["authoring"]["sourceProject"].endswith(".blend"))
        self.assertTrue(self.contract["runtime"]["assetPath"].endswith(".glb"))


if __name__ == "__main__":
    unittest.main()
