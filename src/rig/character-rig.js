import * as THREE from 'three';
import { validateRigDefinition, validateSkinGeometry } from './rig-validation.js';

export { validateRigDefinition, validateSkinGeometry };

export function createCharacterRig(definition) {
  validateRigDefinition(definition);
  const root = new THREE.Group();
  root.name = definition.name || 'CharacterRig';
  const bones = new Map();

  for (const spec of definition.bones) {
    const bone = new THREE.Bone();
    bone.name = spec.name;
    bone.position.fromArray(spec.position || [0, 0, 0]);
    bones.set(spec.name, bone);
    const parent = spec.parent ? bones.get(spec.parent) : root;
    if (!parent) throw new Error(`Bone parent must precede child: ${spec.name} -> ${spec.parent}`);
    parent.add(bone);
  }

  root.updateMatrixWorld(true);
  const skeleton = new THREE.Skeleton([...bones.values()]);
  skeleton.calculateInverses();
  const mixer = new THREE.AnimationMixer(root);

  return {
    root, bones, skeleton, mixer, clips: new Map(),
    attach(name, object, options = {}) {
      const bone = bones.get(options.bone);
      if (!bone) throw new Error(`Unknown attachment bone: ${options.bone}`);
      object.name = name;
      object.userData.characterSlot = options.slot || name;
      object.renderOrder = Number.isFinite(options.renderOrder) ? options.renderOrder : 0;
      bone.add(object);
      return object;
    },
    addSkinnedMesh(name, geometry, material, options = {}) {
      validateSkinGeometry(geometry, skeleton.bones.length);
      const mesh = new THREE.SkinnedMesh(geometry, material);
      mesh.name = name;
      mesh.frustumCulled = options.frustumCulled ?? true;

      // Bind only after the mesh is parented and the complete hierarchy has
      // current world matrices. This keeps inverse bind matrices correct when
      // the character root has a non-identity transform.
      root.add(mesh);
      root.updateMatrixWorld(true);
      mesh.bind(skeleton);
      skeleton.update();
      return mesh;
    },
    addClip(clip) {
      if (!(clip instanceof THREE.AnimationClip)) throw new TypeError('Expected a THREE.AnimationClip');
      this.clips.set(clip.name, clip);
      return clip;
    },
    play(name, options = {}) {
      const clip = this.clips.get(name);
      if (!clip) throw new Error(`Unknown animation clip: ${name}`);
      const action = mixer.clipAction(clip);
      action.reset();
      action.setLoop(options.loop === false ? THREE.LoopOnce : THREE.LoopRepeat, options.loop === false ? 1 : Infinity);
      action.clampWhenFinished = options.loop === false;
      action.fadeIn(options.fadeIn ?? 0.15);
      action.play();
      return action;
    },
    update(deltaSeconds) {
      if (!Number.isFinite(deltaSeconds)) return;
      mixer.update(Math.max(0, Math.min(deltaSeconds, 0.1)));
    }
  };
}
