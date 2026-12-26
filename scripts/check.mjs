import { readFileSync, existsSync } from 'node:fs';
import assert from 'node:assert/strict';

const main = readFileSync('src/main.js', 'utf8');
const puppet = readFileSync('src/puppet.js', 'utf8');
const html = readFileSync('index.html', 'utf8');
const readme = readFileSync('README.md', 'utf8');
const rigRuntime = readFileSync('src/rig/character-rig.js', 'utf8');
const rigData = JSON.parse(readFileSync('data/characters/myriam/rig.json', 'utf8'));
const artPipeline = readFileSync('docs/CHARACTER_ART_PIPELINE.md', 'utf8');

assert(main.includes("import { createMyriamPuppet } from './puppet.js';"), 'reference artwork viewer connection is missing');
assert(main.includes("./assets/myriam-base.webp"), 'reference art path is missing');
assert(puppet.includes('PlaneGeometry(width, height, 72, 144)'), 'reference depth-relief mesh is missing');
assert(puppet.includes('setDepth'), 'depth toggle API is missing');
assert(html.includes('data-view="threeq"'), 'three-quarter view control is missing');
assert(html.includes('id="depth-btn"'), 'depth control is missing');
assert(readme.includes('not yet a fully rigged cutout puppet'), 'production limitation must be documented');
assert(rigRuntime.includes('new THREE.Skeleton'), 'real Three.js skeleton construction is missing');
assert(rigRuntime.includes('new THREE.SkinnedMesh'), 'weighted mesh binding is missing');
assert(rigRuntime.includes('AnimationMixer'), 'animation mixer support is missing');
assert(rigData.characterId === 'myriam-sheltear', 'Myriam rig identity is invalid');
assert(rigData.bones.some(bone => bone.name === 'tail_03'), 'tail chain is missing');
assert(rigData.bones.some(bone => bone.name === 'scarf_l_03'), 'scarf chain is missing');
assert(rigData.artSlots.every(slot => rigData.bones.some(bone => bone.name === slot.bone)), 'art slot references an unknown bone');
assert(artPipeline.includes('Production honesty'), 'production boundaries must be documented');

const names = new Set();
for (const bone of rigData.bones) {
  assert(!names.has(bone.name), 'Duplicate bone: ' + bone.name);
  names.add(bone.name);
  assert(!bone.parent || names.has(bone.parent), 'Parent must appear before child: ' + bone.name);
}
for (const path of ['index.html', 'styles.css', 'src/main.js', 'src/puppet.js', 'src/rig/character-rig.js', 'data/characters/myriam/rig.json', 'docs/CHARACTER_ART_PIPELINE.md']) {
  assert(existsSync(path), 'Required project asset missing: ' + path);
}
console.log('2.5D reference viewer and skeletal pipeline checks passed.');
