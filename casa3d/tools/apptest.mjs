import { launch } from './launch.mjs';
import fs from 'node:fs';
const out = process.argv[2];
const b = await launch();
const ctx = await b.newContext({ viewport: { width: 412, height: 915 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
const pg = await ctx.newPage();
const errs = [];
pg.on('console', (m) => { const t = m.text(); if (!/GL Driver|GPU stall/.test(t)) console.log('[console]', t); });
pg.on('pageerror', (e) => { errs.push(e.message); console.log('[pageerror]', e.message); });
await pg.goto('file:///home/user/MoneyPrinterTurbo/casa3d/dist/casa3d_interactivo.html');
await pg.waitForTimeout(3500);
const shot = async (n) => { await pg.screenshot({ path: `${out}/${n}.png` }); };
await shot('app1_orbit');
// girar con el dedo
await pg.evaluate(() => { window.CASA3D.controls.autoRotate = false; });
await pg.click('#bRoof'); await pg.waitForTimeout(1600); await shot('app2_noroof');
await pg.click('#bTop'); await pg.waitForTimeout(2600); await shot('app3_top');
await pg.click('#bRooms'); await pg.waitForTimeout(400); await shot('app4_sheet');
await pg.click('#sheet button:has-text("Sala")'); await pg.waitForTimeout(900); await shot('app5_walk_sala');
// caminar hacia adelante 3 s con joystick simulado
const p0 = await pg.evaluate(() => ({ x: window.CASA3D.cam.position.x, z: window.CASA3D.cam.position.z }));
await pg.evaluate(() => { window.CASA3D.walk.joy.y = 1; });
await pg.waitForTimeout(3500);
await pg.evaluate(() => { window.CASA3D.walk.joy.y = 0; });
const p1 = await pg.evaluate(() => ({ x: window.CASA3D.cam.position.x, z: window.CASA3D.cam.position.z }));
console.log('walk', JSON.stringify(p0), '->', JSON.stringify(p1));
await shot('app6_walk_after');
// ir a Hab. 2 y a la cocina
for (const r of ['Hab. 2', 'Cocina', 'Baño 1']) { await pg.click('#bRooms'); await pg.click(`#sheet button:has-text("${r}")`); await pg.waitForTimeout(700); await shot('app7_' + r.replace(/\W/g, '')); }
// colisión: caminar contra pared desde Baño 1 hacia adelante 4 s
await pg.evaluate(() => { window.CASA3D.walk.joy.y = 1; }); await pg.waitForTimeout(4000); await pg.evaluate(() => { window.CASA3D.walk.joy.y = 0; });
console.log('bath1 end', JSON.stringify(await pg.evaluate(() => ({ x: window.CASA3D.cam.position.x, z: window.CASA3D.cam.position.z }))));
console.log('errors', errs.length);
await b.close();
