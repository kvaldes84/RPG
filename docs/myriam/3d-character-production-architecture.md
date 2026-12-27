# Myriam — Full 3D Character Production Architecture (Blender 5.3)

**Status:** Replacement production specification. Supersedes the 2.5D cutout-puppet plan.
**Target application:** Blender 5.3.x only.
**Runtime target:** Three.js 0.180 browser RPG.
**Character:** Myriam Sheltear, original anime-styled character.

## 1. Corrected production target

Myriam is a genuine, fully volumetric 3D character authored in Blender. The source asset must have readable front, side, rear, and three-quarter forms; real head and facial geometry; body volume; separate clothing/accessory geometry; a deformation-capable armature; facial animation controls; and exportable animation clips.

The browser viewer is a downstream presentation/runtime target. Its previous single textured plane, shallow depth relief, and front-hemisphere camera limits are prototype implementation details, not constraints on Blender authoring.

The existing 52-layer transparent PNG manifest and 38-bone cutout rig are **legacy 2.5D data**. They must not be used as the specification for the 3D model or treated as a final 3D skeleton. Preserve them for historical reference until the new 3D contract and viewer loader are proven; then remove or archive them in a controlled migration.

## 2. Character design lock

Preserve the approved Myriam design without redesign drift:

- Warm light skin; amber slit-pupil eyes; half-lidded smirk; small fang; freckles; beauty mark beneath the left eye.
- Deep ember-red hair fading to gold, layered chin/shoulder cut, short high ponytail, side-swept bangs, face-framing locks, ahoge, gold dove clip.
- Two swept-back garnet horns with gold tips; pointed ears; slim tail with heart-shaped spade tip.
- Cream high-neck long-sleeve inner shirt ending at the natural waist, with the approved modest midriff gap.
- Cropped crimson tunic with gold trim; single right burnt-orange pauldron with Venus emblem; tan belt; dark crimson pleated wrap skirt; cream thigh-highs; dark brown boots; bracers; gold choker and rose-quartz shell pendant; orange-gold waist scarf with long tails.
- Paired copper-steel leaf-shaped daggers with shell guards and dove-wing pommels.
- No cape. Keep approved outfit asymmetry and proportions.

The visual target is hand-crafted, saturated anime character art with deliberate silhouette design, clean stylized forms, controlled highlights, and readable facial expression. It is not a generic realistic human with a toon shader. Do not copy protected franchise characters or assets.

## 3. Production asset architecture

Use a modular, single-character asset with clear ownership and stable names:

1. **Body foundation:** head, neck, torso, pelvis, upper/lower arms, hands/fingers, thighs, calves, feet. Build correct anatomy and silhouette before clothing.
2. **Face:** dedicated facial topology and material regions; separate eye components; eyelid geometry; mouth/jaw geometry; shape keys or equivalent controls for blink, gaze, brow, smile/fang, and combat expressions.
3. **Hair:** scalp/cap foundation plus intentionally shaped hair clumps/locks with volume and layered silhouette. Use meshes/curves where appropriate; avoid flat cards as the primary silhouette. Hair cards may be optional accents only if they improve the final render.
4. **Horns and ears:** independent volumetric meshes, mirrored but not mechanically identical if the approved design indicates asymmetry.
5. **Clothing and armor:** separate garments with thickness, edge treatment, overlap, and correct attachment. Model the cropped shirt/tunic, skirt panels, pauldron, bracers, belt, boots, and scarf as real 3D forms.
6. **Accessories:** pendant, hair clip, pouch, daggers, shell details, and emblems as separate named assets parented to appropriate attachment points.
7. **Secondary forms:** tail, ponytail, and scarf tails receive dedicated deformation chains and collision/overlap planning.

Do not merge all geometry into one undifferentiated mesh. Do not create a forest of untracked primitive objects either. Group by semantic asset part, material, deformation behavior, and export responsibility.

## 4. Modeling and topology workflow

### Blockout and sculpt

- The primary approved Myriam reference sheet states 157 cm. The sheet does not specify whether this includes horn tips. Keep 1.57 m as the approved target height, but do not apply final root scaling until boots, hair, horns, and all geometry are complete and the measurement endpoints are resolved.
- Create front, side, and three-quarter reference views from approved design artwork.
- Block out primary proportions and silhouette using simple volumes.
- Sculpt high-resolution forms only where they add visible value: face, hands, anatomy transitions, hair, and clothing folds.
- The final character must not be assembled from scaled spheres, capsules, cubes, tubes, or other primitive props. Those may be used temporarily for greybox proportion studies, but they are not acceptable final body, face, hair, garment, or accessory geometry.
- Build the visible silhouette from intentionally modeled surfaces and designed mesh forms. The face requires a coherent head shape, cheek/jaw transitions, eyelid volumes, eye sockets, nose bridge/tip, mouth/jaw construction, and readable profile—not facial features floating on a sphere.
- Hair must read as layered, tapered 3D locks with controlled clump rhythm and a designed front/side/rear silhouette. Clothing must have real thickness, seams/trim geometry, and separate overlap where the design requires it.
- Use Blender 5.3 voxel remeshing for sculpt/blockout cleanup when appropriate, not as final deformation topology.

### Retopology

- Build animation-ready topology with deliberate edge flow.
- Prioritize loops around eyes, mouth, jaw, shoulders, elbows, wrists, fingers, hips, knees, ankles, and skirt/garment deformation boundaries.
- Avoid poles and stretched quads at high-deformation zones; keep topology density proportional to silhouette and deformation needs.
- Separate intersecting clothing layers where needed; use hidden overlap to prevent gaps during animation.
- Validate normals, non-manifold edges, duplicate geometry, degenerate faces, scale, and transforms.
- Do not treat automatic QuadriFlow or voxel output as final skin topology without manual review. Blender 5.3's manual explicitly notes automatic remeshing does not produce topology suited to deformation and describes manual retopology as the typical next step.

## 5. Materials, UVs, and anime rendering

- Author UV layouts per logical material/texture set. Keep texel density consistent and avoid unnecessary texture fragmentation.
- Create hand-painted base-color maps for skin, hair, garments, metals, leather, and gems. Use separate masks/maps for controlled highlights, shadow bands, roughness, and material accents where needed.
- Establish a consistent palette and readable value hierarchy. Face and silhouette take priority over micro-detail.
- Use a controllable stylized lighting/shading setup: stepped or ramp-based diffuse response, carefully authored highlights, and restrained rim lighting. Avoid relying on a single post-process effect to create the anime look.
- Treat Blender beauty rendering and glTF runtime shading as two deliberately matched implementations. The glTF material model does not preserve arbitrary Blender node graphs; use a documented Three.js toon-material conversion for skin/hair/cloth, PBR for metal/gem accents, or bake only effects that genuinely need to be static.
- Test the actual exported material in Three.js. Blender-only shader nodes that do not translate to glTF must have an explicit runtime equivalent or be baked to textures.
- Keep a Blender beauty-render material setup separate from the game-export material setup when the shader requirements differ.

## 6. Rig architecture

Build the deform rig only after the body and major clothing topology are stable.

- Root/master, pelvis, spine chain, chest, neck, head, jaw.
- Clavicles, upper arms, forearms, hands, and finger chains. The runtime hand bones begin at the wrist joints; no separate wrist deform bones are required unless later pose tests reveal a deformation defect.
- Thighs, calves, and feet. The runtime foot bones begin at the ankle joints; no separate ankle deform bones are required unless later pose tests reveal a deformation defect.
- Facial controls: eye aim, eyelids/blinks, brows, jaw, mouth shapes, and expression controls. Use shape keys for high-value facial deformations when they export reliably.
- Dedicated chains for ponytail, tail, and both scarf tails.
- Weapon and accessory sockets on hands, hips, and head as appropriate.
- Separate the animator control rig from the runtime skeleton. The runtime skeleton contains weighted deform bones plus required non-deforming bones such as the root and eye attachment/aim bones. Export the complete runtime skeleton; exclude the animator controls, mechanisms, and constraints. Rigify may be evaluated as a starting point, but its generated rig must be reviewed and simplified for the game export contract.
- Reject the MPFB 163-bone `default` preset: Blender 5.3 inspection found anatomically inconsistent generated neck/jaw positions.
- Use the MPFB 53-bone `game_engine` rig as the main body/authoring foundation. Its Root bone is non-deforming, with its weights transferred to pelvis.
- The verified runtime weight pass retains the strongest four bone influences per vertex and renormalizes them. It preserves 100% vertex coverage and a zero measured weight-sum error.
- The runtime target is 69 bones: 66 deform bones (52 body-base bones plus 14 custom jaw/pony/tail/scarf bones) and 3 non-deform bones (root and two eye attachments). The custom bones still need final geometry, rest positions, weights, and pose validation.
- The base pipeline fits the armature rest-space to the mesh while preserving the mesh world transform; this passed Blender 5.3 rest-bounds validation.
- Bake the measured armature object transform into rest bones before final GLB export.
- Validate deformation at joint extremes, not only in the bind pose.
- Preserve stable semantic bone names and a versioned rig schema. Never rely on Blender-generated bone indices as stable runtime IDs.

## 7. Animation and validation

Required initial animation coverage:

- Idle loop with subtle breathing, weight shift, hair/tail/scarf secondary motion.
- Blink and expression changes.
- Combat-ready stance and return to idle.
- At least one representative dagger attack with anticipation, contact, follow-through, and recovery.
- Hit reaction and stagger.
- Victory/pose.
- Transition tests between clips, including interruption/crossfade behavior.

For each deformation-critical joint, create pose tests for expected extremes. Inspect shoulder volume, elbow/knee collapse, wrist/ankle twists, skirt clipping, hair intersections, tail/scarf intersections, face deformation, and weapon grip. A successful export alone is not proof of acceptable deformation.

## 8. Export and Three.js integration

- Export GLB/glTF from Blender using the Blender 5.3-supported glTF exporter.
- Lock the coordinate conversion: Blender authoring is Z-up with the character facing -Y; the glTF exporter converts to Y-up with runtime forward +Z. Keep units in meters and origin at ground center. Validate orientation with front/side/back test exports before modeling is considered scale-locked.
- Prefer GLB for the packaged runtime character unless a concrete reason requires separate files.
- Export only intended meshes, armature, materials, and animation clips. Exclude sculpt sources, control rigs, reference objects, cameras, lights, and toolkit collections from the game asset.
- Validate the exported file by loading it with Three.js 0.180's GLTFLoader in the actual viewer.
- Test skinning, material appearance, texture color space, alpha behavior, root motion policy, animation names, and memory disposal in the browser.
- Keep Blender source .blend and export artifacts separate. The .blend remains the editable source of truth; GLB is a generated deliverable.

## 9. Blender 5.3 toolkit requirements

The extension is an operator/workflow layer, not a substitute for Blender. Keep the core pipeline modular and testable.

Required capabilities, delivered incrementally:

1. **Project bootstrap:** create a new versioned .blend source file, scene collections, unit settings, render setup, reference cameras, and asset metadata without destroying user data.
2. **Design/reference manager:** load and align approved front/side/back/three-quarter references with calibrated scale and opacity.
3. **Character structure:** create and validate semantic collections, object naming, material slots, and asset-part metadata.
4. **Rig tools:** build/import the deform skeleton, validate hierarchy, generate weight diagnostics, and run pose-test actions.
5. **Material/texture tools:** validate UVs, image paths, texture dimensions, color spaces, and export compatibility.
6. **Animation tools:** validate required clips, frame ranges, action naming, and transitions.
7. **Export tools:** preflight all data, export to a staging path, re-import the result, validate expected contents, and only then promote it to the release path.
8. **Recovery:** versioned backups, non-destructive operations, idempotency, clear reports, and rollback for failed automated operations.

The add-on must use Blender 5.3's extension manifest and packaging/validation commands. CI must run Blender 5.3 itself in background mode to validate/build the extension and execute smoke tests; TOML parsing and Python compilation alone are insufficient.

## 10. Changes required by the corrected 3D target

- Replace the cutout-layer manifest and 38-bone 2D rig as the production source contract with a full 3D mesh, material, skeleton, facial-shape, animation, and GLB contract. Keep the old files only as migration history until the viewer has been replaced.
- Do not reuse the abandoned procedural primitive assembly in `src/character.js` as the production model. It is not the approved character asset and is not the basis for Blender modeling.
- Keep the current browser cutout viewer operational while the Blender source is developed. The 3D viewer migration is a separate gate after the first real GLB exists.
- Create a genuine editable `.blend` project scaffold first; then model the character as art-directed 3D geometry. The scaffold is not the character and must not be presented as such.

## 11. Opportunities

- Use Blender's native sculpt, retopology, UV, texture-paint, armature, shape-key, and animation systems rather than inventing parallel tools.
- Automate repeatable setup, naming, validation, export, and regression checks while leaving artistic decisions reviewable.
- Build reusable stylized-character materials and reusable rig modules for future RPG characters.
- Design the character asset contract so later alternate outfits, awakened forms, weapon swaps, expressions, and animation additions do not require rewriting the loader.
- Generate low-cost LODs and texture variants only after the hero model is approved; do not optimize away silhouette or face quality prematurely.
- Keep source geometry and high-resolution sculpt separate from optimized game meshes.

## 12. Risks and mitigations

| Risk | Mitigation |
|---|---|
| A procedural script creates a technically valid but visually generic character | Use approved references, staged art reviews, silhouette/face gates, and human visual approval; scripts automate setup and validation, not taste. |
| Sculpt topology deforms poorly | Manual retopology and pose-based deformation tests. |
| Hair/clothing/accessories clip in combat | Plan overlap and dedicated deformation; test representative poses and motion. |
| Blender materials do not match Three.js | Maintain export material rules and test GLB in the actual runtime early. |
| Rig becomes overcomplicated | Separate animator controls from a minimal, stable deform skeleton; version names and contracts. |
| Asset pipeline corrupts user work | Non-destructive collections, explicit ownership, backups, staging exports, rollback. |
| Large textures or excessive geometry hurt browser performance | Profile actual devices; use measured LODs, texture budgets, compression, and sensible draw-call grouping after quality is established. |
| Blender version/API drift breaks the toolkit | Pin CI and documentation to Blender 5.3.x; add runtime smoke tests and explicit version gates. |
| Browser viewer remains coupled to old cutout assumptions | Replace the loader and presentation in a separate migration after a validated GLB exists. |

## 13. Milestones and gates

### M0 — Repository and contract reset
- Mark 2.5D viewer and cutout manifest as legacy.
- Define the 3D asset contract, scale, axes, origin, rig naming, material and clip naming.
- Audit the existing Three.js runtime and isolate reusable generic rig utilities.
- Gate: no 2.5D assumptions remain in the new production specification.

### M1 — Blender 5.3 pipeline foundation
- Build an installable Blender 5.3 extension and a genuine .blend project bootstrap.
- Run Blender 5.3 headless CI for manifest validation, extension build, import/registration smoke tests, and scene bootstrap tests.
- Gate: reproducible .blend starter project and automated runtime tests.

### M2 — 3D design blockout
- Generate a full-volume base mesh from pinned MPFB 2.0.18 CC0 topology, apply restrained stylization targets, and create a facial/body authoring rig.
- Sculpt Myriam-specific anime proportions on the base topology; do not accept generic human proportions or disconnected tube-like anatomy as final.
- Build original 3D hair clumps, layered clothing, horns, tail, daggers, and accessories as full-volume geometry.
- Inspect front, side, rear, and three-quarter views. Keep canonical scale unlocked until the approved reference is measured.
- Gate: recognizable Myriam silhouette and approved proportions before surface detailing.
- Current status: MPFB integration and Blender 5.3 runtime validation are the next implementation milestone.

### M3 — Hero modeling and retopology
- Sculpt/model approved forms; create animation-ready retopology.
- Gate: topology, silhouette, and deformation readiness audit.

### M4 — UVs and stylized materials
- Create UVs, hand-painted textures, and matched Blender/Three.js shading.
- Gate: rendered beauty views and runtime material parity.

### M5 — Rig and animation
- Build deform rig, controls, weights, facial shapes, and secondary-motion chains.
- Gate: pose tests and required animation clips pass.

### M6 — GLB and runtime integration
- Export, re-import, load in Three.js, and validate animation/material/performance.
- Gate: user visual verification of the real 3D model in the viewer.


## 14. Blender 5.3 implementation audit

The following Blender 5.3-specific behaviors are treated as implementation constraints, not assumptions:

- **Extension packaging:** the manifest is validated and the ZIP is built with Blender's own `--command extension validate` and `--command extension build`. The manifest tagline must be no more than 64 characters. The ZIP must contain the manifest and add-on files at the expected package root.
- **RNA properties:** add-on property annotations must be evaluated by Python at class-definition time. Avoid postponed/stringified annotations on classes that declare `bpy.props` properties.
- **Headless runtime checks:** CI must run the pinned Blender 5.3 executable, import/register/unregister the extension, create a starter scene, save a `.blend`, reopen it, and verify expected data. Pure Python tests cannot validate `bpy`, RNA registration, operators, or exporter behavior.
- **Render-engine identifiers:** use enum values exposed by the actual Blender 5.3 runtime. The pinned 5.3 build exposes `BLENDER_EEVEE`; do not copy `BLENDER_EEVEE_NEXT` from assumptions about other releases.
- **Retopology:** Blender's 5.3 manual says automatic remeshing is not a final solution for deformation topology. Voxel remesh is a sculpt/blockout tool; retopology must follow the intended deformation flow and be inspected manually.
- **Shape-key sequencing:** finalize facial mesh topology before creating facial shape keys. Blender's 5.3 manual explains that shape keys store positions for the existing topology; vertex additions/deletions affect every key.
- **Shape keys:** use relative shape keys for facial expressions and corrective deformations. Finalize mesh topology before authoring shape keys because vertex additions/deletions change the topology on which the keys depend.
- **glTF animation:** Blender 5.3's exporter supports pose-bone and shape-key animation, but only supported transform/shape-key channels are exported. Each game animation must be explicitly organized as an exportable Action/NLA track. Export settings must include shape keys and animation, reset pose/shape-key state between actions where needed, and sample animation when unsampled curves could produce incorrect results.
- **Skinning:** use a tested four-influence export budget per vertex unless the actual Three.js target demonstrates a justified need for eight. Do not export every influence indiscriminately.
- **Runtime skeleton:** do not enable Blender's “Export Deformation Bones only” filter for this character, because the root and eye attachment/aim bones are required even though they do not carry skin weights. Export the complete game skeleton and keep animator controls in a separate armature/rig collection excluded from GLB. Verify the exported hierarchy and animation after re-import and in Three.js.

These constraints are grounded in the Blender 5.3 extension, retopology, shape-key, armature, and glTF documentation. They do not remove the need for actual runtime and visual testing.

## 15. Definition of done

Myriam is not considered a production 3D character until all of the following are true:

- A genuine volumetric Blender 5.3 source model exists and is editable.
- Approved design details and proportions are preserved.
- Topology is suitable for the intended deformations.
- UVs and stylized textures/materials are complete.
- A working deform rig and facial controls exist.
- Required animation clips work and pass deformation review.
- GLB export re-imports cleanly and loads in Three.js 0.180.
- Runtime materials and animations visually match the approved Blender presentation closely enough for the game.
- Performance is measured and acceptable on target desktop/mobile devices.
- Source, export, documentation, and automated validation are versioned and reproducible.

A Blender extension installing successfully, a rendered static pose, or a green CI job is only an intermediate milestone.
