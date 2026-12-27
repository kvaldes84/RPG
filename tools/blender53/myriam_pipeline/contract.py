"""Validation for the full 3D Myriam production contract."""
from __future__ import annotations

import json
import math
from pathlib import Path

CONTRACT_RELATIVE_PATH = Path("data/characters/myriam/character-3d.json")
REQUIRED_COLLECTIONS = {
    "MYRIAM_3D", "00_REFERENCES", "01_BODY", "02_FACE", "03_HAIR",
    "04_CLOTHING", "05_ACCESSORIES", "06_RIG", "07_ANIMATION",
    "08_REVIEW_CAMERAS", "09_STUDIO_LIGHTS", "90_EXPORT",
}
REQUIRED_MESH_GROUPS = {
    "body", "face", "hair", "horns_ears", "clothing",
    "armor", "tail", "scarf", "weapons", "accessories",
}
REQUIRED_BONES = {"pelvis", "head", "jaw"}
REQUIRED_NON_DEFORM_BONES = {"root", "eye_l", "eye_r"}
REQUIRED_FACE_KEYS = {
    "Blink_L", "Blink_R", "Blink_Both", "Smirk", "Smile", "Frown",
    "Mouth_Open", "Brow_Raise_L", "Brow_Raise_R",
}
REQUIRED_MATERIALS = {
    "MAT_Skin", "MAT_Hair", "MAT_Eyes", "MAT_Cloth_Cream",
    "MAT_Cloth_Crimson", "MAT_Leather", "MAT_Metal_Copper",
    "MAT_Metal_Gold", "MAT_Gem_RoseQuartz",
}
REQUIRED_CLIPS = {
    "MYR_Idle", "MYR_CombatReady", "MYR_Attack_Dagger_L",
    "MYR_HitReact", "MYR_Victory",
}


def _unique_nonempty_strings(value, label, errors):
    if not isinstance(value, list) or not value:
        errors.append(f"{label} must be a non-empty array.")
        return set()
    values = set()
    for item in value:
        if not isinstance(item, str) or not item.strip():
            errors.append(f"{label} entries must be non-empty strings.")
        elif item in values:
            errors.append(f"{label} contains duplicate entry: {item}.")
        else:
            values.add(item)
    return values


def validate_character_contract(data: dict) -> list[str]:
    errors = []
    if not isinstance(data, dict):
        return ["3D character contract must be a JSON object."]
    if data.get("schemaVersion") != 1:
        errors.append("Unsupported 3D character contract schemaVersion.")
    if data.get("characterId") != "myriam-sheltear":
        errors.append("characterId must be 'myriam-sheltear'.")
    if data.get("productionTarget") != "full-3d":
        errors.append("productionTarget must be 'full-3d'.")

    authoring = data.get("authoring")
    if not isinstance(authoring, dict):
        errors.append("authoring must be an object.")
    else:
        if authoring.get("application") != "Blender":
            errors.append("Authoring application must be Blender.")
        if authoring.get("requiredVersion") != "5.3.x":
            errors.append("Authoring version must be Blender 5.3.x.")
        if authoring.get("upAxis") != "+Z" or authoring.get("frontAxis") != "-Y":
            errors.append("Blender authoring axes must be +Z up and -Y front.")
        source = authoring.get("sourceProject")
        if not isinstance(source, str) or not source.endswith(".blend") or Path(source).is_absolute() or ".." in Path(source).parts:
            errors.append("sourceProject must be a safe relative .blend path.")

    runtime = data.get("runtime")
    if not isinstance(runtime, dict):
        errors.append("runtime must be an object.")
    else:
        if runtime.get("format") != "glb":
            errors.append("Runtime format must be GLB.")
        if runtime.get("threeJsVersion") != "0.180.0":
            errors.append("Runtime target must be Three.js 0.180.0.")
        if runtime.get("upAxis") != "+Y" or runtime.get("forwardAxis") != "+Z":
            errors.append("Runtime axes must be +Y up and +Z forward.")
        if runtime.get("units") != "meters" or runtime.get("origin") != "ground-center":
            errors.append("Runtime units/origin contract is invalid.")
        asset_path = runtime.get("assetPath")
        if not isinstance(asset_path, str) or not asset_path.endswith(".glb") or Path(asset_path).is_absolute() or ".." in Path(asset_path).parts:
            errors.append("assetPath must be a safe relative .glb path.")

    scale = data.get("scale")
    if not isinstance(scale, dict):
        errors.append("scale must be an object.")
    else:
        height = scale.get("targetHeightMeters")
        status = scale.get("status")
        if status == "pending_reference_measurement":
            if height is not None:
                errors.append("targetHeightMeters must remain null until the approved reference is measured.")
        elif status in {"provisional", "approved", "reference_confirmed"}:
            if not isinstance(height, (int, float)) or isinstance(height, bool) or not math.isfinite(height) or height <= 0:
                errors.append("targetHeightMeters must be a positive finite number once measured.")
        else:
            errors.append("Scale status must be pending_reference_measurement, provisional, approved, or reference_confirmed.")

    if data.get("bindPose") != "A_POSE":
        errors.append("bindPose must be A_POSE.")

    collections = _unique_nonempty_strings(data.get("requiredCollections"), "requiredCollections", errors)
    if not REQUIRED_COLLECTIONS.issubset(collections):
        errors.append("requiredCollections is missing one or more production collections.")
    mesh_groups = _unique_nonempty_strings(data.get("requiredMeshGroups"), "requiredMeshGroups", errors)
    if not REQUIRED_MESH_GROUPS.issubset(mesh_groups):
        errors.append("requiredMeshGroups is missing one or more semantic mesh groups.")
    bones = _unique_nonempty_strings(data.get("requiredDeformBones"), "requiredDeformBones", errors)
    if not REQUIRED_BONES.issubset(bones):
        errors.append("requiredDeformBones must include pelvis, head, and jaw.")
    non_deform_bones = _unique_nonempty_strings(
        data.get("requiredNonDeformBones"), "requiredNonDeformBones", errors
    )
    if not REQUIRED_NON_DEFORM_BONES.issubset(non_deform_bones):
        errors.append("requiredNonDeformBones must include the root and both eye aim/attachment bones.")
    if bones.intersection(non_deform_bones):
        errors.append("A bone cannot be both deforming and non-deforming.")
    face_keys = _unique_nonempty_strings(
        data.get("requiredFacialShapeKeys"), "requiredFacialShapeKeys", errors
    )
    if not REQUIRED_FACE_KEYS.issubset(face_keys):
        errors.append("requiredFacialShapeKeys is missing one or more baseline expressions.")
    materials = _unique_nonempty_strings(data.get("requiredMaterialSlots"), "requiredMaterialSlots", errors)
    if not REQUIRED_MATERIALS.issubset(materials):
        errors.append("requiredMaterialSlots is missing one or more required materials.")
    clips = _unique_nonempty_strings(data.get("requiredAnimationClips"), "requiredAnimationClips", errors)
    if not REQUIRED_CLIPS.issubset(clips):
        errors.append("requiredAnimationClips is missing one or more required clips.")

    export = data.get("export")
    if not isinstance(export, dict):
        errors.append("export must be an object.")
    else:
        if export.get("fileFormat") != "GLB":
            errors.append("Export fileFormat must be GLB.")
        if export.get("exportYUp") is not True:
            errors.append("GLB export must convert Blender Z-up coordinates to glTF Y-up.")
        if export.get("exportDeformBonesOnly") is not False:
            errors.append(
                "Export must retain non-deforming runtime bones such as root and eye attachments; "
                "keep animator controls in a separate, excluded control rig."
            )
        if export.get("maxBoneInfluencesPerVertex") not in {4, 8}:
            errors.append("maxBoneInfluencesPerVertex must be 4 or 8.")
        for flag in ("includeShapeKeys", "includeAnimations", "excludeControlRig", "excludeCamerasLightsAndReferences"):
            if export.get(flag) is not True:
                errors.append(f"Export option {flag} must be true.")
    return errors


def load_character_contract(project_root: str | Path) -> dict:
    root = Path(project_root).expanduser().resolve()
    path = root / CONTRACT_RELATIVE_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Missing full 3D character contract: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_character_contract(data)
    if errors:
        raise ValueError("\n".join(errors))
    return data
