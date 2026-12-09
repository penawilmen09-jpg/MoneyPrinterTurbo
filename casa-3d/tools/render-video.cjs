// Renderiza el recorrido fotograma a fotograma con Chromium (WebGL por software) y lo codifica con ffmpeg.
// Uso:  NODE_PATH=/opt/node22/lib/node_modules node tools/render-video.cjs [--w 1920 --h 1080 --fps 30 --workers 3 --frames ./frames --out ../output/casa.mp4]
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path'), { spawnSync } = require('child_process');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const W = +arg('w', 1920), H = +arg('h', 1080), FPS = +arg('fps', 30), WORKERS = +arg('workers', 3);
const FRAMES = path.resolve(arg('frames', path.join(__dirname, '../render/frames')));
const OUT = path.resolve(arg('out', path.join(__dirname, '../output/casa_familiar_recorrido.mp4')));
const DUR = +arg('dur', 47.5), ONLY_ENCODE = process.argv.includes('--encode-only');
const ROOT = path.join(__dirname, '../web');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css' };

(async () => {
  fs.mkdirSync(FRAMES, { recursive: true }); fs.mkdirSync(path.dirname(OUT), { recursive: true });
  const N = Math.round(DUR * FPS);
  if (!ONLY_ENCODE) {
    const srv = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(d); } }); });
    await new Promise(r => srv.listen(0, r)); const port = srv.address().port;
    const todo = []; for (let i = 0; i < N; i++) if (!fs.existsSync(path.join(FRAMES, `f_${String(i).padStart(5, '0')}.jpg`))) todo.push(i);
    console.log(`Fotogramas: ${N} (${todo.length} pendientes) a ${W}x${H}, ${FPS} fps, ${WORKERS} procesos`);
    let done = 0; const t0 = Date.now();
    const work = async (wid) => {
      const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
      const p = await b.newPage({ viewport: { width: W, height: H } });
      p.on('pageerror', e => console.log('[pageerror]', e.message));
      await p.goto(`http://localhost:${port}/render.html?w=${W}&h=${H}`); await p.waitForFunction('window.ready===true', { timeout: 300000 });
      for (let k = wid; k < todo.length; k += WORKERS) {
        const i = todo[k];
        const d = await p.evaluate(t => window.renderFrame(t, 0.95), i / FPS);
        fs.writeFileSync(path.join(FRAMES, `f_${String(i).padStart(5, '0')}.jpg`), Buffer.from(d.split(',')[1], 'base64'));
        if (++done % 25 === 0) { const el = (Date.now() - t0) / 1000; console.log(`${done}/${todo.length}  ${el.toFixed(0)}s  ETA ${(el / done * (todo.length - done) / 60).toFixed(1)} min`); }
      }
      await b.close();
    };
    await Promise.all(Array.from({ length: WORKERS }, (_, i) => work(i)));
    srv.close();
  }
  console.log('Codificando MP4…');
  const vf = 'eq=contrast=1.04:saturation=1.07:gamma=0.98,vignette=PI/6,unsharp=5:5:0.35:5:5:0.0,noise=alls=3:allf=t';
  const r = spawnSync('ffmpeg', ['-y', '-framerate', String(FPS), '-i', path.join(FRAMES, 'f_%05d.jpg'), '-vf', vf, '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart', '-r', String(FPS), OUT], { stdio: 'inherit' });
  process.exit(r.status || 0);
})();
