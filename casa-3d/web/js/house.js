// Construye la casa completa (estructura, carpintería, techo extraíble, mobiliario, terreno)
import * as THREE from 'three';
import { FOOT, T_EXT, FLOOR_Y, CEIL_Y, WALL_TOP, ROOF_PITCH, PORCH, ROOMS, WALLS, FURN } from './plan.js';
import { makeKit, planarUV } from './kit.js';
import { buildPiece } from './furniture.js';

export function buildHouse(T, env, opts = {}) {
  const K = makeKit(T, env), { M, B, Bp, R, C } = K;
  const root = new THREE.Group(); root.name = 'casa';
  const structure = new THREE.Group(), roof = new THREE.Group(), site = new THREE.Group(), furn = new THREE.Group(), labels = new THREE.Group();
  root.add(structure, roof, site, furn, labels);
  const fans = [], doors = [];

  // ------------------------------------------------------------------ MUROS
  const sideMat = (w, name) => name === 'ext' ? (w.extMat ? M[w.extMat] : M.ext) : M[name];
  function addWall(w) {
    const H = w.ext ? WALL_TOP : CEIL_Y;
    const horiz = w.axis === 'x';
    let { a, b } = w;
    if (w.ext && horiz) { a = Math.max(a, T_EXT); b = Math.min(b, FOOT.w - T_EXT); }   // las esquinas las cierran los muros E/O
    const mNeg = sideMat(w, w.neg), mPos = sideMat(w, w.pos), end = M.reveal, top = M.edge;
    const mats = horiz ? [end, end, top, top, mPos, mNeg] : [mPos, mNeg, top, top, end, end];
    const outSign = w.neg === 'ext' ? -1 : 1;
    const cuts = w.openings.map(o => {
      const y1 = FLOOR_Y + ((o.kind === 'door' || o.kind === 'open') ? 0 : o.sill);
      return { o, a: o.at - o.w / 2, b: o.at + o.w / 2, y1, y2: y1 + o.h };
    }).sort((p, q) => p.a - q.a);
    const piece = (pa, pb, y1, y2) => {
      if (pb - pa < 1e-4 || y2 - y1 < 1e-4) return;
      const L = pb - pa, hh = y2 - y1, ca = (pa + pb) / 2, yc = (y1 + y2) / 2;
      const m = horiz ? B(L, hh, w.t, mats, ca, yc, w.c, structure) : B(w.t, hh, L, mats, w.c, yc, ca, structure);
      if (w.ext && y1 < 0.6) {  // zócalo exterior
        const sh = Math.min(y2, 0.6) - y1, off = outSign * (w.t / 2 + 0.01);
        const sk = horiz ? B(L, sh, 0.022, M.skirt, ca, y1 + sh / 2, w.c + off, structure, { cast: false }) : B(0.022, sh, L, M.skirt, w.c + off, y1 + sh / 2, ca, structure, { cast: false });
      }
    };
    // recorte por franjas verticales (soporta aperturas superpuestas, p.ej. rejilla sobre una puerta)
    const xs = [a, b]; for (const c of cuts) { xs.push(Math.max(a, c.a), Math.min(b, c.b)); }
    const bp = [...new Set(xs.map(v => +v.toFixed(5)))].sort((p, q) => p - q);
    for (let i = 0; i < bp.length - 1; i++) {
      const xa = bp[i], xb = bp[i + 1]; if (xb - xa < 1e-4) continue;
      const blocked = cuts.filter(c => c.a <= xa + 1e-4 && c.b >= xb - 1e-4).map(c => [c.y1, c.y2]).sort((p, q) => p[0] - q[0]);
      let y = 0;
      for (const [y1, y2] of blocked) { if (y1 > y) piece(xa, xb, y, y1); y = Math.max(y, y2); }
      if (y < H) piece(xa, xb, y, H);
    }
    for (const o of w.openings) {
      if (o.kind === 'window') addWindow(w, o, outSign);
      else if (o.kind === 'door') addDoor(w, o);
      else if (o.kind === 'vent') addVent(w, o);
      else if (o.kind === 'open') addOpenTrim(w, o);
    }
  }
  const wallLocal = (w, at, y) => { const g = new THREE.Group(); if (w.axis === 'x') g.position.set(at, y, w.c); else { g.position.set(w.c, y, at); g.rotation.y = Math.PI / 2; } structure.add(g); return g; };

  function addWindow(w, o, s) {
    const g = wallLocal(w, o.at, FLOOR_Y + o.sill + o.h / 2);   // local x = a lo largo, z = espesor (+ = lado 'pos')
    const fw = 0.045, fd = 0.085, W = o.w, H = o.h;
    const louver = o.id.startsWith('v-bano');
    B(W, fw, fd, M.frame, 0, H / 2 - fw / 2, 0, g); B(W, fw, fd, M.frame, 0, -H / 2 + fw / 2, 0, g);
    B(fw, H, fd, M.frame, -W / 2 + fw / 2, 0, 0, g); B(fw, H, fd, M.frame, W / 2 - fw / 2, 0, 0, g);
    if (louver) {
      const n = Math.max(3, Math.round((H - 2 * fw) / 0.1));
      for (let i = 0; i < n; i++) {
        const y = -H / 2 + fw + ((i + 0.5) * (H - 2 * fw)) / n;
        const bl = B(W - 2 * fw, 0.12, 0.006, M.glass, 0, y, 0, g, { cast: false }); bl.rotation.x = -0.45;
      }
    } else {
      // corredera: dos hojas con marco fino
      const pw = (W - 2 * fw) / 2;
      for (const k of [0, 1]) {
        const cx = -W / 2 + fw + pw * (k + 0.5), z = k ? 0.014 : -0.014;
        B(pw, 0.03, 0.03, M.frame, cx, H / 2 - fw - 0.015, z, g); B(pw, 0.03, 0.03, M.frame, cx, -H / 2 + fw + 0.015, z, g);
        B(0.03, H - 2 * fw, 0.03, M.frame, cx - pw / 2 + 0.015, 0, z, g); B(0.03, H - 2 * fw, 0.03, M.frame, cx + pw / 2 - 0.015, 0, z, g);
        B(pw - 0.05, H - 2 * fw - 0.05, 0.006, M.glass, cx, 0, z, g, { cast: false });
      }
      if (H > 0.9) B(0.012, 0.16, 0.02, M.black, 0.0, 0, 0.03, g);
    }
    // repisa exterior de concreto y tabla interior
    B(W + 0.14, 0.045, w.t + 0.08, M.paintWhite, 0, -H / 2 - 0.0225, s * 0.04, g);
    B(W + 0.07, 0.03, 0.14, M.paintWhite, 0, -H / 2 + 0.0, -s * (w.t / 2 - 0.0), g, { cast: false });
    B(W + 0.10, 0.05, 0.02, M.paintWhite, 0, H / 2 + 0.025, s * (w.t / 2 + 0.01), g);   // dintel visto
  }

  function addVent(w, o) {
    const g = wallLocal(w, o.at, FLOOR_Y + o.sill + o.h / 2);
    B(o.w, 0.025, 0.08, M.frame, 0, o.h / 2 - 0.0125, 0, g); B(o.w, 0.025, 0.08, M.frame, 0, -o.h / 2 + 0.0125, 0, g);
    B(0.025, o.h, 0.08, M.frame, -o.w / 2 + 0.0125, 0, 0, g); B(0.025, o.h, 0.08, M.frame, o.w / 2 - 0.0125, 0, 0, g);
    for (let i = 0; i < 4; i++) { const s = B(o.w - 0.04, 0.02, 0.07, M.frame, 0, -o.h / 2 + 0.05 + i * 0.05, 0, g); s.rotation.x = 0.6; }
  }

  function addOpenTrim(w, o) {
    const g = wallLocal(w, o.at, FLOOR_Y + o.h / 2);
    B(0.07, o.h + 0.04, w.t + 0.03, M.reveal, -o.w / 2 - 0.0, 0, 0, g); B(0.07, o.h + 0.04, w.t + 0.03, M.reveal, o.w / 2, 0, 0, g);
    B(o.w + 0.14, 0.07, w.t + 0.03, M.reveal, 0, o.h / 2 + 0.02, 0, g);
  }

  function addDoor(w, o) {
    const horiz = w.axis === 'x';
    const axisV = horiz ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 0, 1);
    const normV = horiz ? new THREE.Vector3(0, 0, 1) : new THREE.Vector3(1, 0, 0);
    const g = wallLocal(w, o.at, FLOOR_Y + o.h / 2);
    const fw = 0.055, depth = w.t + 0.03;
    B(fw, o.h + 0.02, depth, M.frame, -o.w / 2 - fw / 2 + 0.02, 0.0, 0, g); B(fw, o.h + 0.02, depth, M.frame, o.w / 2 + fw / 2 - 0.02, 0, 0, g);
    B(o.w + fw * 2 - 0.04, fw, depth, M.frame, 0, o.h / 2 + fw / 2, 0, g);
    // hoja
    const hingeAt = o.hinge === 'a' ? o.at - o.w / 2 + 0.01 : o.at + o.w / 2 - 0.01;
    const d = o.hinge === 'a' ? 1 : -1, len = o.w - 0.025;
    const v = axisV.clone().multiplyScalar(d * Math.cos(o.ang)).add(normV.clone().multiplyScalar(o.swing * Math.sin(o.ang)));
    const pivot = new THREE.Group();
    pivot.position.copy(axisV.clone().multiplyScalar(hingeAt)).add(normV.clone().multiplyScalar(w.c)); pivot.position.y = FLOOR_Y + 0.012;
    pivot.rotation.y = Math.atan2(-v.z, v.x);
    structure.add(pivot);
    const mat = o.main ? M.doorMain : M.doorInt, hh = o.h - 0.03;
    // la hoja se construye a lo largo de +x local con el signo ya aplicado por la rotación
    B(len, hh, 0.042, mat, len / 2, hh / 2, 0, pivot);
    if (o.main) {   // tableros en relieve
      for (const [y0, h2] of [[0.18, 0.75], [1.05, 0.9]]) B(len - 0.26, h2, 0.012, M.doorMain, len / 2, y0 + h2 / 2, 0.025, pivot);
      for (const [y0, h2] of [[0.18, 0.75], [1.05, 0.9]]) B(len - 0.26, h2, 0.012, M.doorMain, len / 2, y0 + h2 / 2, -0.025, pivot);
    } else {
      B(len - 0.18, hh - 0.3, 0.008, M.doorInt, len / 2, hh / 2, 0.025, pivot); B(len - 0.18, hh - 0.3, 0.008, M.doorInt, len / 2, hh / 2, -0.025, pivot);
    }
    const hx = d > 0 ? len - 0.08 : len - 0.08;   // manilla en el extremo libre (local +x)
    const hl = new THREE.Group(); pivot.add(hl);
    for (const s of [-1, 1]) { C(0.012, 0.012, 0.12, M.metal, len - 0.07, 1.0, s * 0.042, hl).rotation.z = Math.PI / 2; C(0.025, 0.025, 0.012, M.metal, len - 0.07, 1.0, s * 0.026, hl).rotation.x = Math.PI / 2; }
    doors.push({ pivot, id: o.id });
  }

  WALLS.forEach(addWall);

  // ------------------------------------------------------------------ PISOS y LOSA
  for (const r of Object.values(ROOMS)) {
    const mat = M[r.floor];
    B(r.x1 - r.x0, 0.012, r.z1 - r.z0, mat, (r.x0 + r.x1) / 2, FLOOR_Y - 0.006, (r.z0 + r.z1) / 2, structure, { cast: false });
  }
  B(FOOT.w - 0.4, 0.16, FOOT.d - 0.4, M.slab, FOOT.w / 2, FLOOR_Y / 2 - 0.02, FOOT.d / 2, structure, { cast: false });
  // zapata visible (mínima) alrededor: acera perimetral 0.9 m
  const ap = 0.9;
  const apron = (x0, z0, x1, z1) => B(x1 - x0, 0.03, z1 - z0, M.concrete, (x0 + x1) / 2, 0.015, (z0 + z1) / 2, site, { cast: false });
  apron(-ap, -ap, FOOT.w + ap, 0); apron(-ap, 0, 0, FOOT.d); apron(FOOT.w, 0, FOOT.w + ap, FOOT.d);
  apron(-ap, FOOT.d, FOOT.w + ap, FOOT.d + 0.0);

  // ------------------------------------------------------------------ PORCHE
  const P = PORCH;
  const pw = P.x1 - P.x0 + 0.3, px = (P.x0 + P.x1) / 2, pz0 = 9.9, pz1 = P.z1 + 0.2;
  B(pw, 0.17, pz1 - pz0, M.concrete, px, 0.085, (pz0 + pz1) / 2, site);
  B(pw, 0.012, pz1 - pz0, M.porchFloor, px, FLOOR_Y - 0.006, (pz0 + pz1) / 2, site, { cast: false });
  // escalones
  B(pw - 0.5, 0.09, 0.34, M.concrete, px, 0.045, pz1 + 0.17, site);
  B(pw - 0.2, 0.135, 0.01, M.concrete, px, 0.0675, pz1 + 0.005, site, { cast: false });
  // losa de cubierta del porche (concreto, pintada) + vigas
  const A = M.extAccent, slabMats = [A, A, M.concrete, M.ceiling, A, A];
  B(P.x1 - P.x0 + 0.3, 0.14, P.z1 - 9.9 + 0.2, slabMats, px, P.h - 0.07, (9.9 + P.z1 + 0.2) / 2, site);
  for (const x of [P.x0 + 0.1, P.x1 - 0.1]) B(0.2, 2.37, 0.2, M.paintWhite, x, FLOOR_Y + (P.h - 0.14 - FLOOR_Y) / 2, P.z1 - 0.1, site);
  // luminaria del porche
  C(0.07, 0.07, 0.03, M.lampGlow, 3.0, 2.05, 9.9 + 0.12, site, { cast: false }).rotation.x = Math.PI / 2;
  // bajantes y canal de lluvia (techo lo lleva)
  for (const x of [0.12, FOOT.w - 0.12]) for (const z of [-0.0, FOOT.d + 0.0]) {
    const zz = z === 0 ? -0.09 : FOOT.d + 0.09;
    if (!(x < P.x1 && z > 5 && x > P.x0 - 0.5)) C(0.04, 0.04, WALL_TOP - 0.15, K.M.metal, x, (WALL_TOP - 0.15) / 2 + 0.05, zz, site);
  }


  // tanque de agua elevado (típico en el Caribe) detrás de la casa y caja del medidor
  { const g = new THREE.Group(); g.position.set(6.6, 0, -2.2); site.add(g);
    for (const [x, z] of [[-0.45, -0.45], [0.45, -0.45], [-0.45, 0.45], [0.45, 0.45]]) B(0.14, 2.0, 0.14, M.concrete, x, 1.0, z, g);
    B(1.2, 0.12, 1.2, M.concrete, 0, 2.06, 0, g);
    const tank = C(0.48, 0.48, 1.15, K.std({ color: 0x24262a, roughness: 0.55, metalness: 0.1 }, 0.6), 0, 2.72, 0, g, { seg: 32 });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(0.48, 32, 12, 0, Math.PI * 2, 0, Math.PI / 2), tank.material); dome.position.y = 3.295; dome.castShadow = true; g.add(dome);
    C(0.03, 0.03, 2.1, M.metal, 0.55, 1.1, 0.0, g, { seg: 10 }); }
  { const g = new THREE.Group(); g.position.set(7.3, 1.55, 10.02); site.add(g);
    B(0.3, 0.42, 0.13, K.std({ color: 0x8e9396, roughness: 0.5, metalness: 0.4 }, 0.5), 0, 0, 0.065, g);
    B(0.2, 0.16, 0.01, M.glass, 0, 0.06, 0.135, g, { cast: false });
    C(0.015, 0.015, 1.4, M.black, 0, 0.7 + 0.21, 0.04, g, { seg: 8 }); }

  // ------------------------------------------------------------------ TECHO (grupo extraíble)
  const ridgeY = WALL_TOP + (FOOT.d / 2) * Math.tan(ROOF_PITCH);
  const ov = 0.55, ovx = 0.35;
  const half = FOOT.d / 2;
  const run = half + ov, L = run / Math.cos(ROOF_PITCH);
  const roofW = FOOT.w + 2 * ovx;
  const mk = (sgn) => {
    const m = Bp(roofW, 0.05, L, [M.fascia, M.fascia, M.zinc, M.soffit, M.fascia, M.fascia], FOOT.w / 2, 0, 0, roof);
    // centro del panel: a mitad de la pendiente
    const cz = half + sgn * run / 2, cy = ridgeY - (run / 2) * Math.tan(ROOF_PITCH) + 0.025;
    m.position.set(FOOT.w / 2, cy, cz); m.rotation.x = sgn * ROOF_PITCH;
    return m;
  };
  mk(1); mk(-1);
  // cumbrera
  const ridge = Bp(roofW, 0.13, 0.13, M.zinc, FOOT.w / 2, ridgeY + 0.04, half, roof); ridge.rotation.x = Math.PI / 4;
  // fascia y canal
  for (const sgn of [-1, 1]) {
    const ez = half + sgn * run, ey = ridgeY - run * Math.tan(ROOF_PITCH);
    Bp(roofW, 0.17, 0.035, M.fascia, FOOT.w / 2, ey - 0.06, ez, roof);
    Bp(roofW, 0.09, 0.11, K.std({ color: 0x8b8f92, metalness: 0.6, roughness: 0.4 }, 0.8), FOOT.w / 2, ey - 0.13, ez + sgn * 0.06, roof);
  }
  // frontones triangulares (hastiales)
  const gs = new THREE.Shape(); gs.moveTo(-FOOT.d, WALL_TOP); gs.lineTo(0, WALL_TOP); gs.lineTo(-half, ridgeY - 0.0); gs.closePath();
  for (const x0 of [0, FOOT.w - T_EXT]) {
    const gg = new THREE.ExtrudeGeometry(gs, { depth: T_EXT, bevelEnabled: false }); gg.rotateY(Math.PI / 2); gg.translate(x0, 0, 0);
    const m = new THREE.Mesh(gg, M.ext); m.castShadow = m.receiveShadow = true; roof.add(m);
  }
  // cielo raso (cielorraso) interior
  B(FOOT.w - 2 * T_EXT, 0.05, FOOT.d - 2 * T_EXT, [M.ceiling, M.ceiling, M.ceiling, M.ceiling, M.ceiling, M.ceiling], FOOT.w / 2, CEIL_Y + 0.025, FOOT.d / 2, roof);
  // ventiladores de techo y luminarias
  const fanSpots = [[2.5, 8.3], [2.5, 5.55], [1.55, 2.2], [6.35, 1.95], [6.35, 5.3]];
  for (const [x, z] of fanSpots) fans.push(addFan(x, z));
  for (const [x, z] of [[6.35, 8.4], [3.9, 1.4], [3.9, 3.5]]) {
    C(0.16, 0.16, 0.025, M.lampGlow, x, CEIL_Y - 0.012, z, roof, { cast: false });
  }
  function addFan(x, z) {
    const g = new THREE.Group(); g.position.set(x, CEIL_Y, z); roof.add(g);
    C(0.05, 0.05, 0.03, M.black, 0, -0.015, 0, g); C(0.012, 0.012, 0.28, M.black, 0, -0.17, 0, g);
    C(0.11, 0.09, 0.1, M.frame, 0, -0.33, 0, g);
    const blades = new THREE.Group(); blades.position.y = -0.36; g.add(blades);
    for (let i = 0; i < 4; i++) {
      const arm = new THREE.Group(); arm.rotation.y = i * Math.PI / 2; blades.add(arm);
      const b = B(0.55, 0.012, 0.13, M.woodMid, 0, 0, 0, arm); b.position.set(0.42, 0, 0); b.rotation.z = 0.08; b.rotation.x = 0.1;
    }
    const lampG = new THREE.Mesh(new THREE.SphereGeometry(0.09, 16, 10, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), M.lampGlow); lampG.position.y = -0.4; g.add(lampG);
    return blades;
  }

  // ------------------------------------------------------------------ MOBILIARIO y DECORACIÓN
  for (const f of FURN) { const p = buildPiece(K, f); p.position.y = FLOOR_Y; furn.add(p); }
  // alfombra de sala
  { const m = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 1.5), M.rug); m.rotation.x = -Math.PI / 2; m.rotation.z = Math.PI / 2; m.position.set(2.1, FLOOR_Y + 0.006, 8.2); m.receiveShadow = true; furn.add(m); }
  // cuadros
  const art = (seedc, w, h, x, y, z, ry) => {
    const c = document.createElement('canvas'); c.width = 256; c.height = Math.round(256 * h / w); const g = c.getContext('2d');
    g.fillStyle = '#f2ead9'; g.fillRect(0, 0, c.width, c.height);
    const cols = seedc;
    cols.forEach((col, i) => { g.fillStyle = col; g.beginPath(); g.arc(50 + i * 70, c.height * (0.35 + 0.18 * (i % 2)), 38 + i * 6, 0, 6.28); g.fill(); });
    g.fillStyle = cols[0]; g.fillRect(0, c.height * 0.82, c.width, c.height * 0.18);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
    const grp = new THREE.Group(); grp.position.set(x, y, z); grp.rotation.y = ry; furn.add(grp);
    B(w + 0.05, h + 0.05, 0.03, M.woodDark, 0, 0, 0, grp);
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: 0.8 })); p.position.z = 0.017; grp.add(p);
  };
  art(['#d9704f', '#3f8f90', '#dba93b'], 0.9, 0.6, 1.7, 1.55, 4.36, 0);     // pared sur de hab.1 (comedor)
    // planta en maceta
  { const g = new THREE.Group(); g.position.set(0.5, FLOOR_Y, 4.6); furn.add(g);
    C(0.14, 0.1, 0.26, M.pot, 0, 0.13, 0, g);
    for (let i = 0; i < 11; i++) { const l = new THREE.Mesh(new THREE.SphereGeometry(1, 10, 8), M.leaf); l.scale.set(0.04, 0.22, 0.012); const a = i * 0.57; l.position.set(Math.cos(a) * 0.08, 0.5, Math.sin(a) * 0.08); l.rotation.set(Math.sin(a) * 0.6, a, Math.cos(a) * 0.6); l.castShadow = true; g.add(l); } }
  // tendedero/ropero baño: toallero + toalla
  // zapatero/mat de bienvenida
  { const m = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.55), K.std({ color: 0x6b5a45, map: T.rep(T.fabric, 0.2), roughness: 1 })); m.rotation.x = -Math.PI / 2; m.position.set(2.2, FLOOR_Y + 0.008, 10.55); m.receiveShadow = true; site.add(m); }

  // ------------------------------------------------------------------ LUCES INTERIORES (sin sombras: baratas)
  const lightDefs = {
    sala: [2.5, 8.3, 11], comedor: [2.5, 5.5, 9], pasillo: [3.9, 3.5, 3.5], hab1: [1.55, 2.0, 7], hab2: [6.35, 1.9, 7], hab3: [6.35, 5.3, 7], cocina: [6.2, 8.4, 8], bano: [3.9, 1.4, 4.5],
  };
  const roomLights = [];
  for (const [k, [x, z, I]] of Object.entries(lightDefs)) {
    const l = new THREE.PointLight(0xfff1de, I, 7.5, 1.6); l.position.set(x, CEIL_Y - 0.25, z); root.add(l); roomLights.push({ l, I, room: k });
  }
  // luz de ventana (relleno del cielo) en las habitaciones principales
  const windowFills = [];
  for (const [x, y, z, I] of [[1.0, 1.7, 8.2, 3.5], [5.5, 1.7, 5.3, 2.2], [7.3, 1.7, 1.6, 2.2], [1.2, 1.7, 1.5, 2.2], [6.8, 1.7, 8.4, 2.2], [1.4, 1.7, 5.6, 2.4]]) {
    const l = new THREE.PointLight(0xcfe3ff, I, 6, 1.8); l.position.set(x, y, z); root.add(l); windowFills.push({ l, I });
  }

  // ------------------------------------------------------------------ ETIQUETAS (vista aérea)
  const tex = (title, sub) => {
    const c = document.createElement('canvas'); c.width = 512; c.height = 256; const g = c.getContext('2d');
    g.clearRect(0, 0, 512, 256);
    g.font = '800 92px system-ui, Arial'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.lineWidth = 16; g.lineJoin = 'round'; g.strokeStyle = 'rgba(0,0,0,.62)'; g.strokeText(title, 256, 104); g.fillStyle = '#fff'; g.fillText(title, 256, 104);
    g.font = '700 62px system-ui, Arial'; g.strokeText(sub, 256, 200); g.fillStyle = '#ffe9a8'; g.fillText(sub, 256, 200);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
  };
  const labelMats = [];
  for (const r of Object.values(ROOMS)) {
    if (r.name === 'Pasillo') continue;
    const area = ((r.x1 - r.x0) * (r.z1 - r.z0)).toFixed(1) + ' m²';
    const m = new THREE.MeshBasicMaterial({ map: tex(r.name.replace('Habitación', 'Hab.'), area), transparent: true, depthWrite: false, opacity: 0 });
    const s = Math.min(2.1, (r.x1 - r.x0) * 0.8);
    const p = new THREE.Mesh(new THREE.PlaneGeometry(s, s / 2), m); p.rotation.x = -Math.PI / 2; p.position.set((r.x0 + r.x1) / 2, FLOOR_Y + 0.03, (r.z0 + r.z1) / 2 + (r.name === 'Sala' ? 0.2 : 0));
    p.renderOrder = 10; labels.add(p); labelMats.push(m);
  }

  // ------------------------------------------------------------------ API
  const roofMats = new Set(); roof.traverse(o => { if (o.isMesh) (Array.isArray(o.material) ? o.material : [o.material]).forEach(m => roofMats.add(m)); });
  const baseOp = new Map(); roofMats.forEach(m => baseOp.set(m, m.opacity));
  let roofF = 0;
  const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  function setRoof(f) {   // 0 = techo puesto, 1 = techo retirado
    roofF = f;
    roof.visible = f < 0.999;
    roof.position.y = ss(0, 1, f) * 7.5; roof.position.x = 0; roof.position.z = ss(0.15, 1, f) * 0;
    const op = 1 - ss(0.35, 0.95, f);
    roofMats.forEach(m => { const t = op < 0.999; if (m.transparent !== t) { m.transparent = t; m.needsUpdate = true; } m.opacity = baseOp.get(m) * op; });
    const k = 1 - 0.55 * ss(0, 0.8, f);     // sin techo hay mucha luz de día: bajamos luces interiores
    roomLights.forEach(o => o.l.intensity = o.I * k); windowFills.forEach(o => o.l.intensity = o.I * (1 - 0.85 * ss(0, 0.8, f)));
  }
  function setLabels(a) { labelMats.forEach(m => m.opacity = a); labels.visible = a > 0.01; }
  setLabels(0);
  function update(t) { fans.forEach((b, i) => b.rotation.y = -t * (4 + i * 0.2)); }
  function setDoorAngle(id, factor) { /* reservado */ }

  root.traverse(o => { if (o.isMesh) o.matrixAutoUpdate = o.matrixAutoUpdate; });
  return { root, roof, setRoof, getRoof: () => roofF, setLabels, update, fans, doors, roomLights, windowFills, K, ridgeY };
}
