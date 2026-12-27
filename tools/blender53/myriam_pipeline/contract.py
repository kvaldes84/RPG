"""Pure-Python validation for Myriam's registered 2.5D art contract."""
from __future__ import annotations
import json
import math
from pathlib import Path

EXPECTED_LAYERS = 52
EXPECTED_CANVAS = (2048, 3072)
REQUIRED_LAYER_IDS = {
    "shirt_inner", "tunic_crimson", "pauldron_r", "skirt_front",
    "tail", "scarf_tail_l", "scarf_tail_r", "dagger_l", "dagger_r",
    "face_eye_l", "face_eye_r",
}


def validate_rig(rig: dict) -> list[str]:
    errors = []
    bones = rig.get("bones") if isinstance(rig, dict) else None
    if not isinstance(bones, list) or not bones:
        return ["Rig must contain a non-empty bones array."]
    names, by_name, roots = [], {}, 0
    for index, bone in enumerate(bones):
        if not isinstance(bone, dict):
            errors.append(f"Bone entry {index} is not an object.")
            continue
        name = bone.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"Bone entry {index} requires a non-empty name.")
            continue
        if name in by_name:
            errors.append(f"Duplicate bone name: {name}.")
            continue
        by_name[name] = bone
        names.append(name)
        parent = bone.get("parent")
        if parent is None:
            roots += 1
        elif not isinstance(parent, str) or not parent.strip():
            errors.append(f"Invalid parent for bone {name}.")
        elif parent == name:
            errors.append(f"Bone {name} cannot parent itself.")
        elif parent not in names:
            errors.append(f"Parent {parent} must precede child {name}.")
        position = bone.get("position")
        if (not isinstance(position, list) or len(position) != 3
                or any(not isinstance(v, (int, float)) or isinstance(v, bool)
                       for v in position)):
            errors.append(f"Bone {name} requires a finite three-number position.")
        elif any(not math.isfinite(v) for v in position):
            errors.append(f"Bone {name} has a non-finite position.")
    if roots != 1:
        errors.append(f"Rig must have exactly one root; found {roots}.")
    for name, bone in by_name.items():
        visited, parent = {name}, bone.get("parent")
        while parent is not None:
            if parent in visited:
                errors.append(f"Bone hierarchy cycle involving {parent}.")
                break
            visited.add(parent)
            parent_bone = by_name.get(parent)
            if parent_bone is None:
                break
            parent = parent_bone.get("parent")
    return errors


def validate_manifest(manifest: dict, rig: dict) -> list[str]:
    errors = []
    if not isinstance(manifest, dict):
        return ["Manifest must be a JSON object."]
    if not isinstance(rig, dict):
        return ["Rig must be a JSON object."]
    if manifest.get("schemaVersion") != 1:
        errors.append("Unsupported art manifest schemaVersion.")
    if manifest.get("characterId") != rig.get("characterId"):
        errors.append("Manifest and rig characterId values must match.")
    if manifest.get("bindPose") != "A_POSE":
        errors.append("The registered bind pose must be A_POSE.")
    canvas = manifest.get("canvas", {})
    if (canvas.get("width"), canvas.get("height")) != EXPECTED_CANVAS:
        errors.append("Artwork canvas must be 2048 x 3072 pixels.")
    if canvas.get("origin") != "top-left" or canvas.get("registration") != "shared-full-canvas":
        errors.append("Artwork must use shared top-left full-canvas registration.")
    export = manifest.get("export", {})
    expected_export = {
        "format": "png", "colorMode": "RGBA", "bitDepth": 8,
        "transparentBackground": True, "premultipliedAlpha": False,
    }
    for key, expected in expected_export.items():
        if export.get(key) != expected:
            errors.append(f"Export setting {key} must be {expected!r}.")
    layers = manifest.get("layers")
    if not isinstance(layers, list) or len(layers) != EXPECTED_LAYERS:
        errors.append(f"Manifest must contain exactly {EXPECTED_LAYERS} registered layers.")
        layers = layers if isinstance(layers, list) else []
    bone_names = {b.get("name") for b in rig.get("bones", []) if isinstance(b, dict)}
    ids, paths, orders = set(), set(), set()
    for layer in layers:
        if not isinstance(layer, dict):
            errors.append("Every layer entry must be an object.")
            continue
        layer_id = layer.get("id")
        if not isinstance(layer_id, str) or not layer_id.strip() or layer_id in ids:
            errors.append(f"Missing or duplicate layer ID: {layer_id!r}.")
        else:
            ids.add(layer_id)
        relative_path = layer.get("file")
        if not isinstance(relative_path, str) or not relative_path.strip():
            errors.append(f"Layer {layer_id!r} requires a file path.")
        else:
            candidate = Path(relative_path)
            if candidate.is_absolute() or ".." in candidate.parts or "\\" in relative_path:
                errors.append(f"Unsafe relative path for layer {layer_id!r}.")
            if relative_path in paths:
                errors.append(f"Duplicate artwork path: {relative_path}.")
            paths.add(relative_path)
        if layer.get("bone") not in bone_names:
            errors.append(f"Layer {layer_id!r} references unknown bone {layer.get('bone')!r}.")
        if layer.get("kind") not in {"deform", "rigid"}:
            errors.append(f"Layer {layer_id!r} has unsupported kind.")
        order = layer.get("drawOrder")
        if not isinstance(order, int) or isinstance(order, bool):
            errors.append(f"Layer {layer_id!r} requires an integer drawOrder.")
        elif order in orders:
            errors.append(f"Duplicate drawOrder: {order}.")
        else:
            orders.add(order)
        if layer.get("required") is not True:
            errors.append(f"Layer {layer_id!r} must be required in schema version 1.")
    for required_id in sorted(REQUIRED_LAYER_IDS - ids):
        errors.append(f"Required design layer is missing: {required_id}.")
    slot_names = set()
    for slot in rig.get("artSlots", []):
        if not isinstance(slot, dict):
            errors.append("Every rig artSlot must be an object.")
            continue
        name = slot.get("name")
        if not isinstance(name, str) or not name.strip() or name in slot_names:
            errors.append(f"Missing or duplicate rig artSlot name: {name!r}.")
        else:
            slot_names.add(name)
        if slot.get("bone") not in bone_names:
            errors.append(f"Art slot {name!r} references an unknown bone.")
        if not isinstance(slot.get("depthOrder"), int):
            errors.append(f"Art slot {name!r} requires an integer depthOrder.")
    return errors


def load_contract(project_root: str | Path) -> tuple[dict, dict]:
    root = Path(project_root).expanduser().resolve()
    manifest_path = root / "data" / "characters" / "myriam" / "art-manifest.json"
    rig_path = root / "data" / "characters" / "myriam" / "rig.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing art manifest: {manifest_path}")
    if not rig_path.is_file():
        raise FileNotFoundError(f"Missing rig definition: {rig_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rig = json.loads(rig_path.read_text(encoding="utf-8"))
    errors = validate_rig(rig) + validate_manifest(manifest, rig)
    if errors:
        raise ValueError("\n".join(errors))
    return manifest, rig


def inspect_art_files(project_root: str | Path, manifest: dict) -> dict:
    root = Path(project_root).expanduser().resolve()
    art_root = (root / "assets" / "characters" / "myriam").resolve()
    present, missing = [], []
    for layer in manifest["layers"]:
        path = (art_root / layer["file"]).resolve()
        if art_root not in path.parents:
            missing.append(layer["id"] + " (unsafe path)")
        elif path.is_file():
            present.append(layer["id"])
        else:
            missing.append(layer["id"])
    return {"present": present, "missing": missing, "total": len(manifest["layers"])}
