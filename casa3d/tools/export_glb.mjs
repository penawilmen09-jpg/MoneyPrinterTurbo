// Exporta el modelo 3D completo de la casa a GLB (abre en Blender, Windows 3D Viewer, etc.)
import { launch } from './launch.mjs';
import fs from 'node:fs';
const b = await launch();
const pg = await b.newPage({ viewport: { width: 640, height: 360 } });
pg.on('pageerror', (e) => console.log('[pageerror]', e.message));
await pg.goto('file:///home/user/MoneyPrinterTurbo/casa3d/render/video.html');
await pg.evaluate(() => window.CASA.init(640, 360, { shadow: 1024 }));
const b64 = await pg.evaluate(() => window.CASA.exportGLB());
fs.mkdirSync('modelo', { recursive: true });
fs.writeFileSync('modelo/casa_4_habitaciones.glb', Buffer.from(b64, 'base64'));
console.log('GLB', (fs.statSync('modelo/casa_4_habitaciones.glb').size / 1024) | 0, 'KB');
await b.close();
