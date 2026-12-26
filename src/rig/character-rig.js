import * as THREE from 'three';
import { validateRigDefinition, validateSkinGeometry } from './rig-validation.js';

export { validateRigDefinition, validateSkinGeometry };

export function createCharacterRig(definition) {
  validateRigDefinition(definition);
  const root = new THREE.Group();
  root.name = definition.name || 'CharacterRig';
  const bones = new Map();
  const attachments = new Map();
  const meshes = new Set();
  const clips = new Map();
  const actions = new Map();
  let disposed = false;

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

  function assertActive() {
    if (disposed) throw new Error('Character rig has been disposed');
  }

  return {
    root, bones, skeleton, mixer, clips,
    attach(name, object, options = {}) {
      assertActive();
      if (typeof name !== 'string' || !name.trim()) throw new TypeError('Attachment name must be non-empty');
      if (!(object instanceof THREE.Object3D)) throw new TypeError('Attachment must be a THREE.Object3D');
      if (attachments.has(name)) throw new Error(`Duplicate attachment name: ${name}`);
      const bone = bones.get(options.bone);
      if (!bone) throw new Error(`Unknown attachment bone: ${options.bone}`);
      object.name = name;
      object.userData.characterSlot = options.slot || name;
      object.renderOrder = Number.isFinite(options.renderOrder) ? options.renderOrder : 0;
      bone.add(object);
      attachments.set(name, object);
      return object;
    },
    addSkinnedMesh(name, geometry, material, options = {}) {
      assertActive();
      if (typeof name !== 'string' || !name.trim()) throw new TypeError('Mesh name must be non-empty');
      if (attachments.has(name) || meshes.has(name)) throw new Error(`Duplicate character object name: ${name}`);
      validateSkinGeometry(geometry, skeleton.bones.length);
      const mesh = new THREE.SkinnedMesh(geometry, material);
      mesh.name = name;
      mesh.frustumCulled = options.frustumCulled ?? true;
      root.add(mesh);
      root.updateMatrixWorld(true);
      mesh.bind(skeleton);
      skeleton.update();
      meshes.add(name);
      return mesh;
    },
    addClip(clip) {
      assertActive();
      if (!(clip instanceof THREE.AnimationClip)) throw new TypeError('Expected a THREE.AnimationClip');
      if (!clip.name || !clip.name.trim()) throw new Error('Animation clips require a non-empty name');
      if (clips.has(clip.name)) throw new Error(`Duplicate animation clip: ${clip.name}`);
      clips.set(clip.name, clip);
      return clip;
    },
    play(name, options = {}) {
      assertActive();
      const clip = clips.get(name);
      if (!clip) throw new Error(`Unknown animation clip: ${name}`);
      const previous = actions.get(name);
      if (previous) previous.stop();
      const action = mixer.clipAction(clip);
      action.reset();
      action.setLoop(options.loop === false ? THREE.LoopOnce : THREE.LoopRepeat, options.loop === false ? 1 : Infinity);
      action.clampWhenFinished = options.loop === false;
      action.fadeIn(Math.max(0, options.fadeIn ?? 0.15));
      action.play();
      actions.set(name, action);
      return action;
    },
    update(deltaSeconds) {
      if (disposed || !Number.isFinite(deltaSeconds)) return;
      mixer.update(Math.max(0, Math.min(deltaSeconds, 0.1)));
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      mixer.stopAllAction();
      mixer.uncacheRoot(root);
      for (const object of attachments.values()) object.removeFromParent();
      for (const child of [...root.children]) child.removeFromParent();
      attachments.clear();
      meshes.clear();
      actions.clear();
      clips.clear();
      skeleton.dispose();
    }
  };
}
