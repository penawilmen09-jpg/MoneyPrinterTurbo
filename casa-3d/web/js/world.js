// Ensambla renderer + escena + casa
import * as THREE from 'three';
import { makeTextures } from './tex.js';
import { makeSkyEnv, makeLights } from './env.js';
import { buildHouse } from './house.js';
import { buildSite } from './landscape.js';

export function makeRenderer(canvas, { pixelRatio = 1, antialias = true, preserve = false } = {}) {
  const r = new THREE.WebGLRenderer({ canvas, antialias, powerPreference: 'high-performance', preserveDrawingBuffer: preserve });
  r.setPixelRatio(pixelRatio);
  r.outputColorSpace = THREE.SRGBColorSpace;
  r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 0.78;
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
  return r;
}

export function createWorld(renderer, { shadowSize = 4096 } = {}) {
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0xd5e3ef, 110, 520);
  const T = makeTextures(Math.min(8, renderer.capabilities.getMaxAnisotropy()));
  const env = makeSkyEnv(renderer, scene);
  const lights = makeLights(scene, { shadowSize });
  const house = buildHouse(T, env);
  scene.add(house.root);
  buildSite(house.K, house.root);
  return { scene, house, lights, env, T };
}
