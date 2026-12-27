"""Blender 5.3 bone-weight reduction utilities for Myriam."""
from __future__ import annotations

import bmesh


def rig_stats(mesh, armature):
    bone_names = {bone.name for bone in armature.data.bones}
    deform_names = {bone.name for bone in armature.data.bones if bone.use_deform}
    bone_group_indices = {
        group.index for group in mesh.vertex_groups
        if group.name in deform_names
    }
    max_influences = 0
    weighted_vertices = 0
    max_weight_sum_error = 0.0
    for vertex in mesh.data.vertices:
        influences = [
            item for item in vertex.groups
            if item.group in bone_group_indices and item.weight > 1e-5
        ]
        max_influences = max(max_influences, len(influences))
        weighted_vertices += int(bool(influences))
        if influences:
            max_weight_sum_error = max(
                max_weight_sum_error,
                abs(sum(item.weight for item in influences) - 1.0),
            )
    return {
        "bones": len(armature.data.bones),
        "bone_names": [bone.name for bone in armature.data.bones],
        "deform_bones": [bone.name for bone in armature.data.bones if bone.use_deform],
        "nondeform_bones": [bone.name for bone in armature.data.bones if not bone.use_deform],
        "vertex_groups": [group.name for group in mesh.vertex_groups],
        "weighted_vertices": weighted_vertices,
        "weight_coverage": round(weighted_vertices / max(1, len(mesh.data.vertices)), 4),
        "max_bone_influences": max_influences,
        "max_weight_sum_error": round(max_weight_sum_error, 7),
    }


def prune_to_four(mesh, armature):
    """Keep each vertex's four strongest deform weights; transfer Root to pelvis."""
    bones = armature.data.bones
    if bones.get("Root") is None or bones.get("pelvis") is None:
        raise RuntimeError("MPFB game_engine rig must contain Root and pelvis bones.")

    deform_names = {bone.name for bone in bones if bone.use_deform}
    old_group_indices = {
        group.index for group in mesh.vertex_groups
        if group.name in deform_names
    }
    kept_by_vertex = {}
    for vertex in mesh.data.vertices:
        merged = {}
        for item in vertex.groups:
            if item.group not in old_group_indices or item.weight <= 1e-5:
                continue
            source_name = mesh.vertex_groups[item.group].name
            runtime_name = "pelvis" if source_name == "Root" else source_name
            merged[runtime_name] = merged.get(runtime_name, 0.0) + item.weight
        strongest = sorted(merged.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(weight for _, weight in strongest)
        if total <= 1e-8:
            raise RuntimeError(f"Vertex {vertex.index} has no usable bone weights.")
        kept_by_vertex[vertex.index] = [
            (name, weight / total) for name, weight in strongest
        ]

    # Remove only deform groups. MPFB helper/mask groups remain intact.
    for group in list(mesh.vertex_groups):
        if group.name in deform_names:
            mesh.vertex_groups.remove(group)

    bones["Root"].use_deform = False
    new_group_indices = {}
    for bone in bones:
        if not bone.use_deform:
            continue
        group = mesh.vertex_groups.new(name=bone.name)
        new_group_indices[bone.name] = group.index

    bm = bmesh.new()
    try:
        bm.from_mesh(mesh.data)
        deform_layer = bm.verts.layers.deform.verify()
        for vertex in bm.verts:
            deform = vertex[deform_layer]
            for bone_name, weight in kept_by_vertex[vertex.index]:
                deform[new_group_indices[bone_name]] = weight
        bm.to_mesh(mesh.data)
    finally:
        bm.free()
    mesh.data.update()

    result = rig_stats(mesh, armature)
    if "Root" in mesh.vertex_groups or bones["Root"].use_deform:
        raise RuntimeError("Runtime Root must be non-deforming and unweighted.")
    if result["max_bone_influences"] > 4:
        raise RuntimeError("Four-influence pruning failed.")
    if result["weight_coverage"] != 1.0:
        raise RuntimeError("Weight pruning left one or more vertices unweighted.")
    if result["max_weight_sum_error"] > 1e-4:
        raise RuntimeError("Pruned vertex weights are not normalized.")
    return result
