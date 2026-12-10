// Modelo 3D de la casa. Todas las medidas se toman sobre la imagen de referencia (en píxeles)
// y se convierten a metros con la escala S = 0.02 m/px  (la casa mide ~12 x 16 m).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { makeMaterials } from './textures.js';

export const S = 0.02, OX = 65, OY = 155;
export const FL = 0.4;     // altura del piso terminado sobre el terreno
export const WH = 2.8;     // altura de paredes
export const X = (x) => (x - OX) * S;
export const Z = (y) => (y - OY) * S;

// ---------- utilidades de geometría ----------
function boxGeo(w, h, d, tile = 1.0) {
  const g = new THREE.BoxGeometry(w, h, d);
  const uv = g.attributes.uv;
  const dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
  for (let f = 0; f < 6; f++) for (let i = 0; i < 4; i++) {
    const k = f * 4 + i;
    uv.setXY(k, uv.getX(k) * dims[f][0] / tile, uv.getY(k) * dims[f][1] / tile);
  }
  return g;
}
function mesh(parent, geo, mat, x = 0, y = 0, z = 0, shadow = true) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(x, y, z);
  m.castShadow = shadow; m.receiveShadow = true;
  parent.add(m);
  return m;
}
// caja con la base en y
function B(p, w, h, d, mat, x = 0, y = 0, z = 0, ry = 0, tile = 1.0) {
  const m = mesh(p, boxGeo(w, h, d, tile), mat, x, y + h / 2, z);
  m.rotation.y = ry; return m;
}
function RB(p, w, h, d, r, mat, x = 0, y = 0, z = 0) {
  return mesh(p, new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2 - 0.001, h / 2 - 0.001, d / 2 - 0.001)), mat, x, y + h / 2, z);
}
function CY(p, rt, rb, h, mat, x = 0, y = 0, z = 0, seg = 16) {
  return mesh(p, new THREE.CylinderGeometry(rt, rb, h, seg), mat, x, y + h / 2, z);
}
function grp(p, x = 0, y = 0, z = 0, ry = 0) {
  const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.y = ry; p.add(g); return g;
}

export function buildHouse() {
  const { M } = makeMaterials();
  const root = new THREE.Group(); root.name = 'Casa';
  const inner = new THREE.Group(); inner.position.y = FL; inner.name = 'Planta'; root.add(inner);
  const roofGroup = new THREE.Group(); roofGroup.name = 'Techo'; inner.add(roofGroup);
  const colliders = [];     // AABB en planta (metros): {x0,z0,x1,z1}
  const doors = [];
  const lights = [];
  const addCol = (x0, z0, x1, z1) => colliders.push({ x0: Math.min(x0, x1), z0: Math.min(z0, z1), x1: Math.max(x0, x1), z1: Math.max(z0, z1) });
  const colPx = (x0, y0, x1, y1) => addCol(X(x0), Z(y0), X(x1), Z(y1));

  // ================= PAREDES =================
  function addWindow(ax, fixed, c, w, sill, hh, t) {
    const g = grp(inner, ax === 'h' ? c : fixed, 0, ax === 'h' ? fixed : c, ax === 'h' ? 0 : Math.PI / 2);
    const n = Math.max(1, Math.round(w / 0.8));
    B(g, w, 0.05, 0.07, M.alu, 0, sill, 0); B(g, w, 0.05, 0.07, M.alu, 0, sill + hh - 0.05, 0);
    B(g, 0.05, hh, 0.07, M.alu, -w / 2 + 0.025, sill, 0); B(g, 0.05, hh, 0.07, M.alu, w / 2 - 0.025, sill, 0);
    for (let i = 1; i < n; i++) B(g, 0.04, hh, 0.06, M.alu, -w / 2 + (w * i) / n, sill, 0);
    mesh(g, new THREE.BoxGeometry(w - 0.06, hh - 0.06, 0.01), M.glass, 0, sill + hh / 2, 0, false);
    // repisa
    B(g, w + 0.12, 0.04, t + 0.12, M.white, 0, sill - 0.04, 0);
  }
  function addDoor(ax, fixed, c, w, hinge, swing, t, key) {
    // hinge: 'lo' bisagra en el extremo menor del eje; swing: +1/-1 dirección perpendicular
    const hc = hinge === 'lo' ? c - w / 2 : c + w / 2;
    const d0 = new THREE.Vector2(...(ax === 'h' ? [hinge === 'lo' ? 1 : -1, 0] : [0, hinge === 'lo' ? 1 : -1]));
    const n = new THREE.Vector2(...(ax === 'h' ? [0, swing] : [swing, 0]));
    const pivot = grp(inner, ax === 'h' ? hc : fixed, 0, ax === 'h' ? fixed : hc);
    const leaf = new THREE.Group(); pivot.add(leaf);
    const lw = w - 0.03;
    const m = B(leaf, lw, 2.05, 0.045, M.door, lw / 2, 0.01, 0, 0, 1.0);
    m.userData.door = key;
    // manija
    const hx = lw - 0.08;
    mesh(leaf, new THREE.SphereGeometry(0.03, 10, 8), M.steel, hx, 1.0, 0.04);
    mesh(leaf, new THREE.SphereGeometry(0.03, 10, 8), M.steel, hx, 1.0, -0.04);
    // marco
    const f = grp(inner, ax === 'h' ? c : fixed, 0, ax === 'h' ? fixed : c, ax === 'h' ? 0 : Math.PI / 2);
    B(f, 0.05, 2.1, t + 0.04, M.doorFrame, -w / 2 - 0.0, 0, 0); B(f, 0.05, 2.1, t + 0.04, M.doorFrame, w / 2, 0, 0);
    B(f, w + 0.05, 0.05, t + 0.04, M.doorFrame, 0, 2.1, 0);
    const D = { key, pivot, d0, n, open: 0, target: 0, hx: 0, hz: 0, max: 1.75 };
    D.hx = pivot.position.x; D.hz = pivot.position.z;
    doors.push(D);
    setDoor(D, 0);
  }
  function setDoor(D, a) {
    D.open = a;
    const th = a * D.max;
    const dx = D.d0.x * Math.cos(th) + D.n.x * Math.sin(th);
    const dz = D.d0.y * Math.cos(th) + D.n.y * Math.sin(th);
    D.pivot.rotation.y = Math.atan2(-dz, dx);
  }

  function wall(o) {
    const t = o.t || 0.12, h = o.h || WH;
    const ax = o.ax;
    const fixed = ax === 'h' ? Z(o.at) : X(o.at);
    const e0 = o.e0 ?? t / 2, e1 = o.e1 ?? t / 2;
    const A = ax === 'h' ? X : Z;
    const s0 = A(o.a) - e0, s1 = A(o.b) + e1;
    const extMat = o.dark ? M.wallExtDark : M.wallExt;
    const mats = [M.wallInt, M.wallInt, o.topMat || M.wallTop, M.wallInt, M.wallInt, M.wallInt];
    if (o.out) {
      const idx = { '+x': 0, '-x': 1, '+z': 4, '-z': 5 }[o.out];
      mats[idx] = extMat;
    }
    const ops = (o.op || []).map((p) => ({ ...p, cm: A(p.c) })).sort((a, b) => a.cm - b.cm);
    const piece = (lo, hi, y0, y1, solid) => {
      if (hi - lo < 0.01 || y1 - y0 < 0.01) return;
      const L = hi - lo, cen = (lo + hi) / 2;
      const m = ax === 'h'
        ? mesh(inner, boxGeo(L, y1 - y0, t), mats, cen, (y0 + y1) / 2, fixed)
        : mesh(inner, boxGeo(t, y1 - y0, L), mats, fixed, (y0 + y1) / 2, cen);
      if (solid) {
        if (ax === 'h') addCol(lo, fixed - t / 2, hi, fixed + t / 2); else addCol(fixed - t / 2, lo, fixed + t / 2, hi);
      }
      return m;
    };
    let cur = s0;
    ops.forEach((p, i) => {
      const lo = p.cm - p.w / 2, hi = p.cm + p.w / 2;
      piece(cur, lo, 0, h, true);
      if (p.type === 'window') {
        piece(lo, hi, 0, p.sill, false); piece(lo, hi, p.sill + p.hh, h, false);
        if (ax === 'h') addCol(lo, fixed - t / 2, hi, fixed + t / 2); else addCol(fixed - t / 2, lo, fixed + t / 2, hi);
        addWindow(ax, fixed, p.cm, p.w, p.sill, p.hh, t);
      } else {
        piece(lo, hi, 2.1, h, false);
        if (p.type === 'door') addDoor(ax, fixed, p.cm, p.w, p.hinge || 'lo', p.swing || 1, t, p.key || `puerta_${doors.length + 1}`);
      }
      cur = hi;
    });
    piece(cur, s1, 0, h, true);
  }

  // ---- Paredes exteriores (bloque, 20 cm) ----
  const EX = { t: 0.2 };
  wall({ ...EX, ax: 'h', at: 158, a: 68, b: 665, out: '-z', op: [
    { type: 'window', c: 128, w: 1.5, sill: 1.0, hh: 1.3 },
    { type: 'window', c: 400, w: 0.7, sill: 1.7, hh: 0.5 },
    { type: 'window', c: 585, w: 1.7, sill: 1.0, hh: 1.3 } ] });
  wall({ ...EX, ax: 'v', at: 665, a: 158, b: 975, out: '+x', op: [
    { type: 'window', c: 250, w: 1.7, sill: 1.0, hh: 1.3 },
    { type: 'window', c: 435, w: 0.7, sill: 1.7, hh: 0.5 },
    { type: 'window', c: 565, w: 1.7, sill: 1.0, hh: 1.3 },
    { type: 'window', c: 692, w: 0.7, sill: 1.7, hh: 0.5 },
    { type: 'window', c: 860, w: 1.7, sill: 1.0, hh: 1.3 } ] });
  wall({ ...EX, ax: 'h', at: 975, a: 460, b: 665, out: '+z', dark: true, op: [
    { type: 'window', c: 585, w: 1.6, sill: 1.0, hh: 1.3 } ] });
  wall({ ...EX, ax: 'v', at: 460, a: 900, b: 975, out: '-x', dark: true });
  wall({ ...EX, ax: 'h', at: 900, a: 68, b: 460, out: '+z', op: [
    { type: 'door', c: 112, w: 0.95, hinge: 'lo', swing: -1, key: 'Puerta terraza' },
    { type: 'window', c: 250, w: 3.0, sill: 0.9, hh: 1.4 },
    { type: 'door', c: 418, w: 1.05, hinge: 'hi', swing: -1, key: 'Puerta principal' } ] });
  wall({ ...EX, ax: 'v', at: 68, a: 158, b: 900, out: '-x', op: [
    { type: 'window', c: 258, w: 1.6, sill: 1.1, hh: 1.2 },
    { type: 'window', c: 490, w: 1.2, sill: 1.1, hh: 1.0 },
    { type: 'window', c: 765, w: 2.4, sill: 2.0, hh: 0.6 } ] });

  // ---- Paredes interiores (bloque, 12 cm) ----
  wall({ ax: 'v', at: 345, a: 158, b: 395, op: [{ type: 'door', c: 350, w: 0.9, hinge: 'lo', swing: -1, key: 'Puerta hab. 1' }] });
  wall({ ax: 'v', at: 262, a: 158, b: 305, op: [{ type: 'arch', c: 240, w: 1.2 }] });
  wall({ ax: 'h', at: 305, a: 262, b: 460, op: [{ type: 'door', c: 400, w: 0.8, hinge: 'lo', swing: 1, key: 'Puerta aseo' }] });
  wall({ ax: 'v', at: 460, a: 158, b: 372, op: [{ type: 'door', c: 345, w: 0.9, hinge: 'lo', swing: 1, key: 'Puerta hab. 2' }] });
  wall({ ax: 'v', at: 460, a: 495, b: 900, e1: 0.1, op: [
    { type: 'door', c: 522, w: 0.9, hinge: 'lo', swing: 1, key: 'Puerta hab. 3' },
    { type: 'door', c: 692, w: 0.8, hinge: 'lo', swing: -1, key: 'Puerta baño 2' },
    { type: 'door', c: 812, w: 0.9, hinge: 'lo', swing: 1, key: 'Puerta hab. 4' } ] });
  wall({ ax: 'h', at: 372, a: 460, b: 665 });
  wall({ ax: 'v', at: 515, a: 372, b: 495, op: [{ type: 'door', c: 445, w: 0.8, hinge: 'lo', swing: -1, key: 'Puerta baño 1' }] });
  wall({ ax: 'h', at: 495, a: 460, b: 665 });
  wall({ ax: 'h', at: 645, a: 460, b: 665 });
  wall({ ax: 'h', at: 740, a: 460, b: 665 });
  wall({ ax: 'h', at: 395, a: 68, b: 365 });
  wall({ ax: 'v', at: 285, a: 395, b: 535 });
  wall({ ax: 'h', at: 535, a: 285, b: 365, op: [{ type: 'door', c: 335, w: 0.8, hinge: 'lo', swing: -1, key: 'Puerta lavandería' }] });
  wall({ ax: 'v', at: 365, a: 395, b: 535 });
  wall({ ax: 'h', at: 612, a: 120, b: 250, h: 1.0, topMat: M.woodDark });   // media pared de cocina
  // columna
  B(inner, 0.55, WH, 0.9, M.wallInt, X(350), 0, Z(625)); colPx(335, 603, 365, 648);

  // ================= PISOS =================
  const sideMat = M.plinth;
  const floorBox = (x0, z0, x1, z1, top, h0 = -FL, topY = 0, side = sideMat) => {
    const w = x1 - x0, d = z1 - z0, h = topY - h0;
    const mats = [side, side, top, side, side, side];
    const g = boxGeo(w, h, d, 1.2);
    // la cara superior usa su propio mapeo
    const m = mesh(inner, g, mats, (x0 + x1) / 2, (h0 + topY) / 2, (z0 + z1) / 2); m.castShadow = false;
    return m;
  };
  floorBox(X(68) - 0.1, Z(158) - 0.1, X(460), Z(900) + 0.1, M.tile);
  floorBox(X(460), Z(158) - 0.1, X(665) + 0.1, Z(975) + 0.1, M.tile);
  // pisos de baños (cerámica azul-gris)
  const bathFloor = (x0, y0, x1, y1) => {
    const g = new THREE.PlaneGeometry(X(x1) - X(x0), Z(y1) - Z(y0)); g.rotateX(-Math.PI / 2);
    const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * (X(x1) - X(x0)) / 1.2, uv.getY(i) * (Z(y1) - Z(y0)) / 1.2);
    const m = mesh(inner, g, M.bathTile, (X(x0) + X(x1)) / 2, 0.004, (Z(y0) + Z(y1)) / 2, false);
  };
  bathFloor(515, 372, 665, 495); bathFloor(460, 645, 665, 740); bathFloor(345, 158, 460, 305);
  // alfombra / pisos madera del closet
  // terraza, descanso, escalones
  floorBox(X(35), Z(900) + 0.1, X(345), Z(1000), M.deck);
  floorBox(X(345), Z(900) + 0.1, X(458), Z(945), M.concrete);
  floorBox(X(345), Z(945), X(458), Z(965), M.concrete, -FL, -0.1);
  floorBox(X(345), Z(965), X(458), Z(985), M.concrete, -FL, -0.2);
  floorBox(X(345), Z(985), X(440), Z(1005), M.deck, -FL, -0.2);
  floorBox(X(35), Z(1005), X(440), Z(1105), M.deck, -FL, -0.2);
  // zócalo / losa de terreno
  const apron = new THREE.Mesh(boxGeo(X(665) - X(68) + 2.4, 0.02, Z(975) - Z(158) + 2.4, 1.2), M.concrete);
  apron.position.set((X(68) + X(665)) / 2, -FL + 0.01, (Z(158) + Z(975)) / 2); apron.receiveShadow = true; inner.add(apron);
  const path = new THREE.Mesh(boxGeo(1.8, 0.02, 14, 1.2), M.concrete);
  path.position.set(X(400), -FL + 0.012, Z(1105) + 6.8); path.receiveShadow = true; inner.add(path);
  const path2 = new THREE.Mesh(boxGeo(1.8, 0.02, 14, 1.2), M.concrete);
  path2.position.set(X(400), -FL + 0.012, Z(1105) + 6.8); inner.add(path2); path2.visible = false;

  // terraza: barandas
  const rail = (x0, z0, x1, z1, n, h = 0.95) => {
    const len = Math.hypot(x1 - x0, z1 - z0), ang = Math.atan2(-(z1 - z0), x1 - x0);
    const g = grp(inner, (x0 + x1) / 2, 0, (z0 + z1) / 2, ang);
    B(g, len, 0.06, 0.1, M.woodDark, 0, h, 0); B(g, len, 0.04, 0.05, M.rail, 0, 0.5, 0);
    for (let i = 0; i <= n; i++) B(g, 0.06, h, 0.06, M.rail, -len / 2 + (len * i) / n, 0, 0);
    for (let i = 0; i < n * 5; i++) B(g, 0.02, h - 0.08, 0.02, M.rail, -len / 2 + (len * (i + 0.5)) / (n * 5), 0.04, 0);
  };
  rail(X(35), Z(1000), X(345), Z(1000), 8); rail(X(35), Z(900) + 0.1, X(35), Z(1000), 3);
  addCol(X(35) - 0.1, Z(900), X(35), Z(1000)); addCol(X(35), Z(1000), X(345), Z(1000) + 0.1);
  addCol(X(345), Z(945), X(458), Z(945) + 0.1); addCol(X(345) - 0.05, Z(945), X(345), Z(1000));
  rail(X(35), Z(1105), X(440), Z(1105), 10, 0.9); rail(X(35), Z(1005), X(35), Z(1105), 3, 0.9);

  // ================= TECHO =================
  function gable(x0, x1, z0, z1, rise, zw0, zw1) {
    const g = grp(roofGroup, 0, WH, 0);
    const xm = (x0 + x1) / 2, half = xm - x0;
    const ang = Math.atan2(rise, half), len = Math.hypot(half, rise);
    const depth = z1 - z0;
    for (const side of [-1, 1]) {
      const geo = new THREE.BoxGeometry(len + 0.04, 0.07, depth);
      const uv = geo.attributes.uv;
      for (let k = 8; k < 12; k++) { const u = uv.getX(k), v = uv.getY(k); uv.setXY(k, v * depth / 0.9, u * len / 1.0); }
      const m = new THREE.Mesh(geo, [M.roofEdge, M.roofEdge, M.roof, M.roofEdge, M.roofEdge, M.roofEdge]);
      m.position.set(xm + side * half / 2, rise / 2 + 0.035, (z0 + z1) / 2);
      m.rotation.z = -side * ang;
      m.castShadow = m.receiveShadow = true; g.add(m);
    }
    B(g, 0.22, 0.1, depth + 0.02, M.roofEdge, xm, rise - 0.02, (z0 + z1) / 2);   // cumbrera
    // frontones triangulares (remate de bloque)
    const sh = new THREE.Shape(); sh.moveTo(x0 + 0.1, 0); sh.lineTo(x1 - 0.1, 0); sh.lineTo(xm, rise - 0.04); sh.closePath();
    const gm = new THREE.MeshStandardMaterial({ color: 0xf0ebe2, roughness: 0.95, side: THREE.DoubleSide });
    for (const zz of [zw0, zw1]) {
      const m = new THREE.Mesh(new THREE.ShapeGeometry(sh), gm); m.position.set(0, 0, zz); m.castShadow = true; m.receiveShadow = true;
      g.add(m);
    }
    return g;
  }
  const ov = 0.55;
  // bloque izquierdo (sala/cocina/hab.1) y bloque derecho (hab. 2-4 y baños)
  gable(X(68) - ov, X(460) + 0.1, Z(158) - ov, Z(900) + ov, 1.35, Z(158) - 0.1, Z(900) + 0.1);
  gable(X(460) - 0.1, X(665) + ov, Z(158) - ov, Z(975) + ov, 0.85, Z(158) - 0.1, Z(975) + 0.1);
  // cielo raso
  const ceil1 = B(roofGroup, X(460) - X(68) + 0.2, 0.05, Z(900) - Z(158) + 0.2, M.ceiling, (X(68) + X(460)) / 2, WH - 0.05, (Z(158) + Z(900)) / 2);
  const ceil2 = B(roofGroup, X(665) - X(460) + 0.2, 0.05, Z(975) - Z(158) + 0.2, M.ceiling, (X(460) + X(665)) / 2, WH - 0.05, (Z(158) + Z(975)) / 2);
  ceil1.castShadow = ceil2.castShadow = false;

  // ================= MOBILIARIO =================
  const at = (x, y) => [X(x), Z(y)];

  function bed(x, y, dir, W = 1.6, L = 2.0) {
    // dir: +1 cabecera hacia -x (pared izquierda) / -1 cabecera hacia +x (pared derecha)
    const [bx, bz] = at(x, y);
    const g = grp(inner, bx, 0, bz, dir > 0 ? 0 : Math.PI);
    B(g, L, 0.28, W, M.woodDark, 0, 0, 0, 0, 0.8);
    B(g, 0.08, 1.0, W + 0.12, M.woodDark, -L / 2 - 0.02, 0, 0, 0, 0.8);
    RB(g, L - 0.08, 0.22, W - 0.1, 0.05, M.sheet, 0.02, 0.28, 0);
    RB(g, L * 0.58, 0.06, W - 0.04, 0.03, M.blue, L * 0.2, 0.49, 0);
    RB(g, 0.3, 0.07, W - 0.04, 0.03, M.blueLight, L * 0.01, 0.5, 0);
    RB(g, 0.4, 0.13, 0.62, 0.05, M.pillow, -L / 2 + 0.3, 0.5, -W / 4);
    RB(g, 0.4, 0.13, 0.62, 0.05, M.pillow, -L / 2 + 0.3, 0.5, W / 4);
    const wx = Math.cos(dir > 0 ? 0 : Math.PI), r = dir > 0 ? 1 : -1;
    // colisión (aprox. caja alineada)
    const cx = bx - r * 0.0, cz = bz;
    addCol(cx - L / 2 - 0.1, cz - W / 2 - 0.1, cx + L / 2, cz + W / 2 + 0.1);
    return g;
  }
  function lamp(parent, x, y, z) {
    CY(parent, 0.05, 0.07, 0.04, M.black, x, y, z, 12);
    CY(parent, 0.012, 0.012, 0.22, M.steel, x, y + 0.04, z, 8);
    const s = mesh(parent, new THREE.CylinderGeometry(0.1, 0.15, 0.17, 14, 1, true), M.warm, x, y + 0.35, z, false);
    s.material = new THREE.MeshStandardMaterial({ color: 0xfff1c9, emissive: 0xffd58a, emissiveIntensity: 1.4, side: THREE.DoubleSide });
  }
  function nightstand(x, y) {
    const [nx, nz] = at(x, y);
    const g = grp(inner, nx, 0, nz);
    B(g, 0.42, 0.5, 0.42, M.woodLight, 0, 0.0, 0); B(g, 0.38, 0.02, 0.01, M.black, 0, 0.25, 0.215);
    lamp(g, 0, 0.5, 0);
    addCol(nx - 0.22, nz - 0.22, nx + 0.22, nz + 0.22);
  }
  function wardrobe(x, y, w, rot = 0, h = 2.3) {
    const [wx, wz] = at(x, y);
    const g = grp(inner, wx, 0, wz, rot);
    B(g, 0.6, h, w, M.woodLight, 0, 0, 0, 0, 0.8);
    const n = Math.max(2, Math.round(w / 0.55));
    for (let i = 0; i <= n; i++) B(g, 0.02, h - 0.1, 0.012, M.woodDark, 0.31, 0.05, -w / 2 + (w * i) / n);
    for (let i = 0; i < n; i += 1) B(g, 0.03, 0.22, 0.02, M.steel, 0.32, 1.1, -w / 2 + (w * (i + 0.5)) / n - 0.04);
    B(g, 0.03, 0.22, 0.02, M.steel, 0.32, 1.1, 0);
    const c = rot % Math.PI === 0 ? [0.6, w] : [w, 0.6];
    addCol(wx - c[0] / 2, wz - c[1] / 2, wx + c[0] / 2, wz + c[1] / 2);
  }
  function plant(parent, x, y, z, s = 1, potMat = M.pot, leaves = 11) {
    const g = grp(parent, x, y, z);
    CY(g, 0.24 * s, 0.17 * s, 0.4 * s, potMat, 0, 0, 0, 16);
    CY(g, 0.22 * s, 0.22 * s, 0.02, M.woodDark, 0, 0.4 * s, 0, 12);
    const geo = new THREE.SphereGeometry(1, 8, 6);
    for (let i = 0; i < leaves; i++) {
      const h = new THREE.Group(); h.position.y = 0.4 * s;
      h.rotation.set(0, (i / leaves) * Math.PI * 2 + i, 0);
      const t = new THREE.Group(); t.rotation.x = 0.25 + 0.7 * ((i * 37 % 10) / 10); h.add(t);
      const m = new THREE.Mesh(geo, i % 3 === 0 ? M.leafLight : M.leaf);
      const len = (0.33 + 0.18 * ((i * 53 % 7) / 7)) * s;
      m.scale.set(0.07 * s, len, 0.02 * s); m.position.y = len; m.castShadow = true; t.add(m);
      g.add(m.parent.parent === g ? m : h);
    }
    return g;
  }
  function toilet(x, y, rot) {
    const [tx, tz] = at(x, y);
    const g = grp(inner, tx, 0, tz, rot);   // el respaldo está en -x local (pared)
    B(g, 0.2, 0.42, 0.34, M.ceramic, -0.15, 0, 0);            // tanque inferior
    B(g, 0.2, 0.34, 0.38, M.ceramic, -0.12, 0.42, 0);         // tanque
    const bowl = mesh(g, new THREE.SphereGeometry(0.2, 18, 12), M.ceramic, 0.12, 0.28, 0); bowl.scale.set(1.2, 0.7, 0.9);
    CY(g, 0.17, 0.12, 0.28, M.ceramic, 0.12, 0, 0, 16);
    const seat = mesh(g, new THREE.CylinderGeometry(0.19, 0.19, 0.03, 18), M.white, 0.14, 0.4, 0); seat.scale.set(1.15, 1, 0.9);
    B(g, 0.05, 0.03, 0.08, M.steel, -0.12, 0.76, 0);
    const c = Math.abs(Math.sin(rot)) > 0.5 ? [0.55, 0.7] : [0.7, 0.55];
    addCol(tx - c[0] / 2, tz - c[1] / 2, tx + c[0] / 2, tz + c[1] / 2);
  }
  function bidet(x, y, rot) {
    const [tx, tz] = at(x, y);
    const g = grp(inner, tx, 0, tz, rot);
    B(g, 0.15, 0.35, 0.3, M.ceramic, -0.15, 0, 0);
    const bowl = mesh(g, new THREE.SphereGeometry(0.18, 16, 10), M.ceramic, 0.06, 0.28, 0); bowl.scale.set(1.2, 0.6, 0.85);
    CY(g, 0.15, 0.1, 0.28, M.ceramic, 0.06, 0, 0, 14);
    CY(g, 0.015, 0.015, 0.08, M.steel, -0.1, 0.4, 0, 8);
  }
  function vanity(x, y, rot, w = 0.85) {
    const [vx, vz] = at(x, y);
    const g = grp(inner, vx, 0, vz, rot);       // espalda en -x local
    B(g, 0.46, 0.8, w, M.woodLight, 0, 0, 0, 0, 0.8);
    B(g, 0.5, 0.04, w + 0.02, M.ceramic, 0, 0.8, 0);
    const b = mesh(g, new THREE.CylinderGeometry(0.17, 0.12, 0.08, 20), M.white, 0.04, 0.84, 0); b.scale.set(1, 1, 1);
    CY(g, 0.012, 0.012, 0.18, M.steel, -0.14, 0.84, 0, 8); B(g, 0.12, 0.015, 0.015, M.steel, -0.09, 1.0, 0);
    B(g, 0.02, 0.8, w - 0.3, M.mirror, -0.23, 1.15, 0);
    const c = Math.abs(Math.sin(rot)) > 0.5 ? [w, 0.55] : [0.55, w];
    addCol(vx - c[0] / 2, vz - c[1] / 2, vx + c[0] / 2, vz + c[1] / 2);
  }
  function shower(x, y, sx, sz, rot) {
    const [px, pz] = at(x, y);
    const g = grp(inner, px, 0, pz, rot);
    B(g, sx, 0.05, sz, M.ceramic, 0, 0.0, 0);
    mesh(g, new THREE.BoxGeometry(0.02, 2.0, sz), M.glass, -sx / 2 + 0.01, 1.0, 0, false);
    mesh(g, new THREE.BoxGeometry(sx, 2.0, 0.02), M.glass, 0, 1.0, -sz / 2 + 0.01, false);
    CY(g, 0.012, 0.012, 1.0, M.steel, sx / 2 - 0.1, 1.2, sz / 2 - 0.05, 8);
    B(g, 0.2, 0.012, 0.012, M.steel, sx / 2 - 0.2, 2.15, sz / 2 - 0.05);
    CY(g, 0.09, 0.09, 0.015, M.steel, sx / 2 - 0.3, 2.14, sz / 2 - 0.05, 14);
    const c = Math.abs(Math.sin(rot)) > 0.5 ? [sz, sx] : [sx, sz];
    addCol(px - c[0] / 2, pz - c[1] / 2, px + c[0] / 2, pz + c[1] / 2);
  }

  // ---------- HABITACIÓN 1 (principal) ----------
  bed(125, 288, 1, 1.7, 2.05);            // cabecera contra pared izquierda
  nightstand(86, 232); nightstand(86, 346);
  // armario vestidor (closet walk-in)
  {
    const [cx, cz] = at(300, 232);
    const g = grp(inner, cx, 0, cz);
    B(g, 1.55, 0.04, 0.4, M.woodDark, 0, 0, -1.2 + 0);
    // estantes al fondo (pared superior) y a la derecha
    B(g, 1.5, 2.2, 0.5, M.woodLight, 0, 0, -1.1, 0, 0.8);
    for (let i = 0; i < 4; i++) B(g, 1.46, 0.025, 0.48, M.woodDark, 0, 0.5 + i * 0.5, -1.09);
    B(g, 0.5, 2.2, 1.6, M.woodLight, 0.55, 0, -0.1, 0, 0.8);
    const cl = [M.clothA, M.clothB, M.clothC, M.clothD];
    for (let i = 0; i < 14; i++) B(g, 0.07, 0.7, 0.4, cl[i % 4], -0.7 + i * 0.1, 1.05, -0.9);
    CY(g, 0.012, 0.012, 1.6, M.steel, 0.0, 1.8, 0.1, 6).rotation.z = Math.PI / 2;
    addCol(cx - 0.8, cz - 1.3, cx + 0.8, cz - 0.7);
  }
  // cómoda
  {
    const [dx, dz] = at(205, 377);
    B(inner, 1.1, 0.85, 0.5, M.woodLight, dx, 0, dz, 0, 0.8); addCol(dx - 0.55, dz - 0.25, dx + 0.55, dz + 0.25);
  }
  plant(inner, X(88), 0, Z(385), 0.9, M.potDark, 9);

  // ---------- ASEO (junto al vestidor) ----------
  toilet(362, 215, 0); vanity(445, 250, Math.PI, 0.7);
  // pequeño lavamanos en pared opuesta
  // ---------- HABITACIÓN 2 ----------
  bed(603, 292, -1, 1.5, 2.0); nightstand(642, 239); nightstand(642, 345);
  wardrobe(484, 245, 2.2, 0);
  // ---------- BAÑO 1 ----------
  vanity(524, 396, 0, 0.8); toilet(642, 430, Math.PI); bidet(642, 395, Math.PI);
  shower(634, 466, 1.0, 1.0, 0);
  // ---------- HABITACIÓN 3 ----------
  bed(603, 578, -1, 1.5, 2.0); nightstand(642, 526); nightstand(642, 631);
  wardrobe(484, 598, 1.7, 0);
  // ---------- BAÑO 2 ----------
  shower(635, 673, 1.0, 1.0, Math.PI / 2);
  vanity(500, 722, Math.PI / 2, 0.8); toilet(560, 722, Math.PI / 2); bidet(592, 722, Math.PI / 2);
  // ---------- HABITACIÓN 4 ----------
  bed(603, 856, -1, 1.5, 2.0); nightstand(642, 804); nightstand(642, 909);
  wardrobe(484, 908, 2.4, 0);
  plant(inner, X(560), 0, Z(950), 0.9, M.potDark, 9);

  // ---------- COCINA ----------
  function counter(x0, y0, x1, y1) {
    // caja alineada a ejes en píxeles
    const X0 = X(x0), Z0 = Z(y0), X1 = X(x1), Z1 = Z(y1);
    const w = X1 - X0, d = Z1 - Z0, cx = (X0 + X1) / 2, cz = (Z0 + Z1) / 2;
    B(inner, w, 0.85, d, M.woodLight, cx, 0, cz, 0, 0.7);
    B(inner, w + 0.02, 0.04, d + 0.03, M.stone, cx, 0.85, cz);
    // juntas de puertas
    const long = w > d, n = Math.max(1, Math.round((long ? w : d) / 0.55));
    for (let i = 1; i < n; i++) {
      const o = ((long ? w : d) * i) / n - (long ? w : d) / 2;
      if (long) B(inner, 0.012, 0.7, 0.012, M.woodDark, cx + o, 0.08, cz + d / 2 + 0.003); else B(inner, 0.012, 0.7, 0.012, M.woodDark, cx + w / 2 + 0.003, 0.08, cz + o);
    }
    addCol(X0, Z0, X1, Z1);
  }
  counter(73, 398, 282, 430);            // línea superior
  counter(73, 430, 105, 566);            // línea izquierda
  // gabinetes altos
  B(inner, X(282) - X(110), 0.7, 0.34, M.woodLight, (X(110) + X(282)) / 2, 1.55, Z(397) + 0.17, 0, 0.7);
  // estufa (en línea izquierda)
  {
    const [sx, sz] = at(89, 490);
    B(inner, 0.62, 0.02, 0.62, M.black, sx, 0.89, sz);
    for (const [ox, oz] of [[-0.14, -0.14], [0.14, -0.14], [-0.14, 0.14], [0.14, 0.14]]) CY(inner, 0.08, 0.08, 0.015, M.steel, sx + ox, 0.91, sz + oz, 16);
    B(inner, 0.01, 0.55, 0.45, M.steel, sx + 0.31, 0.2, sz);  // puerta horno
  }
  // fregadero (en línea superior)
  {
    const [fx, fz] = at(190, 414);
    B(inner, 0.7, 0.03, 0.42, M.steel, fx, 0.88, fz);
    B(inner, 0.62, 0.02, 0.34, M.black, fx, 0.895, fz);
    CY(inner, 0.015, 0.015, 0.28, M.steel, fx, 0.88, fz - 0.15, 8); B(inner, 0.015, 0.015, 0.16, M.steel, fx, 1.15, fz - 0.08);
  }
  // nevera
  {
    const [rx, rz] = at(93, 589);
    B(inner, 0.8, 1.85, 0.72, M.steel, rx, 0, rz); B(inner, 0.02, 0.9, 0.03, M.black, rx + 0.41, 0.9, rz - 0.2); B(inner, 0.02, 0.5, 0.03, M.black, rx + 0.41, 0.2, rz - 0.2);
    B(inner, 0.01, 0.02, 0.7, M.black, rx + 0.41, 0.68, rz); addCol(rx - 0.4, rz - 0.36, rx + 0.4, rz + 0.36);
  }
  // isla con taburetes
  {
    const [ix, iz] = at(180, 545);
    B(inner, 2.0, 0.9, 0.9, M.woodLight, ix, 0, iz, 0, 0.7); B(inner, 2.1, 0.05, 1.0, M.stoneLight, ix, 0.9, iz);
    addCol(ix - 1.05, iz - 0.5, ix + 1.05, iz + 0.5);
    for (let i = -1; i <= 1; i++) {
      const sx = ix + i * 0.7, sz = iz + 0.75;
      CY(inner, 0.17, 0.17, 0.05, M.woodDark, sx, 0.66, sz, 18);
      CY(inner, 0.02, 0.02, 0.66, M.steel, sx, 0, sz, 8); CY(inner, 0.14, 0.14, 0.02, M.steel, sx, 0, sz, 14);
      addCol(sx - 0.2, sz - 0.2, sx + 0.2, sz + 0.2);
    }
  }
  // lavandería: lavadora + secadora + tendedero
  {
    const [wx, wz] = at(318, 425);
    for (const dx of [-0.3, 0.3]) {
      B(inner, 0.58, 0.85, 0.6, M.white, wx + dx, 0, wz);
      CY(inner, 0.2, 0.2, 0.02, M.black, wx + dx, 0.43, wz + 0.31, 18).rotation.x = Math.PI / 2;
    }
    addCol(wx - 0.65, wz - 0.32, wx + 0.65, wz + 0.32);
    B(inner, X(362) - X(290), 0.04, 0.3, M.woodLight, (X(290) + X(362)) / 2, 1.5, Z(395) + 0.16);
  }
  // ---------- COMEDOR (junto a la cocina) ----------
  {
    const [tx, tz] = at(300, 572);
    B(inner, 0.9, 0.05, 1.5, M.woodLight, tx, 0.72, tz, 0, 0.7);
    for (const [ox, oz] of [[-0.4, -0.7], [0.4, -0.7], [-0.4, 0.7], [0.4, 0.7]]) B(inner, 0.06, 0.72, 0.06, M.woodDark, tx + ox, 0, tz + oz);
    addCol(tx - 0.5, tz - 0.8, tx + 0.5, tz + 0.8);
    const chair = (cx, cz, rot) => {
      const g = grp(inner, cx, 0, cz, rot);
      RB(g, 0.42, 0.06, 0.42, 0.02, M.woodDark, 0, 0.45, 0);
      for (const [ox, oz] of [[-0.18, -0.18], [0.18, -0.18], [-0.18, 0.18], [0.18, 0.18]]) B(g, 0.04, 0.45, 0.04, M.woodDark, ox, 0, oz);
      B(g, 0.04, 0.45, 0.42, M.woodDark, -0.2, 0.5, 0);
      B(g, 0.03, 0.4, 0.38, M.sofaDark, -0.18, 0.55, 0);
      addCol(cx - 0.25, cz - 0.25, cx + 0.25, cz + 0.25);
    };
    for (const oz of [-0.4, 0.4]) { chair(tx - 0.72, tz + oz, 0); chair(tx + 0.72, tz + oz, Math.PI); }
  }

  // ---------- SALA ----------
  {
    // alfombra
    const [rx, rz] = at(188, 780);
    const rg = new THREE.PlaneGeometry(2.8, 4.0); rg.rotateX(-Math.PI / 2);
    const rug = mesh(inner, rg, M.rug, rx, 0.012, rz, false); rug.material = M.rug.clone(); rug.material.polygonOffset = true; rug.material.polygonOffsetFactor = -3;
    // sofá en L (respaldo contra el norte, lado largo hacia el este)
    const sofa = (cx, cz, len, rot) => {
      const g = grp(inner, cx, 0, cz, rot);
      RB(g, len, 0.4, 0.95, 0.06, M.sofa, 0, 0.08, 0);
      RB(g, len, 0.5, 0.24, 0.08, M.sofa, 0, 0.35, -0.36);
      RB(g, 0.22, 0.28, 0.95, 0.07, M.sofaDark, -len / 2 + 0.11, 0.45, 0);
      RB(g, 0.22, 0.28, 0.95, 0.07, M.sofaDark, len / 2 - 0.11, 0.45, 0);
      const n = Math.max(2, Math.round(len / 0.9));
      for (let i = 0; i < n; i++) RB(g, (len - 0.44) / n - 0.02, 0.14, 0.66, 0.06, M.sofa, -len / 2 + 0.22 + ((len - 0.44) * (i + 0.5)) / n, 0.48, 0.1);
      for (let i = 0; i < n; i += 1) RB(g, 0.4, 0.4, 0.14, 0.06, i % 2 ? M.blue : M.sofaDark, -len / 2 + 0.5 + i * 0.9, 0.58, -0.27).rotation.x = -0.25;
      return g;
    };
    const [s1x, s1z] = at(210, 668);
    sofa(s1x, s1z, 2.7, 0);
    const [s2x, s2z] = at(278, 765);
    sofa(s2x, s2z, 2.7, -Math.PI / 2);   // mirando al oeste
    colPx(143, 648, 276, 692); colPx(255, 695, 302, 835);
    // mesa de centro
    const [cx, cz] = at(192, 772);
    B(inner, 0.9, 0.04, 1.2, M.woodLight, cx, 0.38, cz, 0, 0.7);
    for (const [ox, oz] of [[-0.4, -0.55], [0.4, -0.55], [-0.4, 0.55], [0.4, 0.55]]) B(inner, 0.05, 0.38, 0.05, M.woodDark, cx + ox, 0, cz + oz);
    B(inner, 0.5, 0.025, 0.7, M.white, cx, 0.42, cz).material = M.white;
    plant(inner, cx, 0.42, cz, 0.35, M.potDark, 6);
    addCol(cx - 0.5, cz - 0.65, cx + 0.5, cz + 0.65);
    // sillón
    const [ax, az] = at(168, 836);
    const ar = grp(inner, ax, 0, az, -0.8);
    RB(ar, 0.9, 0.35, 0.85, 0.08, M.sofa, 0, 0.1, 0); RB(ar, 0.9, 0.55, 0.2, 0.08, M.sofa, 0, 0.3, 0.33);
    RB(ar, 0.15, 0.3, 0.85, 0.06, M.sofaDark, -0.38, 0.35, 0); RB(ar, 0.15, 0.3, 0.85, 0.06, M.sofaDark, 0.38, 0.35, 0);
    addCol(ax - 0.5, az - 0.5, ax + 0.5, az + 0.5);
    // TV y mueble
    const [tx, tz] = at(88, 765);
    B(inner, 0.42, 0.5, 3.2, M.woodDark, tx, 0, tz, 0, 0.8);
    B(inner, 0.05, 0.95, 1.75, M.black, tx - 0.08, 1.0, tz);
    B(inner, 0.01, 0.88, 1.68, M.screen, tx - 0.05, 1.03, tz);
    B(inner, 0.04, 0.16, 0.5, M.black, tx + 0.03, 0.5, tz + 0.7);
    addCol(tx - 0.22, tz - 1.6, tx + 0.22, tz + 1.6);
    // jardinera divisoria con plantas
    const [jx, jz] = at(346, 782);
    B(inner, 0.7, 0.45, 2.8, M.potDark, jx, 0, jz); addCol(jx - 0.35, jz - 1.4, jx + 0.35, jz + 1.4);
    for (let i = -1; i <= 1; i++) plant(inner, jx, 0.45, jz + i * 0.9, 0.6, M.potDark, 10).children[0].visible = false;
    // mueble lateral con plantas junto al pasillo
    const [mx, mz] = at(440, 705);
    B(inner, 0.4, 0.75, 1.6, M.woodLight, mx, 0, mz, 0, 0.8); addCol(mx - 0.2, mz - 0.8, mx + 0.2, mz + 0.8);
    plant(inner, mx, 0.75, mz - 0.4, 0.55); plant(inner, mx, 0.75, mz + 0.4, 0.45);
    plant(inner, X(437), 0, Z(655), 0.7); plant(inner, X(437), 0, Z(868), 0.7);
    // buró cerca de la puerta
    const [bx, bz] = at(113, 872);
  }
  // plantas de terraza
  plant(inner, X(62), 0, Z(965), 1.25, M.pot, 14); plant(inner, X(300), 0, Z(965), 1.25, M.pot, 14);
  plant(inner, X(180), 0, Z(975), 1.0, M.potDark, 10);
  // banca de terraza
  {
    const [bx, bz] = at(190, 935);
    B(inner, 1.6, 0.08, 0.45, M.woodDark, bx, 0.42, bz); B(inner, 0.06, 0.42, 0.4, M.woodDark, bx - 0.7, 0, bz); B(inner, 0.06, 0.42, 0.4, M.woodDark, bx + 0.7, 0, bz);
    addCol(bx - 0.85, bz - 0.25, bx + 0.85, bz + 0.25);
  }

  // ================= LUCES INTERIORES =================
  const roomLights = [
    ['Hab. 1', 170, 275], ['Vestidor', 300, 230], ['Aseo', 400, 230], ['Hab. 2', 560, 265], ['Baño 1', 590, 435],
    ['Hab. 3', 560, 570], ['Baño 2', 570, 692], ['Hab. 4', 565, 860], ['Cocina', 180, 500], ['Lavandería', 325, 465],
    ['Sala', 230, 760], ['Pasillo', 410, 450], ['Comedor', 330, 640]];
  roomLights.forEach(([n, px, py]) => {
    const L = new THREE.PointLight(0xfff0d6, 3.4, 9, 1.3);
    L.position.set(X(px), WH - 0.8, Z(py)); L.userData.room = n; inner.add(L); lights.push(L);
  });

  // ================= ENTORNO =================
  const env = new THREE.Group(); env.name = 'Entorno'; root.add(env);
  const gm = M.grass.clone(); gm.map = M.grass.map.clone(); gm.map.repeat.set(80, 80); gm.map.needsUpdate = true;
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), gm);
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; env.add(ground);
  function tree(x, z, s = 1) {
    const g = grp(env, x, 0, z);
    CY(g, 0.18 * s, 0.28 * s, 3.2 * s, M.trunk, 0, 0, 0, 8);
    const cm = new THREE.MeshStandardMaterial({ color: 0x3f7f32, roughness: 0.9, flatShading: true });
    for (const [ox, oy, oz, r] of [[0, 3.6, 0, 1.7], [0.9, 3.1, 0.3, 1.2], [-0.8, 3.3, -0.5, 1.3], [0.1, 4.6, 0.2, 1.1]]) {
      const m = new THREE.Mesh(new THREE.IcosahedronGeometry(r * s, 1), cm); m.position.set(ox * s, oy * s, oz * s); m.castShadow = Math.hypot(x - X(366), z - Z(566)) < 19; m.receiveShadow = true; g.add(m);
    }
  }
  function bush(x, z, s = 1) {
    const m = new THREE.Mesh(new THREE.IcosahedronGeometry(0.55 * s, 1), new THREE.MeshStandardMaterial({ color: 0x3c7a30, roughness: 0.9, flatShading: true }));
    m.position.set(x, 0.4 * s, z); m.scale.y = 0.8; m.castShadow = true; m.receiveShadow = true; env.add(m);
  }
  const cx = X(366), cz = Z(566);
  [[-31, 4, 1.1], [-29, 19, 1.2], [-27, -14, 1.0], [31, 2, 1.2], [30, 17, 1.1], [28, -12, 1.3], [-9, -25, 1.2], [11, -27, 1.1], [1, -31, 1.3], [-25, 33, 1.2], [27, 31, 1.1], [17, 41, 1.3], [-15, 42, 1.2], [-38, 30, 1.3], [40, 12, 1.2]]
    .forEach(([dx, dz, s]) => tree(cx + dx, cz + dz, s));
  for (let i = 0; i < 9; i++) { bush(X(80) + i * 1.4 - 1.4, Z(158) - 1.35, 0.9 + (i % 3) * 0.15); }
  for (let i = 0; i < 6; i++) { bush(X(665) + 1.4, Z(200) + i * 1.5 + (i > 2 ? 3 : 0), 0.85); }
  for (let i = 0; i < 4; i++) { bush(X(68) - 1.2, Z(500) + i * 2.3, 0.85); }
  bush(X(30), Z(1110), 1.0); bush(X(445), Z(1110), 1.1); bush(X(480), Z(980), 1.0); bush(X(600), Z(1010), 1.2); bush(X(640), Z(990), 1.0);

  const info = {
    center: new THREE.Vector3(X(366), 0, Z(566)),
    colliders, doors, lights, roofGroup, setDoor,
  };
  return { root, inner, ...info };
}

// ---------- cielo y luces globales ----------
export function addSky(scene) {
  const g = new THREE.SphereGeometry(500, 24, 16);
  const col = [];
  const top = new THREE.Color(0x5b9be0), mid = new THREE.Color(0xbfdcf7), bot = new THREE.Color(0xe9f1f7);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i) / 500;
    const c = new THREE.Color();
    if (y > 0) c.copy(mid).lerp(top, Math.pow(y, 0.6)); else c.copy(mid).lerp(bot, Math.min(1, -y * 3));
    col.push(c.r, c.g, c.b);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  const sky = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false, depthWrite: false }));
  scene.add(sky);
  scene.fog = new THREE.Fog(0xd5e6f5, 90, 330);
  return sky;
}

export function addSun(scene, center, quality = 2048) {
  const hemi = new THREE.HemisphereLight(0xdcecff, 0xb7ad9f, 1.1);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff3dc, 3.1);
  sun.position.set(center.x - 18, 34, center.z + 26);
  sun.target.position.copy(center);
  sun.castShadow = true;
  sun.shadow.mapSize.set(quality, quality);
  const c = sun.shadow.camera; c.left = -24; c.right = 24; c.top = 24; c.bottom = -24; c.near = 1; c.far = 120;
  sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03;
  scene.add(sun, sun.target);
  return { hemi, sun };
}
