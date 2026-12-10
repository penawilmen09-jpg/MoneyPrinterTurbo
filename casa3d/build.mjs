import * as esbuild from 'esbuild';
import fs from 'node:fs';
const target = process.argv[2] || 'all';
const common = { bundle: true, minify: true, format: 'iife', target: ['chrome100'], write: false, legalComments: 'none', logLevel: 'warning' };
if (target === 'all' || target === 'video') {
  const r = await esbuild.build({ ...common, entryPoints: ['src/video.js'] });
  fs.mkdirSync('render', { recursive: true });
  fs.writeFileSync('render/video.html', `<!doctype html><meta charset="utf-8"><body style="margin:0;background:#000"><canvas id="c"></canvas><script>${r.outputFiles[0].text.replace(/<\/script/g, '<\\/script')}</script>`);
  console.log('render/video.html', (r.outputFiles[0].text.length / 1024) | 0, 'KB');
}
if ((target === 'all' || target === 'app') && fs.existsSync('src/main.js')) {
  const r = await esbuild.build({ ...common, entryPoints: ['src/main.js'] });
  const tpl = fs.readFileSync('src/index.template.html', 'utf8');
  fs.mkdirSync('dist', { recursive: true });
  fs.writeFileSync('dist/casa3d_interactivo.html', tpl.replace('/*__APP__*/', () => r.outputFiles[0].text.replace(/<\/script/g, '<\\/script')));
  console.log('dist/casa3d_interactivo.html');
}
