// Materiales y utilidades de modelado compartidos
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// UV planares en metros (continuas entre piezas) según la normal dominante
export function planarUV(geo, ox = 0, oy = 0, oz = 0) {
  const p = geo.attributes.position, n = geo.attributes.normal, uv = geo.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) + ox, y = p.getY(i) + oy, z = p.getZ(i) + oz;
    const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
    if (ax >= ay && ax >= az) uv.setXY(i, z, y);
    else if (ay >= az) uv.setXY(i, x, z);
    else uv.setXY(i, x, y);
  }
  uv.needsUpdate = true;
  return geo;
}

export function makeKit(T, env, opts = {}) {
  const std = (o, e) => {
    const m = new THREE.MeshStandardMaterial(o);
    if (e && env) { m.envMap = env; m.envMapIntensity = e === true ? 0.75 : e; }
    return m;
  };
  const M = {};
  const plaster = (color, e) => std({ color, map: T.rep(T.plaster, 1.2), bumpMap: T.rep(T.plasterBump, 1.2), bumpScale: 0.22, roughness: 0.93 }, e);
  const tile = (color, rough = 0.28, size = 1.6) => std({ color, map: T.rep(T.tile, size), bumpMap: T.rep(T.tileBump, size), bumpScale: 1.4, roughness: rough, metalness: 0.0 }, 0.35);

  // ---- pinturas ----
  M.cream   = plaster(0xf3ead3);
  M.blue    = plaster(0xc4dbe8);
  M.peach   = plaster(0xf4d6c0);
  M.green   = plaster(0xd0e3c0);
  M.kitchen = plaster(0xf4f0e3);
  M.ext     = plaster(0xf8ecd2, 0.3);
  M.extAccent = plaster(0x3d9a92, 0.3);
  M.skirt   = plaster(0x9a9a93, 0.3);
  M.reveal  = plaster(0xf6f3ec);
  M.edge    = plaster(0xe9e3d4);
  M.ceiling = std({ color: 0xfbf9f5, roughness: 0.95 });
  M.bath    = std({ color: 0xeaf1f3, map: T.repXY(T.wallTile, 1.0, 1.6), bumpMap: T.repXY(T.wallTileBump, 1.0, 1.6), bumpScale: 1.3, roughness: 0.18 }, 0.5);
  // ---- pisos ----
  M.tileMain    = tile(0xe3d6bd);
  M.tileLight   = tile(0xe9e5dc);
  M.tileBath    = std({ color: 0xa9bcc4, map: T.rep(T.tileSmall, 0.8), bumpMap: T.rep(T.tileSmallBump, 0.8), bumpScale: 1.4, roughness: 0.38 }, 0.3);
  M.tileKitchen = tile(0xd7cfc1, 0.25);
  M.slab        = std({ color: 0xb9b6ae, map: T.rep(T.concrete, 1.0), bumpMap: T.rep(T.concreteBump, 1.0), bumpScale: 1.4, roughness: 0.9 }, 0.4);
  M.porchFloor  = tile(0xcfc8bb, 0.4, 1.6);
  M.concrete    = std({ color: 0xd6d3cc, map: T.rep(T.concrete, 1.5), bumpMap: T.rep(T.concreteBump, 1.5), bumpScale: 0.8, roughness: 0.95 }, 0.45);
  M.grass       = std({ color: 0xffffff, map: T.rep(T.grass, 5), bumpMap: T.rep(T.grassBump, 5), bumpScale: 1.5, roughness: 1 }, 0.25);
  M.asphalt     = std({ color: 0xa8a8a8, map: T.rep(T.asphalt, 3), roughness: 0.95 }, 0.3);
  M.paintWhite  = plaster(0xf5f3ee, 0.55);
  // ---- techo ----
  M.zinc   = std({ color: 0xb0502f, map: repZinc(T.zinc), roughness: 0.6, metalness: 0.12 }, 0.22);
  M.fascia = std({ color: 0xf1ece0, roughness: 0.8 }, 0.4);
  M.soffit = std({ color: 0xe9e3d6, roughness: 0.95 }, 0.2);
  function repZinc(t) { const k = t.clone(); k.needsUpdate = true; k.repeat.set(1.6, 1.6); return k; }
  // ---- carpintería ----
  M.frame   = std({ color: 0xf2f2f0, roughness: 0.42, metalness: 0.35 }, 0.7);
  M.glass   = new THREE.MeshPhysicalMaterial({ color: 0xa6cddb, transparent: true, opacity: 0.20, roughness: 0.03, metalness: 0, depthWrite: false, side: THREE.DoubleSide, envMap: env, envMapIntensity: 1.6 });
  M.glass.userData.keep = true;
  M.doorMain = std({ color: 0x6b4a33, map: T.rep(T.wood, 1.0), roughness: 0.55 }, 0.5);
  M.doorInt  = std({ color: 0xe0c9a6, map: T.rep(T.wood, 1.0), roughness: 0.6 }, 0.3);
  M.metal   = std({ color: 0xcfd2d4, metalness: 1, roughness: 0.22 }, 1.0);
  M.inox    = std({ color: 0xc4c8cb, metalness: 0.9, roughness: 0.34 }, 0.9);
  M.black   = std({ color: 0x18191b, roughness: 0.4, metalness: 0.2 }, 0.5);
  M.screen  = std({ color: 0x07080a, roughness: 0.12, metalness: 0.6 }, 1.0);
  M.mirror  = std({ color: 0xffffff, metalness: 1, roughness: 0.04 }, 1.6);
  M.porcelain = std({ color: 0xfbfbfa, roughness: 0.12 }, 0.8);
  // ---- muebles ----
  M.woodLight = std({ color: 0xe9d6b4, map: T.rep(T.wood, 1.0), roughness: 0.55 }, 0.25);
  M.woodMid   = std({ color: 0xc4a07a, map: T.rep(T.wood, 1.0), roughness: 0.55 }, 0.25);
  M.woodDark  = std({ color: 0x6c4e3a, map: T.rep(T.wood, 1.0), roughness: 0.5 }, 0.25);
  M.laminate  = std({ color: 0xf1efe9, roughness: 0.4 }, 0.3);
  M.laminateT = std({ color: 0x78b3ad, roughness: 0.45 }, 0.3);
  M.counter   = std({ color: 0xb4b0a8, roughness: 0.35, map: T.rep(T.concrete, 0.6) }, 0.5);
  M.fabricGray = std({ color: 0x7c8289, map: T.rep(T.fabric, 0.4), roughness: 1 });
  M.fabricCoral = std({ color: 0xd9704f, map: T.rep(T.fabric, 0.4), roughness: 1 });
  M.fabricTeal = std({ color: 0x3f8f90, map: T.rep(T.fabric, 0.4), roughness: 1 });
  M.fabricMustard = std({ color: 0xdba93b, map: T.rep(T.fabric, 0.4), roughness: 1 });
  M.sheet     = std({ color: 0xf7f5f0, map: T.rep(T.fabric, 0.5), roughness: 1 });
  M.blanketBlue  = std({ color: 0x4f86ad, map: T.rep(T.fabric, 0.5), roughness: 1 });
  M.blanketPeach = std({ color: 0xe48a63, map: T.rep(T.fabric, 0.5), roughness: 1 });
  M.blanketGreen = std({ color: 0x6aa56a, map: T.rep(T.fabric, 0.5), roughness: 1 });
  M.rug       = std({ color: 0xffffff, map: T.rug, roughness: 1 });
  M.pot       = std({ color: 0xb8623f, roughness: 0.8 }, 0.3);
  M.leaf      = std({ color: 0x3f7a35, roughness: 0.7, side: THREE.DoubleSide });
  M.lampGlow  = new THREE.MeshStandardMaterial({ color: 0xfff1cf, emissive: 0xffd9a0, emissiveIntensity: 1.6, roughness: 0.6 });
  M.picA = std({ color: 0xffffff, roughness: 0.6 }); M.picB = std({ color: 0xffffff, roughness: 0.6 });
  M.foliage = std({ color: 0xffffff, map: T.rep(T.foliage, 2.0), roughness: 0.9 }, 0.3);
  M.trunk   = std({ color: 0xffffff, map: T.trunk, roughness: 0.95 });
  M.palmLeaf = new THREE.MeshStandardMaterial({ color: 0xe6f5c8, map: T.leaf, emissive: 0x3a6a22, emissiveMap: T.leaf, emissiveIntensity: 0.9, alphaTest: 0.45, side: THREE.DoubleSide, roughness: 0.8 });
  M.soil = std({ color: 0x4d3a2a, roughness: 1 });
  // pinturas por nombre (para muros)
  const paint = { cream: M.cream, blue: M.blue, peach: M.peach, green: M.green, kitchen: M.kitchen, bath: M.bath, ext: M.ext, extAccent: M.extAccent };

  // ---------- helpers ----------
  const shadowDefaults = { cast: true, receive: true };
  function B(w, h, d, mat, x, y, z, parent, o = {}) {
    const g = new THREE.BoxGeometry(w, h, d); g.translate(x, y, z); planarUV(g);
    const m = new THREE.Mesh(g, mat);
    m.castShadow = o.cast ?? true; m.receiveShadow = o.receive ?? true;
    if (parent) parent.add(m); return m;
  }
  // caja con centro en (x,y,z) pero pivotando en su centro (para rotaciones locales)
  function Bp(w, h, d, mat, x, y, z, parent, o = {}) {
    const g = new THREE.BoxGeometry(w, h, d); planarUV(g);
    const m = new THREE.Mesh(g, mat); m.position.set(x, y, z);
    m.castShadow = o.cast ?? true; m.receiveShadow = o.receive ?? true;
    if (parent) parent.add(m); return m;
  }
  function R(w, h, d, r, mat, x, y, z, parent, o = {}) {
    const g = new RoundedBoxGeometry(w, h, d, o.seg ?? 3, Math.min(r, w / 2 - 1e-3, h / 2 - 1e-3, d / 2 - 1e-3)); g.translate(x, y, z); planarUV(g);
    const m = new THREE.Mesh(g, mat); m.castShadow = o.cast ?? true; m.receiveShadow = o.receive ?? true;
    if (parent) parent.add(m); return m;
  }
  function C(rt, rb, h, mat, x, y, z, parent, o = {}) {
    const g = new THREE.CylinderGeometry(rt, rb, h, o.seg ?? 24); g.translate(x, y, z);
    const m = new THREE.Mesh(g, mat); m.castShadow = o.cast ?? true; m.receiveShadow = o.receive ?? true;
    if (parent) parent.add(m); return m;
  }
  function P(w, h, mat, x, y, z, parent, o = {}) { // plano
    const g = new THREE.PlaneGeometry(w, h); const m = new THREE.Mesh(g, mat); m.position.set(x, y, z);
    if (o.rx) m.rotation.x = o.rx; if (o.ry) m.rotation.y = o.ry; m.receiveShadow = true; m.castShadow = o.cast ?? false;
    if (parent) parent.add(m); return m;
  }
  return { M, B, Bp, R, C, P, paint, std, T, env };
}
