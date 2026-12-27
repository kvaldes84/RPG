"""Generate a production-topology 3D base mesh using pinned MPFB 2.0.18.

MPFB is a build-time authoring dependency only. The saved .blend contains the
generated mesh and armature; the game does not ship or depend on MPFB.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from rig_weights import align_armature_to_mesh, prune_to_four, rig_stats

MPFB_COMMIT = "30c159e4632ce72a6c0c6ec9650987cf432608cc"
MPFB_VERSION = "2.0.18"

# These are initial stylization weights, not final approved proportions.
# They deliberately enlarge the head/eyes and reduce nose/jaw/torso scale.
MYRIAM_TARGETS = {
    "head-scale-horiz-incr": 0.28,
    "head-scale-vert-incr": 0.34,
    "l-eye-scale-incr": 0.42,
    "r-eye-scale-incr": 0.42,
    "l-eye-height2-incr": 0.34,
    "r-eye-height2-incr": 0.34,
    "nose-scale-horiz-decr": 0.65,
    "nose-scale-depth-decr": 0.60,
    "chin-triangle": 0.42,
    "chin-width-decr": 0.24,
    "neck-scale-horiz-decr": 0.30,
    "torso-scale-horiz-decr": 0.22,
    "hip-waist-up": 0.28,
}


def _collection(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        raise RuntimeError(f"Missing Myriam collection: {name}")
    return collection


def _move_to_collection(obj, destination):
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    destination.objects.link(obj)


def _make_skin_material():
    material = bpy.data.materials.get("MAT_Skin")
    if material is None:
        material = bpy.data.materials.new("MAT_Skin")
    material.diffuse_color = (0.91, 0.72, 0.62, 1.0)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = material.diffuse_color
        bsdf.inputs["Roughness"].default_value = 0.78
    return material


def _raw_world_bounds(obj):
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        min(p.x for p in points), max(p.x for p in points),
        min(p.y for p in points), max(p.y for p in points),
        min(p.z for p in points), max(p.z for p in points),
    )


def _world_bounds(obj):
    """Bounds of evaluated visible surface faces, excluding masked helper vertices."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        used_indices = {
            vertex_index
            for polygon in mesh.polygons
            for vertex_index in polygon.vertices
        }
        if not used_indices:
            used_indices = set(range(len(mesh.vertices)))
        points = [
            evaluated.matrix_world @ mesh.vertices[index].co
            for index in used_indices
        ]
    finally:
        evaluated.to_mesh_clear()
    if not points:
        raise RuntimeError("Evaluated base mesh has no visible vertices.")
    return (
        min(p.x for p in points), max(p.x for p in points),
        min(p.y for p in points), max(p.y for p in points),
        min(p.z for p in points), max(p.z for p in points),
    )


def _armature_space_bounds(obj, armature):
    """Visible evaluated surface bounds expressed in the armature's local space."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        used_indices = {
            vertex_index
            for polygon in mesh.polygons
            for vertex_index in polygon.vertices
        }
        if not used_indices:
            used_indices = set(range(len(mesh.vertices)))
        inverse_armature = armature.matrix_world.inverted()
        points = [
            inverse_armature @ (evaluated.matrix_world @ mesh.vertices[index].co)
            for index in used_indices
        ]
    finally:
        evaluated.to_mesh_clear()
    if not points:
        raise RuntimeError("Evaluated base mesh has no vertices in armature space.")
    return (
        min(p.x for p in points), max(p.x for p in points),
        min(p.y for p in points), max(p.y for p in points),
        min(p.z for p in points), max(p.z for p in points),
    )


def _vertex_group_bounds(mesh, armature, group_names):
    inverse_armature = armature.matrix_world.inverted()
    result = {}
    for name in group_names:
        group = mesh.vertex_groups.get(name)
        if group is None:
            continue
        indices = {
            vertex.index
            for vertex in mesh.data.vertices
            if any(item.group == group.index and item.weight > 0.1 for item in vertex.groups)
        }
        if not indices:
            result[name] = None
            continue
        points = [
            inverse_armature @ (mesh.matrix_world @ mesh.data.vertices[index].co)
            for index in indices
        ]
        result[name] = [
            round(min(point.x for point in points), 5), round(max(point.x for point in points), 5),
            round(min(point.y for point in points), 5), round(max(point.y for point in points), 5),
            round(min(point.z for point in points), 5), round(max(point.z for point in points), 5),
        ]
    return result


def generate_base():
    if bpy.app.version[:2] != (5, 3):
        raise RuntimeError(f"Blender 5.3.x required; found {bpy.app.version_string}")
    scene = bpy.context.scene
    if scene.get("myriam_model_status") != "not_started":
        raise RuntimeError("Expected a clean Myriam 3D scaffold; refusing to overwrite.")

    try:
        from bl_ext.user_default.mpfb.services.humanservice import HumanService
        from bl_ext.user_default.mpfb.services.targetservice import TargetService
    except Exception as exc:
        raise RuntimeError(
            "MPFB 2.0.18 must be installed and enabled in Blender's user_default extension repository."
        ) from exc

    macro = TargetService.get_default_macro_info_dict()
    macro.update({
        "gender": 1.0,
        "age": 0.18,
        "muscle": 0.24,
        "weight": 0.28,
        "proportions": 0.50,
        "height": 0.50,
        "cupsize": 0.28,
        "firmness": 0.50,
    })
    # Keep MPFB's neutral default macro mix; character identity is established by sculpt and art direction.

    basemesh = HumanService.create_human(
        mask_helpers=True,
        detailed_helpers=False,
        extra_vertex_groups=True,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=macro,
    )
    if basemesh is None or basemesh.type != "MESH":
        raise RuntimeError("MPFB did not return a valid base mesh.")
    basemesh.name = "Myriam_Body_Base"
    bpy.ops.object.select_all(action="DESELECT")
    basemesh.select_set(True)
    bpy.context.view_layer.objects.active = basemesh
    if basemesh.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    # Apply the stylization targets while the mesh is still unrigged.
    loaded_targets = []
    for target_name, weight in MYRIAM_TARGETS.items():
        resolved_target = TargetService.target_full_path(target_name)
        if not resolved_target:
            raise FileNotFoundError(f"MPFB target lookup failed: {target_name}")
        target_path = Path(resolved_target)
        if not target_path.is_file():
            raise FileNotFoundError(f"Missing pinned MPFB target file: {target_name} ({target_path})")
        TargetService.load_target(basemesh, str(target_path), weight=weight)
        loaded_targets.append(target_name)
    bpy.ops.object.select_all(action="DESELECT")
    basemesh.select_set(True)
    bpy.context.view_layer.objects.active = basemesh
    TargetService.bake_targets(basemesh)

    # The MPFB default preset has malformed generated neck/jaw bone positions.
    # Use its explicit-joint game_engine body rig and add Myriam-specific facial/
    # secondary bones in later pipeline stages.
    armature = HumanService.add_builtin_rig(basemesh, "game_engine", import_weights=True)
    if armature is None or armature.type != "ARMATURE":
        raise RuntimeError("MPFB failed to create its game_engine weighted armature.")
    armature.name = "Myriam_Armature"
    armature.data.name = "Myriam_Armature_Data"
    root_collection = _collection("MYRIAM_3D")
    body_collection = _collection("01_BODY")
    rig_collection = _collection("06_RIG")
    root = bpy.data.objects.new("MYRIAM_ROOT", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.10
    root["myriam_character_id"] = "myriam-sheltear"
    root["myriam_stage"] = "mpfb_stylized_base"
    root_collection.objects.link(root)

    _move_to_collection(basemesh, body_collection)
    _move_to_collection(armature, rig_collection)
    armature.parent = root
    bpy.context.view_layer.update()

    # MPFB's rig rest coordinates use a pelvis-centered origin/scale. Fit that
    # coordinate frame to the actual body mesh while preserving mesh world pose.
    mesh_bounds_before_alignment = _world_bounds(basemesh)
    armature_alignment = align_armature_to_mesh(
        basemesh, armature, mesh_bounds_before_alignment
    )
    rig_before_pruning = rig_stats(basemesh, armature)
    rig_after_pruning = prune_to_four(basemesh, armature)

    skin = _make_skin_material()
    basemesh.data.materials.clear()
    basemesh.data.materials.append(skin)
    for polygon in basemesh.data.polygons:
        polygon.material_index = 0

    # Keep the Blender authoring camera and scene coordinate contract.
    scene.camera = bpy.data.objects.get("CAM_FRONT")
    if scene.camera:
        scene.camera.data.ortho_scale = 2.20

    scene["myriam_model_status"] = "mpfb_base"
    scene["myriam_base_mesh_provider"] = f"MPFB {MPFB_VERSION}"
    scene["myriam_base_mesh_commit"] = MPFB_COMMIT
    scene["myriam_base_mesh_license"] = "CC0-1.0"
    scene["myriam_base_mesh_rig"] = "game_engine"
    scene["myriam_base_mesh_targets"] = ",".join(loaded_targets)
    scene["myriam_scale_status"] = "reference_confirmed_pending_final_geometry"
    scene["myriam_base_mesh_note"] = (
        "Technical full-3D base with MPFB topology and a four-influence game_engine body rig. "
        "Facial and secondary bones, Myriam sculpt, hair/clothing/accessories, textures, and game export remain pending."
    )
    root["myriam_model_status"] = "mpfb_base"
    root["myriam_target_height_m"] = 1.57

    raw_bounds = _raw_world_bounds(basemesh)
    bounds = _world_bounds(basemesh)
    armature_bounds = _armature_space_bounds(basemesh, armature)
    height = bounds[5] - bounds[4]
    scene["myriam_base_mesh_height_m"] = round(height, 4)
    scene["myriam_target_height_m"] = 1.57
    return basemesh, armature, {
        "vertices": len(basemesh.data.vertices),
        "faces": len(basemesh.data.polygons),
        "uv_layers": len(basemesh.data.uv_layers),
        "vertex_group_count": len(basemesh.vertex_groups),
        "vertex_group_names": [group.name for group in basemesh.vertex_groups],
        "rig_preset": "game_engine",
        "rig_before_pruning": rig_before_pruning,
        "rig_after_pruning": rig_after_pruning,
        "armature_alignment": armature_alignment,
        "vertex_group_bounds_armature_space": _vertex_group_bounds(
            basemesh, armature,
            ["head", "ears", "scalp", "lips", "body", "pelvis", "spine_03", "thigh_l", "calf_l", "foot_l"]
        ),
        "bone_positions": {
            bone.name: {
                "head_local": [round(float(value), 5) for value in bone.head_local],
                "tail_local": [round(float(value), 5) for value in bone.tail_local],
                "head_world": [round(float(value), 5) for value in (armature.matrix_world @ bone.head_local)],
                "tail_world": [round(float(value), 5) for value in (armature.matrix_world @ bone.tail_local)],
                "use_deform": bool(bone.use_deform),
            }
            for bone in armature.data.bones
        },
        "height_m": round(height, 4),
        "bounds": [round(v, 4) for v in bounds],
        "raw_bounds_including_helpers": [round(v, 4) for v in raw_bounds],
        "armature_space_bounds": [round(v, 5) for v in armature_bounds],
        "mesh_to_armature_matrix": [
            [round(float(value), 6) for value in row]
            for row in (armature.matrix_world.inverted() @ basemesh.matrix_world)
        ],
        "mesh_matrix_world": [
            [round(float(value), 6) for value in row]
            for row in basemesh.matrix_world
        ],
        "armature_matrix_world": [
            [round(float(value), 6) for value in row]
            for row in armature.matrix_world
        ],
        "targets": loaded_targets,
    }


def validate_base_scene():
    scene = bpy.context.scene
    basemesh = bpy.data.objects.get("Myriam_Body_Base")
    armature = bpy.data.objects.get("Myriam_Armature")
    root = bpy.data.objects.get("MYRIAM_ROOT")
    if not basemesh or basemesh.type != "MESH":
        raise RuntimeError("Missing Myriam_Body_Base mesh.")
    if not armature or armature.type != "ARMATURE":
        raise RuntimeError("Missing Myriam_Armature.")
    if not root or root.get("myriam_model_status") != "mpfb_base":
        raise RuntimeError("Missing Myriam root metadata.")
    if basemesh.parent != armature or armature.parent != root:
        raise RuntimeError("Base mesh / armature / root hierarchy is invalid.")
    if not any(mod.type == "ARMATURE" and mod.object == armature for mod in basemesh.modifiers):
        raise RuntimeError("Base mesh is missing its weighted armature modifier.")
    if len(basemesh.data.vertices) < 10000:
        raise RuntimeError(f"Base mesh topology too small: {len(basemesh.data.vertices)} vertices.")
    if len(basemesh.data.polygons) < 10000:
        raise RuntimeError(f"Base mesh surface too small: {len(basemesh.data.polygons)} faces.")
    if len(basemesh.data.uv_layers) < 1:
        raise RuntimeError("Base mesh has no UV layer.")
    if len(basemesh.vertex_groups) < 40:
        raise RuntimeError("Base mesh is missing expected deformation/helper vertex groups.")
    if len(armature.data.bones) != 53:
        raise RuntimeError(f"Expected the 53-bone MPFB game_engine rig; found {len(armature.data.bones)}.")
    if armature.data.bones["Root"].use_deform or "Root" in basemesh.vertex_groups:
        raise RuntimeError("Runtime Root must be non-deforming and unweighted.")
    stats = rig_stats(basemesh, armature)
    armature_bounds = _armature_space_bounds(basemesh, armature)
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
    if abs(armature_bounds[4] - bone_bounds[4]) > 0.05 or abs(armature_bounds[5] - bone_bounds[5]) > 0.05:
        raise RuntimeError(
            f"Armature rest bounds do not align to the body mesh: mesh={armature_bounds}, bones={bone_bounds}"
        )
    if stats["max_bone_influences"] > 4 or stats["weight_coverage"] != 1.0:
        raise RuntimeError("Base runtime rig does not meet the four-influence/coverage budget.")
    if stats["max_weight_sum_error"] > 1e-4:
        raise RuntimeError("Base runtime rig weights are not normalized.")
    if scene.get("myriam_base_mesh_provider") != f"MPFB {MPFB_VERSION}":
        raise RuntimeError("Base mesh provider/version metadata mismatch.")
    if scene.get("myriam_base_mesh_rig") != "game_engine":
        raise RuntimeError("Base mesh must use the audited game_engine rig preset.")
    if scene.get("myriam_scale_status") != "reference_confirmed_pending_final_geometry":
        raise RuntimeError("Canonical character scale must remain unlocked.")
    bounds = _world_bounds(basemesh)
    dimensions = (bounds[1]-bounds[0], bounds[3]-bounds[2], bounds[5]-bounds[4])
    # Gross-scale sanity only. This is not a canonical character-height decision.
    if dimensions[0] < 0.1 or dimensions[1] < 0.1 or dimensions[2] < 1.0:
        raise RuntimeError(f"Base mesh dimensions are invalid: {dimensions}")
    return {
        "vertices": len(basemesh.data.vertices),
        "faces": len(basemesh.data.polygons),
        "uv_layers": len(basemesh.data.uv_layers),
        "vertex_groups": len(basemesh.vertex_groups),
        "bones": len(armature.data.bones),
        "deform_bones": len(stats["deform_bones"]),
        "nondeform_bones": len(stats["nondeform_bones"]),
        "max_bone_influences": stats["max_bone_influences"],
        "weight_coverage": stats["weight_coverage"],
        "max_weight_sum_error": stats["max_weight_sum_error"],
        "armature_space_bounds": [round(v, 5) for v in armature_bounds],
        "bone_rest_bounds": [round(v, 5) for v in bone_bounds],
        "dimensions_m": [round(v, 4) for v in dimensions],
        "status": scene["myriam_model_status"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--report")
    args = parser.parse_args(argv)
    output = Path(args.output).expanduser().resolve()
    if output.suffix.lower() != ".blend":
        raise ValueError("Output must be a .blend file.")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing output: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    basemesh, armature, report = generate_base()
    report["validation"] = validate_base_scene()
    bpy.ops.wm.save_as_mainfile(filepath=str(output), check_existing=False)
    if args.report:
        report_path = Path(args.report).expanduser().resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("MYRIAM_MPFb_BASE_RESULT", json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv)
