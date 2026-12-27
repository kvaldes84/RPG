import json
import unittest
from pathlib import Path

from contract import validate_character_contract

PROJECT_ROOT = Path(__file__).resolve().parents[4]
CONTRACT_PATH = PROJECT_ROOT / "data" / "characters" / "myriam" / "character-3d.json"


class Character3DContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))

    def test_valid_full_3d_contract(self):
        self.assertEqual(validate_character_contract(self.contract), [])

    def test_rejects_2_5d_production_target(self):
        data = json.loads(json.dumps(self.contract))
        data["productionTarget"] = "2.5d"
        self.assertTrue(any("full-3d" in error for error in validate_character_contract(data)))

    def test_rejects_legacy_or_wrong_runtime_axes(self):
        data = json.loads(json.dumps(self.contract))
        data["runtime"]["upAxis"] = "+Z"
        self.assertTrue(any("axes" in error for error in validate_character_contract(data)))

    def test_rejects_unsafe_export_path(self):
        data = json.loads(json.dumps(self.contract))
        data["runtime"]["assetPath"] = "../../outside/model.glb"
        self.assertTrue(any("safe relative" in error for error in validate_character_contract(data)))

    def test_rejects_missing_animation_clip(self):
        data = json.loads(json.dumps(self.contract))
        data["requiredAnimationClips"].remove("MYR_Idle")
        self.assertTrue(any("duplicate" not in error and "requiredAnimationClips" in error for error in validate_character_contract(data)))

    def test_height_remains_unset_until_reference_measurement(self):
        self.assertIsNone(self.contract["scale"]["targetHeightMeters"])
        self.assertEqual(self.contract["scale"]["status"], "pending_reference_measurement")
        data = json.loads(json.dumps(self.contract))
        data["scale"]["targetHeightMeters"] = 1.57
        self.assertTrue(any("must remain null" in error for error in validate_character_contract(data)))

    def test_eye_attachment_bones_are_not_deform_bones(self):
        deform = set(self.contract["requiredDeformBones"])
        non_deform = set(self.contract["requiredNonDeformBones"])
        self.assertTrue({"root", "eye_l", "eye_r"}.issubset(non_deform))
        self.assertFalse(deform.intersection(non_deform))
        self.assertFalse(self.contract["export"]["exportDeformBonesOnly"])

    def test_rejects_invalid_bone_influence_budget(self):
        data = json.loads(json.dumps(self.contract))
        data["export"]["maxBoneInfluencesPerVertex"] = 12
        self.assertTrue(any("4 or 8" in error for error in validate_character_contract(data)))


if __name__ == "__main__":
    unittest.main()
