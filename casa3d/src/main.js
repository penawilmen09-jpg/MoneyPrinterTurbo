import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createWorld, makeRenderer } from './scene.js';
import { X, Z, FL } from './house.js';

const $ = (id) => document.getElementById(id);
const canvas = $('c');
const coarse = matchMedia('(pointer:coarse)').matches;

let renderer, world, cam, controls;
try {
  renderer = makeRenderer(canvas, { antialias: true, pixelRatio: Math.min(devicePixelRatio || 1, coarse ? 2 : 2) });
  world = createWorld({ shadow: coarse ? 2048 : 4096 });
} catch (e) {
  $('load').style.display = 'none'; const er = $('err'); er.style.display = 'block';
  er.innerHTML = '<b>No se pudo iniciar WebGL.</b><br>Abre este archivo con Chrome, Samsung Internet o Firefox actualizados. ' + e.message;
  throw e;
}
const { scene, house, sun } = world;
cam = new THREE.PerspectiveCamera(48, innerWidth / innerHeight, 0.05, 700);
const C = house.center.clone();
const EXT_DIR = new THREE.Vector3(-0.36, 0.40, 0.84).normalize();
const EXT_TGT = new THREE.Vector3(C.x, 0.6, C.z + 0.5);
const extPos = () => EXT_TGT.clone().addScaledVector(EXT_DIR, innerWidth / innerHeight < 1 ? 40 : 30);
const EXT_POS = extPos();
cam.position.copy(EXT_POS);
controls = new OrbitControls(cam, canvas);
controls.target.copy(EXT_TGT);
controls.enableDamping = true; controls.dampingFactor = 0.08;
controls.minDistance = 3; controls.maxDistance = 75;
controls.maxPolarAngle = Math.PI * 0.495;
controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN };
controls.screenSpacePanning = true; controls.rotateSpeed = 0.7; controls.zoomSpeed = 1.0;
controls.autoRotate = true; controls.autoRotateSpeed = 0.6;
controls.update();

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false); cam.aspect = w / h; cam.fov = w / h < 1 ? 62 : 48; cam.updateProjectionMatrix();
}
addEventListener('resize', resize); addEventListener('orientationchange', () => setTimeout(resize, 250)); resize();

// ---------- mensajes ----------
let hintT;
function hint(t, ms = 3200) { const h = $('hint'); h.textContent = t; h.classList.add('on'); clearTimeout(hintT); hintT = setTimeout(() => h.classList.remove('on'), ms); }

// ---------- vuelo de cámara ----------
let fly = null;
function flyTo(pos, tgt, dur = 1.3, done) {
  fly = { p0: cam.position.clone(), t0: controls.target.clone(), p1: pos, t1: tgt, t: 0, dur, done };
}

// ---------- techo ----------
let roofOn = true, roofAnim = null;
function setRoof(on) {
  roofOn = on; roofAnim = { from: house.roofGroup.position.y, to: on ? 0 : 14, t: 0 };
  if (on) house.roofGroup.visible = true;
  $('bRoof').classList.toggle('on', !on); $('bRoof').querySelector('span').textContent = on ? 'Techo' : 'Sin techo';
}

// ---------- modos ----------
let mode = 'orbit';
const walk = { yaw: 0, pitch: 0, pos: new THREE.Vector3(), joy: { x: 0, y: 0 }, keys: {} };
function enterOrbit(pos = extPos(), tgt = EXT_TGT) {
  document.body.classList.remove('walk'); $('bWalk').classList.remove('on');
  if (mode === 'walk') {
    // salir del recorrido: dejar la cámara orbitando delante de donde estaba
    const dir = new THREE.Vector3(); cam.getWorldDirection(dir);
    cam.up.set(0, 1, 0);
    controls.target.copy(cam.position).addScaledVector(dir, 4); controls.target.y = Math.max(0.6, controls.target.y);
  }
  mode = 'orbit'; controls.enabled = true;
  flyTo(pos.clone(), tgt.clone(), 1.4);
}
function enterWalk(px, py, lx, ly) {
  mode = 'walk'; controls.enabled = false; controls.autoRotate = false; fly = null; if (!roofOn) setRoof(true);
  document.body.classList.add('walk'); $('bWalk').classList.add('on'); closeSheet();
  walk.pos.set(X(px), FL + 1.62, Z(py));
  walk.yaw = Math.atan2(-(X(lx) - X(px)), -(Z(ly) - Z(py))); walk.pitch = -0.04;
  cam.rotation.order = 'YXZ'; cam.position.copy(walk.pos); cam.rotation.set(walk.pitch, walk.yaw, 0);
  hint(coarse ? 'Joystick = caminar · arrastra = mirar · toca una puerta' : 'W A S D = caminar · arrastra = mirar · clic en una puerta', 4200);
}
$('bExt').onclick = () => { closeSheet(); controls.autoRotate = false; enterOrbit(); setRoof(true); };
$('bTop').onclick = () => {
  closeSheet(); controls.autoRotate = false;
  if (mode === 'walk') { mode = 'orbit'; controls.enabled = true; document.body.classList.remove('walk'); $('bWalk').classList.remove('on'); cam.up.set(0, 1, 0); }
  setRoof(false); flyTo(new THREE.Vector3(C.x + 0.01, 30, C.z + 0.9), new THREE.Vector3(C.x, 0, C.z), 1.6);
};
$('bRoof').onclick = () => setRoof(!roofOn);
$('bWalk').onclick = () => { if (mode === 'walk') enterOrbit(); else enterWalk(405, 862, 150, 760); };

// ---------- lista de cuartos ----------
const ROOMS = [
  ['Exterior', null],
  ['Terraza', [190, 960, 190, 850]], ['Entrada', [418, 960, 418, 850]], ['Sala', [395, 850, 100, 740]],
  ['Comedor', [400, 585, 300, 572]], ['Cocina', [245, 470, 100, 520]], ['Lavandería', [325, 440, 325, 530]],
  ['Hab. 1 (principal)', [290, 360, 110, 290]], ['Vestidor', [300, 285, 300, 170]], ['Aseo', [410, 275, 410, 165]],
  ['Hab. 2', [500, 335, 640, 285]], ['Hab. 3', [505, 560, 640, 580]], ['Hab. 4', [505, 830, 640, 860]],
  ['Baño 1', [540, 440, 650, 425]], ['Baño 2', [500, 695, 600, 722]],
];
const sheet = $('sheet');
sheet.innerHTML = '<h4>Ir a una zona (modo recorrido)</h4>' + ROOMS.filter((r) => r[1]).map((r, i) => `<button data-i="${ROOMS.indexOf(r)}">${r[0]}</button>`).join('');
function closeSheet() { sheet.classList.remove('on'); $('bRooms').classList.remove('on'); }
$('bRooms').onclick = () => { const on = !sheet.classList.contains('on'); sheet.classList.toggle('on', on); $('bRooms').classList.toggle('on', on); };
sheet.onclick = (e) => { const b = e.target.closest('button'); if (!b) return; const r = ROOMS[+b.dataset.i][1]; enterWalk(...r); };

// ---------- puertas ----------
const leafMap = new Map();
house.doors.forEach((D) => { D.manual = 0; D.pivot.traverse((o) => { if (o.userData.door) leafMap.set(o, D); }); });
const leaves = [...leafMap.keys()];
const ray = new THREE.Raycaster();
function tapDoor(cx, cy) {
  ray.setFromCamera(new THREE.Vector2((cx / innerWidth) * 2 - 1, -(cy / innerHeight) * 2 + 1), cam);
  const hit = ray.intersectObjects(leaves, false)[0];
  if (hit) { const D = leafMap.get(hit.object); D.manual = D.manual ? 0 : 1; hint(`${D.key}: ${D.manual ? 'abierta' : 'cerrada'}`, 1600); return true; }
  return false;
}
function updateDoors(dt) {
  for (const D of house.doors) {
    let tgt = D.manual;
    if (mode === 'walk') {
      const d = Math.hypot(cam.position.x - D.hx, cam.position.z - D.hz);
      const a = Math.min(1, Math.max(0, (2.3 - d) / 1.0)); tgt = Math.max(tgt, a);
    }
    const diff = tgt - D.open;
    if (Math.abs(diff) > 0.002) house.setDoor(D, D.open + Math.sign(diff) * Math.min(Math.abs(diff), dt * 2.6));
  }
}

// ---------- entrada táctil / ratón ----------
let pDown = null;
const look = new Map();
canvas.addEventListener('pointerdown', (e) => {
  canvas.setPointerCapture(e.pointerId);
  pDown = { x: e.clientX, y: e.clientY, t: performance.now(), moved: 0, id: e.pointerId };
  controls.autoRotate = false; closeSheet();
  if (mode === 'walk') look.set(e.pointerId, { x: e.clientX, y: e.clientY });
});
canvas.addEventListener('pointermove', (e) => {
  if (pDown && e.pointerId === pDown.id) pDown.moved = Math.max(pDown.moved, Math.hypot(e.clientX - pDown.x, e.clientY - pDown.y));
  if (mode === 'walk' && look.has(e.pointerId)) {
    const p = look.get(e.pointerId);
    walk.yaw -= (e.clientX - p.x) * 0.0042; walk.pitch = Math.max(-1.25, Math.min(1.25, walk.pitch - (e.clientY - p.y) * 0.0042));
    p.x = e.clientX; p.y = e.clientY;
  }
});
const up = (e) => {
  look.delete(e.pointerId);
  if (pDown && e.pointerId === pDown.id && pDown.moved < 9 && performance.now() - pDown.t < 450) tapDoor(e.clientX, e.clientY);
};
canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', (e) => look.delete(e.pointerId));
addEventListener('keydown', (e) => { walk.keys[e.code] = true; });
addEventListener('keyup', (e) => { walk.keys[e.code] = false; });

// joystick
{
  const joy = $('joy'), knob = joy.firstElementChild; let id = null;
  const set = (e) => {
    const r = joy.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    let dx = (e.clientX - cx) / (r.width / 2), dy = (e.clientY - cy) / (r.height / 2);
    const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
    walk.joy.x = dx; walk.joy.y = -dy; knob.style.transform = `translate(${dx * 38}px,${dy * 38}px)`;
  };
  joy.addEventListener('pointerdown', (e) => { id = e.pointerId; joy.setPointerCapture(id); set(e); e.stopPropagation(); });
  joy.addEventListener('pointermove', (e) => { if (e.pointerId === id) set(e); });
  const end = (e) => { if (e.pointerId === id) { id = null; walk.joy.x = walk.joy.y = 0; knob.style.transform = ''; } };
  joy.addEventListener('pointerup', end); joy.addEventListener('pointercancel', end);
}

// ---------- colisiones ----------
const R_PLAYER = 0.26;
function collide(p) {
  for (let it = 0; it < 3; it++) for (const c of house.colliders) {
    const nx = Math.max(c.x0, Math.min(p.x, c.x1)), nz = Math.max(c.z0, Math.min(p.z, c.z1));
    let dx = p.x - nx, dz = p.z - nz; const d = Math.hypot(dx, dz);
    if (d < R_PLAYER) {
      if (d > 1e-5) { p.x = nx + (dx / d) * R_PLAYER; p.z = nz + (dz / d) * R_PLAYER; }
      else { // dentro del rectángulo: sacar por el lado más cercano
        const l = p.x - c.x0, r = c.x1 - p.x, t = p.z - c.z0, b = c.z1 - p.z, m = Math.min(l, r, t, b);
        if (m === l) p.x = c.x0 - R_PLAYER; else if (m === r) p.x = c.x1 + R_PLAYER; else if (m === t) p.z = c.z0 - R_PLAYER; else p.z = c.z1 + R_PLAYER;
      }
    }
  }
}

// ---------- bucle ----------
let lastT = performance.now();
let frames = 0;
function tick() {
  const nowT = performance.now(); const dt = Math.min(0.05, (nowT - lastT) / 1000); lastT = nowT;
  if (roofAnim) {
    roofAnim.t = Math.min(1, roofAnim.t + dt / 0.9);
    const e = roofAnim.t * roofAnim.t * (3 - 2 * roofAnim.t);
    house.roofGroup.position.y = roofAnim.from + (roofAnim.to - roofAnim.from) * e;
    if (roofAnim.t >= 1) { if (!roofOn) house.roofGroup.visible = false; roofAnim = null; }
  }
  if (fly) {
    fly.t = Math.min(1, fly.t + dt / fly.dur); const e = fly.t * fly.t * (3 - 2 * fly.t);
    cam.position.lerpVectors(fly.p0, fly.p1, e); controls.target.lerpVectors(fly.t0, fly.t1, e);
    if (fly.t >= 1) { const d = fly.done; fly = null; d && d(); }
  }
  if (mode === 'orbit') { controls.update(); }
  else {
    const k = walk.keys;
    let jx = walk.joy.x + ((k.KeyD || k.ArrowRight) ? 1 : 0) - ((k.KeyA || k.ArrowLeft) ? 1 : 0);
    let jy = walk.joy.y + ((k.KeyW || k.ArrowUp) ? 1 : 0) - ((k.KeyS || k.ArrowDown) ? 1 : 0);
    const m = Math.hypot(jx, jy); if (m > 1) { jx /= m; jy /= m; }
    const sp = 1.9 * ((k.ShiftLeft) ? 1.8 : 1);
    const fx = -Math.sin(walk.yaw), fz = -Math.cos(walk.yaw), rx = Math.cos(walk.yaw), rz = -Math.sin(walk.yaw);
    walk.pos.x += (fx * jy + rx * jx) * sp * dt; walk.pos.z += (fz * jy + rz * jx) * sp * dt;
    collide(walk.pos);
    cam.position.set(walk.pos.x, FL + 1.62 + Math.sin(performance.now() / 260) * 0.012 * Math.hypot(jx, jy), walk.pos.z);
    cam.rotation.set(walk.pitch, walk.yaw, 0, 'YXZ');
  }
  updateDoors(dt);
  renderer.render(scene, cam);
  if (++frames === 2) { $('load').classList.add('off'); setTimeout(() => hint(coarse ? 'Gira con un dedo · pellizca para acercar · toca una puerta' : 'Arrastra para girar · rueda para acercar · clic en una puerta', 4500), 700); }
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
window.CASA3D = { cam, controls, house, enterWalk, setRoof, get mode() { return mode; }, walk };
