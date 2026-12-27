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


def _preflight_collection(name):
    existing = bpy.data.collections.get(name)
    if existing is not None and existing.get(OWNER_KEY) != OWNER_VALUE:
        raise RuntimeError(
            f"Collection '{name}' already exists but is not owned by this toolkit. "
            "It will not be modified."
        )


def _preflight_object(object_id, expected_type):
    matches = [obj for obj in bpy.data.objects if obj.get(OBJECT_ID_KEY) == object_id]
    if len(matches) > 1:
        raise RuntimeError(f"Duplicate toolkit object identifier: {object_id}")
    if matches and matches[0].type != expected_type:
        raise RuntimeError(
            f"Toolkit identifier '{object_id}' belongs to {matches[0].type}, "
            f"not {expected_type}. No scene data was changed."
        )


def _managed_collection(scene, name, parent=None, created=None):
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
        if created is not None:
            created.append(collection)
        collection[OWNER_KEY] = OWNER_VALUE
        (parent or scene.collection).children.link(collection)
    elif collection.get(OWNER_KEY) != OWNER_VALUE:
        raise RuntimeError(f"Refusing to modify unowned collection '{name}'.")
    target_parent = parent or scene.collection
    if collection.name not in target_parent.children:
        target_parent.children.link(collection)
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


def _get_or_create_camera(collection, object_id, label, location, target, ortho_scale, created):
    obj = _managed_object(object_id)
    if obj is None:
        data = bpy.data.cameras.new(label + " Data")
        obj = bpy.data.objects.new(label, data)
        created.append(obj)
        obj[OBJECT_ID_KEY] = object_id
        obj.location = location
        obj.data.type = "ORTHO"
        obj.data.ortho_scale = ortho_scale
        _aim_camera(obj, target)
    # Existing toolkit cameras are deliberately preserved, including user adjustments.
    _link_if_needed(collection, obj)
    return obj


def _get_or_create_reference(collection, image, height, created):
    object_id = "myriam_reference_art"
    obj = _managed_object(object_id)
    if obj is None and image is not None:
        obj = bpy.data.objects.new("Myriam Approved Artwork Reference", None)
        created.append(obj)
        obj[OBJECT_ID_KEY] = object_id
        obj.empty_display_type = "IMAGE"
        obj.data = image
        obj.empty_display_size = height
        obj.empty_image_offset = (0.0, 0.0)
        obj.location = (0.0, height * 0.5, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.show_in_front = True
    if obj is not None:
        _link_if_needed(collection, obj)
    return obj


def _rollback(created_objects, created_collections, created_images):
    for obj in reversed(created_objects):
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            if isinstance(data, bpy.types.Camera):
                bpy.data.cameras.remove(data)
    for collection in reversed(created_collections):
        # These collections were created by this invocation, so unlink only these.
        bpy.data.collections.remove(collection, do_unlink=True)
    for image in created_images:
        if image.users == 0:
            bpy.data.images.remove(image)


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
        created_objects = []
        created_collections = []
        created_images = []
        previous_camera = context.scene.camera
        try:
            root = _project_root(context)
            manifest, rig = load_contract(root)
            art = inspect_art_files(root, manifest)

            # Complete all predictable conflict checks before changing the scene.
            for name in ("MYRIAM_PIPELINE", "00_REFERENCE", "01_REVIEW_CAMERAS"):
                _preflight_collection(name)
            for object_id, expected_type in (
                ("myriam_reference_art", "EMPTY"),
                ("myriam_camera_front", "CAMERA"),
                ("myriam_camera_threeq", "CAMERA"),
                ("myriam_camera_portrait", "CAMERA"),
            ):
                _preflight_object(object_id, expected_type)

            image_path = root / "assets" / "myriam-base.webp"
            image = None
            image_message = "Composite reference image not found; cameras only."
            if image_path.is_file():
                existing_image_pointers = {item.as_pointer() for item in bpy.data.images}
                image = bpy.data.images.load(str(image_path), check_existing=True)
                if image.as_pointer() not in existing_image_pointers:
                    created_images.append(image)
                image_message = f"Reference image loaded ({image.size[0]} x {image.size[1]} px)."

            scene = context.scene
            stage = _managed_collection(scene, "MYRIAM_PIPELINE", created=created_collections)
            references = _managed_collection(scene, "00_REFERENCE", stage, created_collections)
            cameras = _managed_collection(scene, "01_REVIEW_CAMERAS", stage, created_collections)

            _get_or_create_reference(references, image, 3.04, created_objects)
            front = _get_or_create_camera(
                cameras, "myriam_camera_front", "Myriam Front Review",
                (0.0, 1.52, 6.0), (0.0, 1.52, 0.0), 3.35, created_objects
            )
            _get_or_create_camera(
                cameras, "myriam_camera_threeq", "Myriam Three-Quarter Review",
                (2.0, 1.52, 5.8), (0.0, 1.52, 0.0), 3.35, created_objects
            )
            _get_or_create_camera(
                cameras, "myriam_camera_portrait", "Myriam Portrait Review",
                (0.0, 2.20, 3.2), (0.0, 2.20, 0.0), 1.45, created_objects
            )
            if scene.camera is None:
                scene.camera = front

            message = (
                f"Review stage ready. {image_message} "
                f"Artwork layers present: {len(art['present'])}/{art['total']}. "
                "Existing scene objects were preserved."
            )
            scene["myriam_pipeline_last_report"] = message
            self.report({"INFO"}, message[:240])
            return {"FINISHED"}
        except Exception as exc:
            context.scene.camera = previous_camera
            _rollback(created_objects, created_collections, created_images)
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
