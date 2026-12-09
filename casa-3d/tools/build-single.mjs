// Empaqueta la app en UN solo archivo HTML (sin servidor, sin internet): dist/casa3d-android.html
import { build } from 'esbuild';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const web = join(root, 'web');
const res = await build({
  entryPoints: [join(web, 'js/app.js')], bundle: true, minify: true, format: 'iife', target: ['chrome90'], write: false,
  alias: { three: join(web, 'lib/three.module.js'), 'three/addons': join(web, 'lib/addons') }, legalComments: 'none',
});
let js = res.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
let html = readFileSync(join(web, 'index.html'), 'utf8');
const css = readFileSync(join(web, 'style.css'), 'utf8');
html = html.replace(/<script type="importmap">.*?<\/script>\n?/s, '')
           .replace('<link rel="stylesheet" href="style.css">', `<style>${css}</style>`)
           .replace('<script type="module" src="./js/app.js"></script>', `<script>${js}</script>`);
mkdirSync(join(root, 'dist'), { recursive: true });
const out = join(root, 'dist/casa3d-android.html');
writeFileSync(out, html);
console.log('OK', out, (html.length / 1024 / 1024).toFixed(2) + ' MB');
