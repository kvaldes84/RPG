# Myriam Blender 5.3 Toolkit — Legacy Foundation

**Status: superseded for character production.** This extension foundation was built against an incorrect 2.5D cutout assumption. The project target is now a fully volumetric 3D Myriam character authored in Blender 5.3.x.

The existing extension code is retained temporarily as a non-destructive scene/reference-stage prototype. Its 52-layer manifest validation and 38-bone cutout-rig assumptions are legacy and must not be extended into the 3D production pipeline.

The authoritative replacement specification is:

- `docs/myriam/3d-character-production-architecture.md`

That architecture defines the full 3D modeling, retopology, UV/material, rigging, animation, validation, GLB export, and Three.js integration workflow.

## Current foundation limitations

- The extension has not been executed in a Blender 5.3 runtime.
- Its current validator reads the legacy 2.5D art manifest and rig.
- The review-stage cameras are reusable only if they remain useful for the 3D workflow.
- It does not create a production 3D character, deformation rig, or animation.
- Its Python-only CI is not a Blender runtime/API compatibility test.

Do not use this package as the production character builder. The replacement toolkit must be validated and packaged by Blender 5.3 itself, and must create a real editable `.blend` project.
