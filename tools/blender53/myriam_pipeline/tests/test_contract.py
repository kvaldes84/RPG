import unittest
from contract import validate_manifest, validate_rig


def fixture():
    bones = [
        {"name": "root", "parent": None, "position": [0, 0, 0]},
        {"name": "head", "parent": "root", "position": [0, 1, 0]},
    ]
    rig = {"characterId": "myriam-sheltear", "bones": bones, "artSlots": []}
    ids = [
        "shirt_inner", "tunic_crimson", "pauldron_r", "skirt_front",
        "tail", "scarf_tail_l", "scarf_tail_r", "dagger_l", "dagger_r",
        "face_eye_l", "face_eye_r",
    ]
    layers = []
    for index in range(52):
        layer_id = ids[index] if index < len(ids) else f"part_{index}"
        layers.append({
            "id": layer_id, "label": layer_id,
            "bone": "head" if index else "root",
            "kind": "rigid" if index % 2 else "deform",
            "drawOrder": index, "required": True,
            "file": f"layers/{layer_id}.png",
        })
    manifest = {
        "schemaVersion": 1, "characterId": "myriam-sheltear", "bindPose": "A_POSE",
        "canvas": {"width": 2048, "height": 3072, "origin": "top-left", "registration": "shared-full-canvas"},
        "export": {"format": "png", "colorMode": "RGBA", "bitDepth": 8, "transparentBackground": True, "premultipliedAlpha": False},
        "layers": layers,
    }
    return manifest, rig


class ContractTests(unittest.TestCase):
    def test_valid_contract(self):
        manifest, rig = fixture()
        self.assertEqual(validate_rig(rig), [])
        self.assertEqual(validate_manifest(manifest, rig), [])

    def test_rejects_duplicate_bone(self):
        manifest, rig = fixture()
        rig["bones"].append({"name": "head", "parent": "root", "position": [0, 0, 0]})
        self.assertTrue(any("Duplicate bone" in error for error in validate_rig(rig)))

    def test_rejects_manifest_drift(self):
        manifest, rig = fixture()
        manifest["canvas"]["width"] = 1024
        manifest["layers"][0]["bone"] = "not_a_bone"
        errors = validate_manifest(manifest, rig)
        self.assertTrue(any("2048" in error for error in errors))
        self.assertTrue(any("unknown bone" in error for error in errors))

    def test_rejects_duplicate_paths_and_orders(self):
        manifest, rig = fixture()
        manifest["layers"][1]["file"] = manifest["layers"][0]["file"]
        manifest["layers"][1]["drawOrder"] = manifest["layers"][0]["drawOrder"]
        errors = validate_manifest(manifest, rig)
        self.assertTrue(any("Duplicate artwork path" in error for error in errors))
        self.assertTrue(any("Duplicate drawOrder" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
