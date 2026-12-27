# Myriam 3D Character Pipeline — Blender 5.3

**Production target:** fully volumetric 3D character authored in Blender 5.3.x and exported as GLB for Three.js 0.180.

## Current milestone

The extension now validates the new full 3D asset contract at:

`data/characters/myriam/character-3d.json`

It deliberately does not consume the legacy 52-layer 2.5D art manifest or the legacy 38-bone cutout rig.

Current capabilities:
- Blender 5.3.x version gate.
- Guided project-root selection.
- Validation of the full 3D asset contract, including Blender version, GLB runtime target, axes, source/export paths, semantic mesh groups, deform-bone requirements, material slots, animation clips, and export constraints.
- Non-destructive UI and error reporting.

Not yet implemented:
- Automated .blend project bootstrap.
- Reference-image alignment.
- Character geometry creation or sculpting.
- Retopology and UV validation.
- Material/texture tools.
- Deform rig, skinning, facial controls, or animation.
- GLB export and Three.js runtime validation.

These are separate production milestones. The extension must not claim that the character exists until those assets and tests exist.

## Installation

1. Download the inner extension ZIP built by Blender 5.3's extension command.
2. In Blender 5.3, open **Edit → Preferences → Get Extensions → Install from Disk**.
3. Select the extension ZIP and enable Myriam Character Pipeline.
4. In a 3D View, press **N** and open the **Myriam** tab.
5. Set RPG Project Folder to the local RPG repository directory.
6. Run **Validate Full 3D Contract**.

## Source and runtime contract

- Editable source: `art/characters/myriam/Myriam.blend`.
- Runtime asset: `assets/characters/myriam/myriam.glb`.
- Blender authoring: Z-up; game runtime: Y-up, +Z forward.
- Units: meters; origin: ground center.
- Scale target: 1.57 m is provisional inherited viewer metadata, not yet approved for final export.
- Bind pose: A-pose.
- Runtime: Three.js 0.180.

## Verification boundary

Python unit tests validate contract data only. CI additionally uses the actual Blender 5.3 executable to validate/build the extension and smoke-test add-on registration. A passing extension test does not prove character modeling, deformation, animation, or GLB runtime quality.
