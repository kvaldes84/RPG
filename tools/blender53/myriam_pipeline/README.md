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
- Saved-project validation after reopening generated `.blend` files.
- Blender-native extension validation and packaging in CI.
- A pinned MPFB 2.0.18 integration is being tested as the source of animation-ready base topology and a facial/body authoring rig. MPFB is a build-time dependency only; the generated Blender project will be self-contained.

The starter `.blend` is a **project scaffold only**. It intentionally contains no character meshes, sculpt, UVs, textures, rig, or animation. It must never be described as Myriam's model.

A first custom loft/sweep blockout was generated and then rejected by internal visual review: despite being volumetric, it read as disconnected primitive-like parts and did not meet the anime character target. It is not an approved asset and has been removed from the active build pipeline.

Current modeling direction:
- Use the CC0 MPFB base mesh and weights as a topology/rig foundation, then perform Myriam-specific proportion sculpting and retopology.
- Build original 3D hair clumps, layered clothing, horns, tail, daggers, and accessories as full-volume geometry.
- Add hand-painted/anime materials, facial expression support, and the final runtime rig only after the sculpt is approved.

Not yet implemented:
- MPFB 2.0.18 installation and Blender 5.3 runtime validation.
- Myriam-specific sculpt, clothing, hair, and accessories.
- Final UVs/materials, facial shapes, animation rig, and game export.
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
