import { readFileSync, existsSync } from 'node:fs';
import { dirname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '..');
const manifestPath = resolve(root, 'data/characters/myriam/art-manifest.json');
const rigPath = resolve(root, 'data/characters/myriam/rig.json');

export function validateCharacterArtManifest(manifest, rig) {
  const errors = [];
  const fail = message => errors.push(message);
  if (manifest?.schemaVersion !== 1) fail('Unsupported art manifest schemaVersion.');
  if (manifest?.characterId !== rig?.characterId) fail('Manifest and rig characterId must match.');
  if (manifest?.bindPose !== 'A_POSE') fail('The rig bind pose must be the symmetric A_POSE.');
  if (manifest?.canvas?.width !== 2048 || manifest?.canvas?.height !== 3072) fail('All art layers must use the canonical 2048x3072 canvas.');
  if (manifest?.export?.format !== 'png' || manifest?.export?.colorMode !== 'RGBA' || manifest?.export?.transparentBackground !== true) fail('Exports must be transparent RGBA PNGs.');
  if (!Array.isArray(manifest?.layers) || manifest.layers.length < 1) fail('Manifest must define at least one layer.');
  const boneNames = new Set((rig?.bones || []).map(b => b.name));
  const ids = new Set();
  const files = new Set();
  const orders = new Set();
  for (const layer of manifest.layers || []) {
    if (!layer.id || ids.has(layer.id)) fail(`Missing or duplicate layer id: ${layer.id}`);
    ids.add(layer.id);
    if (!layer.file || files.has(layer.file)) fail(`Missing or duplicate layer file: ${layer.file}`);
    files.add(layer.file);
    if (!boneNames.has(layer.bone)) fail(`Layer ${layer.id} references unknown bone ${layer.bone}.`);
    if (!['deform', 'rigid'].includes(layer.kind)) fail(`Layer ${layer.id} has unsupported kind ${layer.kind}.`);
    if (!Number.isInteger(layer.drawOrder)) fail(`Layer ${layer.id} requires an integer drawOrder.`);
    if (orders.has(layer.drawOrder)) fail(`Duplicate drawOrder ${layer.drawOrder}; ordering must be deterministic.`);
    orders.add(layer.drawOrder);
    if (layer.required !== true) fail(`Layer ${layer.id} must be marked required until an explicit variant system exists.`);
    if (typeof layer.file === 'string' && (layer.file.startsWith('/') || layer.file.split('/').includes('..'))) fail(`Unsafe asset path for ${layer.id}.`);
  }
  for (const required of ['shirt_inner','tunic_crimson','pauldron_r','skirt_front','tail','scarf_tail_l','scarf_tail_r','dagger_l','dagger_r','face_eye_l','face_eye_r']) {
    if (!ids.has(required)) fail(`Required character-design layer is missing: ${required}.`);
  }
  return errors;
}

function inspectPng(path, expectedWidth, expectedHeight) {
  const bytes = readFileSync(path);
  const signature = Buffer.from([137,80,78,71,13,10,26,10]);
  if (bytes.length < 33 || !bytes.subarray(0,8).equals(signature)) throw new Error('not a valid PNG signature');
  if (bytes.toString('ascii',12,16) !== 'IHDR') throw new Error('PNG IHDR chunk is missing');
  const width = bytes.readUInt32BE(16);
  const height = bytes.readUInt32BE(20);
  const bitDepth = bytes[24];
  const colorType = bytes[25];
  if (width !== expectedWidth || height !== expectedHeight) throw new Error(`canvas is ${width}x${height}; expected ${expectedWidth}x${expectedHeight}`);
  if (![4,6].includes(colorType)) throw new Error('PNG must contain an explicit alpha channel (grayscale-alpha or RGBA)');
  if (![8,16].includes(bitDepth)) throw new Error(`unsupported PNG bit depth ${bitDepth}; expected 8 or 16`);
  return {width,height,bitDepth,colorType,bytes:bytes.length};
}

const manifest = JSON.parse(readFileSync(manifestPath,'utf8'));
const rig = JSON.parse(readFileSync(rigPath,'utf8'));
const errors = validateCharacterArtManifest(manifest,rig);
if (errors.length) {
  console.error('Character art manifest validation failed:');
  for (const error of errors) console.error(' - '+error);
  process.exitCode = 1;
} else {
  console.log(`Character art manifest valid: ${manifest.layers.length} registered layers, ${manifest.canvas.width}x${manifest.canvas.height} RGBA canvas.`);
}

if (process.argv.includes('--assets') && errors.length === 0) {
  let failed = false;
  for (const layer of manifest.layers) {
    if (!layer.required) continue;
    const path = resolve(root,'assets/characters/myriam',layer.file);
    const allowedRoot = resolve(root,'assets/characters/myriam') + sep;
    if (!path.startsWith(allowedRoot) || !existsSync(path)) {
      console.error(`Missing required art: ${layer.file}`);
      failed = true;
      continue;
    }
    try {
      const info = inspectPng(path,manifest.canvas.width,manifest.canvas.height);
      console.log(`OK ${layer.id}: ${info.width}x${info.height}, ${info.bytes} bytes`);
    } catch (error) {
      console.error(`Invalid art ${layer.id}: ${error.message}`);
      failed = true;
    }
  }
  if (failed) process.exitCode = 1;
}
