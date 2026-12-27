"""Create and validate a clean Blender 5.3 source-project scaffold.

This bootstrap creates production organization only. It deliberately creates no
character mesh from primitive shapes and makes no claim that Myriam is modeled.
Run in a dedicated Blender process; an existing destination is never overwritten.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

COLLECTIONS = (
    "00_REFERENCES",
    "01_BODY",
    "02_FACE",
    "03_HAIR",
    "04_CLOTHING",
    "05_ACCESSORIES",
    "06_RIG",
    "07_ANIMATION",
    "08_REVIEW_CAMERAS",
    "09_STUDIO_LIGHTS",
    "90_EXPORT",
)
PROJECT_ROOT_COLLECTION = "MYRIAM_3D"
# Blender authoring convention: Z-up, character faces -Y.
CAMERAS = {
    "CAM_FRONT": (0.0, -5.0, 0.82),
    "CAM_SIDE": (5.0, 0.0, 0.82),
    "CAM_BACK": (0.0, 5.0, 0.82),
    "CAM_THREE_QUARTER": (3.6, -4.2, 1.15),
    "CAM_PORTRAIT": (0.0, -3.0, 1.28),
}


def _require_blender_53():
    if bpy.app.version[:2] != (5, 3):
        raise RuntimeError(
            "Myriam project bootstrap requires Blender 5.3.x; "
            f"detected {bpy.app.version_string}."
        )


def _link_object(collection, name, data):
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    return obj


def _aim_camera(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _create_camera(collection, name, position, target, ortho_scale):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = ortho_scale
    data.lens = 50
    obj = _link_object(collection, name, data)
    obj.location = position
    _aim_camera(obj, target)
    obj["myriam_role"] = "review_camera"
    return obj


def _create_area_light(collection, name, position, target, energy, size, color):
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = _link_object(collection, name, data)
    obj.location = position
    _aim_camera(obj, target)
    obj["myriam_role"] = "studio_light"
    return obj


def create_project_scene():
    """Build the scene scaffold in an empty Blender scene without deleting data."""
    _require_blender_53()
    scene = bpy.context.scene
    if any(collection.name == PROJECT_ROOT_COLLECTION for collection in bpy.data.collections):
        raise RuntimeError(
            f"Collection {PROJECT_ROOT_COLLECTION!r} already exists; refusing to "
            "modify or replace an existing Myriam project."
        )

    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1600
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.frame_start = 1
    scene.frame_end = 240
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"

    root = bpy.data.collections.new(PROJECT_ROOT_COLLECTION)
    scene.collection.children.link(root)
    collections = {}
    for name in COLLECTIONS:
        child = bpy.data.collections.new(name)
        root.children.link(child)
        collections[name] = child

    # Reference anchors are empty objects, not fabricated artwork.
    for name, role in (
        ("REF_FRONT_PENDING", "front"),
        ("REF_SIDE_PENDING", "side"),
        ("REF_BACK_PENDING", "back"),
        ("REF_THREE_QUARTER_PENDING", "three_quarter"),
    ):
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_type = "PLAIN_AXES"
        obj.empty_display_size = 0.15
        obj["myriam_role"] = "reference_anchor"
        obj["reference_view"] = role
        obj["reference_status"] = "awaiting approved image assignment"
        collections["00_REFERENCES"].objects.link(obj)

    target = (0.0, 0.0, 0.82)
    cameras = {}
    for name, position in CAMERAS.items():
        cameras[name] = _create_camera(
            collections["08_REVIEW_CAMERAS"],
            name,
            position,
            target,
            2.15 if name == "CAM_PORTRAIT" else 2.05,
        )
    scene.camera = cameras["CAM_FRONT"]

    _create_area_light(
        collections["09_STUDIO_LIGHTS"], "LIGHT_KEY", (3.0, -4.0, 4.0),
        target, 900, 4.0, (1.0, 0.82, 0.68)
    )
    _create_area_light(
        collections["09_STUDIO_LIGHTS"], "LIGHT_FILL", (-3.0, -2.0, 2.0),
        target, 500, 3.5, (0.62, 0.75, 1.0)
    )
    _create_area_light(
        collections["09_STUDIO_LIGHTS"], "LIGHT_RIM", (0.0, 3.0, 3.0),
        target, 1100, 2.5, (1.0, 0.55, 0.28)
    )

    world = bpy.data.worlds.new("MYRIAM_STUDIO_WORLD")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (
        0.12, 0.12, 0.12, 1.0
    )
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    scene.world = world

    scene["myriam_character_id"] = "myriam-sheltear"
    scene["myriam_pipeline_schema"] = 1
    scene["myriam_production_target"] = "full-3d"
    scene["myriam_authoring_version"] = "5.3.x"
    scene["myriam_authoring_up_axis"] = "+Z"
    scene["myriam_authoring_front_axis"] = "-Y"
    scene["myriam_model_status"] = "not_started"
    scene["myriam_reference_status"] = "awaiting_approved_reference_assignment"
    scene["myriam_note"] = (
        "Production scaffold only. No character geometry, rig, textures, or "
        "animation are included yet."
    )

    # Keep the scene genuinely empty of character geometry at this milestone.
    if any(obj.type == "MESH" for obj in bpy.data.objects):
        raise RuntimeError("Bootstrap unexpectedly created mesh geometry.")

    return {
        "collections": [PROJECT_ROOT_COLLECTION, *COLLECTIONS],
        "cameras": list(CAMERAS),
        "reference_anchors": 4,
        "mesh_count": 0,
    }


def validate_project_scene():
    """Validate a saved scaffold after reopening it in Blender 5.3."""
    _require_blender_53()
    scene = bpy.context.scene
    root = bpy.data.collections.get(PROJECT_ROOT_COLLECTION)
    if root is None or root.name not in {c.name for c in scene.collection.children}:
        raise RuntimeError("Missing MYRIAM_3D root collection.")
    missing = [name for name in COLLECTIONS if bpy.data.collections.get(name) is None]
    if missing:
        raise RuntimeError("Missing production collections: " + ", ".join(missing))
    cameras = [
        obj for obj in bpy.data.objects
        if obj.type == "CAMERA" and obj.get("myriam_role") == "review_camera"
    ]
    if len(cameras) != len(CAMERAS):
        raise RuntimeError(f"Expected {len(CAMERAS)} review cameras, found {len(cameras)}.")
    camera_map = {obj.name: obj for obj in cameras}
    if camera_map["CAM_FRONT"].location.y >= 0:
        raise RuntimeError("Front review camera must be on Blender's -Y front side.")
    if camera_map["CAM_SIDE"].location.x <= 0:
        raise RuntimeError("Side review camera must be on Blender's +X side.")
    if camera_map["CAM_BACK"].location.y <= 0:
        raise RuntimeError("Back review camera must be on Blender's +Y side.")
    if scene.camera != camera_map["CAM_FRONT"]:
        raise RuntimeError("The default scene camera must be CAM_FRONT.")
    anchors = [
        obj for obj in bpy.data.objects
        if obj.get("myriam_role") == "reference_anchor"
    ]
    if len(anchors) != 4:
        raise RuntimeError(f"Expected 4 reference anchors, found {len(anchors)}.")
    if any(obj.type == "MESH" for obj in bpy.data.objects):
        raise RuntimeError("Scaffold must not contain generated character/mesh geometry.")
    if scene.unit_settings.system != "METRIC" or scene.unit_settings.scale_length != 1.0:
        raise RuntimeError("Scene metric units are not configured.")
    if scene.get("myriam_production_target") != "full-3d":
        raise RuntimeError("Scene is not tagged as a full 3D production project.")
    if scene.get("myriam_authoring_up_axis") != "+Z" or scene.get("myriam_authoring_front_axis") != "-Y":
        raise RuntimeError("Blender source axes are not tagged as Z-up / -Y-front.")
    if scene.get("myriam_model_status") != "not_started":
        raise RuntimeError("Unexpected model status; scaffold must not claim a model exists.")
    return {
        "collections": len(COLLECTIONS) + 1,
        "review_cameras": len(cameras),
        "reference_anchors": len(anchors),
        "character_meshes": 0,
        "model_status": scene["myriam_model_status"],
    }


def main(argv=None):
    _require_blender_53()
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="New .blend output path")
    args = parser.parse_args(argv)
    output = Path(args.output).expanduser().resolve()
    if output.suffix.lower() != ".blend":
        raise ValueError("Output path must end in .blend.")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing project: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    report = create_project_scene()
    bpy.ops.wm.save_as_mainfile(filepath=str(output), check_existing=False)
    print("MYRIAM_BOOTSTRAP_RESULT", report)
    print("MYRIAM_BLEND_SAVED", output)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv)
