import { launch } from './launch.mjs';
import fs from 'node:fs';
const out = process.argv[2];
const views = JSON.parse(process.argv[3]);
const [w, h] = (process.argv[4] || '1280x720').split('x').map(Number);
const b = await launch();
const pg = await b.newPage({ viewport: { width: w, height: h } });
pg.on('console', (m) => console.log('[console]', m.text()));
pg.on('pageerror', (e) => console.log('[pageerror]', e.message));
await pg.goto('file:///home/user/MoneyPrinterTurbo/casa3d/render/video.html');
await pg.evaluate(([w, h]) => window.CASA.init(w, h, { shadow: 2048 }), [w, h]);
for (const [name, v] of Object.entries(views)) {
  const t0 = Date.now();
  const d = await pg.evaluate((v) => v.t !== undefined ? window.CASA.shot(v.t) : window.CASA.debugCam(v.pos, v.look, v.fov || 60, v.roof !== false), v);
  fs.writeFileSync(`${out}/${name}.jpg`, Buffer.from(d.split(',')[1], 'base64'));
  console.log(name, Date.now() - t0, 'ms');
}
console.log(JSON.stringify(await pg.evaluate(() => window.CASA.stats())));
await b.close();
