import json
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

    def test_runtime_rig_map_matches_character_contract(self):
        mapping_path = PROJECT_ROOT / "data" / "characters" / "myriam" / "runtime-rig-map.json"
        mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
        plan = self.contract["runtime"]["rigPlan"]

        source_map = mapping["sourceBoneToRuntimeBone"]
        custom = {bone["name"] for bone in mapping["customDeformBones"]}
        nondeform = {bone["name"] for bone in mapping["nonDeformBones"]}
        mapped_base_deform = set(source_map.values()) - nondeform

        self.assertEqual(len(source_map), plan["baseBoneCount"])
        self.assertEqual(len(custom), plan["customDeformBoneCount"])
        self.assertEqual(len(self.contract["requiredDeformBones"]), plan["requiredDeformBoneCount"])
        self.assertEqual(mapped_base_deform | custom, set(self.contract["requiredDeformBones"]))
        self.assertEqual(nondeform, set(self.contract["requiredNonDeformBones"]))
        self.assertEqual(mapping["sourceRig"]["maxInfluencesAfterReduction"], 4)
        self.assertTrue(mapping["weightReduction"]["tested"])
        self.assertTrue(mapping["weightReduction"]["fullVertexCoverage"])
        self.assertEqual(mapping["weightReduction"]["maxInfluences"], 4)
        self.assertLessEqual(mapping["weightReduction"]["maxWeightSumError"], 1e-4)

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
