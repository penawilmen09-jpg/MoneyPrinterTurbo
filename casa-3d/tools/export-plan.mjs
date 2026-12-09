// Exporta la planta arquitectónica como SVG (output/planta.svg)
import { writeFileSync, mkdirSync } from 'node:fs';
import { planSVG } from '../web/js/plan2d.js';
mkdirSync(new URL('../output/', import.meta.url), { recursive: true });
writeFileSync(new URL('../output/planta.svg', import.meta.url), planSVG({ scale: 80, pad: 80 }));
console.log('output/planta.svg');
