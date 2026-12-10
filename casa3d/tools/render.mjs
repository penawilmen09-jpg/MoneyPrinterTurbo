// Renderiza el video fotograma a fotograma (determinista) con Chromium + WebGL y lo codifica con ffmpeg.
import { launch } from './launch.mjs';
import fs from 'node:fs';
import { spawn } from 'node:child_process';
const FPS = +(process.env.FPS || 30), W = 1920, H = 1080;
const WORKERS = +(process.env.WORKERS || 3);
const dir = process.env.FRAMES || '/tmp/casa3d_frames';
const only = process.env.ONLY ? process.env.ONLY.split(',').map(Number) : null;   // para pruebas: tiempos concretos
fs.mkdirSync(dir, { recursive: true });
const b = await launch();
const probe = await b.newPage({ viewport: { width: 400, height: 300 } });
await probe.goto('file:///home/user/MoneyPrinterTurbo/casa3d/render/video.html');
const DUR = await probe.evaluate(() => window.CASA.DURATION);
await probe.close();
const N = Math.round(DUR * FPS);
const idx = only ? only.map((t) => Math.round(t * FPS)) : [...Array(N).keys()];
console.log(`duración ${DUR}s · ${N} fotogramas a ${FPS} fps · ${WORKERS} procesos`);
let next = 0, done = 0; const t0 = Date.now();
async function worker(k) {
  const pg = await b.newPage({ viewport: { width: W, height: H } });
  pg.on('pageerror', (e) => console.log('[pageerror]', e.message));
  await pg.goto('file:///home/user/MoneyPrinterTurbo/casa3d/render/video.html');
  await pg.evaluate(([w, h]) => window.CASA.init(w, h, { shadow: 4096 }), [W, H]);
  while (true) {
    const i = next++; if (i >= idx.length) break;
    const f = idx[i], file = `${dir}/f${String(f).padStart(5, '0')}.jpg`;
    if (fs.existsSync(file) && fs.statSync(file).size > 10000 && !only) { done++; continue; }
    const d = await pg.evaluate((t) => window.CASA.shot(t, 0.95), f / FPS);
    fs.writeFileSync(file, Buffer.from(d.split(',')[1], 'base64'));
    if (++done % 60 === 0) console.log(`${done}/${idx.length}  ${((Date.now() - t0) / 1000) | 0}s`);
  }
  await pg.close();
}
await Promise.all([...Array(WORKERS).keys()].map(worker));
await b.close();
console.log('fotogramas listos en', ((Date.now() - t0) / 1000) | 0, 's');
