"""Diagnostic: test MPFB's lightweight game_engine rig on a duplicate base mesh.

This never changes or saves the authoritative authoring project.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy


def _rig_stats(mesh, armature):
    bone_names = [bone.name for bone in armature.data.bones]
    bone_group_indices = {
        group.index for group in mesh.vertex_groups
        if group.name in armature.data.bones
    }
    max_influences = 0
    weighted_vertices = 0
    for vertex in mesh.data.vertices:
        influences = [
            item for item in vertex.groups
            if item.group in bone_group_indices and item.weight > 1e-5
        ]
        max_influences = max(max_influences, len(influences))
        weighted_vertices += int(bool(influences))
    return {
        "bones": len(armature.data.bones),
        "bone_names": bone_names,
        "vertex_groups": [group.name for group in mesh.vertex_groups],
        "weighted_vertices": weighted_vertices,
        "weight_coverage": round(weighted_vertices / max(1, len(mesh.data.vertices)), 4),
        "max_bone_influences": max_influences,
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    args = parser.parse_args(argv)

    try:
        from bl_ext.user_default.mpfb.services.humanservice import HumanService
    except Exception as exc:
        raise RuntimeError("MPFB 2.0.18 must be enabled for the runtime rig test.") from exc

    source = bpy.data.objects.get("Myriam_Body_Base")
    authoring_rig = bpy.data.objects.get("Myriam_Armature")
    if not source or not authoring_rig:
        raise RuntimeError("The saved MPFB authoring base and rig are required.")

    runtime_mesh = source.copy()
    runtime_mesh.data = source.data.copy()
    runtime_mesh.name = "TEMP_Game_Engine_Rig_Test_Mesh"
    runtime_mesh.parent = None
    bpy.context.scene.collection.objects.link(runtime_mesh)

    # Keep MPFB helper/mask groups; remove only the old authoring-bone weights.
    old_bones = {bone.name for bone in authoring_rig.data.bones}
    for group in list(runtime_mesh.vertex_groups):
        if group.name in old_bones:
            runtime_mesh.vertex_groups.remove(group)
    for modifier in list(runtime_mesh.modifiers):
        if modifier.type == "ARMATURE":
            runtime_mesh.modifiers.remove(modifier)

    bpy.ops.object.select_all(action="DESELECT")
    runtime_mesh.select_set(True)
    bpy.context.view_layer.objects.active = runtime_mesh
    runtime_armature = HumanService.add_builtin_rig(
        runtime_mesh, "game_engine", import_weights=True
    )
    if runtime_armature is None or runtime_armature.type != "ARMATURE":
        raise RuntimeError("MPFB did not create the game_engine runtime rig.")
    report = _rig_stats(runtime_mesh, runtime_armature)
    report["mesh_vertices"] = len(runtime_mesh.data.vertices)
    report["mesh_faces"] = len(runtime_mesh.data.polygons)
    report["rig_preset"] = "game_engine"

    output = Path(args.report).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("MYRIAM_RUNTIME_RIG_TEST", json.dumps(report, sort_keys=True))

    runtime_mesh_data = runtime_mesh.data
    runtime_armature_data = runtime_armature.data
    bpy.data.objects.remove(runtime_mesh, do_unlink=True)
    bpy.data.objects.remove(runtime_armature, do_unlink=True)
    bpy.data.meshes.remove(runtime_mesh_data)
    bpy.data.armatures.remove(runtime_armature_data)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv)
