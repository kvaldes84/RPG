import { readFileSync, existsSync } from 'node:fs';
import assert from 'node:assert/strict';

const main = readFileSync('src/main.js', 'utf8');
const character = readFileSync('src/character.js', 'utf8');
const html = readFileSync('index.html', 'utf8');

assert(!main.includes("character.js';\\\\nimport"), 'main.js contains an escaped newline between imports');
assert.match(main, /import \\{OutlineEffect\\} from 'three\\/addons\\/effects\\/OutlineEffect\\.js';/);
assert.match(main, /const outlineEffect\\s*=\\s*new OutlineEffect\\(renderer\\);/, 'OutlineEffect must be initialized before render');
assert.match(main, /outlineEffect\\.render\\(scene,camera\\)/, 'render loop must use the initialized OutlineEffect');
assert.match(character, /export \\{createMyriam\\}/, 'character module must export createMyriam');
assert.match(html, /href="\\.\\/styles\\.css"/);
assert.match(html, /src="\\.\\/src\\/main\\.js"/);
for (const path of ['index.html', 'styles.css', 'src/main.js', 'src/character.js']) {
  assert(existsSync(path), `Required viewer asset missing: ${path}`);
}
console.log('Viewer structural checks passed.');
