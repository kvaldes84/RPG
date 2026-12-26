import { readFileSync, existsSync } from 'node:fs';
import assert from 'node:assert/strict';

const main = readFileSync('src/main.js', 'utf8');
const puppet = readFileSync('src/puppet.js', 'utf8');
const html = readFileSync('index.html', 'utf8');
const readme = readFileSync('README.md', 'utf8');

assert(main.includes("import { createMyriamPuppet } from './puppet.js';"), '2.5D puppet module is not connected');
assert(main.includes("./assets/myriam-base.webp"), 'viewer art path is missing');
assert(puppet.includes('PlaneGeometry(width, height, 72, 144)'), 'depth-relief mesh is missing');
assert(puppet.includes('setDepth'), 'depth toggle API is missing');
assert(html.includes('data-view="threeq"'), 'three-quarter view control is missing');
assert(html.includes('id="depth-btn"'), 'depth control is missing');
assert(readme.includes('not yet a fully rigged cutout puppet'), 'production limitation must be documented');

for (const path of ['index.html', 'styles.css', 'src/main.js', 'src/puppet.js', 'scripts/check.mjs']) {
  assert(existsSync(path), 'Required viewer asset missing: ' + path);
}
console.log('2.5D viewer structural checks passed.');
