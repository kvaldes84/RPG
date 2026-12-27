"""Validate the saved Myriam game_engine rig and runtime weight budget."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from rig_weights import rig_stats


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    args = parser.parse_args(argv)

    mesh = bpy.data.objects.get("Myriam_Body_Base")
    armature = bpy.data.objects.get("Myriam_Armature")
    if not mesh or mesh.type != "MESH":
        raise RuntimeError("Saved project is missing Myriam_Body_Base.")
    if not armature or armature.type != "ARMATURE":
        raise RuntimeError("Saved project is missing Myriam_Armature.")

    stats = rig_stats(mesh, armature)
    if stats["bones"] != 53:
        raise RuntimeError(f"Expected 53 game_engine bones; found {stats['bones']}.")
    if len(stats["deform_bones"]) != 52:
        raise RuntimeError(f"Expected 52 deform bones; found {len(stats['deform_bones'])}.")
    if stats["nondeform_bones"] != ["Root"]:
        raise RuntimeError(f"Unexpected non-deform bone set: {stats['nondeform_bones']}.")
    if "Root" in mesh.vertex_groups or armature.data.bones["Root"].use_deform:
        raise RuntimeError("Root must be non-deforming and unweighted.")
    if stats["max_bone_influences"] > 4:
        raise RuntimeError("Saved runtime rig exceeds four influences per vertex.")
    if stats["weight_coverage"] != 1.0:
        raise RuntimeError("Saved runtime rig has unweighted vertices.")
    if stats["max_weight_sum_error"] > 1e-4:
        raise RuntimeError("Saved runtime rig weights are not normalized.")
    if not any(mod.type == "ARMATURE" and mod.object == armature for mod in mesh.modifiers):
        raise RuntimeError("Saved base mesh has no matching armature modifier.")

    report = {
        "rig_preset": "MPFB game_engine",
        "mesh_vertices": len(mesh.data.vertices),
        "mesh_faces": len(mesh.data.polygons),
        **stats,
        "runtime_influence_budget": 4,
        "status": "verified",
    }
    output = Path(args.report).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print("MYRIAM_RUNTIME_RIG_TEST", json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv)
