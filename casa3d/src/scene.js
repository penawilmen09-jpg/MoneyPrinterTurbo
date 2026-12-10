import * as THREE from 'three';
import { buildHouse, addSky, addSun } from './house.js';

export function createWorld({ shadow = 2048 } = {}) {
  const scene = new THREE.Scene();
  addSky(scene);
  const house = buildHouse();
  scene.add(house.root);
  const { hemi, sun } = addSun(scene, house.center, shadow);
  return { scene, house, hemi, sun };
}

export function makeRenderer(canvas, { antialias = true, pixelRatio = 1, preserve = false } = {}) {
  const r = new THREE.WebGLRenderer({ canvas, antialias, preserveDrawingBuffer: preserve, powerPreference: 'high-performance' });
  r.setPixelRatio(pixelRatio);
  r.shadowMap.enabled = true;
  r.shadowMap.type = THREE.PCFShadowMap;
  r.toneMapping = THREE.ACESFilmicToneMapping;
  r.toneMappingExposure = 1.0;
  r.outputColorSpace = THREE.SRGBColorSpace;
  return r;
}

// puertas: se abren solas cuando la cámara se acerca (modo recorrido y video)
export function autoDoors(house, camPos, force = null) {
  for (const D of house.doors) {
    const dx = camPos.x - D.hx, dz = camPos.z - D.hz;
    const dist = Math.hypot(dx, dz);
    let a = Math.min(1, Math.max(0, (2.9 - dist) / 1.5));
    a = a * a * (3 - 2 * a);
    if (force !== null && D.key in force) a = force[D.key];
    if (Math.abs(a - D.open) > 1e-4) house.setDoor(D, a);
  }
}
