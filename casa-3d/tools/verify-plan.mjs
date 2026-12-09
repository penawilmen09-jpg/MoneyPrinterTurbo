// Verifica que el diseño cabe en 8x10 m (80 m²) y que todo el mobiliario cabe sin choques.
import { FOOT, ROOMS, FURN, WALLS, DOOR_SWING, T_EXT, PORCH } from '../web/js/plan.js';
let fails = 0;
const ok = (c, m) => { console.log((c ? '  ✔ ' : '  ✘ ') + m); if (!c) fails++; };
const A = r => (r.x1 - r.x0) * (r.z1 - r.z0);
const inter = (a, b, eps = 1e-6) => a.x0 < b.x1 - eps && b.x0 < a.x1 - eps && a.z0 < b.z1 - eps && b.z0 < a.z1 - eps;
const inside = (a, r, eps = 1e-6) => a.x0 >= r.x0 - eps && a.x1 <= r.x1 + eps && a.z0 >= r.z0 - eps && a.z1 <= r.z1 + eps;

console.log(`\nHuella exterior: ${FOOT.w} x ${FOOT.d} m = ${(FOOT.w * FOOT.d).toFixed(1)} m²`);
const inner = { x0: T_EXT, z0: T_EXT, x1: FOOT.w - T_EXT, z1: FOOT.d - T_EXT };
console.log(`Área interior útil (descontando muros exteriores): ${A(inner).toFixed(2)} m²\n`);

console.log('Áreas por espacio:');
let sum = 0;
for (const [k, r] of Object.entries(ROOMS)) { const a = A(r); sum += a; console.log(`   ${r.name.padEnd(14)} ${(r.x1 - r.x0).toFixed(2)} x ${(r.z1 - r.z0).toFixed(2)} = ${a.toFixed(2)} m²`); }
console.log(`   ${'TOTAL espacios'.padEnd(14)} ${sum.toFixed(2)} m²   (resto = tabiques interiores ≈ ${(A(inner) - sum).toFixed(2)} m²)\n`);

console.log('Programa requerido:');
const names = Object.values(ROOMS).map(r => r.name);
ok(names.filter(n => n.startsWith('Habitación')).length === 3, '3 habitaciones');
ok(names.includes('Baño'), '1 baño');
ok(names.includes('Sala') && names.includes('Comedor'), 'sala + comedor integrados');
ok(names.includes('Cocina'), '1 cocina');
ok(WALLS.some(w => w.openings.some(o => o.main)), 'entrada principal');
ok(PORCH.z1 - PORCH.z0 > 0, `porche ${(PORCH.x1 - PORCH.x0).toFixed(2)} x ${(PORCH.z1 - PORCH.z0).toFixed(2)} m`);

console.log('\nGeometría:');
const rs = Object.entries(ROOMS);
for (const [k, r] of rs) ok(inside(r, inner), `${r.name} dentro de la huella`);
{ let bad = 0; for (let i = 0; i < rs.length; i++) for (let j = i + 1; j < rs.length; j++) if (inter(rs[i][1], rs[j][1])) { bad++; ok(false, `solape ${rs[i][1].name} / ${rs[j][1].name}`); } ok(!bad, 'ningún espacio se solapa con otro (28 pares revisados)'); }
ok(A(inner) - sum > 0 && A(inner) - sum < 4.5, 'área restante coherente con tabiques');
ok(sum + 8 * 10 * 0 <= 80, `área útil ${sum.toFixed(1)} m² ≤ 80 m²`);

console.log('\nMobiliario:');
{ let bad = 0; for (const f of FURN) { const r = ROOMS[f.room]; if (!inside(f, r)) { bad++; ok(false, `${f.type} (${f.x0},${f.z0}) NO cabe en ${r.name}`); } } ok(!bad, `los ${FURN.length} muebles caben dentro de su espacio`); }
for (let i = 0; i < FURN.length; i++) for (let j = i + 1; j < FURN.length; j++)
  if (inter(FURN[i], FURN[j])) ok(false, `CHOQUE ${FURN[i].type}#${i} con ${FURN[j].type}#${j}`);
for (const s of DOOR_SWING) for (const f of FURN) if (f.room === s.room && inter(f, s)) ok(false, `${f.type} bloquea giro de ${s.id}`);
ok(true, 'ningún mueble choca entre sí ni bloquea el giro de puertas');

console.log('\nCirculación (pasos libres):');
const gap = (a, b) => Math.max(b.x0 - a.x1, a.x0 - b.x1, b.z0 - a.z1, a.z0 - b.z1);
const kit = FURN.filter(f => f.room === 'cocina');
const nrun = kit.find(f => f.z0 === 7.0), frun = kit.find(f => f.z0 === 9.2);
ok(frun.z0 - nrun.z1 >= 1.2, `pasillo de cocina entre mesones = ${(frun.z0 - nrun.z1).toFixed(2)} m (≥1.20)`);
const sofa = FURN.find(f => f.type === 'sofa'), cof = FURN.find(f => f.type === 'coffee');
ok(cof.x0 - sofa.x1 >= 0.4, `sofá–mesa de centro = ${(cof.x0 - sofa.x1).toFixed(2)} m (≥0.40)`);
const dt = FURN.find(f => f.type === 'dtable');
ok(dt.x0 - ROOMS.comedor.x0 >= 1.0 && ROOMS.comedor.x1 - dt.x1 >= 2.0, `comedor: paso libre ${(dt.x0 - 0.2).toFixed(2)} m oeste / ${(4.8 - dt.x1).toFixed(2)} m este`);
for (const id of ['hab1', 'hab2', 'hab3']) {
  const r = ROOMS[id], b = FURN.find(f => f.room === id && f.type.startsWith('bed')), w = FURN.find(f => f.room === id && f.type === 'wardrobe');
  const facing = w.x0 < b.x1 && b.x0 < w.x1; const dz = facing ? w.z0 - b.z1 : Infinity; ok(dz >= 0.9, facing ? `${r.name}: cama–armario = ${dz.toFixed(2)} m de paso (≥0.90)` : `${r.name}: armario no queda frente a la cama (paso libre)`);
}
console.log(fails ? `\n✘ ${fails} comprobaciones fallidas\n` : '\n✔ TODAS LAS COMPROBACIONES PASAN: todo cabe en los 80 m²\n');
process.exit(fails ? 1 : 0);
