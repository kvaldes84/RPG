import * as THREE from 'three';
import { createMyriamPuppet } from './puppet.js';

const viewport = document.getElementById('viewport');
const loading = document.getElementById('loading');
const warning = document.getElementById('asset-warning');
const viewLabel = document.getElementById('view-label');
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x241c23);
scene.fog = new THREE.Fog(0x241c23, 5.5, 11);

const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 30);
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
viewport.appendChild(renderer.domElement);

scene.add(new THREE.HemisphereLight(0xffe8d5, 0x392832, 1.8));
const key = new THREE.DirectionalLight(0xffe0bd, 2.6);
key.position.set(-3.5, 5, 4);
key.castShadow = true;
key.shadow.mapSize.set(1024, 1024);
key.shadow.camera.left = -2;
key.shadow.camera.right = 2;
key.shadow.camera.top = 3;
key.shadow.camera.bottom = -1;
scene.add(key);
const fill = new THREE.DirectionalLight(0xc4d4ff, 0.8);
fill.position.set(3, 2, 2);
scene.add(fill);
const rim = new THREE.DirectionalLight(0xffb45f, 1.5);
rim.position.set(1.5, 3, -3);
scene.add(rim);

const stage = new THREE.Group();
scene.add(stage);
const floor = new THREE.Mesh(
  new THREE.CircleGeometry(2.2, 64),
  new THREE.MeshStandardMaterial({ color: 0x332831, roughness: 0.92 })
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = -0.012;
floor.receiveShadow = true;
stage.add(floor);
const grid = new THREE.GridHelper(4.4, 22, 0x78606a, 0x4c3c45);
grid.position.y = -0.006;
grid.material.transparent = true;
grid.material.opacity = 0.18;
stage.add(grid);
const ring = new THREE.Mesh(
  new THREE.TorusGeometry(0.7, 0.007, 8, 96),
  new THREE.MeshBasicMaterial({ color: 0x9d754c, transparent: true, opacity: 0.65 })
);
ring.rotation.x = Math.PI / 2;
ring.position.y = 0.002;
stage.add(ring);

let puppet = null;
let radius = 4.05;
let theta = 0;
let phi = Math.PI / 2;
let targetY = 1.52;
let dragging = false;
let lastX = 0;
let lastY = 0;
let depthEnabled = true;
let idleEnabled = true;
let alternateLight = false;
const minRadius = 2.8;
const maxRadius = 5.7;

function updateCamera() {
  theta = THREE.MathUtils.clamp(theta, -0.72, 0.72);
  phi = THREE.MathUtils.clamp(phi, 1.22, 1.88);
  camera.position.set(
    radius * Math.sin(phi) * Math.sin(theta),
    targetY + radius * Math.cos(phi),
    radius * Math.sin(phi) * Math.cos(theta)
  );
  camera.lookAt(0, targetY, 0);
}

function resize() {
  const width = viewport.clientWidth;
  const height = viewport.clientHeight;
  renderer.setSize(width, height, false);
  camera.aspect = width / Math.max(height, 1);
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(viewport);
resize();
updateCamera();

function setView(view) {
  const views = {
    front: [0, Math.PI / 2, 4.05, 1.52, 'FRONT PRESENTATION'],
    threeq: [-0.48, Math.PI / 2.03, 4.05, 1.52, 'THREE-QUARTER RELIEF'],
    portrait: [0, Math.PI / 2, 2.95, 2.28, 'FACE AND UPPER-BODY DETAIL']
  };
  const selected = views[view];
  if (!selected) return;
  theta = selected[0];
  phi = selected[1];
  radius = selected[2];
  targetY = selected[3];
  viewLabel.textContent = selected[4];
  updateCamera();
  document.querySelectorAll('[data-view]').forEach((button) => {
    button.classList.toggle('active', button.dataset.view === view);
  });
}
document.querySelectorAll('[data-view]').forEach((button) => {
  button.addEventListener('click', () => setView(button.dataset.view));
});

const activePointers = new Map();
let pinchDistance = 0;
function getPinchDistance() {
  const points = Array.from(activePointers.values());
  if (points.length < 2) return 0;
  return Math.hypot(points[0].x - points[1].x, points[0].y - points[1].y);
}
renderer.domElement.addEventListener('pointerdown', (event) => {
  activePointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  renderer.domElement.setPointerCapture(event.pointerId);
  if (activePointers.size === 1) {
    dragging = true;
    lastX = event.clientX;
    lastY = event.clientY;
    renderer.domElement.style.cursor = 'grabbing';
  } else {
    dragging = false;
    pinchDistance = getPinchDistance();
  }
});
renderer.domElement.addEventListener('pointermove', (event) => {
  if (!activePointers.has(event.pointerId)) return;
  const previous = activePointers.get(event.pointerId);
  activePointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  if (activePointers.size >= 2) {
    const next = getPinchDistance();
    if (pinchDistance > 0 && next > 0) {
      radius = THREE.MathUtils.clamp(radius + (pinchDistance - next) * 0.008, minRadius, maxRadius);
      updateCamera();
    }
    pinchDistance = next;
    return;
  }
  if (!dragging) return;
  const dx = event.clientX - previous.x;
  const dy = event.clientY - previous.y;
  lastX = event.clientX;
  lastY = event.clientY;
  theta -= dx * 0.006;
  phi -= dy * 0.004;
  updateCamera();
});
function stopPointer(event) {
  activePointers.delete(event.pointerId);
  pinchDistance = getPinchDistance();
  dragging = activePointers.size === 1;
  if (dragging) {
    const point = Array.from(activePointers.values())[0];
    lastX = point.x;
    lastY = point.y;
  } else {
    renderer.domElement.style.cursor = 'grab';
  }
}
renderer.domElement.addEventListener('pointerup', stopPointer);
renderer.domElement.addEventListener('pointercancel', stopPointer);
renderer.domElement.addEventListener('wheel', (event) => {
  event.preventDefault();
  radius = THREE.MathUtils.clamp(radius + event.deltaY * 0.0025, minRadius, maxRadius);
  updateCamera();
}, { passive: false });
renderer.domElement.style.cursor = 'grab';

document.getElementById('depth-btn').addEventListener('click', (event) => {
  depthEnabled = !depthEnabled;
  event.currentTarget.setAttribute('aria-pressed', String(depthEnabled));
  if (puppet) puppet.userData.setDepth(depthEnabled);
});
document.getElementById('idle-btn').addEventListener('click', (event) => {
  idleEnabled = !idleEnabled;
  event.currentTarget.setAttribute('aria-pressed', String(idleEnabled));
});
document.getElementById('light-btn').addEventListener('click', (event) => {
  alternateLight = !alternateLight;
  event.currentTarget.setAttribute('aria-pressed', String(alternateLight));
  key.intensity = alternateLight ? 1.25 : 2.6;
  fill.intensity = alternateLight ? 1.65 : 0.8;
  rim.intensity = alternateLight ? 0.8 : 1.5;
});
document.getElementById('edge-toggle').addEventListener('change', (event) => {
  if (puppet) puppet.userData.setBacking(event.target.checked);
});
document.getElementById('stage-toggle').addEventListener('change', (event) => {
  stage.visible = event.target.checked;
});
document.getElementById('shadow-toggle').addEventListener('change', (event) => {
  if (puppet) puppet.userData.art.castShadow = event.target.checked;
});
document.getElementById('reset-btn').addEventListener('click', () => {
  setView('front');
  if (puppet) puppet.rotation.set(0, 0, 0);
});

const clock = new THREE.Clock();
function render() {
  requestAnimationFrame(render);
  if (puppet) puppet.userData.updateIdle(clock.elapsedTime, idleEnabled);
  renderer.render(scene, camera);
}
render();

const textureLoader = new THREE.TextureLoader();
textureLoader.load(
  './assets/myriam-base.webp',
  (texture) => {
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = renderer.capabilities.getMaxAnisotropy();
    puppet = createMyriamPuppet(texture);
    puppet.position.y = 0.03;
    scene.add(puppet);
    warning.hidden = true;
    loading.classList.add('hidden');
    setTimeout(() => loading.remove(), 450);
    setView('front');
  },
  undefined,
  () => {
    loading.classList.add('hidden');
    warning.hidden = false;
    setTimeout(() => loading.remove(), 450);
  }
);

window.addEventListener('keydown', (event) => {
  if (event.key === '1') setView('front');
  if (event.key === '2') setView('threeq');
  if (event.key === '3') setView('portrait');
  if (event.key === '0') document.getElementById('reset-btn').click();
});
