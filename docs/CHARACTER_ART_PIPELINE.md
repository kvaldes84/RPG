> **LEGACY DOCUMENT — NOT THE CURRENT PRODUCTION PLAN.** This document describes the abandoned 2.5D cutout-puppet approach. The corrected production target is a fully volumetric Blender 5.3 character. Do not use the layer manifest, 38-bone cutout rig, or 2.5D workflow below as the Myriam production specification. See [Myriam Full 3D Character Production Architecture](myriam/3d-character-production-architecture.md).

# Production 2.5D Character Art and Rig Pipeline

## Decision

Keep the RPG's Three.js runtime. Use a hybrid 2.5D character: individually painted anime parts, true skeletal deformation meshes for bendable regions, and rigid attachments for hard-surface pieces. Environments and combat presentation remain fully 3D. Do not migrate the game engine to solve a character-art problem.

The current composite WebP remains a visual reference only. It is not a source from which production-quality separated parts can be recovered automatically.

## Required art deliverables

All parts share one canonical canvas size, origin, pixel density, character scale, and registration grid. Export transparent PNG layers with lossless alpha. Deliver both the neutral presentation sheet and a symmetric A-pose sheet. The A-pose is the rig bind pose; do not use a stylized asymmetric pose as the bind pose.

### Layer groups

1. Rear silhouette: rear hair mass, ponytail base, ears, horns, tail, rear scarf tails.
2. Body base: head, neck, torso, pelvis, upper/lower arms, hands, fingers, thighs, calves, feet. Paint anatomy beneath clothing and beyond joint seams.
3. Clothing and armor: a shortened cream high-neck inner shirt ending at the natural waist (exposing a modest midriff gap above the belt), with its original long sleeves and fingerless-glove construction; cropped crimson tunic with gold trim and shell clasp; separate pauldron, bracers, skirt front/back panels, belt, pouch, boots, choker, pendant, scarf knot and tails. The shorter hem is the only approved clothing change; retain the established design, colors, motifs, accessories, and silhouette everywhere else.
4. Face: eye whites/irises/pupils/highlights, upper/lower lids, brows, mouth variants, fang, freckles, beauty mark. Eye and mouth artwork stays separate for expressions.
5. Hair: rear mass, side locks, bangs, ponytail, ponytail tips; each lock overlaps beneath its parent mass.
6. Weapons and ornaments: daggers, sheaths, shell clasp, Venus emblems, hair clip, boot fittings. Rigid objects attach to hand/hip bones rather than being painted into limb art.

### Minimum overlap rules

- Upper-arm art extends beneath pauldron/sleeve and at least 15% of adjacent forearm length.
- Forearm art extends beneath upper-arm sleeve and wrist/bracer.
- Thigh art extends beneath skirt and knee seam; calf art extends beneath knee and boot.
- Hair locks extend beneath rear hair mass; ponytail base is hidden beneath its attachment.
- Tail segments overlap by at least 20% of segment length; tail tip is a dedicated attachment.
- Scarf tails are independent deformable meshes with at least three control bones per tail.
- Daggers, shell clasp, buckles, and armor plates are rigid attachments; do not skin them like cloth.

These are initial authoring tolerances. Validate final overlap at extreme animation poses.

## Character design lock\n\nMyriam's established character brief is the source of truth for all visual decisions. The only requested revision is shortening the cream inner shirt so its hem ends at the natural waist and leaves a modest midriff gap above the belt. Keep the high neckline, full-length sleeves, crimson cropped tunic, one-sided pauldron, split skirt, thigh-highs, boots, daggers, tail, hair, horns, ornaments, and original palette unchanged. Do not reinterpret or redesign these elements during asset separation.\n\n## Rig contract

The Myriam skeleton definition lives in data/characters/myriam/rig.json. Bone names are stable API identifiers; renaming requires migration. The hierarchy covers body articulation and secondary motion for tail, ponytail, and scarf tails.

- Deformable meshes: torso, upper/lower arms, hands where needed, pelvis/skirt panels, thighs, calves, hair locks, tail, scarf tails.
- Rigid attachments: horns, pauldron, bracers, boots, daggers, belt hardware, clasp, ornaments.
- Facial animation: independent eye/lid/brow/mouth attachments with named expression sets. Blink and mouth-shape changes must not depend on head texture replacement.
- Skin weights: four influences per vertex maximum in the current runtime contract; normalized weights; no zero-influence vertices; every index resolves to the skeleton. The importer normalizes weights by their arithmetic sum (not Three.js's Euclidean `normalizeSkinWeights()` helper), so each vertex's four influences sum to 1 for linear blend skinning.
- Joint corrections: corrective artwork/mesh shapes for shoulder, elbow, wrist, hip, and knee extremes. Weights alone cannot preserve anime line art at extreme bends.

## Runtime implementation

src/rig/character-rig.js builds a real Three.js Skeleton from the data definition, supports SkinnedMesh binding, bone-attached art slots, and animation clips through AnimationMixer. It does not synthesize character geometry or pretend the composite art is rigged. Skinned meshes are parented under the character root and the hierarchy's world transforms are refreshed before binding so inverse bind matrices are calculated in the correct space, including when the character root is transformed.

The future exporter emits rig JSON, skinned mesh geometry with skinIndex and skinWeight, transparent texture atlases, attachment metadata (bone, local transform, draw order), and named animation clips.

## Animation acceptance gates

1. Bind pose: all parts align with the approved A-pose; no gaps at rest.
2. Deformation: test shoulder raise, elbow 0–140 degrees, wrist plus/minus 45 degrees, hip 0–110 degrees, knee 0–140 degrees; no tearing, collapsing, or empty seams.
3. Secondary motion: tail, ponytail, and both scarf tails lag and settle independently without uncontrolled oscillation.
4. Face: blink, eye direction, neutral/smirk/surprised/hurt mouth and brow combinations work independently.
5. Combat: both dagger grips stay aligned through idle, attack, hit reaction, and victory poses.
6. Runtime: deterministic animation state selection, bounded delta time, no per-frame geometry allocation, acceptable mobile GPU/texture budgets.
7. Camera: approved front and limited three-quarter views only until additional painted angle assets exist. No 360-degree claim.

## No-cost toolchain

- Krita: layered painting and transparent PNG export.
- Blender: optional mesh cleanup, UVs, and inspection; not required for the first cutout workflow.
- Three.js: project runtime, skeleton, skinning, attachments, and animation playback.
- Custom project scripts: manifest validation and export checks.

Spine is a mature commercial option, but it is not a dependency because this project requires a no-cost pipeline. Godot's 2D skeleton system is capable, but introducing a second engine into this Three.js project would add avoidable integration cost. The custom runtime is selected; a visual authoring editor is a later deliverable, not a claim that painting and weighting are automated today.

## Production honesty

The current viewer still displays one composite image when that asset is supplied. This stage adds the reusable skeletal runtime and character rig contract. Myriam is not animation-ready until separated artwork, weighted meshes, expressions, and tested animation clips exist.


## Registered art manifest and export validation

The machine-readable layer contract is `data/characters/myriam/art-manifest.json`. It defines every required independent part, stable layer ID, target bone, deformation/rigid-attachment type, deterministic draw order, and export path. It is the source used by the validator; do not rename IDs casually because the runtime/exporter will depend on them.

### Krita authoring rules

- Create one master Krita document at 2048 × 3072 px, transparent background, in the symmetric A-pose. Keep every component in its own named layer/group matching the manifest ID.
- Each exported component PNG must retain the exact full-canvas dimensions and origin. Never crop individual exports to their visible bounds; registration must remain pixel-identical.
- Export 8-bit RGBA PNG with straight (not premultiplied) alpha. Keep editable source layers in the Krita document; PNGs are runtime exports, not the source of truth.
- Paint anatomy and garment/secondary-art overlap under neighboring parts. A layer must not terminate exactly at a joint or occlusion boundary.
- Rigid objects (horns, armor, bracers, boots, belt hardware, daggers, ornaments) remain separate and attach to their named bone. Bendable areas are authored for mesh deformation and corrective shapes.
- Face elements remain independently editable. Eye/lid/brow/mouth expression variants will be added as named assets after the neutral face passes registration review.

### Validation commands

- `npm run check` validates JavaScript syntax, the skeletal/runtime contract, the art manifest, and existing viewer checks. It does not pretend missing artwork exists.
- `npm run check:art` performs strict export validation. It fails until every required layer PNG exists under `assets/characters/myriam/layers/`, has the canonical canvas size, and contains an explicit alpha channel.

The manifest currently defines 52 required layers. This is an art-production contract, not a claim that those images have already been painted or weighted.
