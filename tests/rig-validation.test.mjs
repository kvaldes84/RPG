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

function geometry(indices, weights) {
  const attribute = values => ({
    itemSize: 4,
    count: values.length,
    getComponent(vertex, component) { return values[vertex][component]; }
  });
  return {
    normalized: false,
    getAttribute(name) { return name === 'skinIndex' ? attribute(indices) : name === 'skinWeight' ? attribute(weights) : null; },
    normalizeSkinWeights() { this.normalized = true; }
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

test('accepts valid four-influence skin data and normalizes it', () => {
  const mesh = geometry([[0, 1, 0, 0]], [[0.25, 0.25, 0, 0]]);
  assert.equal(validateSkinGeometry(mesh, 2), true);
  assert.equal(mesh.normalized, true);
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
