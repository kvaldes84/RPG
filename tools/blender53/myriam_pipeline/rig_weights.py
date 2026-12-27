"""Blender 5.3 bone-weight reduction utilities for Myriam."""
from __future__ import annotations

import bmesh
import bpy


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


def align_armature_to_mesh(mesh, armature, mesh_world_bounds):
    """Fit the MPFB rig rest-space height to the visible mesh while preserving mesh world transform."""
    bone_points = [
        coordinate
        for bone in armature.data.bones
        for coordinate in (bone.head_local, bone.tail_local)
    ]
    bone_bounds = (
        min(point.x for point in bone_points), max(point.x for point in bone_points),
        min(point.y for point in bone_points), max(point.y for point in bone_points),
        min(point.z for point in bone_points), max(point.z for point in bone_points),
    )
    bone_height = bone_bounds[5] - bone_bounds[4]
    mesh_height = mesh_world_bounds[5] - mesh_world_bounds[4]
    if bone_height <= 1e-6 or mesh_height <= 1e-6:
        raise RuntimeError("Cannot align a zero-height mesh or skeleton.")

    scale = mesh_height / bone_height
    bone_center_x = (bone_bounds[0] + bone_bounds[1]) * 0.5
    bone_center_y = (bone_bounds[2] + bone_bounds[3]) * 0.5
    mesh_center_x = (mesh_world_bounds[0] + mesh_world_bounds[1]) * 0.5
    mesh_center_y = (mesh_world_bounds[2] + mesh_world_bounds[3]) * 0.5
    translation = (
        mesh_center_x - bone_center_x * scale,
        mesh_center_y - bone_center_y * scale,
        mesh_world_bounds[4] - bone_bounds[4] * scale,
    )

    original_mesh_world = mesh.matrix_world.copy()
    armature.scale = (scale, scale, scale)
    armature.location = translation
    bpy.context.view_layer.update()
    # The mesh is a child of the armature. Preserve its visible world transform
    # so the armature modifier receives the intended mesh-to-rig relative matrix.
    mesh.matrix_world = original_mesh_world
    bpy.context.view_layer.update()

    return {
        "uniform_scale": round(scale, 7),
        "translation": [round(value, 7) for value in translation],
        "bone_bounds_before": [round(value, 7) for value in bone_bounds],
        "mesh_world_bounds": [round(value, 7) for value in mesh_world_bounds],
    }


def prune_to_four(mesh, armature):
    """Keep each vertex's four strongest deform weights; transfer Root to pelvis."""
    bones = armature.data.bones
    if bones.get("Root") is None or bones.get("pelvis") is None:
        raise RuntimeError("MPFB game_engine rig must contain Root and pelvis bones.")

    bone_names = {bone.name for bone in bones}
    old_group_indices = {
        group.index for group in mesh.vertex_groups
        if group.name in bone_names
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
        if group.name in bone_names:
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
