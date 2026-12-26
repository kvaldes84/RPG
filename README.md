# RPG — Myriam Sheltear Character Viewer

A browser-based character development workspace for the RPG project. The first scene presents Myriam Sheltear, the first-year Fire Rogue, as an inspectable 3D construction.

## Current implementation

- Three.js 0.180 browser viewer with no build step.
- Responsive desktop/mobile layout.
- Pointer/touch orbit, wheel zoom, front/right-side/back/three-quarter camera presets.
- Lighting preset toggle, wireframe inspection and semantic component visibility controls.
- Character construction organized into named semantic groups and named body pivots.
- Palette values retained from the character brief.
- Character dimensions are authored against a 1.57 m target and scaled to the requested 7.5-head proportion.

**Production status:** the current procedural geometry is a visual blockout, not the final high-fidelity sculpted character. The named pivots and component groups are an organizational foundation, not a completed deformation rig. Final production acceptance requires refined anatomy and facial sculpting, clean retopology, UVs, authored textures, true skeletal skinning, deformation tests, and a validated GLB export. Do not describe this blockout as a finished AAA model.

## Run locally

Open index.html through a local static web server (ES modules are not supported by all browsers from file:// URLs). For example:

```bash
python -m http.server 8000
```

Then visit http://localhost:8000.

The viewer imports Three.js from jsDelivr using an import map; an internet connection is required.

## Deployment

The GitHub Actions workflow in .github/workflows/pages.yml publishes the static site to GitHub Pages after pushes to main. In repository Settings → Pages, select GitHub Actions as the build and deployment source if it is not already selected.

## Character accuracy rules

The supplied character brief is the canonical source for identity, proportions, silhouette, colors, costume, weapons and expression. Changes that materially alter those design decisions require approval. The reference sheet is a visual guide; it must not override explicit written specifications where the sheet is inconsistent.

## Planned asset pipeline

1. Lock orthographic references and measurement landmarks.
2. Refine body and facial sculpt against the references.
3. Build separate hair, horns, tail, clothing and weapon assets.
4. Retopologize for deformation and create UVs.
5. Author controlled stylized materials and texture maps.
6. Rig and test skinning, facial controls and secondary motion.
7. Export and validate GLB/glTF.
8. Replace the procedural blockout in this viewer without changing the viewer contract.