# Myriam — Blender 5.3 production audit

## Decision

Myriam is a **full-volume 3D character in Blender**. The earlier 2.5D cutout approach was a viewer-side compromise and is not a Blender modeling target. The 52-layer 2D manifest remains a legacy/runtime-viewer concern only; the Blender pipeline validates `character-3d.json` and does not consume that layer manifest.

The first custom loft/sweep blockout was rendered and rejected during internal visual review. It was volumetric but visually read as disconnected, primitive-like parts and did not meet the approved anime design. It has been removed from the active build pipeline.

The new foundation is a pinned MPFB 2.0.18 base mesh and the 53-bone `game_engine` body rig, followed by substantial Myriam-specific sculpting, retopology where needed, custom facial bones/shape keys, hair/clothing/accessories, textures, and final game export.

## 1. Changes

- Blender authoring target is strictly Blender 5.3.x; the RPG viewer does not constrain the Blender model to 2.5D.
- Use MPFB 2.0.18 at pinned source commit `30c159e4632ce72a6c0c6ec9650987cf432608cc` for its CC0 base mesh, modeling targets, weights, and rig presets.
- MPFB is a build-time authoring dependency only. The generated `.blend` and exported GLB contain the resulting character data and do not require MPFB at runtime.
- Apply stylization targets only as a starting point. The base must be sculpted into Myriam's approved anime proportions; a generic MPFB human is not an acceptable deliverable.
- The Blender pipeline is independent from the legacy 2D art manifest.
- The first prototype's disconnected custom tubes and lofts are retired; no further production work should build on that geometry.

## 2. Opportunities

- MPFB supplies a genuine quad-based, UV-mapped human base with existing weights and several rig choices. This avoids rebuilding anatomy and deformation topology from disconnected surfaces.
- Its parametric targets can establish a larger anime head/eyes, narrower nose/jaw/neck, and stylized torso/waist before sculpt refinement.
- Its `game_engine` preset provides a compact, explicit-joint body skeleton. Facial bones and expressions are added deliberately rather than relying on the rejected default facial rig.
- Rigify support can provide animator-friendly controls while a separate deform/export skeleton keeps the GLB lean.
- The character's identity can be built with original volumetric hair clumps, swept-back horns, pointed ears, tail, asymmetric pauldron, pleated wrap skirt, scarf tails, daggers, and custom materials.
- CC0 base assets allow the final character to be used in the game without asset-license fees or attribution requirements.

## 3. Risks

- MPFB is a human generator, not an anime character generator. Using its default output without significant sculpting would repeat the generic-human failure in a different form.
- MPFB's 163-bone `default` preset was rejected after Blender 5.3 inspection showed anatomically inconsistent generated neck/jaw bone positions. Do not use it for Myriam.
- MPFB's 53-bone `game_engine` preset is the verified body-rig foundation. Its source weights reach 7 influences; the tested top-four reduction preserves full vertex coverage and normalizes weights.
- The base mesh includes `HelperGeometry` and `JointCubes` groups plus a mask modifier. Helpers must be removed or the mask modifier correctly baked before GLB export.
- MPFB's code is GPL-3.0-or-later, while its core generated assets are CC0-1.0. The tool is used only during authoring/build; do not bundle MPFB source into the game.
- Blender 5.3 compatibility is not assumed solely from MPFB's minimum version. The exact pinned extension must pass installation, generation, save/reopen, and render checks in Blender 5.3 CI.
- Sculpting can damage deformation loops. Preserve clean topology around shoulders, elbows, wrists, hips, knees, ankles, eyes, mouth, and jaw.
- The primary approved reference states 157 cm, but does not define whether horn tips are included. Keep the base mesh/root at provisional scale until the complete geometry is built and the height endpoints are resolved; do not scale the current body mesh to 157 cm prematurely.
- Final appearance must be checked in both Blender and the actual Three.js 0.180.0 viewer; Blender-only materials or modifiers are not proof of GLB parity.

## 4. Best practices

- Keep the high-detail sculpt and the game mesh as separate, versioned assets when sculpt density exceeds the runtime budget.
- Preserve quad edge flow around joints and facial features. Use remeshing only for rough sculpt stages, not as a substitute for deformation-ready retopology.
- Apply body-proportion targets before rigging; sculpt and retopologize before final weights and facial shape keys.
- Keep any future animator control rig separate from the deform/export skeleton. The current game_engine body rig is the validated base for both posing and runtime; custom deform and attachment bones are added explicitly, and any future controls must be excluded from export.
- Use shape keys for expressive face changes and bone chains for hair, tail, and scarf secondary motion.
- Maintain four bone influences per vertex unless a measured need justifies a higher budget.
- Keep UVs, texture sets, material slots, and export naming deterministic. Prefer hand-painted anime textures and a controlled cel-shading approach over relying on Blender-only viewport effects.
- Apply or explicitly export modifiers in a tested order; never rely on hidden helper geometry surviving the exporter.
- Validate the saved `.blend` after reopening, then export GLB and test the actual runtime loader, materials, skeleton, morph targets, and animations.
- Keep every generation step idempotent and non-destructive: never clear unrelated scene objects or overwrite the last valid project on failure.

## Blender 5.3-specific checks

- Use Blender's extension manifest and CLI build/validate/install workflow rather than treating extension ZIPs as `.blend` projects.
- MPFB 2.0.18 is listed as compatible with Blender 4.2 LTS and newer; its release notes include Blender 5.x EEVEE compatibility fixes and a Blender 5.2 hair-editor API update. The exact 5.3 headless generation test remains mandatory.
- The pipeline uses Blender 5.3's own Python runtime for MPFB, mesh generation, rigging, validation, and rendering. Do not validate against another Blender version and infer 5.3 compatibility.
- The saved project uses +Z up and -Y front. Runtime GLB conversion to Three.js uses +Y up and +Z forward, with the conversion verified in the viewer.

## Primary references

- [MPFB 2.0.18 on Blender Extensions](https://extensions.blender.org/add-ons/mpfb/) — version, compatibility, feature set, and add-on license.
- [MPFB asset/output licensing FAQ](https://static.makehumancommunity.org/mpfb/faq/can_i_sell_models.html) — core assets are CC0 and generated output may be used commercially.
- [MPFB source license breakdown](https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md) — distinguishes GPL source code from CC0 bundled assets and output.
- [MPFB 2.0.18 release notes](https://download.makehumancommunity.org/mpfb/releases/release_2018.html) — Blender 5.x EEVEE and hair-editor compatibility changes.
- [Blender 5.3 extension command-line arguments](https://docs.blender.org/manual/en/5.3/advanced/command_line/extension_arguments.html) — build, validate, install-file, and repository commands.
- [Blender 5.3 glTF 2.0 manual](https://docs.blender.org/manual/en/5.3/addons/import_export/scene_gltf2.html) — runtime export target.

## Verified MPFB base milestone

Blender 5.3.0 generated and reopened the pinned MPFB base successfully:

- 19,158 mesh vertices and 18,486 polygons.
- 1 UV layer.
- The first diagnostic `default` preset produced 163 bones and up to 8 influences, but its generated neck/jaw placements were rejected.
- The selected `game_engine` base rig has 53 bones (52 deform plus non-deforming Root). Its source weights reached 7 influences; the tested reduction produces 4 maximum influences, 100% vertex coverage, and zero measured weight-sum error. Root weights are folded into pelvis.
- The earlier 1.3392 m value came from raw object bounds and may include masked helper geometry; it is not a reliable visible-body measurement. The current Blender report now records evaluated visible-surface bounds separately from helper-inclusive raw bounds.
- The head/eye/nose/chin/neck/torso/waist stylization targets loaded and were baked into the base.
- Front, side, rear, and three-quarter CPU Cycles renders completed.

This is a topology/weight/rig foundation only. It is not an approved Myriam appearance and must not be presented as final character art.

### Runtime skeleton decision

- Do not use the MPFB 163-bone `default` preset; its generated neck/jaw placements failed the Blender 5.3 anatomical audit.
- Use MPFB's 53-bone `game_engine` rig as the body authoring/runtime base. Its Root bone is non-deforming; root weights are transferred to pelvis.
- The verified runtime weight pass keeps the strongest four influences per vertex and renormalizes them. Coverage remains 100%; maximum weight-sum error is 0 in the measured report.
- The target runtime skeleton is 69 bones total: 66 deform bones (52 from the body base plus 14 custom jaw/hair/tail/scarf bones) and 3 non-deform bones (root and two eye attachments).
- Separate wrist and ankle bones were removed from the contract because the hand and foot bones already begin at those joints. Add them only if later deformation tests demonstrate a real need.
- Custom bones and their final rest positions/weights remain to be built and validated.

### Mesh/armature coordinate alignment

- MPFB's body mesh and `game_engine` armature use different rest-space origins/scales even though both objects initially have identity transforms.
- The pipeline now derives a uniform armature scale and translation from visible mesh bounds and bone rest bounds, preserves the mesh world transform, and validates the mesh in armature space.
- Blender 5.3 verification passed: uniform scale 0.8118895; translation (0, 0.0268441, 0.6566478); armature-space mesh Z bounds and bone rest Z bounds both measured (-0.80879, 0.84481).
- The alignment is recorded in `runtime-rig-map.json`. The armature object transform must be baked into rest bones before final GLB export.
