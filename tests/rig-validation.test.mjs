import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { validateRigDefinition, validateSkinGeometry } from '../src/rig/rig-validation.js';

const validRig = () => ({
  bones: [
    { name: 'root', parent: null, position: [0, 0, 0] },
    { name: 'spine', parent: 'root', position: [0, 1, 0] },
    { name: 'head', parent: 'spine', position: [0, 1, 0] }
  ]
});

function geometry(indices, weights, options = {}) {
  const makeAttribute = (values, normalized = false) => ({
    itemSize: 4,
    count: values.length,
    normalized,
    getComponent(vertex, component) { return values[vertex][component]; },
    setComponent(vertex, component, value) { values[vertex][component] = value; },
    get values() { return values; }
  });
  const indexAttribute = makeAttribute(indices, options.normalizedIndices ?? false);
  const weightAttribute = makeAttribute(weights);
  return {
    getAttribute(name) {
      return name === 'skinIndex' ? indexAttribute : name === 'skinWeight' ? weightAttribute : null;
    },
    indexAttribute,
    weightAttribute
  };
}

test('registered Myriam rig has one valid, ordered hierarchy', () => {
  const rig = JSON.parse(readFileSync(new URL('../data/characters/myriam/rig.json', import.meta.url)));
  assert.equal(validateRigDefinition(rig), true);
});

test('rejects duplicate bone names', () => {
  const rig = validRig();
  rig.bones.push({ name: 'head', parent: 'root' });
  assert.throws(() => validateRigDefinition(rig), /Duplicate bone name/);
});

test('rejects child declared before its parent', () => {
  const rig = validRig();
  rig.bones = [rig.bones[0], rig.bones[2], rig.bones[1]];
  assert.throws(() => validateRigDefinition(rig), /parent must precede child/);
});

test('rejects disconnected multiple roots', () => {
  const rig = validRig();
  rig.bones[2].parent = null;
  assert.throws(() => validateRigDefinition(rig), /exactly one root/);
});

test('rejects malformed bone positions', () => {
  const rig = validRig();
  rig.bones[1].position = [0, NaN, 0];
  assert.throws(() => validateRigDefinition(rig), /Invalid local position/);
});

test('normalizes skin weights by arithmetic sum for linear blend skinning', () => {
  const mesh = geometry([[0, 1, 0, 0]], [[0.25, 0.25, 0, 0]]);
  assert.equal(validateSkinGeometry(mesh, 2), true);
  assert.deepEqual(mesh.weightAttribute.values[0], [0.5, 0.5, 0, 0]);
  assert.equal(mesh.weightAttribute.needsUpdate, true);
});

test('does not use Three.js Euclidean normalizeSkinWeights shortcut', () => {
  const mesh = geometry([[0, 1, 0, 0]], [[0.2, 0.2, 0, 0]]);
  validateSkinGeometry(mesh, 2);
  const sum = mesh.weightAttribute.values[0].reduce((total, weight) => total + weight, 0);
  assert.equal(sum, 1);
});

test('rejects normalized bone-index attributes', () => {
  const mesh = geometry([[0, 1, 0, 0]], [[1, 0, 0, 0]], { normalizedIndices: true });
  assert.throws(() => validateSkinGeometry(mesh, 2), /unnormalized integer values/);
});

test('rejects fractional and out-of-range bone indices', () => {
  assert.throws(() => validateSkinGeometry(geometry([[0.5, 0, 0, 0]], [[1, 0, 0, 0]]), 2), /index must be an integer/);
  assert.throws(() => validateSkinGeometry(geometry([[2, 0, 0, 0]], [[1, 0, 0, 0]]), 2), /index must be an integer/);
});

test('rejects negative, non-finite, and zero-sum skin weights', () => {
  assert.throws(() => validateSkinGeometry(geometry([[0, 0, 0, 0]], [[-1, 0, 0, 0]]), 1), /non-negative/);
  assert.throws(() => validateSkinGeometry(geometry([[0, 0, 0, 0]], [[0, 0, 0, 0]]), 1), /no bone influence/);
  assert.throws(() => validateSkinGeometry(geometry([[0, 0, 0, 0]], [[NaN, 0, 0, 0]]), 1), /non-negative/);
});
