import * as THREE from 'three';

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
      mesh.bind(skeleton);
      root.add(mesh);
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
    update(deltaSeconds) { mixer.update(Math.max(0, Math.min(deltaSeconds, 0.1))); }
  };
}

export function validateRigDefinition(definition) {
  if (!definition || typeof definition !== 'object') throw new TypeError('Rig definition must be an object');
  if (!Array.isArray(definition.bones) || definition.bones.length === 0) throw new Error('Rig must define at least one bone');
  const names = new Set();
  for (const bone of definition.bones) {
    if (!bone || typeof bone.name !== 'string' || !bone.name.trim()) throw new Error('Every bone requires a name');
    if (names.has(bone.name)) throw new Error(`Duplicate bone name: ${bone.name}`);
    names.add(bone.name);
    if (bone.parent && !definition.bones.some(candidate => candidate.name === bone.parent)) throw new Error(`Missing parent bone: ${bone.parent}`);
    if (bone.parent === bone.name) throw new Error(`Bone cannot parent itself: ${bone.name}`);
    if (bone.position && (bone.position.length !== 3 || !bone.position.every(Number.isFinite))) throw new Error(`Invalid local position: ${bone.name}`);
  }
  for (const bone of definition.bones) {
    let current = bone;
    const chain = new Set();
    while (current?.parent) {
      if (chain.has(current.name)) throw new Error(`Bone hierarchy cycle at: ${current.name}`);
      chain.add(current.name);
      current = definition.bones.find(candidate => candidate.name === current.parent);
    }
  }
  return true;
}

export function validateSkinGeometry(geometry, boneCount) {
  const indices = geometry?.getAttribute?.('skinIndex');
  const weights = geometry?.getAttribute?.('skinWeight');
  if (!indices || !weights) throw new Error('Skinned geometry requires skinIndex and skinWeight attributes');
  if (indices.itemSize !== 4 || weights.itemSize !== 4 || indices.count !== weights.count) throw new Error('Skin attributes must be matching four-component vertex attributes');
  for (let vertex = 0; vertex < indices.count; vertex++) {
    let totalWeight = 0;
    for (let component = 0; component < 4; component++) {
      const index = indices.getComponent(vertex, component);
      const weight = weights.getComponent(vertex, component);
      if (!Number.isFinite(index) || index < 0 || index >= boneCount) throw new Error(`Skin index out of range at vertex ${vertex}`);
      if (!Number.isFinite(weight) || weight < 0) throw new Error(`Invalid skin weight at vertex ${vertex}`);
      totalWeight += weight;
    }
    if (totalWeight <= 1e-6) throw new Error(`Vertex ${vertex} has no bone influence`);
  }
  geometry.normalizeSkinWeights();
  return true;
}
