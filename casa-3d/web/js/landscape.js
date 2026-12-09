// Terreno, calle, camino de entrada y vegetación sencilla (nada de grandes jardines)
import * as THREE from 'three';
import { planarUV } from './kit.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

let s = 7;
const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };

export function buildSite(K, parent) {
  const { M, B } = K;
  const site = new THREE.Group(); site.name = 'terreno'; parent.add(site);
  // césped
  B(700, 0.02, 700, M.grass, 4, -0.01, 5, site, { cast: false });
  // camino de concreto a la calle y acera frente a la casa
  B(1.3, 0.03, 16.5, M.concrete, 2.25, 0.015, 21.2, site, { cast: false });
  // calle (asfalto) + aceras
  B(700, 0.04, 8, M.asphalt, 4, 0.0, 34, site, { cast: false });
  B(700, 0.12, 2, M.concrete, 4, 0.06, 29.0, site, { receive: true, cast: false });
  B(700, 0.12, 2, M.concrete, 4, 0.06, 39.0, site, { receive: true, cast: false });
  const lineMat = K.std({ color: 0xf0e8c0, roughness: 0.9 });
  for (let x = -200; x < 210; x += 5) B(2.4, 0.005, 0.14, lineMat, x, 0.045, 34, site, { cast: false });

  // arbustos bajos junto a la fachada (jardinera pequeña)
  for (const [x, z, r] of [[5.1, 11.05, 0.45], [5.85, 11.15, 0.55], [6.7, 11.05, 0.45], [7.4, 11.15, 0.4], [0.95, 12.9, 0.4], [3.55, 12.95, 0.42]]) shrub(K, site, x, z, r);
  // jardinera
  B(3.2, 0.3, 0.55, M.concrete, 6.3, 0.15, 11.1, site);
  // árboles
  palm(K, site, -7.5, 20.5, 7.2, 0.4); palm(K, site, 14.5, 19.5, 8.4, -0.3); palm(K, site, 17, -8.5, 7.0, 0.2); palm(K, site, -9.5, -9, 6.4, -0.2);
  tree(K, site, -14, 13.0, 1.25); tree(K, site, 21, 10.0, 1.4);
  // línea de vegetación lejana
  s = 99;
  for (let i = 0; i < 46; i++) { const a = rnd() * Math.PI * 2, r = 70 + rnd() * 45; const x = 4 + Math.cos(a) * r, z = 5 + Math.sin(a) * r; if (z > 24 && z < 44) continue; tree(K, site, x, z, 2.0 + rnd() * 1.5, true); }
  return site;
}

function blob(mat, r, ox, oy, oz, detail = 3) {
  let g = new THREE.IcosahedronGeometry(1, detail); g.deleteAttribute('normal'); g.deleteAttribute('uv'); g = mergeVertices(g, 1e-4); g.setAttribute('uv', new THREE.Float32BufferAttribute(g.attributes.position.count * 2, 2)); const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const n = 1 + 0.22 * Math.sin(x * 5 + y * 3) * Math.cos(z * 4 - y * 2) + (rnd() - 0.5) * 0.12;
    p.setXYZ(i, x * r * n, y * r * n * 0.85, z * r * n);
  }
  g.computeVertexNormals(); planarUV(g, ox * 3, oy * 3, oz * 3);
  const m = new THREE.Mesh(g, mat); m.position.set(ox, oy, oz); m.castShadow = true; m.receiveShadow = true; return m;
}
function shrub(K, parent, x, z, r) {
  const g = new THREE.Group(); g.position.set(x, 0.3, z); parent.add(g);
  const mats = [K.M.foliage];
  g.add(blob(mats[0], r, 0, r * 0.55, 0, 2));
  g.add(blob(mats[0], r * 0.7, r * 0.5, r * 0.4, 0.1, 2)); g.add(blob(mats[0], r * 0.65, -r * 0.5, r * 0.4, -0.1, 2));
}
function tree(K, parent, x, z, sc, far = false) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(sc); parent.add(g);
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.34, 3.2, 10), K.std({ color: 0x5b4330, roughness: 1 })); trunk.position.y = 1.6; trunk.castShadow = true; g.add(trunk);
  const f = K.M.foliage;
  [[0, 4.2, 0, 2.0], [1.3, 3.7, 0.4, 1.4], [-1.2, 3.8, -0.4, 1.5], [0.2, 5.3, 0.3, 1.4], [0.3, 3.6, -1.3, 1.3]].forEach(([a, b, c, r]) => g.add(blob(f, r, a, b, c, far ? 1 : 2)));
}
function palm(K, parent, x, z, h, lean) {
  const g = new THREE.Group(); g.position.set(x, 0, z); parent.add(g);
  const pts = []; for (let i = 0; i <= 8; i++) { const t = i / 8; pts.push(new THREE.Vector3(lean * t * t * 1.6, t * h, Math.sin(t * 2) * 0.15)); }
  const curve = new THREE.CatmullRomCurve3(pts);
  const geo = new THREE.TubeGeometry(curve, 24, 0.16, 10, false);
  // radio decreciente
  const p = geo.attributes.position, seg = 24 + 1;
  for (let i = 0; i < p.count; i++) { const ring = Math.floor(i / 11), t = ring / 24; const c = curve.getPoint(t); const k = 1.5 - 0.7 * t; p.setXYZ(i, c.x + (p.getX(i) - c.x) * k, p.getY(i), c.z + (p.getZ(i) - c.z) * k); }
  geo.computeVertexNormals();
  const tm = K.M.trunk.clone(); tm.map = K.M.trunk.map.clone(); tm.map.needsUpdate = true; tm.map.repeat.set(2, h * 1.3);
  const trunk = new THREE.Mesh(geo, tm); trunk.castShadow = true; trunk.receiveShadow = true; g.add(trunk);
  const top = curve.getPoint(1);
  const crown = new THREE.Group(); crown.position.copy(top); g.add(crown);
  for (let i = 0; i < 13; i++) {
    const ang = (i / 13) * Math.PI * 2 + rnd() * 0.3, len = 2.3 + rnd() * 0.8;
    const pg = new THREE.PlaneGeometry(len, 0.75, 10, 1); pg.rotateX(-Math.PI / 2); const pp = pg.attributes.position;
    for (let k = 0; k < pp.count; k++) { const u = (pp.getX(k) + len / 2) / len; pp.setY(k, -u * u * len * 0.38 * (0.7 + (i % 3) * 0.2)); pp.setX(k, pp.getX(k) + len / 2); }
    pg.computeVertexNormals();
    const m = new THREE.Mesh(pg, K.M.palmLeaf); m.rotation.set(0, ang, 0); m.rotateZ(0.28 + rnd() * 0.25); m.castShadow = true; crown.add(m);
  }
  // cocos
  for (let i = 0; i < 4; i++) { const c = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 8), K.std({ color: 0x6b8a2e, roughness: 0.7 })); c.position.set(Math.cos(i * 1.6) * 0.15, -0.1, Math.sin(i * 1.6) * 0.15); crown.add(c); }
}
