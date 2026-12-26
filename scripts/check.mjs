import { readFileSync, existsSync } from 'node:fs';
import assert from 'node:assert/strict';

const main = readFileSync('src/main.js', 'utf8');
const character = readFileSync('src/character.js', 'utf8');
const html = readFileSync('index.html', 'utf8');

assert(!main.includes("character.js';\\nimport"), 'main.js contains an escaped newline between imports');
assert(main.includes("import {OutlineEffect} from 'three/addons/effects/OutlineEffect.js';"), 'OutlineEffect import is missing');
assert(main.includes('const outlineEffect = new OutlineEffect(renderer);'), 'OutlineEffect must be initialized');
assert(main.includes('outlineEffect.render(scene,camera)'), 'render loop must use OutlineEffect');
assert(character.includes('export {createMyriam};'), 'character module must export createMyriam');
assert(html.includes('href="./styles.css"'), 'stylesheet reference is missing');
assert(html.includes('src="./src/main.js"'), 'main module reference is missing');

for (const path of ['index.html', 'styles.css', 'src/main.js', 'src/character.js']) {
  assert(existsSync(path), `Required viewer asset missing: ${path}`);
}
console.log('Viewer structural checks passed.');
