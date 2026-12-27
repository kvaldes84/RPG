"""Myriam Pipeline — Blender 5.3 extension; non-destructive first milestone."""
from __future__ import annotations

import bpy
from pathlib import Path
from mathutils import Vector

from .contract import load_contract, inspect_art_files

bl_info = {
    "name": "Myriam Character Pipeline",
    "author": "OpenAI",
    "version": (0, 1, 0),
    "blender": (5, 3, 0),
    "location": "View3D > Sidebar > Myriam",
    "description": "Validate Myriam's 2.5D art contract and create a safe reference stage",
    "category": "3D View",
}

OWNER_KEY = "myriam_pipeline_owner"
OWNER_VALUE = "myriam_pipeline"
OBJECT_ID_KEY = "myriam_pipeline_id"


def _version_supported():
    return bpy.app.version[:2] == (5, 3)


def _project_root(context):
    value = context.scene.myriam_pipeline_settings.project_root
    if not value:
        raise ValueError("Set the RPG repository folder first.")
    path = Path(bpy.path.abspath(value)).expanduser().resolve()
    if not path.is_dir():
        raise ValueError(f"Project folder does not exist: {path}")
    return path


def _managed_collection(scene, name, parent=None):
    collection = bpy.data.collections.get(name)
    if collection is not None:
        if collection.get(OWNER_KEY) != OWNER_VALUE:
            raise RuntimeError(
                f"Collection '{name}' exists but is not owned by this toolkit. "
                "It will not be modified."
            )
    else:
        collection = bpy.data.collections.new(name)
        collection[OWNER_KEY] = OWNER_VALUE
        (parent or scene.collection).children.link(collection)
    if parent is not None and collection.name not in parent.children:
        parent.children.link(collection)
    return collection


def _managed_object(object_id):
    matches = [obj for obj in bpy.data.objects if obj.get(OBJECT_ID_KEY) == object_id]
    if len(matches) > 1:
        raise RuntimeError(f"Duplicate toolkit object identifier: {object_id}")
    return matches[0] if matches else None


def _link_if_needed(collection, obj):
    if obj.name not in collection.objects:
        collection.objects.link(obj)


def _aim_camera(camera, target):
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _get_or_create_camera(collection, object_id, label, location, target, ortho_scale):
    obj = _managed_object(object_id)
    if obj is not None and obj.type != "CAMERA":
        raise RuntimeError(f"Toolkit object '{object_id}' exists but is not a camera.")
    if obj is None:
        data = bpy.data.cameras.new(label + " Data")
        obj = bpy.data.objects.new(label, data)
        obj[OBJECT_ID_KEY] = object_id
    obj.location = location
    obj.data.type = "ORTHO"
    obj.data.ortho_scale = ortho_scale
    _aim_camera(obj, target)
    _link_if_needed(collection, obj)
    return obj


def _get_or_create_reference(collection, image_path, height):
    object_id = "myriam_reference_art"
    obj = _managed_object(object_id)
    if obj is not None and obj.type != "EMPTY":
        raise RuntimeError("Registered reference object is not an image empty.")
    if not image_path.is_file():
        return None, "Composite reference image not found; cameras only."
    image = bpy.data.images.load(str(image_path), check_existing=True)
    if obj is None:
        obj = bpy.data.objects.new("Myriam Approved Artwork Reference", None)
        obj[OBJECT_ID_KEY] = object_id
    obj.empty_display_type = "IMAGE"
    obj.data = image
    obj.empty_display_size = height
    obj.empty_image_offset = (0.0, 0.0)
    obj.location = (0.0, height * 0.5, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.show_in_front = True
    _link_if_needed(collection, obj)
    return obj, f"Reference image loaded ({image.size[0]} x {image.size[1]} px)."


class MyriamPipelineSettings(bpy.types.PropertyGroup):
    project_root: bpy.props.StringProperty(
        name="RPG Project Folder",
        description="Folder containing data/characters/myriam and assets",
        subtype="DIR_PATH",
    )


class MYRIAM_OT_validate(bpy.types.Operator):
    bl_idname = "myriam_pipeline.validate"
    bl_label = "Validate Character Contract"
    bl_description = "Check the rig and 52-layer artwork manifest without changing the scene"
    bl_options = {"REGISTER"}

    def execute(self, context):
        try:
            root = _project_root(context)
            manifest, rig = load_contract(root)
            art = inspect_art_files(root, manifest)
            message = (
                f"Contract valid: {len(rig['bones'])} bones, {len(manifest['layers'])} layers. "
                f"Artwork exports present: {len(art['present'])}/{art['total']}."
            )
            context.scene["myriam_pipeline_last_report"] = message
            self.report({"INFO"}, message)
            return {"FINISHED"}
        except Exception as exc:
            context.scene["myriam_pipeline_last_report"] = "FAILED: " + str(exc)
            self.report({"ERROR"}, str(exc)[:240])
            return {"CANCELLED"}


class MYRIAM_OT_build_review_stage(bpy.types.Operator):
    bl_idname = "myriam_pipeline.build_review_stage"
    bl_label = "Build Reference Review Stage"
    bl_description = "Create or reuse toolkit-owned cameras and reference artwork without deleting scene data"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        try:
            root = _project_root(context)
            manifest, rig = load_contract(root)
            art = inspect_art_files(root, manifest)
            scene = context.scene

            stage = _managed_collection(scene, "MYRIAM_PIPELINE")
            references = _managed_collection(scene, "00_REFERENCE", stage)
            cameras = _managed_collection(scene, "01_REVIEW_CAMERAS", stage)

            image_path = root / "assets" / "myriam-base.webp"
            _, image_message = _get_or_create_reference(references, image_path, 3.04)

            front = _get_or_create_camera(
                cameras, "myriam_camera_front", "Myriam Front Review",
                (0.0, 1.52, 6.0), (0.0, 1.52, 0.0), 3.35
            )
            _get_or_create_camera(
                cameras, "myriam_camera_threeq", "Myriam Three-Quarter Review",
                (2.0, 1.52, 5.8), (0.0, 1.52, 0.0), 3.35
            )
            _get_or_create_camera(
                cameras, "myriam_camera_portrait", "Myriam Portrait Review",
                (0.0, 2.20, 3.2), (0.0, 2.20, 0.0), 1.45
            )
            if scene.camera is None:
                scene.camera = front

            message = (
                f"Review stage ready. {image_message} "
                f"Artwork layers present: {len(art['present'])}/{art['total']}. "
                "No existing objects were deleted."
            )
            scene["myriam_pipeline_last_report"] = message
            self.report({"INFO"}, message[:240])
            return {"FINISHED"}
        except Exception as exc:
            context.scene["myriam_pipeline_last_report"] = "FAILED: " + str(exc)
            self.report({"ERROR"}, str(exc)[:240])
            return {"CANCELLED"}


class MYRIAM_PT_panel(bpy.types.Panel):
    bl_label = "Myriam Character Pipeline"
    bl_idname = "MYRIAM_PT_character_pipeline"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Myriam"

    @classmethod
    def poll(cls, context):
        return _version_supported()

    def draw(self, context):
        layout = self.layout
        settings = context.scene.myriam_pipeline_settings
        layout.label(text="Blender 5.3 • Non-destructive tools")
        layout.prop(settings, "project_root")
        layout.operator("myriam_pipeline.validate", icon="CHECKMARK")
        layout.operator("myriam_pipeline.build_review_stage", icon="IMAGE_DATA")
        report = context.scene.get("myriam_pipeline_last_report", "No report yet.")
        layout.separator()
        layout.label(text="Latest result:")
        for line in str(report).splitlines():
            layout.label(text=line[:100])


CLASSES = (
    MyriamPipelineSettings,
    MYRIAM_OT_validate,
    MYRIAM_OT_build_review_stage,
    MYRIAM_PT_panel,
)


def register():
    if not _version_supported():
        raise RuntimeError(
            "Myriam Character Pipeline requires Blender 5.3.x. "
            f"Detected Blender {bpy.app.version_string}."
        )
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.myriam_pipeline_settings = bpy.props.PointerProperty(
        type=MyriamPipelineSettings
    )


def unregister():
    if hasattr(bpy.types.Scene, "myriam_pipeline_settings"):
        del bpy.types.Scene.myriam_pipeline_settings
    for cls in reversed(CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass


if __name__ == "__main__":
    register()
