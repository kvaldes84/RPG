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
  if (manifest?.canvas?.width !== 2048 || manifest?.canvas?.height !== 3072 ||
      manifest?.canvas?.origin !== 'top-left' || manifest?.canvas?.registration !== 'shared-full-canvas') {
    fail('All art layers must use the registered 2048x3072 top-left full-canvas coordinate system.');
  }
  if (manifest?.export?.format !== 'png' || manifest?.export?.colorMode !== 'RGBA' ||
      manifest?.export?.bitDepth !== 8 || manifest?.export?.transparentBackground !== true ||
      manifest?.export?.premultipliedAlpha !== false) {
    fail('Exports must be straight-alpha, transparent, 8-bit RGBA PNGs.');
  }
  if (!Array.isArray(manifest?.layers) || manifest.layers.length !== 52) {
    fail('Myriam art manifest must define exactly 52 registered layers.');
  }
  const boneNames = new Set((rig?.bones || []).map(b => b.name));
  const ids = new Set();
  const files = new Set();
  const orders = new Set();
  for (const layer of manifest.layers || []) {
    if (!layer || typeof layer.id !== 'string' || !layer.id.trim() || ids.has(layer.id)) fail(`Missing or duplicate layer id: ${layer?.id}`);
    else ids.add(layer.id);
    if (typeof layer.file !== 'string' || !layer.file.trim() || files.has(layer.file)) fail(`Missing or duplicate layer file: ${layer?.file}`);
    else files.add(layer.file);
    if (!boneNames.has(layer.bone)) fail(`Layer ${layer.id} references unknown bone ${layer.bone}.`);
    if (!['deform', 'rigid'].includes(layer.kind)) fail(`Layer ${layer.id} has unsupported kind ${layer.kind}.`);
    if (!Number.isInteger(layer.drawOrder)) fail(`Layer ${layer.id} requires an integer drawOrder.`);
    if (orders.has(layer.drawOrder)) fail(`Duplicate drawOrder ${layer.drawOrder}; ordering must be deterministic.`);
    orders.add(layer.drawOrder);
    if (layer.required !== true) fail(`Layer ${layer.id} must be marked required until an explicit variant system exists.`);
    if (typeof layer.file === 'string' &&
        (layer.file.startsWith('/') || layer.file.includes(String.fromCharCode(92)) || layer.file.split('/').includes('..'))) {
      fail(`Unsafe asset path for ${layer.id}.`);
    }
  }
  for (const required of ['shirt_inner','tunic_crimson','pauldron_r','skirt_front','tail','scarf_tail_l','scarf_tail_r','dagger_l','dagger_r','face_eye_l','face_eye_r']) {
    if (!ids.has(required)) fail(`Required character-design layer is missing: ${required}.`);
  }
  return errors;
}

const crcTable = (() => {
  const table = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    table[n] = c >>> 0;
  }
  return table;
})();

function crc32(buffer) {
  let crc = 0xffffffff;
  for (const byte of buffer) crc = crcTable[(crc ^ byte) & 0xff] ^ (crc >>> 8);
  return (crc ^ 0xffffffff) >>> 0;
}

export function inspectPng(path, expectedWidth, expectedHeight) {
  const bytes = readFileSync(path);
  const signature = Buffer.from([137,80,78,71,13,10,26,10]);
  if (bytes.length < 45 || !bytes.subarray(0,8).equals(signature)) throw new Error('not a valid PNG signature or file is truncated');

  let offset = 8;
  let chunkIndex = 0;
  let sawHeader = false;
  let sawData = false;
  let sawEnd = false;
  let width = 0, height = 0, bitDepth = 0, colorType = 0;
  while (offset + 12 <= bytes.length) {
    const length = bytes.readUInt32BE(offset);
    const type = bytes.toString('ascii', offset + 4, offset + 8);
    const dataStart = offset + 8;
    const dataEnd = dataStart + length;
    const chunkEnd = dataEnd + 4;
    if (dataEnd < dataStart || chunkEnd > bytes.length) throw new Error(`truncated ${type} chunk`);
    const expectedCrc = bytes.readUInt32BE(dataEnd);
    const actualCrc = crc32(bytes.subarray(offset + 4, dataEnd));
    if (expectedCrc !== actualCrc) throw new Error(`CRC mismatch in ${type} chunk`);

    if (chunkIndex === 0 && type !== 'IHDR') throw new Error('IHDR must be the first PNG chunk');
    if (type === 'IHDR') {
      if (sawHeader || length !== 13) throw new Error('invalid or duplicate IHDR chunk');
      sawHeader = true;
      width = bytes.readUInt32BE(dataStart);
      height = bytes.readUInt32BE(dataStart + 4);
      bitDepth = bytes[dataStart + 8];
      colorType = bytes[dataStart + 9];
      if (bytes[dataStart + 10] !== 0 || bytes[dataStart + 11] !== 0 || bytes[dataStart + 12] > 1) {
        throw new Error('unsupported PNG compression, filter, or interlace method');
      }
    } else if (type === 'IDAT') {
      if (!sawHeader || sawEnd) throw new Error('misordered image data');
      sawData = true;
    } else if (type === 'IEND') {
      if (length !== 0 || !sawData) throw new Error('invalid IEND or missing image data');
      sawEnd = true;
      offset = chunkEnd;
      break;
    }
    offset = chunkEnd;
    chunkIndex++;
  }
  if (!sawHeader || !sawData || !sawEnd || offset !== bytes.length) throw new Error('PNG is incomplete or has trailing data');
  if (width !== expectedWidth || height !== expectedHeight) throw new Error(`canvas is ${width}x${height}; expected ${expectedWidth}x${expectedHeight}`);
  if (bitDepth !== 8 || colorType !== 6) throw new Error('PNG must be 8-bit RGBA with an explicit alpha channel');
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
