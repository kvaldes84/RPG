"""Validate Myriam's first Blender 5.3 volumetric head feature pass."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import bpy


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    args = parser.parse_args(argv)

    body = bpy.data.objects.get("Myriam_Body_Base")
    armature = bpy.data.objects.get("Myriam_Armature")
    if not body or body.type != "MESH":
        raise RuntimeError("Head prototype is missing Myriam_Body_Base.")
    if not armature or armature.type != "ARMATURE":
        raise RuntimeError("Head prototype is missing Myriam_Armature.")

    required_bones = {"head", "eye_l", "eye_r"}
    missing = required_bones - {bone.name for bone in armature.data.bones}
    if missing:
        raise RuntimeError(f"Head prototype is missing facial attachment bones: {sorted(missing)}")
    for name in ("eye_l", "eye_r"):
        bone = armature.data.bones[name]
        if bone.use_deform or bone.parent is None or bone.parent.name != "head":
            raise RuntimeError(f"{name} must be a non-deforming child of head.")

    if not body.data.shape_keys or not body.data.shape_keys.key_blocks.get("Myriam_Pointed_Ears"):
        raise RuntimeError("Pointed-ear shape key is missing.")
    ear_key = body.data.shape_keys.key_blocks["Myriam_Pointed_Ears"]
    if ear_key.value < 0.99:
        raise RuntimeError("Pointed-ear shape key is not enabled for the prototype.")

    expected_parent = {
        "Myriam_eye_l_Sclera": "head",
        "Myriam_eye_r_Sclera": "head",
        "Myriam_Horn_Left": "head",
        "Myriam_Horn_Right": "head",
        "Myriam_Smirk": "head",
        "Myriam_Small_Fang": "head",
    }
    for object_name, bone_name in expected_parent.items():
        obj = bpy.data.objects.get(object_name)
        if obj is None:
            raise RuntimeError(f"Missing required head feature object: {object_name}")
        if obj.parent != armature or obj.parent_type != "OBJECT":
            raise RuntimeError(f"{object_name} is not parented to the character armature.")
        if obj.type != "MESH" or len(obj.data.vertices) < 3 or len(obj.data.polygons) < 1:
            raise RuntimeError(f"{object_name} has no usable mesh geometry.")
        if obj.vertex_groups.get(bone_name) is None:
            raise RuntimeError(f"{object_name} is missing its {bone_name} attachment weights.")
        if not any(mod.type == "ARMATURE" and mod.object == armature for mod in obj.modifiers):
            raise RuntimeError(f"{object_name} is missing its armature attachment modifier.")

    if not any(mod.type == "ARMATURE" and mod.object == armature for mod in body.modifiers):
        raise RuntimeError("Base body lost its armature modifier.")

    report = {
        "status": "verified",
        "armature_bones": len(armature.data.bones),
        "facial_attachment_bones": ["eye_l", "eye_r"],
        "pointed_ear_shape_key": ear_key.name,
        "head_feature_objects": sorted(expected_parent),
        "head_feature_object_count": len(expected_parent),
        "jaw_deformation": "pending",
        "hair": "pending",
        "face_paint": "pending",
    }
    output = Path(args.report).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("MYRIAM_HEAD_FEATURE_VALIDATION", json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv)
