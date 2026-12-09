// Visor interactivo móvil de la casa (Android / navegador)
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { makeRenderer, createWorld } from './world.js';
import { shotAt, TOUR_DURATION, SEGMENTS } from './tour.js';
import { ROOMS } from './plan.js';
import { planSVG } from './plan2d.js';

const $ = id => document.getElementById(id);
const coarse = matchMedia('(pointer:coarse)').matches;
const canvas = $('c');

// ---------------------------------------------------------------- escena
let pr = Math.min(window.devicePixelRatio || 1, coarse ? 2 : 2);
const renderer = makeRenderer(canvas, { pixelRatio: pr });
renderer.shadowMap.autoUpdate = false;
const resize = () => { renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); dirty = true; };
const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.05, 2000);
camera.rotation.order = 'YXZ';
let dirty = true, world, house, controls;

async function boot() {
  await new Promise(r => setTimeout(r, 60));                 // deja pintar la pantalla de carga
  world = createWorld(renderer, { shadowSize: coarse ? 2048 : 4096 });
  house = world.house;
  world.scene.add(camera);
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true; controls.dampingFactor = 0.09;
  controls.minDistance = 2.5; controls.maxDistance = 70;
  controls.maxPolarAngle = Math.PI * 0.495; controls.rotateSpeed = 0.7; controls.zoomSpeed = 0.9; controls.panSpeed = 0.8;
  controls.screenSpacePanning = true;
  controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN };
  controls.addEventListener('change', () => { dirty = true; clampTarget(); });
  resize(); addEventListener('resize', resize); addEventListener('orientationchange', () => setTimeout(resize, 250));
  setView(VIEWS.tres, true);
  buildUI();
  renderer.shadowMap.needsUpdate = true;
  $('loading').classList.add('hide');
  setTimeout(() => $('loading').remove(), 600);
  toast('Arrastra para girar · Pellizca para acercar');
  requestAnimationFrame(loop);
}

function clampTarget() {
  const t = controls.target; t.x = Math.min(16, Math.max(-8, t.x)); t.z = Math.min(18, Math.max(-8, t.z)); t.y = Math.min(6, Math.max(0, t.y));
}

// ---------------------------------------------------------------- vistas exteriores
const VIEWS = {
  frente: { pos: [4, 2.4, 22], tgt: [4, 1.5, 8] , name: 'Fachada frontal' },
  atras: { pos: [4, 2.6, -13], tgt: [4, 1.5, 4], name: 'Parte trasera' },
  izq: { pos: [-15, 2.8, 5], tgt: [4, 1.5, 5], name: 'Lateral izquierdo' },
  der: { pos: [23, 2.8, 5], tgt: [4, 1.5, 5], name: 'Lateral derecho' },
  tres: { pos: [-9.5, 7.5, 19], tgt: [4, 1.2, 5], name: 'Vista 3D' },
  planta: { pos: [4, 27, 6.4], tgt: [4, 0, 5.1], name: 'Planta (desde arriba)', roof: true },
};

// ---------------------------------------------------------------- estado
let mode = 'orbit';           // orbit | room | tour
let tween = null, roofAnim = null, roofHidden = false, labelsA = 0, labelsTarget = 0;
let tourT = 0, lastScene = '';
const ease = u => u * u * (3 - 2 * u);

function setMode(m, label) { mode = m; $('mode').textContent = label; $('btn-exit').hidden = (m === 'orbit'); document.body.dataset.mode = m; dirty = true; }

function tweenCamera(toPos, toTgt, dur = 1.2, onDone) {
  const p0 = camera.position.clone(), t0 = controls.target.clone(), p1 = new THREE.Vector3(...toPos), t1 = new THREE.Vector3(...toTgt);
  tween = { t: 0, dur, p0, t0, p1, t1, onDone };
  controls.enabled = false;
}
// En pantallas verticales (móvil) alejamos la cámara para que la casa quepa a lo ancho
function fitPos(v) {
  const a = innerWidth / innerHeight; if (a >= 1) return v.pos;
  const k = v === VIEWS.planta ? 1.2 : Math.min(2.3, 1 / (a * 1.12));
  return v.pos.map((c, i) => v.tgt[i] + (c - v.tgt[i]) * k);
}
function setView(v, instant) {
  leaveRoomIfNeeded();
  if (v.roof !== undefined) setRoof(v.roof); else if (roofHidden && v !== VIEWS.planta) { /* mantiene estado */ }
  setMode('orbit', v.name);
  if (instant) { camera.fov = 45; camera.updateProjectionMatrix(); camera.position.set(...fitPos(v)); controls.target.set(...v.tgt); controls.update(); controls.enabled = true; dirty = true; }
  else { camera.fov = 45; camera.updateProjectionMatrix(); tweenCamera(fitPos(v), v.tgt, 1.3); }
}

// ---------------------------------------------------------------- techo
function setRoof(hidden) {
  roofHidden = hidden;
  roofAnim = { from: house.getRoof(), to: hidden ? 1 : 0, t: 0, dur: 1.6 };
  labelsTarget = hidden ? 1 : 0;
  $('btn-roof').classList.toggle('on', hidden);
  $('btn-roof').querySelector('b').textContent = hidden ? 'Techo oculto' : 'Techo visible';
  renderer.shadowMap.needsUpdate = true; dirty = true;
}

// ---------------------------------------------------------------- recorrido interior (primera persona)
const ROOM_VIEWS = {
  sala:    { name: 'Sala',          pos: [3.7, 1.55, 7.35], look: [0.9, 0.9, 9.0],  box: [0.5, 4.55, 4.5, 9.55] },
  comedor: { name: 'Comedor',       pos: [3.7, 1.55, 4.9],  look: [1.9, 0.8, 5.9],  box: [0.5, 4.55, 4.5, 9.55] },
  cocina:  { name: 'Cocina',        pos: [5.35, 1.55, 7.45],look: [7.4, 1.0, 8.8],  box: [5.1, 7.55, 7.2, 9.6] },
  hab1:    { name: 'Habitación 1',  pos: [2.5, 1.55, 3.5],  look: [1.2, 0.7, 1.0],  box: [0.5, 2.65, 0.45, 4.0] },
  hab2:    { name: 'Habitación 2',  pos: [5.35, 1.55, 3.1], look: [6.5, 0.7, 1.0],  box: [5.1, 7.55, 0.45, 3.5] },
  hab3:    { name: 'Habitación 3',  pos: [6.45, 1.55, 6.0], look: [7.0, 0.7, 4.2],  box: [5.1, 7.55, 4.0, 6.65] },
  bano:    { name: 'Baño',          pos: [4.15, 1.6, 2.3],  look: [3.6, 0.9, 0.7],  box: [3.2, 4.6, 0.45, 2.4] },
};
const ROOM_ORDER = ['sala', 'comedor', 'cocina', 'hab1', 'hab2', 'hab3', 'bano'];
let look = { yaw: 0, pitch: 0, fov: 62, box: null, room: null };

function enterRoom(key) {
  const r = ROOM_VIEWS[key]; if (!r) return;
  fadeCut(() => {
    tween = null; controls.enabled = false;
    camera.position.set(...r.pos);
    const d = new THREE.Vector3(...r.look).sub(camera.position);
    look.yaw = Math.atan2(-d.x, -d.z); look.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z)); look.fov = innerWidth < innerHeight ? 82 : 62; look.box = r.box; look.room = key;
    applyLook();
    setRoofForRoom();
    setMode('room', 'Dentro · ' + r.name);
    document.querySelectorAll('.chip').forEach(c => c.classList.toggle('on', c.dataset.room === key));
    renderer.shadowMap.needsUpdate = true;
    toast('Un dedo: mirar · Dos dedos: caminar y zoom');
  });
}
function setRoofForRoom() { if (roofHidden) { /* el usuario ocultó el techo: se respeta */ } }
function applyLook() {
  look.pitch = Math.max(-1.25, Math.min(1.2, look.pitch));
  camera.rotation.set(look.pitch, look.yaw, 0, 'YXZ');
  camera.fov = look.fov; camera.updateProjectionMatrix(); dirty = true;
}
function leaveRoomIfNeeded() {
  if (mode === 'room' || mode === 'tour') {
    camera.rotation.set(0, 0, 0); camera.fov = 45; camera.updateProjectionMatrix();
    document.querySelectorAll('.chip').forEach(c => c.classList.remove('on'));
  }
}
function exitToOrbit() {
  if (mode === 'tour') stopTour(true);
  fadeCut(() => { leaveRoomIfNeeded(); setRoof(false); camera.position.set(...fitPos(VIEWS.tres)); controls.target.set(...VIEWS.tres.tgt); controls.enabled = true; controls.update(); setMode('orbit', VIEWS.tres.name); });
}

// gestos de mirada en primera persona
const ptrs = new Map(); let pinch0 = 0, cen0 = null;
canvas.addEventListener('pointerdown', e => { if (mode !== 'room') return; canvas.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch0 = Math.hypot(a.x - b.x, a.y - b.y); cen0 = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; } });
canvas.addEventListener('pointermove', e => {
  if (mode !== 'room' || !ptrs.has(e.pointerId)) return;
  const p = ptrs.get(e.pointerId), dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY;
  if (ptrs.size === 1) { const k = 0.0055 * (look.fov / 62) * (innerWidth < innerHeight ? 0.75 : 1); look.yaw -= dx * k; look.pitch -= dy * k; applyLook(); }
  else if (ptrs.size === 2) {
    const [a, b] = [...ptrs.values()], d = Math.hypot(a.x - b.x, a.y - b.y), c = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
    if (pinch0) look.fov = Math.max(40, Math.min(100, look.fov * (pinch0 / d))); pinch0 = d;
    const mx = c.x - cen0.x, my = c.y - cen0.y; cen0 = c;
    walk(-my * 0.012, mx * 0.012); applyLook();
  }
});
const up = e => { ptrs.delete(e.pointerId); pinch0 = 0; };
canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
canvas.addEventListener('wheel', e => { if (mode !== 'room') return; e.preventDefault(); look.fov = Math.max(40, Math.min(100, look.fov * (1 + Math.sign(e.deltaY) * 0.06))); applyLook(); }, { passive: false });
function walk(fwd, side) {
  const f = new THREE.Vector3(-Math.sin(look.yaw), 0, -Math.cos(look.yaw)), r = new THREE.Vector3(Math.cos(look.yaw), 0, -Math.sin(look.yaw));
  const p = camera.position.clone().addScaledVector(f, fwd).addScaledVector(r, side), b = look.box;
  p.x = Math.min(b[1], Math.max(b[0], p.x)); p.z = Math.min(b[3], Math.max(b[2], p.z)); camera.position.copy(p);
}

// ---------------------------------------------------------------- recorrido automático
function startTour() {
  if (mode === 'tour') { stopTour(true); return; }
  leaveRoomIfNeeded(); controls.enabled = false; tween = null; tourT = 0; lastScene = '';
  setMode('tour', 'Recorrido'); $('btn-tour').classList.add('on'); $('btn-tour').querySelector('b').textContent = 'Detener';
  document.body.classList.add('touring'); renderer.shadowMap.autoUpdate = true;
}
function stopTour(restore) {
  $('btn-tour').classList.remove('on'); $('btn-tour').querySelector('b').textContent = 'Recorrido';
  document.body.classList.remove('touring'); $('fade').style.opacity = 0; $('caption').classList.remove('show');
  house.setLabels(0); house.setRoof(0); roofHidden = false; labelsA = labelsTarget = 0; $('btn-roof').classList.remove('on'); $('btn-roof').querySelector('b').textContent = 'Techo visible';
  renderer.shadowMap.autoUpdate = false; renderer.shadowMap.needsUpdate = true;
  camera.rotation.set(0, 0, 0); camera.fov = 45; camera.updateProjectionMatrix();
  camera.position.set(...fitPos(VIEWS.tres)); controls.target.set(...VIEWS.tres.tgt); controls.enabled = true; controls.update();
  setMode('orbit', VIEWS.tres.name); dirty = true;
}
function tourStep(dt) {
  tourT += dt;
  if (tourT >= TOUR_DURATION - 0.02) { stopTour(true); return; }
  const s = shotAt(tourT);
  camera.position.set(...s.pos); camera.up.set(0, 1, 0); camera.lookAt(...s.tgt);
  camera.fov = s.fov; camera.updateProjectionMatrix();
  house.setRoof(s.roof); house.setLabels(s.labels);
  $('fade').style.opacity = s.fade;
  if (s.scene !== lastScene) { lastScene = s.scene; const cp = $('caption'); cp.textContent = s.scene; cp.classList.add('show'); clearTimeout(tourStep.h); tourStep.h = setTimeout(() => cp.classList.remove('show'), 2600); }
  house.update(tourT);
}

// ---------------------------------------------------------------- bucle
let last = performance.now(), slow = 0, fast = 0;
function loop(now) {
  requestAnimationFrame(loop);
  const dt = Math.min(0.06, (now - last) / 1000); last = now;
  let need = dirty; dirty = false;
  if (tween) {
    tween.t += dt; const u = Math.min(1, tween.t / tween.dur), e = ease(u);
    camera.position.lerpVectors(tween.p0, tween.p1, e); controls.target.lerpVectors(tween.t0, tween.t1, e); camera.lookAt(controls.target);
    if (u >= 1) { const cb = tween.onDone; tween = null; controls.enabled = (mode === 'orbit'); controls.update(); if (cb) cb(); }
    need = true;
  }
  if (roofAnim) {
    roofAnim.t += dt; const u = Math.min(1, roofAnim.t / roofAnim.dur);
    house.setRoof(roofAnim.from + (roofAnim.to - roofAnim.from) * ease(u)); renderer.shadowMap.needsUpdate = true;
    if (u >= 1) roofAnim = null; need = true;
  }
  if (Math.abs(labelsA - labelsTarget) > 0.001 && mode !== 'tour') { labelsA += Math.sign(labelsTarget - labelsA) * Math.min(Math.abs(labelsTarget - labelsA), dt * 1.2); house.setLabels(labelsA); need = true; }
  if (mode === 'tour') { tourStep(dt); need = true; }
  else if (mode === 'room') { house.update(now / 1000); need = true; }
  else if (controls.enabled && controls.update()) need = true;
  if (need) {
    renderer.render(world.scene, camera);
    // resolución adaptable si el equipo va justo
    if (mode !== 'orbit') {
      if (dt > 0.034) { slow++; fast = 0; } else if (dt < 0.019) { fast++; slow = Math.max(0, slow - 1); }
      if (slow > 40 && pr > 1) { pr = Math.max(1, pr - 0.25); renderer.setPixelRatio(pr); resize(); slow = 0; }
    }
  }
}

// ---------------------------------------------------------------- interfaz
function buildUI() {
  $('btn-roof').onclick = () => { if (mode === 'tour') return; setRoof(!roofHidden); };
  $('btn-views').onclick = () => $('panel-views').toggleAttribute('hidden');
  $('btn-tour').onclick = () => { $('panel-views').hidden = true; startTour(); };
  $('btn-exit').onclick = exitToOrbit;
  $('btn-plan').onclick = () => { $('plan-body').innerHTML = planSVG({ scale: 62, pad: 56, title: false }); $('modal-plan').hidden = false; };
  $('plan-close').onclick = () => $('modal-plan').hidden = true;
  document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => { if (mode === 'tour') stopTour(true); $('panel-views').hidden = true; setView(VIEWS[b.dataset.view]); });
  const chips = $('chips');
  for (const k of ROOM_ORDER) { const b = document.createElement('button'); b.className = 'chip'; b.dataset.room = k; b.textContent = ROOM_VIEWS[k].name; b.onclick = () => { if (mode === 'tour') stopTour(true); $('panel-views').hidden = true; enterRoom(k); }; chips.appendChild(b); }
}
let toastT;
function toast(msg) { const t = $('toast'); t.textContent = msg; t.classList.add('show'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('show'), 3200); }
function fadeCut(fn) { const f = $('fade'); f.style.transition = 'opacity .22s'; f.style.opacity = 1; setTimeout(() => { fn(); f.style.opacity = 0; setTimeout(() => f.style.transition = '', 260); dirty = true; }, 230); }

boot().catch(e => { console.error(e); const l = $('loading'); if (l) l.querySelector('p').textContent = 'No se pudo iniciar WebGL: ' + e.message; });
window.__app = { get camera() { return camera; }, enterRoom, setView, VIEWS, startTour, get mode() { return mode; } };
