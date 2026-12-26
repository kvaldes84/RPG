# RPG — Myriam Sheltear 2.5D Character Viewer

A browser-based character presentation for the RPG project. The active viewer uses hand-painted anime character artwork on a depth-shaped, alpha-cutout mesh in a real-time Three.js stage.

## Current presentation architecture

- Three.js 0.180 with no build step.
- Hand-painted character illustration rendered as a transparent WebP texture.
- Subdivided plane with shallow face, torso, and silhouette depth relief.
- Dark backing silhouette for a restrained edge/parallax cue.
- Camera orbit deliberately constrained to the front hemisphere because the current source artwork is a single front/three-quarter illustration.
- Front, three-quarter, and portrait camera presets.
- Idle sway, depth toggle, stage toggle, ground shadow toggle, and alternate lighting.
- Responsive desktop and mobile viewer with drag orbit, wheel zoom, and touch pinch zoom.

## Required art asset

Place the generated character image at:

    assets/myriam-base.webp

The viewer handles a missing image gracefully and displays an upload instruction. The artwork is supplied separately as an optimized transparent WebP.

## Important production boundary

This is a 2.5D presentation prototype, not yet a fully rigged cutout puppet. The current art is one composite illustration. It has a curved depth mesh and camera parallax, but independent skeletal animation requires separately painted and registered layers (rear hair, torso, upper/lower arms, hands, pelvis, skirt panels, upper/lower legs, tail segments, scarf tails, and weapons), with overlap/occlusion masks and a 2D bone rig. Do not describe the composite image as independently animated or as a 3D model with real rear/side geometry.

## Next production stages

1. Lock the approved front/three-quarter character artwork and color palette.
2. Produce clean registered cutout layers with overlap margins and transparent alpha.
3. Rig a 2D bone hierarchy with deformation meshes for hair, tail, scarf, skirt, and limbs.
4. Author idle, breathing, blink, expression, combat, hit, and victory animation clips.
5. Add optional 3D stage/environment and combat camera integration.
6. Validate mobile performance, alpha edges, texture resolution, and animation deformation.

## Run locally

Serve this folder with any static web server. The viewer imports Three.js from jsDelivr, so an internet connection is required.
