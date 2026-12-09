// Plano arquitectónico 2D (SVG) generado desde plan.js
import { FOOT, ROOMS, WALLS, FURN, PORCH, T_EXT } from './plan.js';

const COLORS = { blue: '#d6e7f1', peach: '#f6dfcf', green: '#dbe9cf', cream: '#f4ecd6', kitchen: '#efe9dc', bath: '#d9e6ea' };
const FURN_FILL = '#ffffff', FURN_STROKE = '#8a8f94';

export function planSVG({ scale = 70, pad = 70, title = true } = {}) {
  const S = scale, X = x => pad + x * S, Z = z => pad + (z) * S;
  const W = FOOT.w * S + pad * 2, H = (FOOT.d + 2.6) * S + pad * 2 + (title ? 20 : 0);
  const o = [];
  o.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="system-ui,Arial,sans-serif">`);
  o.push(`<rect width="${W}" height="${H}" fill="#fbfaf6"/>`);
  if (title) o.push(`<text x="${W / 2}" y="34" text-anchor="middle" font-size="22" font-weight="700" fill="#2b3a3a">PLANTA ARQUITECTÓNICA · Casa familiar 8 × 10 m (80 m²)</text>`);
  const dy = title ? 20 : 0;
  o.push(`<g transform="translate(0,${dy})">`);
  // porche
  o.push(`<rect x="${X(PORCH.x0 - 0.15)}" y="${Z(FOOT.d)}" width="${(PORCH.x1 - PORCH.x0 + 0.3) * S}" height="${(PORCH.z1 + 0.2 - FOOT.d) * S}" fill="#e9e4d9" stroke="#2f8f89" stroke-width="2" stroke-dasharray="7 5"/>`);
  o.push(`<text x="${X((PORCH.x0 + PORCH.x1) / 2)}" y="${Z(FOOT.d + 1.2)}" text-anchor="middle" font-size="15" fill="#2f6f6a">PORCHE 3.6 × 2.0</text>`);
  // pisos de cada espacio
  for (const r of Object.values(ROOMS)) {
    o.push(`<rect x="${X(r.x0)}" y="${Z(r.z0)}" width="${(r.x1 - r.x0) * S}" height="${(r.z1 - r.z0) * S}" fill="${COLORS[r.paint] || '#eee'}"/>`);
  }
  // muros
  const wallRect = (w, a, b) => w.axis === 'x'
    ? `<rect x="${X(a)}" y="${Z(w.c - w.t / 2)}" width="${(b - a) * S}" height="${w.t * S}" fill="#3c4247"/>`
    : `<rect x="${X(w.c - w.t / 2)}" y="${Z(a)}" width="${w.t * S}" height="${(b - a) * S}" fill="#3c4247"/>`;
  for (const w of WALLS) {
    let { a, b } = w; if (w.ext && w.axis === 'x') { a = Math.max(a, T_EXT); b = Math.min(b, FOOT.w - T_EXT); }
    o.push(wallRect(w, a, b));
  }
  // aperturas
  for (const w of WALLS) for (const op of w.openings) {
    if (op.kind === 'vent') continue;
    const a = op.at - op.w / 2, b = op.at + op.w / 2, t = w.t;
    const gap = w.axis === 'x' ? `<rect x="${X(a)}" y="${Z(w.c - t / 2) - 0.5}" width="${op.w * S}" height="${t * S + 1}" fill="#fbfaf6"/>` : `<rect x="${X(w.c - t / 2) - 0.5}" y="${Z(a)}" width="${t * S + 1}" height="${op.w * S}" fill="#fbfaf6"/>`;
    if (op.kind === 'window') {
      o.push(gap);
      if (w.axis === 'x') o.push(`<rect x="${X(a)}" y="${Z(w.c - t / 2)}" width="${op.w * S}" height="${t * S}" fill="#cfe6f0" stroke="#2f6f8f" stroke-width="1.5"/><line x1="${X(a)}" x2="${X(b)}" y1="${Z(w.c)}" y2="${Z(w.c)}" stroke="#2f6f8f" stroke-width="1.5"/>`);
      else o.push(`<rect x="${X(w.c - t / 2)}" y="${Z(a)}" width="${t * S}" height="${op.w * S}" fill="#cfe6f0" stroke="#2f6f8f" stroke-width="1.5"/><line y1="${Z(a)}" y2="${Z(b)}" x1="${X(w.c)}" x2="${X(w.c)}" stroke="#2f6f8f" stroke-width="1.5"/>`);
    } else if (op.kind === 'open') { o.push(gap); }
    else if (op.kind === 'door') {
      o.push(gap);
      const hinge = op.hinge === 'a' ? a : b, free = op.hinge === 'a' ? b : a, r = op.w * S;
      const sw = op.swing;           // lado hacia el que abre
      // hoja a 90° y arco
      let hx, hy, ex, ey, fx, fy;
      if (w.axis === 'x') { hx = X(hinge); hy = Z(w.c); ex = hx; ey = hy + sw * r; fx = X(free); fy = hy; }
      else { hx = X(w.c); hy = Z(hinge); ex = hx + sw * r; ey = hy; fx = hx; fy = Z(free); }
      o.push(`<line x1="${hx}" y1="${hy}" x2="${ex}" y2="${ey}" stroke="#8a5a2e" stroke-width="3"/>`);
      o.push(`<path d="M ${ex} ${ey} A ${r} ${r} 0 0 ${((w.axis === 'x') ? ((op.hinge === 'a') === (sw > 0) ? 0 : 1) : ((op.hinge === 'a') === (sw > 0) ? 1 : 0))} ${fx} ${fy}" fill="none" stroke="#8a5a2e" stroke-width="1" stroke-dasharray="4 3"/>`);
      if (op.main) o.push(`<text x="${X(op.at)}" y="${Z(w.c) + 30}" text-anchor="middle" font-size="12" fill="#6b4a33">ENTRADA</text>`);
    }
  }
  // mobiliario
  const NAMES = { sofa: 'Sofá', coffee: '', tvunit: 'TV', sidetable: '', dtable: 'Mesa', chair: '', bed: 'Cama', bed1: 'Cama', night: '', wardrobe: 'Armario', desk: 'Escritorio', fridge: 'Nev.', stove: 'Estufa', sinkunit: 'Fregad.', basecab: '', toilet: '', shower: 'Ducha', lavabo: '' };
  for (const f of FURN) {
    const rx = f.type === 'chair' || f.type === 'night' ? 3 : 4;
    o.push(`<rect x="${X(f.x0)}" y="${Z(f.z0)}" width="${(f.x1 - f.x0) * S}" height="${(f.z1 - f.z0) * S}" rx="${rx}" fill="${FURN_FILL}" fill-opacity="0.92" stroke="${FURN_STROKE}" stroke-width="1.2"/>`);
    const nm = NAMES[f.type]; if (nm) { const w = f.x1 - f.x0, h = f.z1 - f.z0, vert = h > w * 1.5; const cx = X((f.x0 + f.x1) / 2), cy = Z((f.z0 + f.z1) / 2); o.push(`<text x="${cx}" y="${cy + 4}" text-anchor="middle" font-size="${Math.min(11, Math.max(8, Math.min(w, h) * S * 0.35))}" fill="#5b6166" ${vert ? `transform="rotate(-90 ${cx} ${cy})"` : ''}>${nm}</text>`); }
  }
  // etiquetas de espacios
  const LBL_OFF = { sala: [0.15, 0.55], comedor: [0.8, -0.35], cocina: [-0.35, 0.5], hab1: [0, 0.75], hab2: [0, 0.65], hab3: [0, 0.35], bano: [0, 0.75], pasillo: [0, 0] };
  for (const [k, r] of Object.entries(ROOMS)) {
    if (k === 'pasillo') continue;
    const area = ((r.x1 - r.x0) * (r.z1 - r.z0)).toFixed(1);
    const [ox, oz] = LBL_OFF[k] || [0, 0], cx = X((r.x0 + r.x1) / 2 + ox), cy = Z((r.z0 + r.z1) / 2 + oz);
    o.push(`<text x="${cx}" y="${cy}" text-anchor="middle" font-size="${k === 'bano' ? 13 : 15}" font-weight="700" fill="#243238">${r.name}</text><text x="${cx}" y="${cy + 16}" text-anchor="middle" font-size="12" fill="#4b5a60">${area} m²</text>`);
  }
  // cotas
  const dim = (x1, y1, x2, y2, txt, rot) => `<g stroke="#b3523a" stroke-width="1.3" fill="#b3523a"><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/><line x1="${x1 - (rot ? 5 : 0)}" y1="${y1 - (rot ? 0 : 5)}" x2="${x1 + (rot ? 5 : 0)}" y2="${y1 + (rot ? 0 : 5)}"/><line x1="${x2 - (rot ? 5 : 0)}" y1="${y2 - (rot ? 0 : 5)}" x2="${x2 + (rot ? 5 : 0)}" y2="${y2 + (rot ? 0 : 5)}"/><text x="${(x1 + x2) / 2 + (rot ? -10 : 0)}" y="${(y1 + y2) / 2 + (rot ? 0 : -8)}" text-anchor="middle" stroke="none" font-size="14" font-weight="700" ${rot ? `transform="rotate(-90 ${(x1 + x2) / 2 - 10} ${(y1 + y2) / 2})"` : ''}>${txt}</text></g>`;
  o.push(dim(X(0), Z(-0.45), X(FOOT.w), Z(-0.45), '8.00 m', false));
  o.push(dim(X(-0.5), Z(0), X(-0.5), Z(FOOT.d), '10.00 m', true));
  // norte
  o.push(`<g transform="translate(${X(FOOT.w + 0.15)},${Z(1.2)})"><path d="M0 -26 L8 0 L0 -6 L-8 0 Z" fill="#3c4247"/><text y="18" text-anchor="middle" font-size="14" font-weight="700" fill="#3c4247">N</text></g>`);
  o.push('</g></svg>');
  return o.join('\n');
}
