const isFiniteVector3 = value =>
  Array.isArray(value) && value.length === 3 && value.every(Number.isFinite);

export function validateRigDefinition(definition) {
  if (!definition || typeof definition !== 'object' || Array.isArray(definition)) {
    throw new TypeError('Rig definition must be an object');
  }
  if (!Array.isArray(definition.bones) || definition.bones.length === 0) {
    throw new Error('Rig must define at least one bone');
  }

  const names = new Set();
  const roots = [];
  for (let index = 0; index < definition.bones.length; index++) {
    const bone = definition.bones[index];
    if (!bone || typeof bone.name !== 'string' || !bone.name.trim()) {
      throw new Error('Every bone requires a non-empty name');
    }
    if (names.has(bone.name)) throw new Error(`Duplicate bone name: ${bone.name}`);
    names.add(bone.name);

    if (bone.parent == null) {
      roots.push(bone);
    } else {
      if (typeof bone.parent !== 'string' || !bone.parent.trim()) {
        throw new Error(`Invalid parent name: ${bone.name}`);
      }
      if (bone.parent === bone.name) throw new Error(`Bone cannot parent itself: ${bone.name}`);
      if (!names.has(bone.parent)) {
        const existsLater = definition.bones.slice(index + 1).some(candidate => candidate?.name === bone.parent);
        if (existsLater) throw new Error(`Bone parent must precede child: ${bone.name} -> ${bone.parent}`);
        throw new Error(`Missing parent bone: ${bone.parent}`);
      }
    }

    if (bone.position !== undefined && !isFiniteVector3(bone.position)) {
      throw new Error(`Invalid local position: ${bone.name}`);
    }
  }
  if (roots.length !== 1) throw new Error(`Rig must have exactly one root bone; found ${roots.length}`);

  const byName = new Map(definition.bones.map(bone => [bone.name, bone]));
  for (const bone of definition.bones) {
    const visited = new Set([bone.name]);
    let parentName = bone.parent;
    while (parentName != null) {
      if (visited.has(parentName)) throw new Error(`Bone hierarchy cycle at: ${parentName}`);
      visited.add(parentName);
      const parent = byName.get(parentName);
      if (!parent) throw new Error(`Missing parent bone: ${parentName}`);
      parentName = parent.parent;
    }
  }
  return true;
}

export function validateSkinGeometry(geometry, boneCount) {
  if (!Number.isInteger(boneCount) || boneCount < 1) {
    throw new Error('Bone count must be a positive integer');
  }
  if (!geometry || typeof geometry.getAttribute !== 'function') {
    throw new TypeError('Skinned geometry must be a BufferGeometry');
  }

  const indices = geometry.getAttribute('skinIndex');
  const weights = geometry.getAttribute('skinWeight');
  if (!indices || !weights) throw new Error('Skinned geometry requires skinIndex and skinWeight attributes');
  if (indices.itemSize !== 4 || weights.itemSize !== 4 ||
      indices.count < 1 || indices.count !== weights.count ||
      typeof indices.getComponent !== 'function' ||
      typeof weights.getComponent !== 'function' ||
      typeof weights.setComponent !== 'function') {
    throw new Error('Skin attributes must be matching, writable four-component vertex attributes');
  }
  if (indices.normalized) throw new Error('Skin indices must use unnormalized integer values');

  // Three.js normalizeSkinWeights() uses Euclidean vector normalization.
  // Linear blend skinning requires weights whose arithmetic sum is 1 instead.
  // Normalize each vertex explicitly by its sum to preserve that invariant.
  for (let vertex = 0; vertex < indices.count; vertex++) {
    let totalWeight = 0;
    const vertexWeights = [];
    for (let component = 0; component < 4; component++) {
      const index = indices.getComponent(vertex, component);
      const weight = weights.getComponent(vertex, component);
      if (!Number.isInteger(index) || index < 0 || index >= boneCount) {
        throw new Error(`Skin index must be an integer within the skeleton at vertex ${vertex}`);
      }
      if (!Number.isFinite(weight) || weight < 0) {
        throw new Error(`Skin weight must be finite and non-negative at vertex ${vertex}`);
      }
      vertexWeights.push(weight);
      totalWeight += weight;
    }
    if (!Number.isFinite(totalWeight) || totalWeight <= 1e-6) {
      throw new Error(`Vertex ${vertex} has no bone influence`);
    }
    for (let component = 0; component < 4; component++) {
      weights.setComponent(vertex, component, vertexWeights[component] / totalWeight);
    }
  }
  weights.needsUpdate = true;
  return true;
}
