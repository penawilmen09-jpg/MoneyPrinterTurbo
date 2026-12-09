// Línea de tiempo del recorrido arquitectónico (9 escenas, ≈47.5 s).
// shotAt(t) -> { pos, tgt, fov, roof, labels, fade, scene }
import * as THREE from 'three';

export const TOUR_DURATION = 47.5;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const path = pts => new THREE.CatmullRomCurve3(pts.map(p => V(...p)), false, 'centripetal');
const sstep = u => u * u * (3 - 2 * u);
const easeIO = u => 0.30 * u + 0.70 * sstep(u);         // suave, sin detenerse del todo
const easeOut = u => 1 - (1 - u) * (1 - u) * 0.85 - 0.15 * (1 - u);
const mix = (a, b, u) => a + (b - a) * u;
const clamp01 = x => Math.min(1, Math.max(0, x));

const C = [4, 1.7, 5];                                    // centro de la casa
// ---- Escena 1: fachada ----
const s1 = { t0: 0, t1: 4.5, name: 'Fachada principal',
  pos: path([[-1.8, 1.6, 20.5], [-0.2, 1.62, 18.2], [1.0, 1.66, 16.0]]), tgt: path([[3.9, 1.8, 10], [4.0, 1.85, 10]]), fov: [40, 38], ease: easeIO };
// ---- Escena 2: órbita alrededor de la casa ----
const phi0 = Math.atan2(1.0 - 4, 16.0 - 5), phi1 = phi0 - (2 * Math.PI - 0.40);   // casi vuelta completa, termina frente a la casa
const s2 = { t0: 4.5, t1: 11.5, name: 'Giro alrededor de la vivienda', orbit: u => {
  const e = easeIO(u), phi = mix(phi0, phi1, e), r = 11.4 + 2.1 * Math.sin(Math.PI * e);
  const y = 1.66 + 1.6 * Math.pow(Math.sin(Math.PI * e), 0.9);
  return { pos: [4 + r * Math.sin(phi), y, 5 + r * Math.cos(phi)], tgt: [4, 1.75, 5.2], fov: mix(38, 40, Math.sin(Math.PI * e)) };
} };
const endOrbit = s2.orbit(1);
// ---- Escena 3: acercamiento a la puerta y entrada ----
const s3 = { t0: 11.5, t1: 15, name: 'Entrada principal',
  pos: path([endOrbit.pos, [3.7, 1.8, 13.4], [2.6, 1.64, 11.4], [2.5, 1.58, 9.7], [2.45, 1.55, 8.5]]),
  tgt: path([[4, 1.75, 5.2], [2.7, 1.55, 9.9], [2.4, 1.5, 9.0], [2.4, 1.25, 6.2]]), fov: [40, 58], ease: easeIO };
// ---- Escena 4: sala y comedor ----
const s4 = { t0: 15, t1: 20.5, name: 'Sala y comedor',
  pos: path([[2.45, 1.55, 8.5], [2.95, 1.5, 8.85], [3.35, 1.5, 7.7], [3.35, 1.5, 6.4]]),
  tgt: path([[2.4, 1.25, 6.2], [0.9, 0.8, 8.3], [1.2, 0.8, 7.0], [2.5, 0.9, 5.3]]), fov: [58, 62], ease: easeIO };
// ---- Escena 5: cocina ----
const s5 = { t0: 20.5, t1: 24.5, name: 'Cocina',
  pos: path([[3.35, 1.5, 6.4], [3.65, 1.5, 7.5], [4.6, 1.55, 7.95], [5.45, 1.55, 8.5]]),
  // giro de la mirada controlado (derecha: del comedor hacia la abertura de la cocina), sin cruzar la cámara
  view: [[0, -38, -23], [0.04, -38, -23], [0.86, 102, -9], [1, 113, -12]], fov: [62, 64], ease: easeIO };
// ---- Escena 6: tres habitaciones ----
const s6a = { t0: 24.5, t1: 27, name: 'Habitación 3',
  pos: path([[6.4, 1.55, 6.0], [6.5, 1.55, 5.85]]), tgt: path([[7.3, 0.5, 4.6], [6.2, 0.85, 4.0]]), fov: [64, 64], ease: easeIO };
const s6b = { t0: 27, t1: 29.5, name: 'Habitación 2',
  pos: path([[5.3, 1.55, 3.0], [5.95, 1.55, 2.75]]), tgt: path([[6.05, 0.55, 0.9], [7.5, 1.1, 1.5]]), fov: [66, 66], ease: easeIO };
const s6c = { t0: 29.5, t1: 32, name: 'Habitación 1',
  pos: path([[2.45, 1.55, 3.3], [1.95, 1.55, 3.0]]), tgt: path([[1.35, 0.55, 1.1], [0.3, 1.2, 1.5]]), fov: [66, 66], ease: easeIO };
// ---- Escena 7: baño ----
const s7 = { t0: 32, t1: 35.5, name: 'Baño',
  pos: path([[4.05, 1.55, 4.1], [4.0, 1.57, 3.0], [3.98, 1.6, 2.2]]),
  tgt: path([[3.95, 1.35, 0.6], [4.4, 0.9, 0.55], [3.45, 0.8, 0.6], [3.2, 1.25, 1.7]]), fov: [64, 68], ease: easeIO };
// ---- Escena 8: vista aérea, se retira el techo ----
const s8 = { t0: 35.5, t1: 42, name: 'Distribución interior',
  pos: path([[-9, 13, 21], [4.0, 16.8, 10.6], [4.2, 16.0, 9.6], [9.5, 12.5, 12.5]]),
  tgt: path([[4, 1.0, 5.2], [4, 0.0, 5.7], [4, 0.0, 5.6], [4.2, 0.2, 5.2]]), fov: [40, 38], ease: easeIO };
// ---- Escena 9: fachada final ----
const s9 = { t0: 42, t1: 47.5, name: 'Fachada final',
  pos: path([[-3.9, 1.7, 17.2], [-1.0, 1.74, 16.4], [1.2, 1.78, 15.5]]), tgt: path([[4.0, 1.9, 10], [4.4, 1.9, 10]]), fov: [43, 41], ease: easeIO };

export const SEGMENTS = [s1, s2, s3, s4, s5, s6a, s6b, s6c, s7, s8, s9];
const CUTS = [24.5, 27, 29.5, 32, 35.5, 42];

const tmp = new THREE.Vector3();
function sample(seg, t) {
  const u = clamp01((t - seg.t0) / (seg.t1 - seg.t0));
  if (seg.orbit) return seg.orbit(u);
  const e = (seg.ease || (x => x))(u);
  const pos = seg.pos.getPointAt(e).toArray();
  let tgt;
  if (seg.view) {                                   // mirada por ángulos (guiñada / cabeceo) en lugar de punto objetivo
    const K = seg.view; let i = 0; while (i < K.length - 2 && e > K[i + 1][0]) i++;
    const k = sstep(clamp01((e - K[i][0]) / (K[i + 1][0] - K[i][0])));
    const yaw = mix(K[i][1], K[i + 1][1], k) * Math.PI / 180, pit = mix(K[i][2], K[i + 1][2], k) * Math.PI / 180;
    tgt = [pos[0] + 3 * Math.sin(yaw) * Math.cos(pit), pos[1] + 3 * Math.sin(pit), pos[2] - 3 * Math.cos(yaw) * Math.cos(pit)];
  } else tgt = seg.tgt.getPointAt(e).toArray();
  return { pos, tgt, fov: mix(seg.fov[0], seg.fov[1], e) };
}

export function shotAt(t) {
  t = Math.min(Math.max(t, 0), TOUR_DURATION - 1e-4);
  const seg = SEGMENTS.find(s => t >= s.t0 && t < s.t1) || SEGMENTS[SEGMENTS.length - 1];
  const o = sample(seg, t);
  // vaivén de cámara en mano, apenas perceptible (más sutil en interiores)
  const inside = t >= 13.4 && t < 35.5;
  const a = inside ? 0.004 : 0.016;
  o.pos[0] += a * Math.sin(t * 1.9 + 0.3); o.pos[1] += a * 0.7 * Math.sin(t * 2.7 + 1.1); o.pos[2] += a * Math.sin(t * 1.4 + 2.0);
  // techo / etiquetas (escena 8)
  let roof = 0, labels = 0;
  if (seg === s8) {
    const r = t - s8.t0;
    roof = sstep(clamp01((r - 0.9) / 2.6));
    labels = sstep(clamp01((r - 3.7) / 1.2));
  }
  // fundidos a negro: inicio, final y entre cortes
  let fade = Math.max(1 - t / 1.0, 0);
  fade = Math.max(fade, clamp01((t - (TOUR_DURATION - 1.1)) / 1.0));
  for (const c of CUTS) fade = Math.max(fade, clamp01(1 - Math.abs(t - c) / 0.22));
  return { pos: o.pos, tgt: o.tgt, fov: o.fov, roof, labels, fade, scene: seg.name };
}
