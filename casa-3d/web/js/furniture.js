// Mobiliario modesto, a escala real. Marco local: frente = +z, origen = centro de la huella, y=0 = piso.
import * as THREE from 'three';

export function buildPiece(K, f) {
  const { M } = K;
  const fx = f.x1 - f.x0, fz = f.z1 - f.z0;
  const sideways = f.face === 'e' || f.face === 'w';
  const w = sideways ? fz : fx, d = sideways ? fx : fz;   // ancho (a lo largo del frente) y profundidad
  const g = new THREE.Group(); g.name = f.type;
  const make = BUILDERS[f.type]; if (!make) return g;
  make(K, g, w, d, f);
  g.position.set((f.x0 + f.x1) / 2, 0, (f.z0 + f.z1) / 2);
  g.rotation.y = { s: 0, e: Math.PI / 2, n: Math.PI, w: -Math.PI / 2 }[f.face];
  return g;
}

function lamp(K, g, x, y, z, s = 1) {
  const { M, C } = K;
  C(0.05 * s, 0.07 * s, 0.03, M.black, x, y + 0.015, z, g);
  C(0.012, 0.012, 0.22 * s, M.metal, x, y + 0.13 * s, z, g);
  const sh = C(0.075 * s, 0.11 * s, 0.14 * s, M.lampGlow, x, y + 0.30 * s, z, g, { cast: false }); sh.material = M.lampGlow;
}

function chair(K, g, w, d, color) {
  const { M, B, R, C } = K, mat = color || M.woodMid;
  R(w * 0.96, 0.04, d * 0.94, 0.012, mat, 0, 0.45, 0.01, g);
  R(w * 0.9, 0.05, d * 0.8, 0.02, M.fabricCoral, 0, 0.485, 0.02, g);
  R(w * 0.92, 0.42, 0.035, 0.012, mat, 0, 0.70, -d / 2 + 0.03, g);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) B(0.035, 0.43, 0.035, mat, sx * (w / 2 - 0.04), 0.215, sz * (d / 2 - 0.04), g);
  B(w * 0.9, 0.025, 0.02, mat, 0, 0.92, -d / 2 + 0.03, g);
}

const BUILDERS = {
  chair: (K, g, w, d) => chair(K, g, w, d),

  sofa(K, g, w, d) {
    const { M, R, B, C } = K;
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) C(0.025, 0.02, 0.1, M.woodDark, sx * (w / 2 - 0.08), 0.05, sz * (d / 2 - 0.08), g);
    R(w, 0.24, d, 0.05, M.fabricGray, 0, 0.22, 0, g);                          // base
    R(w, 0.50, 0.22, 0.07, M.fabricGray, 0, 0.58, -d / 2 + 0.11, g);           // respaldo
    for (const sx of [-1, 1]) R(0.17, 0.30, d, 0.06, M.fabricGray, sx * (w / 2 - 0.085), 0.50, 0, g); // brazos
    const cw = (w - 0.34) / 3;
    for (let i = 0; i < 3; i++) {
      R(cw - 0.01, 0.15, d - 0.28, 0.06, M.fabricGray, -w / 2 + 0.17 + cw * (i + .5), 0.415, 0.08, g);          // asiento
      const b = R(cw - 0.03, 0.40, 0.14, 0.06, M.fabricGray, -w / 2 + 0.17 + cw * (i + .5), 0.70, -d / 2 + 0.28, g); b.rotation.x = -0.18;
    }
    const p1 = R(0.4, 0.4, 0.12, 0.05, M.fabricCoral, -w / 2 + 0.36, 0.68, -d / 2 + 0.38, g); p1.rotation.set(-0.2, 0.25, 0.1);
    const p2 = R(0.38, 0.38, 0.12, 0.05, M.fabricTeal, w / 2 - 0.36, 0.67, -d / 2 + 0.38, g); p2.rotation.set(-0.2, -0.2, -0.08);
  },

  coffee(K, g, w, d) {
    const { M, R, B, C } = K;
    R(w, 0.045, d, 0.012, M.woodMid, 0, 0.41, 0, g);
    R(w * 0.9, 0.03, d * 0.85, 0.01, M.woodDark, 0, 0.18, 0, g);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) B(0.04, 0.4, 0.04, M.woodDark, sx * (w / 2 - 0.05), 0.2, sz * (d / 2 - 0.05), g);
    // decoración: libros y planta pequeña
    R(0.26, 0.03, 0.18, 0.004, M.fabricTeal, -0.15, 0.445, 0.05, g); R(0.24, 0.025, 0.17, 0.004, M.fabricMustard, -0.15, 0.4725, 0.05, g);
    C(0.05, 0.04, 0.09, M.pot, 0.22, 0.485, -0.05, g);
    for (let i = 0; i < 6; i++) { const l = new THREE.Mesh(new THREE.SphereGeometry(1, 8, 6), M.leaf); l.scale.set(0.015, 0.09, 0.03); l.position.set(0.22 + Math.cos(i) * 0.03, 0.58, -0.05 + Math.sin(i) * 0.03); l.rotation.set(Math.sin(i) * 0.5, 0, Math.cos(i) * 0.5); l.castShadow = true; g.add(l); }
  },

  tvunit(K, g, w, d) {
    const { M, R, B } = K;
    R(w, 0.48, d, 0.012, M.laminate, 0, 0.27, 0, g);
    R(w + 0.02, 0.03, d + 0.02, 0.008, M.woodMid, 0, 0.525, 0, g);
    B(w / 2 - 0.02, 0.38, 0.015, M.woodLight, -w / 4, 0.27, d / 2 + 0.004, g); B(w / 2 - 0.02, 0.38, 0.015, M.woodLight, w / 4, 0.27, d / 2 + 0.004, g);
    for (const sx of [-1, 1]) B(0.04, 0.05, 0.04, M.black, sx * (w / 2 - 0.05), 0.025, d / 2 - 0.05, g);
    // TV 32"
    B(0.7, 0.42, 0.028, M.screen, 0, 0.86, 0.02, g);
    B(0.72, 0.44, 0.02, M.black, 0, 0.86, 0.0, g);
    B(0.22, 0.015, 0.14, M.black, 0, 0.54, 0.02, g); B(0.04, 0.12, 0.03, M.black, 0, 0.60, 0.02, g);
  },

  sidetable(K, g, w, d) {
    const { M, R, B } = K;
    R(w, 0.04, d, 0.01, M.woodMid, 0, 0.5, 0, g);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) B(0.035, 0.5, 0.035, M.woodDark, sx * (w / 2 - 0.04), 0.25, sz * (d / 2 - 0.04), g);
    lamp(K, g, 0, 0.52, 0, 1.15);
  },

  dtable(K, g, w, d) {
    const { M, R, B, C } = K;
    R(w, 0.04, d, 0.012, M.woodLight, 0, 0.74, 0, g);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) B(0.065, 0.72, 0.065, M.woodMid, sx * (w / 2 - 0.07), 0.36, sz * (d / 2 - 0.07), g);
    B(w - 0.2, 0.06, 0.03, M.woodMid, 0, 0.69, d / 2 - 0.07, g); B(w - 0.2, 0.06, 0.03, M.woodMid, 0, 0.69, -d / 2 + 0.07, g);
    // frutero
    C(0.13, 0.09, 0.06, M.woodDark, 0, 0.79, 0, g);
    [[0xe9772f, -0.04, 0.02], [0xd33a2c, 0.05, -0.02], [0xf2c230, 0.0, -0.05], [0x8cbf3f, 0.0, 0.06]].forEach(([c, x, z], i) => {
      const s = new THREE.Mesh(new THREE.SphereGeometry(0.045, 16, 12), K.std({ color: c, roughness: 0.5 })); s.position.set(x, 0.855 + (i > 1 ? 0.02 : 0), z); s.castShadow = true; g.add(s);
    });
  },

  bed(K, g, w, d, f) { bed(K, g, w, d, f); },
  bed1(K, g, w, d, f) { bed(K, g, w, d, f); },

  night(K, g, w, d) {
    const { M, R, B, C } = K;
    R(w, 0.47, d, 0.012, M.woodMid, 0, 0.255, 0, g);
    B(w - 0.05, 0.17, 0.015, M.woodLight, 0, 0.36, d / 2 + 0.004, g); B(w - 0.05, 0.17, 0.015, M.woodLight, 0, 0.16, d / 2 + 0.004, g);
    C(0.012, 0.012, 0.03, M.metal, 0, 0.36, d / 2 + 0.025, g).rotation.x = Math.PI / 2; C(0.012, 0.012, 0.03, M.metal, 0, 0.16, d / 2 + 0.025, g).rotation.x = Math.PI / 2;
    lamp(K, g, 0, 0.49, -0.02, 0.95);
  },

  wardrobe(K, g, w, d) {
    const { M, R, B } = K;
    B(w, 2.02, d, M.laminate, 0, 1.03, 0, g);
    B(w + 0.02, 0.03, d + 0.02, M.laminate, 0, 2.045, 0, g);
    const n = w > 1.4 ? 3 : 2, pw = w / n;
    for (let i = 0; i < n; i++) {
      B(pw - 0.012, 1.94, 0.018, i % 2 ? M.woodLight : M.woodMid, -w / 2 + pw * (i + 0.5), 1.03, d / 2 + 0.008, g);
      B(0.018, 0.5, 0.022, M.metal, -w / 2 + pw * (i + (i % 2 ? 0.18 : 0.82)), 1.0, d / 2 + 0.03, g);
    }
    B(w, 0.04, d - 0.04, M.black, 0, 0.02, 0, g);
  },

  desk(K, g, w, d) {
    const { M, R, B } = K;
    R(w, 0.035, d, 0.01, M.woodLight, 0, 0.745, 0, g);
    for (const sz of [-1, 1]) B(0.04, 0.73, 0.04, M.metal, -w / 2 + 0.05, 0.365, sz * (d / 2 - 0.05), g);
    B(0.38, 0.62, d - 0.06, M.laminate, w / 2 - 0.22, 0.4, 0, g);
    for (let i = 0; i < 3; i++) B(0.34, 0.17, 0.012, M.woodLight, w / 2 - 0.22, 0.2 + i * 0.2, d / 2 - 0.02, g);
    // laptop
    B(0.32, 0.015, 0.22, M.inox, -0.12, 0.7725 + 0.0, 0.02, g);
    const sc = B(0.32, 0.21, 0.01, M.black, -0.12, 0.88, -0.09, g); sc.rotation.x = -0.25;
    lamp(K, g, -w / 2 + 0.12, 0.76, -d / 2 + 0.12, 1.0);
  },

  fridge(K, g, w, d) {
    const { M, R, B, C } = K;
    R(w, 1.75, d, 0.025, M.inox, 0, 0.9, 0, g);
    B(w - 0.02, 0.012, 0.01, M.black, 0, 1.22, d / 2 + 0.002, g);
    for (const y of [1.45, 0.85]) C(0.012, 0.012, 0.35, M.metal, -w / 2 + 0.08, y, d / 2 + 0.035, g);
    B(w - 0.1, 0.05, 0.04, M.black, 0, 0.03, d / 2 - 0.05, g);
  },

  stove(K, g, w, d) {
    const { M, R, B, C } = K;
    R(w, 0.86, d, 0.012, M.laminate, 0, 0.45, 0, g);
    B(w + 0.005, 0.03, d + 0.005, M.black, 0, 0.885, 0, g);
    for (const [x, z, r] of [[-0.14, -0.12, 0.075], [0.14, -0.12, 0.06], [-0.14, 0.14, 0.06], [0.14, 0.14, 0.075]]) {
      C(r, r, 0.012, M.inox, x, 0.907, z, g, { seg: 20 }); C(r * 0.55, r * 0.55, 0.014, M.black, x, 0.910, z, g, { seg: 16 });
    }
    B(w - 0.06, 0.36, 0.015, M.black, 0, 0.42, d / 2 + 0.004, g);
    B(w - 0.14, 0.2, 0.012, M.screen, 0, 0.4, d / 2 + 0.013, g);
    C(0.009, 0.009, w - 0.12, M.metal, 0, 0.62, d / 2 + 0.04, g).rotation.z = Math.PI / 2;
    for (let i = 0; i < 4; i++) C(0.016, 0.016, 0.02, M.black, -0.2 + i * 0.133, 0.78, d / 2 + 0.01, g).rotation.x = Math.PI / 2;
    // campana
    const hood = new THREE.Group(); g.add(hood);
    B(w, 0.1, 0.5, M.inox, 0, 1.58, -d / 2 + 0.25 - 0.05, hood);
    B(0.28, 0.5, 0.26, M.inox, 0, 1.92, -d / 2 + 0.14, hood);
  },

  sinkunit(K, g, w, d) {
    const { M, R, B, C } = K;
    cabinet(K, g, w, d, 0.0, 2, M.laminate);
    // fregadero doble
    B(w * 0.86, 0.012, d * 0.78, M.inox, 0, 0.9, 0, g);
    for (const s of [-1, 1]) B(w * 0.40, 0.012, d * 0.62, M.black, s * w * 0.225, 0.903, 0, g);
    // grifo
    C(0.016, 0.016, 0.26, M.metal, 0, 1.02, -d / 2 + 0.07, g);
    const arc = new THREE.Mesh(new THREE.TorusGeometry(0.07, 0.014, 8, 16, Math.PI), M.metal); arc.position.set(0, 1.15, -d / 2 + 0.14); arc.rotation.y = Math.PI / 2; arc.castShadow = true; g.add(arc);
    B(0.02, 0.02, 0.07, M.metal, 0, 1.0, -d / 2 + 0.07, g);
    // escurridor + esponja
    B(0.16, 0.02, 0.1, M.fabricMustard, w * 0.30, 0.915, d * 0.16 - 0.1, g);
  },

  basecab(K, g, w, d, f) {
    const { M, R, B } = K;
    const n = Math.max(1, Math.round(w / 0.52));
    cabinet(K, g, w, d, 0.0, n, M.laminate);
    // salpicadero de azulejo
    B(w, 0.5, 0.012, M.bath, 0, 1.18, -d / 2 + 0.006, g);
    if (f.upper) {
      const un = Math.max(1, Math.round(w / 0.5));
      for (let i = 0; i < un; i++) {
        B(w / un - 0.006, 0.7, 0.34, M.laminate, -w / 2 + (w / un) * (i + .5), 1.78, -d / 2 + 0.17, g);
        B(w / un - 0.03, 0.62, 0.014, M.laminateT, -w / 2 + (w / un) * (i + .5), 1.78, -d / 2 + 0.347, g);
        B(0.014, 0.2, 0.02, M.metal, -w / 2 + (w / un) * (i + (i % 2 ? .15 : .85)), 1.55, -d / 2 + 0.37, g);
      }
    }
  },

  toilet(K, g, w, d) {
    const { M, R, B, C } = K;
    R(0.36, 0.42, 0.18, 0.04, M.porcelain, 0, 0.64, -d / 2 + 0.1, g);                       // tanque
    C(0.025, 0.025, 0.02, M.metal, 0.0, 0.86, -d / 2 + 0.1, g);                              // botón
    const bowl = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.12, 0.40, 28), M.porcelain); bowl.scale.set(1, 1, 1.28); bowl.position.set(0, 0.22, -d / 2 + 0.32); bowl.castShadow = bowl.receiveShadow = true; g.add(bowl);
    const seat = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.035, 28), M.porcelain); seat.scale.set(1, 1, 1.3); seat.position.set(0, 0.425, -d / 2 + 0.33); seat.castShadow = true; g.add(seat);
    const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.185, 0.185, 0.015, 28), M.porcelain); lid.scale.set(1, 1, 1.25); lid.position.set(0, 0.455, -d / 2 + 0.33); lid.castShadow = true; g.add(lid);
  },

  shower(K, g, w, d) {
    const { M, R, B, C } = K;
    B(w, 0.07, d, M.porcelain, 0, 0.035, 0, g);
    C(0.04, 0.04, 0.012, M.inox, 0, 0.073, 0.0, g);
    // cristales: lado oeste (x=-w/2) y frente (+z) parcial
    B(0.012, 1.95, d, M.glass, -w / 2 + 0.006, 1.0, 0, g, { cast: false });
    B(w * 0.55, 1.95, 0.012, M.glass, -w / 2 + w * 0.275, 1.0, d / 2 - 0.006, g, { cast: false });
    B(0.03, 1.97, 0.03, M.metal, -w / 2 + 0.015, 1.0, d / 2 - 0.015, g);
    B(0.03, 1.97, 0.03, M.metal, -w / 2 + w * 0.55, 1.0, d / 2 - 0.015, g);
    B(0.03, 0.03, d, M.metal, -w / 2 + 0.015, 1.98, 0, g); B(w * 0.55, 0.03, 0.03, M.metal, -w / 2 + w * 0.275, 1.98, d / 2 - 0.015, g);
    // regadera
    C(0.012, 0.012, 1.1, M.metal, w / 2 - 0.1, 1.55, -d / 2 + 0.04, g);
    C(0.012, 0.012, 0.22, M.metal, w / 2 - 0.1, 2.08, -d / 2 + 0.15, g).rotation.x = Math.PI / 2;
    C(0.075, 0.075, 0.012, M.metal, w / 2 - 0.1, 2.06, -d / 2 + 0.26, g);
    C(0.025, 0.025, 0.03, M.metal, w / 2 - 0.1, 1.15, -d / 2 + 0.04, g);
  },

  lavabo(K, g, w, d) {
    const { M, R, B, C } = K;
    C(0.06, 0.075, 0.62, M.porcelain, 0, 0.31, -d / 2 + 0.12, g);                            // pedestal
    R(w, 0.16, d, 0.07, M.porcelain, 0, 0.78, 0, g);                                           // cubeta
    B(w - 0.14, 0.02, d - 0.12, M.black, 0, 0.862, 0.02, g, { cast: false }).material = K.std({ color: 0xdfe6e8, roughness: 0.1 });
    C(0.012, 0.012, 0.14, M.metal, 0, 0.94, -d / 2 + 0.06, g);
    B(0.012, 0.012, 0.07, M.metal, 0, 1.0, -d / 2 + 0.095, g);
    // espejo con marco, pegado al muro
    B(0.52, 0.72, 0.03, M.frame, 0, 1.55, -d / 2 + 0.015, g);
    B(0.46, 0.66, 0.01, M.mirror, 0, 1.55, -d / 2 + 0.034, g, { cast: false });
  },
};

function cabinet(K, g, w, d, y0, n, doorMat) {
  const { M, B, R } = K;
  B(w, 0.78, d - 0.02, M.laminate, 0, 0.45, -0.01, g);
  B(w - 0.02, 0.08, d - 0.08, M.black, 0, 0.04, -0.01, g);
  B(w + 0.02, 0.035, d + 0.025, M.counter, 0, 0.9, 0.0, g);
  const pw = w / n;
  for (let i = 0; i < n; i++) {
    B(pw - 0.012, 0.7, 0.018, M.laminateT, -w / 2 + pw * (i + .5), 0.46, d / 2 + 0.006, g);
    B(0.012, 0.16, 0.02, M.metal, -w / 2 + pw * (i + (i % 2 ? .12 : .88)), 0.74, d / 2 + 0.03, g);
  }
}

function bed(K, g, w, d, f) {
  const { M, R, B, C } = K;
  const blanket = { blue: M.blanketBlue, peach: M.blanketPeach, green: M.blanketGreen }[f.color] || M.blanketBlue;
  R(w, 0.20, d, 0.03, M.woodMid, 0, 0.19, 0, g);                                   // base
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) B(0.05, 0.1, 0.05, M.woodDark, sx * (w / 2 - 0.04), 0.05, sz * (d / 2 - 0.04), g);
  R(w - 0.04, 0.22, d - 0.10, 0.07, M.sheet, 0, 0.40, 0.03, g);                    // colchón
  R(w + 0.02, 0.06, d * 0.62, 0.025, blanket, 0, 0.53, d / 2 - d * 0.31 - 0.02, g);          // cobija
  for (const sx of [-1, 1]) R(0.05, 0.22, d * 0.62, 0.02, blanket, sx * (w / 2 + 0.0), 0.43, d / 2 - d * 0.31 - 0.02, g);
  R(w + 0.02, 0.06, 0.34, 0.02, blanket, 0, 0.545, -d / 2 + d * 0.38 + 0.02 - 0.0, g).scale.set(1, 0.7, 0.2);
  R(w + 0.10, 0.80, 0.07, 0.025, M.woodMid, 0, 0.55, -d / 2 + 0.035, g);          // cabecera
  R(w, 0.05, 0.06, 0.02, M.woodDark, 0, 0.98, -d / 2 + 0.035, g);
  const np = w > 1.1 ? 2 : 1;
  for (let i = 0; i < np; i++) {
    const x = np === 1 ? 0 : (i ? 1 : -1) * w * 0.25;
    const p = R(Math.min(0.58, w * 0.42), 0.13, 0.36, 0.06, M.sheet, x, 0.58, -d / 2 + 0.34, g); p.rotation.x = -0.18;
  }
}
