// Texturas procedurales (canvas) – sin archivos externos, sin descargas.
import * as THREE from 'three';

let seed = 1337;
const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
const cv = (w, h = w) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

// Ruido fractal en escala de grises (devuelve canvas)
function fbm(size, { base = 0.5, amp = 0.2, octaves = 5, start = 4 } = {}) {
  const out = cv(size), g = out.getContext('2d');
  g.fillStyle = `rgb(${base * 255},${base * 255},${base * 255})`; g.fillRect(0, 0, size, size);
  let n = start, a = amp;
  for (let o = 0; o < octaves; o++) {
    const s = cv(n), sg = s.getContext('2d'), id = sg.createImageData(n, n);
    for (let i = 0; i < n * n; i++) { const v = 128 + (rnd() - 0.5) * 255 * 1.0; id.data[i * 4] = id.data[i * 4 + 1] = id.data[i * 4 + 2] = v; id.data[i * 4 + 3] = 255; }
    sg.putImageData(id, 0, 0);
    g.globalAlpha = a; g.globalCompositeOperation = o ? 'overlay' : 'source-over';
    g.imageSmoothingEnabled = true; g.drawImage(s, 0, 0, size, size);
    // envolver bordes para que repita sin costuras: se dibuja desplazado
    n *= 2; a *= 0.8;
  }
  g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  return out;
}
function seamless(c) { // mezcla con una copia desplazada para disimular costuras
  const s = c.width, o = cv(s), g = o.getContext('2d');
  g.drawImage(c, 0, 0);
  const t = cv(s), tg = t.getContext('2d');
  tg.drawImage(c, s / 2, s / 2); tg.drawImage(c, -s / 2, s / 2); tg.drawImage(c, s / 2, -s / 2); tg.drawImage(c, -s / 2, -s / 2);
  const m = cv(s), mg = m.getContext('2d');
  const gr = mg.createRadialGradient(s / 2, s / 2, s * 0.18, s / 2, s / 2, s * 0.5);
  gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
  mg.fillStyle = gr; mg.fillRect(0, 0, s, s);
  // t (desplazada) * (1-mask) sobre c
  const tmp = cv(s), tt = tmp.getContext('2d'); tt.drawImage(t, 0, 0);
  tt.globalCompositeOperation = 'destination-out'; tt.drawImage(m, 0, 0);
  g.drawImage(tmp, 0, 0);
  return o;
}
function toTex(c, { srgb = true, repeat = 1, aniso = 8 } = {}) {
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = aniso; t.repeat.set(repeat, repeat);
  return t;
}
const rep = (t, sizeMeters) => { const k = t.clone(); k.needsUpdate = true; k.repeat.set(1 / sizeMeters, 1 / sizeMeters); return k; };
const repXY = (t, sx, sy) => { const k = t.clone(); k.needsUpdate = true; k.repeat.set(1 / sx, 1 / sy); return k; };

export function makeTextures(aniso = 8) {
  seed = 1337;
  const T = {};

  // ---- friso / pintura (gris claro con grano) ----
  { const c = seamless(fbm(512, { base: 0.94, amp: 0.045, octaves: 6, start: 8 }));
    const g = c.getContext('2d'); for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(${rnd() < .5 ? 255 : 90},${rnd() < .5 ? 255 : 90},${rnd() < .5 ? 255 : 90},${rnd() * 0.05})`; g.fillRect(rnd() * 512, rnd() * 512, 1 + rnd() * 2, 1 + rnd() * 2); }
    const b = seamless(fbm(512, { base: 0.5, amp: 0.55, octaves: 6, start: 16 }));
    T.plaster = toTex(c, { aniso }); T.plasterBump = toTex(b, { srgb: false, aniso }); }

  // ---- cerámica 40x40 (4x4 piezas por 1.6 m) ----
  const tileCanvas = (cols, rows, tone, grout) => {
    const W = 1024, c = cv(W), g = c.getContext('2d'), b = cv(W), bg = b.getContext('2d');
    g.fillStyle = grout; g.fillRect(0, 0, W, W); bg.fillStyle = '#000'; bg.fillRect(0, 0, W, W);
    const tw = W / cols, th = W / rows, gap = 5;
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
      const v = tone + (rnd() - 0.5) * 0.07;
      const x = i * tw + gap / 2, y = j * th + gap / 2, w = tw - gap, h = th - gap;
      const gr = g.createLinearGradient(x, y, x + w, y + h);
      gr.addColorStop(0, `rgb(${(v + 0.02) * 255},${(v + 0.02) * 255},${(v + 0.015) * 255})`); gr.addColorStop(1, `rgb(${(v - 0.02) * 255},${(v - 0.02) * 255},${(v - 0.02) * 255})`);
      g.fillStyle = gr; g.fillRect(x, y, w, h);
      // moteado tipo cerámica
      for (let k = 0; k < 160; k++) { g.fillStyle = `rgba(${rnd() < .5 ? 0 : 255},${rnd() < .5 ? 0 : 255},${rnd() < .5 ? 0 : 255},${rnd() * 0.06})`; g.fillRect(x + rnd() * w, y + rnd() * h, 2 + rnd() * 5, 2 + rnd() * 5); }
      bg.fillStyle = '#fff'; bg.fillRect(x, y, w, h);
    }
    return { map: toTex(c, { aniso }), bump: toTex(b, { srgb: false, aniso }) };
  };
  { const t = tileCanvas(4, 4, 0.93, '#8d8a84'); T.tile = t.map; T.tileBump = t.bump; }
  { const t = tileCanvas(5, 8, 0.95, '#a7a9aa'); T.wallTile = t.map; T.wallTileBump = t.bump; }   // 20 x 12.5 cm por celda en 1m x 1.6
  { const t = tileCanvas(8, 8, 0.96, '#9a9a96'); T.tileSmall = t.map; T.tileSmallBump = t.bump; }

  // ---- concreto ----
  { const c = seamless(fbm(512, { base: 0.84, amp: 0.10, octaves: 6, start: 8 }));
    const g = c.getContext('2d'); for (let i = 0; i < 4000; i++) { g.fillStyle = `rgba(40,40,40,${rnd() * 0.07})`; g.fillRect(rnd() * 512, rnd() * 512, 1 + rnd() * 3, 1 + rnd() * 3); }
    T.concrete = toTex(c, { aniso }); T.concreteBump = toTex(seamless(fbm(512, { base: .5, amp: .6, octaves: 6, start: 16 })), { srgb: false, aniso }); }

  // ---- césped ----
  { const c = cv(1024); const g = c.getContext('2d'); g.fillStyle = '#8fb556'; g.fillRect(0, 0, 1024, 1024);
    g.globalAlpha = 0.28; g.globalCompositeOperation = 'overlay'; g.drawImage(seamless(fbm(1024, { base: 0.5, amp: 0.5, octaves: 7, start: 8 })), 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
    for (let i = 0; i < 14000; i++) { const x = rnd() * 1024, y = rnd() * 1024, l = 4 + rnd() * 9; g.strokeStyle = `rgba(${60 + rnd() * 80},${110 + rnd() * 80},${30 + rnd() * 40},${0.25 + rnd() * 0.3})`; g.lineWidth = 1 + rnd(); g.beginPath(); g.moveTo(x, y); g.lineTo(x + (rnd() - .5) * 4, y - l); g.stroke(); }
    T.grass = toTex(c, { aniso }); T.grassBump = toTex(seamless(fbm(1024, { base: .5, amp: .7, octaves: 7, start: 32 })), { srgb: false, aniso }); }

  // ---- asfalto ----
  { const c = seamless(fbm(512, { base: 0.30, amp: 0.25, octaves: 6, start: 16 })); const g = c.getContext('2d');
    for (let i = 0; i < 6000; i++) { g.fillStyle = `rgba(${150 + rnd() * 100},${150 + rnd() * 100},${150 + rnd() * 100},${rnd() * 0.18})`; g.fillRect(rnd() * 512, rnd() * 512, 1 + rnd() * 2, 1 + rnd() * 2); }
    T.asphalt = toTex(c, { aniso }); }

  // ---- zinc acanalado (8 ondas por textura) ----
  { const W = 512, c = cv(W), g = c.getContext('2d'), b = cv(W), bg = b.getContext('2d');
    const gc = g.createLinearGradient(0, 0, W, 0), gb = bg.createLinearGradient(0, 0, W, 0);
    for (let i = 0; i <= 64; i++) { const ph = (i / 64) * 8 * Math.PI * 2, s = Math.sin(ph), v = 0.80 + 0.11 * s; gc.addColorStop(i / 64, `rgb(${v * 255},${v * 255},${v * 255})`); const hb = 0.5 + 0.5 * s; gb.addColorStop(i / 64, `rgb(${hb * 255},${hb * 255},${hb * 255})`); }
    g.fillStyle = gc; g.fillRect(0, 0, W, W); bg.fillStyle = gb; bg.fillRect(0, 0, W, W);
    g.globalAlpha = 0.5; g.drawImage(fbm(W, { base: 0.5, amp: 0.35, octaves: 5, start: 4 }), 0, 0); g.globalAlpha = 1;
    // vetas verticales de lluvia
    for (let i = 0; i < 260; i++) { g.fillStyle = `rgba(30,25,20,${rnd() * 0.07})`; g.fillRect(rnd() * W, rnd() * W * .6, 1 + rnd() * 2, 40 + rnd() * 250); }
    T.zinc = toTex(c, { aniso }); T.zincBump = toTex(b, { srgb: false, aniso }); }

  // ---- madera (vetas) ----
  { const W = 512, c = cv(W), g = c.getContext('2d');
    g.fillStyle = '#c9a47a'; g.fillRect(0, 0, W, W);
    for (let i = 0; i < 380; i++) { const y = rnd() * W, v = rnd(); g.strokeStyle = v < .5 ? `rgba(90,55,25,${0.05 + rnd() * 0.14})` : `rgba(255,235,200,${0.04 + rnd() * 0.10})`; g.lineWidth = 0.5 + rnd() * 2.5; g.beginPath(); g.moveTo(0, y); for (let x = 0; x <= W; x += 64) g.lineTo(x, y + Math.sin(x * 0.02 + i) * 2.0 + (rnd() - .5) * 1.4); g.stroke(); }
    g.globalAlpha = .25; g.drawImage(fbm(W, { base: .5, amp: .3, octaves: 4, start: 4 }), 0, 0); g.globalAlpha = 1;
    T.wood = toTex(seamless(c), { aniso }); }

  // ---- tela (sofá, cobijas) ----
  { const W = 256, c = cv(W), g = c.getContext('2d'); g.fillStyle = '#e8e8e8'; g.fillRect(0, 0, W, W);
    for (let y = 0; y < W; y += 2) { g.fillStyle = `rgba(0,0,0,${0.05 + rnd() * 0.05})`; g.fillRect(0, y, W, 1); }
    for (let x = 0; x < W; x += 2) { g.fillStyle = `rgba(0,0,0,${0.04 + rnd() * 0.05})`; g.fillRect(x, 0, 1, W); }
    g.globalAlpha = .12; g.drawImage(fbm(W, { base: .5, amp: .5, octaves: 4, start: 8 }), 0, 0); g.globalAlpha = 1;
    T.fabric = toTex(c, { aniso }); }

  // ---- alfombra con diseño sencillo ----
  { const W = 512, c = cv(W), g = c.getContext('2d'); g.fillStyle = '#d9c9a8'; g.fillRect(0, 0, W, W);
    g.fillStyle = '#b05a3c'; g.fillRect(24, 24, W - 48, W - 48); g.fillStyle = '#e8d9b8'; g.fillRect(44, 44, W - 88, W - 88);
    g.fillStyle = '#3d7f84'; g.fillRect(70, 70, W - 140, W - 140);
    for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(255,255,255,${rnd() * 0.06})`; g.fillRect(rnd() * W, rnd() * W, 1, 2); g.fillStyle = `rgba(0,0,0,${rnd() * 0.06})`; g.fillRect(rnd() * W, rnd() * W, 1, 2); }
    T.rug = toTex(c, { aniso }); T.rug.wrapS = T.rug.wrapT = THREE.ClampToEdgeWrapping; }

  // ---- hoja de palma (alpha) ----
  { const W = 512, H = 128, c = cv(W, H), g = c.getContext('2d');
    g.clearRect(0, 0, W, H);
    g.strokeStyle = '#4a6a24'; g.lineWidth = 5; g.beginPath(); g.moveTo(0, H / 2); g.lineTo(W, H / 2); g.stroke();
    for (let i = 0; i < 70; i++) { const x = 10 + i * (W - 30) / 70, len = (H / 2 - 4) * Math.sin(Math.PI * Math.min(1, (i + 6) / 70) ** 0.8) ; const lean = 12;
      for (const sgn of [-1, 1]) { g.strokeStyle = `rgb(${50 + rnd() * 30},${110 + rnd() * 50},${35 + rnd() * 20})`; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, H / 2); g.lineTo(x + lean, H / 2 + sgn * len); g.stroke(); } }
    T.leaf = toTex(c, { aniso }); T.leaf.wrapS = T.leaf.wrapT = THREE.ClampToEdgeWrapping; T.leaf.repeat.set(1, 1); }

  // ---- hojas de arbusto (alpha ruidoso) para follaje ----
  { const W = 256, c = cv(W), g = c.getContext('2d'); g.fillStyle = '#5d9a43'; g.fillRect(0, 0, W, W);
    for (let i = 0; i < 1600; i++) { const x = rnd() * W, y = rnd() * W, r = 3 + rnd() * 7; g.fillStyle = `rgba(${60 + rnd() * 40},${120 + rnd() * 50},${40 + rnd() * 30},${0.55})`; g.beginPath(); g.ellipse(x, y, r, r * 0.55, rnd() * 6.28, 0, 6.28); g.fill(); }
    T.foliage = toTex(c, { aniso }); }

  // ---- anillos de tronco de palma ----
  { const W = 128, H = 512, c = cv(W, H), g = c.getContext('2d'); g.fillStyle = '#8b7455'; g.fillRect(0, 0, W, H);
    for (let y = 0; y < H; y += 14) { g.fillStyle = `rgba(40,30,15,${0.35 + rnd() * 0.2})`; g.fillRect(0, y, W, 3 + rnd() * 2); g.fillStyle = 'rgba(255,240,200,0.12)'; g.fillRect(0, y + 5, W, 3); }
    for (let i = 0; i < 400; i++) { g.fillStyle = `rgba(0,0,0,${rnd() * 0.12})`; g.fillRect(rnd() * W, rnd() * H, 2, 6 + rnd() * 8); }
    T.trunk = toTex(c, { aniso }); }

  // helpers de escala
  T.rep = rep; T.repXY = repXY;
  return T;
}
