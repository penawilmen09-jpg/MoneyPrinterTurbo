import * as THREE from 'three';
import { createWorld, makeRenderer, autoDoors } from './scene.js';
import { X, Z, FL } from './house.js';

const P = (px, py, h) => new THREE.Vector3(X(px), h, Z(py));
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const EYE = FL + 1.55;

const C = V(X(366), 0, Z(566));
function orbit(a0, a1, n, R, h0, h1) {
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const u = i / n, a = (a0 + (a1 - a0) * u) * Math.PI / 180;
    pts.push(V(C.x + R * Math.sin(a), h0 + (h1 - h0) * u, C.z + R * Math.cos(a)));
  }
  return pts;
}

// ---------------------------------------------------------------------------------
// Línea de tiempo: 58 s. dur en segundos; pos/look son listas de puntos (spline Catmull-Rom)
// ---------------------------------------------------------------------------------
const shots = [
  { id: 1, cap: 'Escena 1 · Vista aérea de la casa', dur: 5, fov: 42, ease: 'sine',
    pos: [V(-11, 25, 33), V(-6, 20, 30), V(-2, 17, 27)], look: [V(6, 0.5, 7.5), V(6, 0.5, 8)], fi: 0.9, fo: 0.3 },
  { id: 2, cap: 'Escena 2 · Giro alrededor del exterior', dur: 8, fov: 42, ease: 'lin',
    pos: orbit(35, 265, 12, 23, 8.5, 6.5), look: [V(C.x, 1.6, C.z)], fi: 0.3, fo: 0.3 },
  { id: 3, cap: 'Escena 3 · Fachada y terraza delantera', dur: 5, fov: 55, ease: 'sine',
    pos: [V(-4.5, 1.9, 23), V(2.5, 1.9, 22.5), V(8.5, 1.9, 22)], look: [V(2.2, 1.5, 15.5), V(5.5, 1.6, 15.2)], fi: 0.3, fo: 0.3 },
  { id: 4, cap: 'Escena 4 · Entrada por la puerta principal', dur: 5, fov: 62, ease: 'sine',
    pos: [V(7.3, 1.8, 21.5), V(7.1, 1.85, 17.8), V(7.05, EYE, 15.4), V(6.9, EYE, 13.8), V(6.7, EYE, 12.6)],
    look: [V(7.06, 1.5, 14.9), V(7.0, 1.6, 12.5), V(3.0, 1.5, 12.2)], fi: 0.3, fo: 0 },
  { id: 5, cap: 'Escena 5 · Sala de estar y comedor', dur: 5, fov: 64, ease: 'sine',
    pos: [V(6.7, EYE, 12.6), V(6.7, EYE, 11.0), V(6.6, EYE, 9.6)],
    look: [V(0.6, 1.2, 12.4), V(2.2, 1.1, 11.6), V(4.6, 1.0, 8.2)], fi: 0, fo: 0 },
  { id: 6, cap: 'Escena 6 · Recorrido por la cocina', dur: 4, fov: 66, ease: 'sine',
    pos: [V(6.6, EYE, 9.2), V(5.0, EYE, 9.0), V(3.2, EYE, 8.9)],
    look: [V(3.6, 1.0, 7.0), V(1.5, 1.2, 5.4), V(0.4, 1.0, 6.0)], fi: 0.3, fo: 0.3 },
  { id: 7, cap: 'Escena 7 · Habitación 1 (principal con vestidor)', dur: 2.5, fov: 70, ease: 'sine',
    pos: [V(7.2, EYE, 3.9), V(5.6, EYE, 3.9), V(3.7, EYE, 3.9)],
    look: [V(2.0, 1.1, 3.0), V(1.2, 0.9, 2.7)], fi: 0.25, fo: 0.25 },
  { id: 7, cap: 'Escena 7 · Habitación 2', dur: 2.5, fov: 70, ease: 'sine',
    pos: [V(6.6, EYE, 3.9), V(8.0, EYE, 3.85), V(9.6, EYE, 3.5)],
    look: [V(10.5, 1.2, 3.0), V(11.4, 0.9, 2.7)], fi: 0.25, fo: 0.25 },
  { id: 7, cap: 'Escena 7 · Habitación 3', dur: 2.5, fov: 70, ease: 'sine',
    pos: [V(6.6, EYE, 7.4), V(8.0, EYE, 7.4), V(9.6, EYE, 7.7)],
    look: [V(10.5, 1.2, 8.3), V(11.4, 0.9, 8.5)], fi: 0.25, fo: 0.25 },
  { id: 7, cap: 'Escena 7 · Habitación 4', dur: 2.5, fov: 70, ease: 'sine',
    pos: [V(6.6, EYE, 13.2), V(8.0, EYE, 13.2), V(9.7, EYE, 13.2)],
    look: [V(10.5, 1.2, 13.9), V(11.4, 0.9, 14.0)], fi: 0.25, fo: 0.25 },
  { id: 8, cap: 'Escena 8 · Baño 1', dur: 2, fov: 72, ease: 'sine',
    pos: [V(7.2, EYE, 5.8), V(9.0, EYE, 5.8), V(10.0, EYE, 5.7)],
    look: [V(11.2, 1.0, 5.4), V(11.6, 1.0, 5.4)], fi: 0.25, fo: 0.25 },
  { id: 8, cap: 'Escena 8 · Baño 2', dur: 2, fov: 72, ease: 'sine',
    pos: [V(6.6, EYE, 10.7), V(8.2, EYE, 10.7), V(9.4, EYE, 10.5)],
    look: [V(9.6, 0.9, 11.4), V(11.0, 1.0, 11.3)], fi: 0.25, fo: 0.25 },
  { id: 9, cap: 'Escena 9 · Vista aérea con el techo oculto', dur: 7, fov: 40, ease: 'sine',
    pos: [V(-6, 15, 25), V(1, 24, 18), V(5.2, 30, 11.2), V(7.0, 29, 10.2)], look: [V(6, 1.2, 8.4)], up: true, fi: 0.3, fo: 0.3 },
  { id: 10, cap: 'Escena 10 · Casa completa en 3D', dur: 5, fov: 42, ease: 'sine',
    pos: [V(2, 13, 31), V(-4, 11, 29.5), V(-9, 8.8, 27)], look: [V(6, 1.4, 8.6)], fi: 0.4, fo: 0.9 },
];
let T = 0; shots.forEach((s) => { s.t0 = T; T += s.dur; s.curveP = new THREE.CatmullRomCurve3(s.pos, false, 'centripetal'); s.curveL = new THREE.CatmullRomCurve3(s.look.length > 1 ? s.look : [s.look[0], s.look[0].clone().add(V(0.0001, 0, 0))], false, 'centripetal'); });
export const DURATION = T;

const ease = { sine: (u) => 0.5 - 0.5 * Math.cos(Math.PI * u), lin: (u) => u };

let R, world, cam, overlay, ovCam, fadeMat, capTex, capCtx, capMesh, W = 1920, Hh = 1080, lastCap = '';

function drawCaption(text, alpha) {
  capCtx.clearRect(0, 0, W, Hh);
  if (!text || alpha <= 0) { capTex.needsUpdate = true; return; }
  const [a, b] = text.split(' · ');
  capCtx.globalAlpha = alpha;
  const s = W / 1920;
  capCtx.font = `600 ${44 * s}px "Helvetica Neue", Arial, sans-serif`;
  const w1 = capCtx.measureText(b || a).width;
  capCtx.font = `500 ${26 * s}px "Helvetica Neue", Arial, sans-serif`;
  const w0 = b ? capCtx.measureText(a).width : 0;
  const bw = Math.max(w0, w1) + 70 * s, bh = (b ? 120 : 84) * s, bx = 70 * s, by = Hh - 70 * s - bh;
  capCtx.fillStyle = 'rgba(14,20,30,0.62)';
  capCtx.beginPath(); capCtx.roundRect(bx, by, bw, bh, 20 * s); capCtx.fill();
  capCtx.fillStyle = '#ffb259'; capCtx.fillRect(bx, by + 18 * s, 6 * s, bh - 36 * s);
  capCtx.fillStyle = '#ffffff';
  if (b) {
    capCtx.font = `500 ${26 * s}px "Helvetica Neue", Arial, sans-serif`; capCtx.globalAlpha = alpha * 0.8; capCtx.fillText(a, bx + 34 * s, by + 40 * s);
    capCtx.globalAlpha = alpha; capCtx.font = `600 ${44 * s}px "Helvetica Neue", Arial, sans-serif`; capCtx.fillText(b, bx + 34 * s, by + 92 * s);
  } else { capCtx.font = `600 ${44 * s}px "Helvetica Neue", Arial, sans-serif`; capCtx.fillText(a, bx + 34 * s, by + 56 * s); }
  capCtx.globalAlpha = 1;
  capTex.needsUpdate = true;
}

function roofOffset(t) {
  const s9 = shots.find((s) => s.id === 9), s10 = shots.find((s) => s.id === 10);
  if (t < s9.t0) return 0;
  if (t < s9.t0 + s9.dur) {
    const u = (t - s9.t0) / s9.dur, v = Math.min(1, Math.max(0, (u - 0.06) / 0.34));
    return v * v * 16;
  }
  if (t < s10.t0 + 2.6) {
    const u = Math.min(1, Math.max(0, (t - s10.t0 - 0.25) / 2.2));
    return 6 * (1 - u * u * (3 - 2 * u));
  }
  return 0;
}
function roofVisible(t) {
  const s9 = shots.find((s) => s.id === 9), s10 = shots.find((s) => s.id === 10);
  if (t >= s9.t0 + s9.dur * 0.42 && t < s10.t0) return false;
  return true;
}

function frame(t) {
  t = Math.min(Math.max(t, 0), DURATION - 1e-3);
  let s = shots[shots.length - 1];
  for (const sh of shots) if (t >= sh.t0 && t < sh.t0 + sh.dur) { s = sh; break; }
  const lt = t - s.t0, u = ease[s.ease](Math.min(1, lt / s.dur));
  const p = s.curveP.getPoint(u), l = s.curveL.getPoint(u);
  cam.fov = s.fov; cam.updateProjectionMatrix();
  cam.position.copy(p);
  if (s.up) { const k = Math.min(1, Math.max(0, (u - 0.25) / 0.55)); const e = k * k * (3 - 2 * k); cam.up.set(0, 1 - e, -e).normalize(); } else cam.up.set(0, 1, 0);
  cam.lookAt(l);
  // techo
  const ro = roofOffset(t), rv = roofVisible(t);
  world.house.roofGroup.visible = rv; world.house.roofGroup.position.y = ro;
  autoDoors(world.house, cam.position);
  // fundido + subtítulo
  const fi = s.fi ? Math.max(0, 1 - lt / s.fi) : 0, fo = s.fo ? Math.max(0, 1 - (s.dur - lt) / s.fo) : 0;
  fadeMat.opacity = Math.max(fi, fo);
  const ca = Math.min(1, lt / 0.6) * Math.min(1, (s.dur - lt) / 0.5);
  const key = s.cap + '|' + ca.toFixed(2);
  if (key !== lastCap) { drawCaption(s.cap, Math.max(0, Math.min(1, ca)) * (1 - Math.max(fi, fo) * 0.8)); lastCap = key; }
  R.clear();
  R.render(world.scene, cam);
  R.render(overlay, ovCam);
}

async function init(w, h, opts = {}) {
  W = w; Hh = h;
  const canvas = document.getElementById('c'); canvas.width = w; canvas.height = h;
  R = makeRenderer(canvas, { antialias: true, pixelRatio: 1, preserve: true });
  R.setSize(w, h, false); R.autoClear = false;
  world = createWorld({ shadow: opts.shadow || 4096 });
  world.sun.shadow.camera.left = -22; world.sun.shadow.camera.right = 22; world.sun.shadow.camera.top = 22; world.sun.shadow.camera.bottom = -22;
  world.sun.shadow.camera.updateProjectionMatrix();
  cam = new THREE.PerspectiveCamera(50, w / h, 0.05, 600);
  overlay = new THREE.Scene(); ovCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  fadeMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0, depthTest: false, depthWrite: false });
  overlay.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), fadeMat));
  const cc = document.createElement('canvas'); cc.width = w; cc.height = h; capCtx = cc.getContext('2d');
  capTex = new THREE.CanvasTexture(cc); capTex.colorSpace = THREE.SRGBColorSpace;
  capMesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ map: capTex, transparent: true, depthTest: false, depthWrite: false, toneMapped: false }));
  capMesh.renderOrder = 2; overlay.add(capMesh);
  return { duration: DURATION, shots: shots.map((s) => [s.cap, s.t0, s.dur]) };
}

function shot(t, q = 0.92, type = 'image/jpeg') { frame(t); return R.domElement.toDataURL(type, q); }
function debugCam(pos, look, fov = 60, roof = true) {
  cam.fov = fov; cam.updateProjectionMatrix(); cam.position.set(...pos); cam.up.set(0, 1, 0); cam.lookAt(...look);
  world.house.roofGroup.visible = roof; autoDoors(world.house, cam.position);
  fadeMat.opacity = 0; drawCaption('', 0); R.clear(); R.render(world.scene, cam);
  return R.domElement.toDataURL('image/jpeg', 0.9);
}

async function exportGLB() {
  const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js');
  const ex = new GLTFExporter();
  world.house.roofGroup.visible = true; world.house.roofGroup.position.y = 0;
  const ab = await ex.parseAsync(world.house.root, { binary: true, onlyVisible: true, maxTextureSize: 1024 });
  let bin = ''; const u8 = new Uint8Array(ab); const CH = 0x8000;
  for (let i = 0; i < u8.length; i += CH) bin += String.fromCharCode.apply(null, u8.subarray(i, i + CH));
  return btoa(bin);
}
function stats() { const i = R.info; return { calls: i.render.calls, tris: i.render.triangles, geoms: i.memory.geometries, tex: i.memory.textures }; }

window.CASA = { init, frame, shot, debugCam, exportGLB, stats, get world() { return world; }, shots, DURATION };
