"""Myriam full 3D character pipeline — Blender 5.3 extension."""
from pathlib import Path

import bpy

from .contract import load_character_contract

bl_info = {
    "name": "Myriam 3D Character Pipeline",
    "author": "OpenAI",
    "version": (0, 3, 0),
    "blender": (5, 3, 0),
    "location": "View3D > Sidebar > Myriam",
    "description": "Validate the full 3D Myriam production contract",
    "category": "3D View",
}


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


class MyriamPipelineSettings(bpy.types.PropertyGroup):
    project_root: bpy.props.StringProperty(
        name="RPG Project Folder",
        description="Repository containing data/characters/myriam/character-3d.json",
        subtype="DIR_PATH",
    )


class MYRIAM_OT_validate_3d_contract(bpy.types.Operator):
    bl_idname = "myriam_pipeline.validate_3d_contract"
    bl_label = "Validate Full 3D Contract"
    bl_description = "Validate the Blender 5.3 and Three.js full 3D character asset contract"
    bl_options = {"REGISTER"}

    def execute(self, context):
        try:
            root = _project_root(context)
            contract = load_character_contract(root)
            message = (
                f"Full 3D contract valid: {len(contract['requiredDeformBones'])} required deform bones, "
                f"{len(contract['requiredMeshGroups'])} mesh groups, "
                f"{len(contract['requiredAnimationClips'])} required animation clips. "
                "The 2.5D manifest is not used."
            )
            context.scene["myriam_pipeline_last_report"] = message
            self.report({"INFO"}, message)
            return {"FINISHED"}
        except Exception as exc:
            context.scene["myriam_pipeline_last_report"] = "FAILED: " + str(exc)
            self.report({"ERROR"}, str(exc)[:240])
            return {"CANCELLED"}


class MYRIAM_PT_panel(bpy.types.Panel):
    bl_label = "Myriam 3D Pipeline"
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
        layout.label(text="Full 3D production • Blender 5.3.x")
        layout.prop(settings, "project_root")
        layout.operator("myriam_pipeline.validate_3d_contract", icon="CHECKMARK")
        layout.separator()
        layout.label(text="Modeling, rigging and export tools")
        layout.label(text="will be added after runtime gates.")
        report = context.scene.get("myriam_pipeline_last_report", "No validation run yet.")
        layout.separator()
        layout.label(text="Latest result:")
        for line in str(report).splitlines():
            layout.label(text=line[:100])


CLASSES = (
    MyriamPipelineSettings,
    MYRIAM_OT_validate_3d_contract,
    MYRIAM_PT_panel,
)


def register():
    if not _version_supported():
        raise RuntimeError(
            "Myriam 3D Pipeline requires Blender 5.3.x. "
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
