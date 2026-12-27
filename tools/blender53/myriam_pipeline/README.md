# Myriam 3D Character Pipeline — Blender 5.3

**Production target:** fully volumetric 3D character authored in Blender 5.3.x and exported as GLB for Three.js 0.180.

## Current milestone

The extension validates the full 3D asset contract at:

`data/characters/myriam/character-3d.json`

It does not consume the legacy 52-layer 2.5D art manifest or 38-bone cutout rig. The former primitive-built Three.js character prototype has also been removed from the active branch because it is not the approved production model.

Current capabilities:
- Blender 5.3.x version gate.
- Guided project-root selection and full 3D contract validation.
- Clean source-project bootstrap with semantic collections, review cameras, studio lights, reference anchors, metric units, and render settings.
- First full-volume proportion blockout generated from custom lofted/swept meshes and authored curves, not scaled primitive props.
- Saved-project and blockout validation after reopening generated `.blend` files.
- Blender-native extension validation, packaging, blockout rendering, and artifact upload in CI.

The starter `.blend` is a **project scaffold only**. It intentionally contains no character meshes, sculpt, UVs, textures, rig, or animation. It must never be described as Myriam's model.

The current blockout is only a proportion/silhouette study. It is not final character art.

Not yet implemented:
- Approved front/side/back reference-image alignment.
- Final high-resolution sculpt and animation-ready retopology.
- Animation-ready retopology and UV validation.
- Hand-painted textures and Blender/Three.js material parity.
- Production deform rig, skinning, facial controls, and animation.
- GLB export and Three.js runtime validation.

These are separate production milestones. The extension and scaffold must not claim that the character exists until those assets and tests exist.

## Installation

1. Download the extension ZIP built by Blender 5.3's native extension command.
2. In Blender 5.3, open **Edit → Preferences → Get Extensions → Install from Disk**.
3. Select the extension ZIP and enable Myriam Character Pipeline.
4. In a 3D View, press **N** and open the **Myriam** tab.
5. Set RPG Project Folder to the local RPG repository directory.
6. Run **Validate Full 3D Contract**.

## Source and runtime contract

- Editable source: `art/characters/myriam/Myriam.blend`.
- Runtime asset: `assets/characters/myriam/myriam.glb`.
- Blender authoring: Z-up, -Y front; GLB export converts to runtime Y-up, +Z forward.
- Units: meters; origin: ground center.
- Character height: intentionally unset until measured against the approved full-body reference.
- Bind pose: A-pose.
- Runtime: Three.js 0.180.

## Verification boundary

CI runs the actual Blender 5.3 executable to validate/build the extension, smoke-test add-on registration, create the starter project, reopen it, and validate its scene structure. A passing scaffold test does not prove character modeling, deformation, animation, visual quality, or GLB runtime quality.
