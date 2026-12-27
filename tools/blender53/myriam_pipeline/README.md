# Myriam Character Pipeline — Blender 5.3

## Purpose

This is the first, deliberately limited Blender extension milestone. It does not
attempt to turn Myriam into a conventional 3D character. The RPG's production
target is a hand-painted 2.5D cutout puppet rendered by Three.js 0.180.

The extension currently provides:

- Validation of the repository's 52-layer artwork manifest and 38-bone rig.
- A report of how many registered PNG layer exports exist.
- A non-destructive Blender review stage with front, three-quarter, and portrait cameras.
- An image-empty reference using assets/myriam-base.webp, when present.
- Stable toolkit ownership tags so repeated runs reuse the same managed objects.
- No scene reset, no global object deletion, and no reliance on context-sensitive modeling operators.

It does not generate final character geometry, paint missing artwork, create skin weights,
or claim that the composite WebP is rigged.

## Installation

1. Download the extension ZIP containing blender_manifest.toml, __init__.py,
   and contract.py at the ZIP root.
2. In Blender 5.3, open Preferences → Get Extensions → Install from Disk.
3. Select the ZIP and enable Myriam Character Pipeline.
4. Open a 3D View, press N to open the sidebar, and select the Myriam tab.
5. Set RPG Project Folder to the local RPG repository directory.

## Use

- Validate Character Contract reads the rig and art manifest. It does not modify the scene.
- Build Reference Review Stage creates or reuses a toolkit-owned collection,
  the approved composite reference image, and three review cameras.

The extension will not overwrite a collection with the same name unless it carries
the extension's ownership marker. It does not delete existing objects. It does not
save the Blender file automatically.

## Current project contract

- Artwork: 52 independent transparent PNG layers.
- Canvas: 2048 × 3072 px, shared full-canvas registration.
- Export: 8-bit RGBA PNG, straight alpha.
- Rig: 38 named bones; bone names are stable runtime identifiers.
- Deformable layers use skinned meshes in the Three.js runtime.
- Rigid parts use bone-attached objects.
- Krita remains the primary painting tool. Blender is optional support tooling.

## Limitations and verification

This extension is authored against the Blender 5.3 API target but has not yet
been executed in a Blender 5.3 runtime. Installation, panel registration, image
display, and camera behavior require a real Blender 5.3 verification pass.

The reference stage is a workspace aid, not a production character asset.
