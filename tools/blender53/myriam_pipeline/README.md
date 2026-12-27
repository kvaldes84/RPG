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
- Pinned MPFB 2.0.18 runs under Blender 5.3 to generate a full-volume, UV-mapped anatomical base mesh.
- The selected MPFB `game_engine` body rig is generated and validated in Blender 5.3. The source has 53 bones; the saved base has 52 deform bones plus a non-deforming Root and a verified four-influence weight budget.
- MPFB's 163-bone `default` preset was rejected after its generated neck/jaw positions failed anatomical inspection.
- MPFB is a build-time dependency only; the generated Blender project is self-contained.

The original starter `.blend` remains a **project scaffold only**. A separate generated base `.blend` now contains real 3D mesh, UVs, skinning, and the selected body rig. That base is a technical foundation, not finished Myriam art.

A first custom loft/sweep blockout was generated and then rejected by internal visual review: despite being volumetric, it read as disconnected primitive-like parts and did not meet the anime character target. It is not an approved asset and has been removed from the active build pipeline.

Current modeling direction:
- Use the CC0 MPFB base mesh and weights as a topology/rig foundation, then perform Myriam-specific proportion sculpting and retopology.
- Build original 3D hair clumps, layered clothing, horns, tail, daggers, and accessories as full-volume geometry.
- Add hand-painted/anime materials, facial expression support, and the final runtime rig only after the sculpt is approved.

Not yet implemented:
- Myriam-specific sculpt and anime face/hair proportions.
- Clothing, horns, tail, daggers, and accessories.
- Final UVs/materials, facial shapes, animation rig, and game export.
- Final retopology/UV validation after Myriam-specific sculpting.
- Custom skinning for clothing, hair, horns, tail, scarf, and accessories.
- Facial shape keys/controls, secondary-motion bones, and production animation clips.
- Hand-painted textures and Blender/Three.js material parity.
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
- Target character height: 1.57 m from the primary approved reference; final scale application is deferred until the model is complete because horn-tip inclusion is unspecified.
- Bind pose: A-pose.
- Runtime: Three.js 0.180.

## Verification boundary

CI runs the actual Blender 5.3 executable to validate/build the extension, generate the MPFB base, reopen the saved project, validate the selected game_engine rig, enforce the four-influence weight budget, and render four review views. Passing these tests proves the technical base only; it does not prove finished character modeling, custom-bone deformation, facial animation, visual quality, or GLB runtime quality.
