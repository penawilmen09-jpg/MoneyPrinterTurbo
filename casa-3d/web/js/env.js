// Cielo, sol, sombras y terreno
import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';

export const SUN_DIR = new THREE.Vector3(-14, 21, 23).normalize();

export function makeSkyEnv(renderer, scene) {
  const mk = (scale) => {
    const sky = new Sky(); sky.scale.setScalar(scale);
    const u = sky.material.uniforms;
    u.turbidity.value = 3.2; u.rayleigh.value = 1.25; u.mieCoefficient.value = 0.0045; u.mieDirectionalG.value = 0.82;
    u.sunPosition.value.copy(SUN_DIR); return sky;
  };
  scene.add(mk(9000));
  // entorno para reflejos (PMREM)
  const envScene = new THREE.Scene(); envScene.add(mk(90));
  // un suelo verde/gris tenue para que los reflejos no sean sólo cielo
  const g = new THREE.Mesh(new THREE.CircleGeometry(80, 24).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x6f7a55 }));
  g.position.y = -0.5; envScene.add(g);
  const pm = new THREE.PMREMGenerator(renderer);
  const rt = pm.fromScene(envScene, 0.02, 0.1, 200);
  pm.dispose();
  return rt.texture;
}

export function makeLights(scene, { shadowSize = 4096 } = {}) {
  const sun = new THREE.DirectionalLight(0xfff0dc, 3.6);
  sun.position.copy(SUN_DIR).multiplyScalar(60).add(new THREE.Vector3(4, 0, 6));
  sun.target.position.set(4, 0, 6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(shadowSize, shadowSize);
  const c = sun.shadow.camera; c.left = -15; c.right = 15; c.top = 15; c.bottom = -15; c.near = 5; c.far = 140;
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03; sun.shadow.radius = 2.2;
  scene.add(sun, sun.target);
  const hemi = new THREE.HemisphereLight(0xf3f0ea, 0xb9a47e, 1.0);
  scene.add(hemi);
  return { sun, hemi };
}
