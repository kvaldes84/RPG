import * as THREE from 'three';

export function createMyriamPuppet(texture) {
  const root = new THREE.Group();
  root.name = 'Myriam / 2.5D painted puppet';
  const width = 1.34;
  const height = 3.04;
  const geometry = new THREE.PlaneGeometry(width, height, 72, 144);
  const position = geometry.attributes.position;
  const uv = geometry.attributes.uv;
  const base = new Float32Array(position.count * 3);
  for (let i = 0; i < position.count; i++) {
    const x = uv.getX(i) - 0.5;
    const y = uv.getY(i);
    const silhouetteCurve = 0.055 * (1 - Math.min(1, Math.abs(x) * 2.05));
    const faceDepth = 0.075 * Math.exp(-((x / 0.16) ** 2 + ((y - 0.83) / 0.11) ** 2));
    const chestDepth = 0.052 * Math.exp(-((x / 0.28) ** 2 + ((y - 0.59) / 0.13) ** 2));
    const waistDepth = 0.026 * Math.exp(-((x / 0.23) ** 2 + ((y - 0.43) / 0.10) ** 2));
    const z = silhouetteCurve + faceDepth + chestDepth + waistDepth;
    position.setZ(i, z);
    base[i * 3] = position.getX(i);
    base[i * 3 + 1] = position.getY(i);
    base[i * 3 + 2] = z;
  }
  geometry.computeVertexNormals();
  const material = new THREE.MeshStandardMaterial({
    map: texture,
    transparent: true,
    alphaTest: 0.025,
    roughness: 0.96,
    metalness: 0,
    side: THREE.DoubleSide,
    depthWrite: true
  });
  const art = new THREE.Mesh(geometry, material);
  art.name = 'Myriam hand-painted character artwork';
  art.castShadow = true;
  art.receiveShadow = true;
  root.add(art);

  const backingMaterial = new THREE.MeshBasicMaterial({
    map: texture,
    color: 0x6c2424,
    transparent: true,
    alphaTest: 0.08,
    side: THREE.DoubleSide,
    depthWrite: false
  });
  const backing = new THREE.Mesh(geometry.clone(), backingMaterial);
  backing.name = 'Painted silhouette backing';
  backing.position.z = -0.055;
  backing.scale.set(1.012, 1.006, 1);
  root.add(backing);

  root.userData.art = art;
  root.userData.backing = backing;
  root.userData.basePositions = base;
  root.userData.depthEnabled = true;
  root.userData.setDepth = (enabled) => {
    root.userData.depthEnabled = enabled;
    const p = art.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) {
      p.setZ(i, enabled ? base[i * 3 + 2] : 0);
    }
    p.needsUpdate = true;
    art.geometry.computeVertexNormals();
    backing.visible = enabled;
  };
  root.userData.setBacking = (visible) => { backing.visible = visible && root.userData.depthEnabled; };
  root.userData.updateIdle = (time, enabled) => {
    root.rotation.y = enabled ? Math.sin(time * 0.65) * 0.035 : 0;
    root.rotation.z = enabled ? Math.sin(time * 0.9) * 0.008 : 0;
    const breath = enabled ? 1 + Math.sin(time * 1.35) * 0.003 : 1;
    art.scale.x = breath;
    backing.scale.x = 1.012 * breath;
  };
  return root;
}
