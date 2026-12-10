// Texturas procedurales (canvas) y materiales. No se usan imágenes externas ni servicios de pago.
import * as THREE from 'three';

let seed = 1234567;
const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

function canvasTex(w, h, draw, opts = {}) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = opts.aniso || 8;
  return t;
}

function speckle(g, w, h, n, colors, size = 2, alpha = 0.25) {
  for (let i = 0; i < n; i++) {
    g.globalAlpha = alpha * rnd();
    g.fillStyle = colors[(rnd() * colors.length) | 0];
    g.fillRect(rnd() * w, rnd() * h, size * (0.5 + rnd()), size * (0.5 + rnd()));
  }
  g.globalAlpha = 1;
}

export function makeMaterials() {
  const T = {};
  // Repetición: cada textura cubre un número de metros (ver boxGeo en house.js, 1 unidad = 1 m / tileM)
  T.plaster = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#efe9df'; g.fillRect(0, 0, w, h);
    speckle(g, w, h, 5000, ['#d8d0c2', '#ffffff', '#c9c1b3'], 2, 0.35);
  });
  T.plasterDark = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#4b535e'; g.fillRect(0, 0, w, h);
    speckle(g, w, h, 5000, ['#3c434d', '#5b6470', '#2f353d'], 2, 0.35);
  });
  T.tile = canvasTex(512, 512, (g, w, h) => {
    g.fillStyle = '#e6e1d7'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) {
      const v = 226 + ((rnd() * 10) | 0);
      g.fillStyle = `rgb(${v},${v - 4},${v - 12})`;
      g.fillRect(i * 256 + 3, j * 256 + 3, 250, 250);
      const gr = g.createLinearGradient(i * 256, j * 256, i * 256 + 256, j * 256 + 256);
      gr.addColorStop(0, 'rgba(255,255,255,0.25)'); gr.addColorStop(1, 'rgba(0,0,0,0.05)');
      g.fillStyle = gr; g.fillRect(i * 256 + 3, j * 256 + 3, 250, 250);
    }
    speckle(g, w, h, 1500, ['#bdb6a8', '#ffffff'], 2, 0.2);
    g.strokeStyle = '#b4ad9f'; g.lineWidth = 4;
    g.strokeRect(0, 0, w, h); g.beginPath(); g.moveTo(256, 0); g.lineTo(256, 512); g.moveTo(0, 256); g.lineTo(512, 256); g.stroke();
  });
  T.bathTile = canvasTex(512, 512, (g, w, h) => {
    g.fillStyle = '#e9f0f6'; g.fillRect(0, 0, w, h);
    const n = 4, s = w / n;
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const v = (rnd() * 14) | 0;
      g.fillStyle = `rgb(${142 + v},${163 + v},${188 + v})`;
      g.fillRect(i * s + 3, j * s + 3, s - 6, s - 6);
    }
  });
  T.wood = canvasTex(256, 512, (g, w, h) => {
    g.fillStyle = '#a05d2c'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 90; i++) {
      g.strokeStyle = `rgba(${60 + rnd() * 40},${25 + rnd() * 20},10,${0.15 + rnd() * 0.25})`;
      g.lineWidth = 1 + rnd() * 2;
      const x = rnd() * w; g.beginPath(); g.moveTo(x, 0);
      g.bezierCurveTo(x + rnd() * 10 - 5, h * 0.3, x + rnd() * 10 - 5, h * 0.6, x + rnd() * 8 - 4, h); g.stroke();
    }
  });
  T.door = canvasTex(256, 512, (g, w, h) => {
    g.fillStyle = '#9b5a2b'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 80; i++) {
      g.strokeStyle = `rgba(70,30,10,${0.1 + rnd() * 0.25})`; g.lineWidth = 1 + rnd() * 2;
      const x = rnd() * w; g.beginPath(); g.moveTo(x, 0); g.lineTo(x + rnd() * 6 - 3, h); g.stroke();
    }
    // paneles
    g.strokeStyle = 'rgba(40,18,6,0.55)'; g.lineWidth = 5;
    g.strokeRect(34, 36, 188, 190); g.strokeRect(34, 262, 188, 214);
    g.strokeStyle = 'rgba(255,220,170,0.25)'; g.lineWidth = 2;
    g.strokeRect(38, 40, 180, 182); g.strokeRect(38, 266, 180, 206);
  });
  T.woodDark = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#6a4127'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 70; i++) {
      g.strokeStyle = `rgba(30,15,5,${0.1 + rnd() * 0.25})`; g.lineWidth = 1 + rnd() * 1.5;
      const y = rnd() * h; g.beginPath(); g.moveTo(0, y); g.lineTo(w, y + rnd() * 6 - 3); g.stroke();
    }
  });
  T.woodLight = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#c99d68'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 70; i++) {
      g.strokeStyle = `rgba(120,80,40,${0.1 + rnd() * 0.2})`; g.lineWidth = 1 + rnd() * 1.5;
      const y = rnd() * h; g.beginPath(); g.moveTo(0, y); g.lineTo(w, y + rnd() * 6 - 3); g.stroke();
    }
  });
  T.deck = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#2a170b'; g.fillRect(0, 0, w, h);
    const n = 6, s = h / n;
    for (let i = 0; i < n; i++) {
      const v = (rnd() * 30) | 0;
      g.fillStyle = `rgb(${165 + v},${100 + v * 0.6},${58 + v * 0.3})`;
      g.fillRect(0, i * s + 2, w, s - 4);
      for (let k = 0; k < 14; k++) {
        g.strokeStyle = `rgba(80,40,15,${0.2 + rnd() * 0.2})`; g.lineWidth = 1;
        const y = i * s + 3 + rnd() * (s - 6); g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke();
      }
    }
  });
  T.roof = canvasTex(512, 256, (g, w, h) => {
    const ribs = 8, rw = w / ribs;
    for (let i = 0; i < ribs; i++) {
      const gr = g.createLinearGradient(i * rw, 0, (i + 1) * rw, 0);
      gr.addColorStop(0, '#3c4047'); gr.addColorStop(0.5, '#7a828d'); gr.addColorStop(1, '#3c4047');
      g.fillStyle = gr; g.fillRect(i * rw, 0, rw, h);
    }
    speckle(g, w, h, 1200, ['#2a2d32', '#8b929c'], 2, 0.2);
  });
  T.grass = canvasTex(512, 512, (g, w, h) => {
    g.fillStyle = '#5d8a3c'; g.fillRect(0, 0, w, h);
    speckle(g, w, h, 20000, ['#4a7a2f', '#78a64c', '#3f6b28', '#8cb860'], 3, 0.5);
  });
  T.concrete = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#b9b8b3'; g.fillRect(0, 0, w, h);
    speckle(g, w, h, 6000, ['#9d9c97', '#d0cfca', '#8e8d89'], 2, 0.4);
    g.strokeStyle = 'rgba(80,80,80,0.5)'; g.lineWidth = 2; g.strokeRect(0, 0, w, h);
  });
  T.plinth = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#7b7f84'; g.fillRect(0, 0, w, h);
    speckle(g, w, h, 5000, ['#686c71', '#8d9196'], 2, 0.4);
  });
  T.rug = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#cdb392'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 40; i++) {
      g.strokeStyle = `rgba(${120 + rnd() * 60},${90 + rnd() * 50},${60 + rnd() * 40},0.5)`;
      g.lineWidth = 3 + rnd() * 6; g.beginPath();
      g.ellipse(w / 2 + rnd() * 40 - 20, h / 2 + rnd() * 40 - 20, 20 + rnd() * 100, 10 + rnd() * 90, rnd() * 3, 0, 6.28); g.stroke();
    }
    g.strokeStyle = '#8c6a45'; g.lineWidth = 10; g.strokeRect(5, 5, w - 10, h - 10);
  });
  T.stone = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#3b3e44'; g.fillRect(0, 0, w, h);
    speckle(g, w, h, 4000, ['#55585f', '#2a2c30', '#6a6d74'], 2, 0.5);
  });
  T.leaf = canvasTex(128, 128, (g, w, h) => {
    g.fillStyle = '#2f7a34'; g.fillRect(0, 0, w, h);
    g.strokeStyle = '#8fd07a'; g.lineWidth = 2; g.beginPath(); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke();
    speckle(g, w, h, 600, ['#1f5a24', '#4f9a3c'], 3, 0.5);
  });

  const std = (o) => new THREE.MeshStandardMaterial(o);
  const M = {};
  M.wallExt = std({ map: T.plaster, roughness: 0.92 });
  M.wallExtDark = std({ map: T.plasterDark, roughness: 0.9 });
  M.wallInt = std({ map: T.plaster, color: 0xfaf6ee, roughness: 0.95 });
  M.wallTop = std({ color: 0x2f3b4c, roughness: 0.8 });
  M.tile = std({ map: T.tile, roughness: 0.28, metalness: 0.02 });
  M.bathTile = std({ map: T.bathTile, roughness: 0.25, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  M.plinth = std({ map: T.plinth, roughness: 0.95 });
  M.concrete = std({ map: T.concrete, roughness: 0.95 });
  M.deck = std({ map: T.deck, roughness: 0.7 });
  M.grass = std({ map: T.grass, roughness: 1 });
  M.roof = std({ map: T.roof, roughness: 0.45, metalness: 0.35, side: THREE.DoubleSide });
  M.roofEdge = std({ color: 0x3d4148, roughness: 0.6, metalness: 0.2 });
  M.ceiling = std({ color: 0xf6f3ee, roughness: 1, emissive: 0xefeae0, emissiveIntensity: 0.22 });
  M.door = std({ map: T.door, roughness: 0.55 });
  M.doorFrame = std({ map: T.woodDark, color: 0xd0a080, roughness: 0.6 });
  M.alu = std({ color: 0x2b2f35, roughness: 0.35, metalness: 0.8 });
  M.glass = new THREE.MeshPhysicalMaterial({ color: 0xa9d3ee, roughness: 0.05, metalness: 0, transparent: true, opacity: 0.28, side: THREE.DoubleSide, depthWrite: false });
  M.woodDark = std({ map: T.woodDark, roughness: 0.6 });
  M.woodLight = std({ map: T.woodLight, roughness: 0.6 });
  M.wood = std({ map: T.wood, roughness: 0.6 });
  M.white = std({ color: 0xf4f4f2, roughness: 0.6 });
  M.ceramic = std({ color: 0xffffff, roughness: 0.15 });
  M.steel = std({ color: 0xc4c8cc, roughness: 0.3, metalness: 0.85 });
  M.black = std({ color: 0x15171a, roughness: 0.4, metalness: 0.2 });
  M.screen = std({ color: 0x0b0e14, roughness: 0.4, metalness: 0.4, emissive: 0x16233a, emissiveIntensity: 0.6 });
  M.stone = std({ map: T.stone, roughness: 0.35 });
  M.stoneLight = std({ color: 0xaeb3b9, roughness: 0.3 });
  M.blue = std({ color: 0x2f6fd0, roughness: 0.85 });
  M.blueLight = std({ color: 0x8fb4ea, roughness: 0.85 });
  M.pillow = std({ color: 0xfafafa, roughness: 0.9 });
  M.sheet = std({ color: 0xf1f1ef, roughness: 0.9 });
  M.sofa = std({ color: 0xdcd7cc, roughness: 0.95 });
  M.sofaDark = std({ color: 0xb9b3a6, roughness: 0.95 });
  M.rug = std({ map: T.rug, roughness: 1 });
  M.pot = std({ color: 0xb4623a, roughness: 0.8 });
  M.potDark = std({ color: 0x33363b, roughness: 0.6 });
  M.leaf = std({ map: T.leaf, roughness: 0.7, side: THREE.DoubleSide });
  M.leafLight = std({ color: 0x5fa83c, roughness: 0.7, side: THREE.DoubleSide });
  M.trunk = std({ color: 0x5b3d24, roughness: 1 });
  M.warm = new THREE.MeshStandardMaterial({ color: 0xfff1c9, emissive: 0xffd58a, emissiveIntensity: 1.6, roughness: 0.6 });
  M.mirror = std({ color: 0xdfeaf2, roughness: 0.08, metalness: 0.3, emissive: 0x6d8294, emissiveIntensity: 0.9 });
  M.rail = std({ color: 0xf2f2f0, roughness: 0.5 });
  M.clothA = std({ color: 0x3a5a8c, roughness: 1 });
  M.clothB = std({ color: 0xd9d4c8, roughness: 1 });
  M.clothC = std({ color: 0x8c3a3a, roughness: 1 });
  M.clothD = std({ color: 0x2c2f36, roughness: 1 });
  M.road = std({ color: 0xcdc9bf, roughness: 1 });
  return { T, M };
}
