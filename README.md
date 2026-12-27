# RPG — Myriam Sheltear Character Development

The production target is an original, fully volumetric 3D anime character authored in **Blender 5.3.x**, rigged and animated for the RPG, then exported as GLB/glTF for the Three.js 0.180 runtime.

## Current repository status

The existing browser page is a **legacy 2.5D presentation prototype**. It renders a single transparent illustration on a shallow depth-shaped plane. It is not Myriam's production 3D model and does not constrain how the Blender source character is built.

The previous 52-layer PNG manifest and 38-bone cutout rig are legacy 2.5D specifications. They are retained temporarily for migration/reference only and must not be used as the 3D model contract.

## Production specification

See [Myriam — Full 3D Character Production Architecture](docs/myriam/3d-character-production-architecture.md). It defines:

- Approved design lock and asset-part breakdown.
- Sculpt/blockout, animation-ready retopology, UVs, and hand-painted stylized materials.
- Full body, facial, finger, hair, tail, scarf, and accessory rigging.
- Animation coverage and deformation validation.
- Blender 5.3 extension/toolkit requirements and actual Blender runtime CI.
- GLB export contract and Three.js integration.
- Risks, mitigations, milestones, and definition of done.

## Technology targets

- Blender **5.3.x only** for the authoring toolkit and source project.
- Three.js **0.180** for the browser runtime.
- GLB/glTF as the game-facing character interchange format.
- The editable Blender project remains the source of truth; exported files are generated deliverables.

## Important quality boundary

A successful extension install, a static render, a green Python-only CI job, or a GLB that merely loads is not proof of a production-ready character. Modeling, topology, deformation, materials, animation, and runtime appearance each have their own review gates.
