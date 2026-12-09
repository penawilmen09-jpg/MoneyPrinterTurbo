// =====================================================================
//  CASA FAMILIAR ECONÓMICA – 8 m x 10 m (80 m²), una planta
//  Fuente única de verdad: la usan el verificador y el modelo 3D.
//  Sistema de coordenadas (metros):  x = oeste→este (0..8)
//                                    z = fondo→frente (0..10)  (la fachada y el porche miran a +z)
// =====================================================================
export const FOOT = { w: 8.0, d: 10.0 };        // huella exterior
export const T_EXT = 0.20;                       // muro exterior: bloque 15 cm + frisos
export const T_INT = 0.10;                       // tabique interior: bloque 10 cm
export const FLOOR_Y = 0.18;                     // nivel de piso terminado sobre el terreno
export const CEIL_H = 2.60;                      // altura libre interior
export const CEIL_Y = FLOOR_Y + CEIL_H;          // 2.78
export const WALL_TOP = CEIL_Y + 0.17;           // 2.95 (viga de amarre / solera)
export const ROOF_PITCH = 12 * Math.PI / 180;    // zinc: 12° (≈21 %)
export const PORCH = { x0: 0.45, x1: 4.05, z0: 10.0, z1: 12.0, h: 2.55 };

// Habitaciones: rectángulos interiores (caras acabadas de los muros)
export const ROOMS = {
  hab1:    { name: 'Habitación 1', x0: 0.2, z0: 0.2, x1: 2.9, z1: 4.2, floor: 'tileLight', paint: 'blue' },
  bano:    { name: 'Baño',         x0: 3.0, z0: 0.2, x1: 4.8, z1: 2.6, floor: 'tileBath',  paint: 'bath' },
  hab2:    { name: 'Habitación 2', x0: 4.9, z0: 0.2, x1: 7.8, z1: 3.7, floor: 'tileLight', paint: 'peach' },
  hab3:    { name: 'Habitación 3', x0: 4.9, z0: 3.8, x1: 7.8, z1: 6.9, floor: 'tileLight', paint: 'green' },
  cocina:  { name: 'Cocina',       x0: 4.9, z0: 7.0, x1: 7.8, z1: 9.8, floor: 'tileKitchen', paint: 'kitchen' },
  pasillo: { name: 'Pasillo',      x0: 3.0, z0: 2.7, x1: 4.8, z1: 4.3, floor: 'tileMain',  paint: 'cream' },
  comedor: { name: 'Comedor',      x0: 0.2, z0: 4.3, x1: 4.8, z1: 6.8, floor: 'tileMain',  paint: 'cream' },
  sala:    { name: 'Sala',         x0: 0.2, z0: 6.8, x1: 4.8, z1: 9.8, floor: 'tileMain',  paint: 'cream' },
};

// Muros. axis 'x' = corre a lo largo de x (en z=c); axis 'z' = corre a lo largo de z (en x=c)
// neg/pos = acabado de la cara -(oeste/norte) y +(este/sur). 'ext' = fachada.
// openings: door | window | vent | open ; at = centro a lo largo del muro; sill/h relativos al piso.
export const WALLS = [
  // ---- muro trasero (norte), z=0.1 ----
  { id:'N1', axis:'x', c:0.1, a:0, b:2.95, t:T_EXT, ext:true, neg:'ext', pos:'blue',
    openings:[ {kind:'window', at:2.45, w:0.7, h:0.6, sill:1.5, id:'v-hab1-n'} ] },
  { id:'N2', axis:'x', c:0.1, a:2.95, b:4.85, t:T_EXT, ext:true, neg:'ext', pos:'bath',
    openings:[ {kind:'window', at:3.5, w:0.6, h:0.5, sill:1.5, id:'v-bano-n'} ] },
  { id:'N3', axis:'x', c:0.1, a:4.85, b:8, t:T_EXT, ext:true, neg:'ext', pos:'peach',
    openings:[ {kind:'window', at:7.3, w:0.8, h:0.8, sill:1.2, id:'v-hab2-n'} ] },
  // ---- muro oeste, x=0.1 ----
  { id:'W1', axis:'z', c:0.1, a:0, b:4.25, t:T_EXT, ext:true, neg:'ext', pos:'blue',
    openings:[ {kind:'window', at:1.6, w:1.2, h:1.2, sill:0.95, id:'v-hab1-w'} ] },
  { id:'W2', axis:'z', c:0.1, a:4.25, b:10, t:T_EXT, ext:true, neg:'ext', pos:'cream',
    openings:[ {kind:'window', at:5.55, w:1.2, h:1.2, sill:0.95, id:'v-comedor-w'},
               {kind:'window', at:8.25, w:1.2, h:1.2, sill:1.0,  id:'v-sala-w'} ] },
  // ---- muro este, x=7.9 ----
  { id:'E1', axis:'z', c:7.9, a:0, b:3.75, t:T_EXT, ext:true, neg:'peach', pos:'ext',
    openings:[ {kind:'window', at:1.6, w:1.2, h:1.2, sill:0.95, id:'v-hab2-e'} ] },
  { id:'E2', axis:'z', c:7.9, a:3.75, b:6.95, t:T_EXT, ext:true, neg:'green', pos:'ext',
    openings:[ {kind:'window', at:5.35, w:1.2, h:1.2, sill:0.95, id:'v-hab3-e'} ] },
  { id:'E3', axis:'z', c:7.9, a:6.95, b:10, t:T_EXT, ext:true, neg:'kitchen', pos:'ext',
    openings:[ {kind:'window', at:9.3, w:0.8, h:0.7, sill:1.1, id:'v-cocina-e'} ] },
  // ---- fachada frontal (sur), z=9.9 ----
  { id:'S1', axis:'x', c:9.9, a:0, b:4.85, t:T_EXT, ext:true, extMat:'extAccent', neg:'cream', pos:'ext',
    openings:[ {kind:'window', at:1.0,  w:1.0, h:1.2, sill:0.95, id:'v-sala-s1'},
               {kind:'door',   at:2.2,  w:0.95, h:2.1, hinge:'a', swing:-1, ang:1.4, id:'puerta-principal', main:true},
               {kind:'window', at:3.85, w:1.4, h:1.2, sill:0.95, id:'v-sala-s2'} ] },
  { id:'S2', axis:'x', c:9.9, a:4.85, b:8, t:T_EXT, ext:true, neg:'kitchen', pos:'ext',
    openings:[ {kind:'window', at:6.4, w:1.0, h:0.8, sill:1.1, id:'v-cocina-s'} ] },

  // ---- tabiques interiores ----
  { id:'P1a', axis:'z', c:2.95, a:0.2, b:2.65, t:T_INT, neg:'blue', pos:'bath', openings:[] },
  { id:'P1b', axis:'z', c:2.95, a:2.65, b:4.3, t:T_INT, neg:'blue', pos:'cream',
    openings:[ {kind:'door', at:3.4, w:0.8, h:2.05, hinge:'b', swing:-1, ang:1.2, id:'puerta-hab1'},
               {kind:'vent', at:3.4, w:0.6, h:0.25, sill:2.18, id:'rej-hab1'} ] },
  { id:'P2',  axis:'x', c:4.25, a:0.2, b:2.9, t:T_INT, neg:'blue', pos:'cream', openings:[] },
  { id:'P3',  axis:'x', c:2.65, a:3.0, b:4.8, t:T_INT, neg:'bath', pos:'cream',
    openings:[ {kind:'door', at:3.9, w:0.8, h:2.05, hinge:'a', swing:1, ang:1.35, id:'puerta-bano'},
               {kind:'vent', at:3.9, w:0.6, h:0.25, sill:2.18, id:'rej-bano'} ] },
  { id:'P4a', axis:'z', c:4.85, a:0.2, b:2.65, t:T_INT, neg:'bath', pos:'peach', openings:[] },
  { id:'P4b', axis:'z', c:4.85, a:2.65, b:3.75, t:T_INT, neg:'cream', pos:'peach',
    openings:[ {kind:'door', at:3.2, w:0.8, h:2.05, hinge:'b', swing:1, ang:1.2, id:'puerta-hab2'},
               {kind:'vent', at:3.2, w:0.6, h:0.25, sill:2.18, id:'rej-hab2'} ] },
  { id:'P4c', axis:'z', c:4.85, a:3.75, b:6.95, t:T_INT, neg:'cream', pos:'green',
    openings:[ {kind:'door', at:5.0, w:0.8, h:2.05, hinge:'a', swing:1, ang:1.2, id:'puerta-hab3'},
               {kind:'vent', at:5.0, w:0.6, h:0.25, sill:2.18, id:'rej-hab3'} ] },
  { id:'P4d', axis:'z', c:4.85, a:6.95, b:9.8, t:T_INT, neg:'cream', pos:'kitchen',
    openings:[ {kind:'open', at:7.9, w:1.2, h:2.05, id:'paso-cocina'} ] },
  { id:'P5',  axis:'x', c:3.75, a:4.9, b:7.8, t:T_INT, neg:'peach', pos:'green', openings:[] },
  { id:'P6',  axis:'x', c:6.95, a:4.9, b:7.8, t:T_INT, neg:'green', pos:'kitchen', openings:[] },
];

// Mobiliario (huella x0,z0,x1,z1 en metros; face = hacia dónde mira el frente del mueble: n,s,e,w)
export const FURN = [
  // Sala
  { type:'sofa',       room:'sala',   x0:0.25, z0:7.30, x1:1.15, z1:9.20, face:'e' },
  { type:'coffee',     room:'sala',   x0:1.65, z0:7.75, x1:2.15, z1:8.75, face:'e' },
  { type:'tvunit',     room:'sala',   x0:4.30, z0:8.65, x1:4.80, z1:9.65, face:'w' },
  { type:'sidetable',  room:'sala',   x0:0.25, z0:9.30, x1:0.65, z1:9.70, face:'e' },
  // Comedor
  { type:'dtable',     room:'comedor',x0:1.30, z0:5.40, x1:2.50, z1:6.20, face:'s' },
  { type:'chair',      room:'comedor',x0:1.45, z0:4.85, x1:1.88, z1:5.30, face:'s' },
  { type:'chair',      room:'comedor',x0:1.92, z0:4.85, x1:2.35, z1:5.30, face:'s' },
  { type:'chair',      room:'comedor',x0:1.45, z0:6.30, x1:1.88, z1:6.75, face:'n' },
  { type:'chair',      room:'comedor',x0:1.92, z0:6.30, x1:2.35, z1:6.75, face:'n' },
  // Habitación 1
  { type:'bed',        room:'hab1',   x0:0.65, z0:0.25, x1:2.05, z1:2.15, face:'s', color:'blue' },
  { type:'night',      room:'hab1',   x0:0.25, z0:0.25, x1:0.62, z1:0.60, face:'s' },
  { type:'night',      room:'hab1',   x0:2.08, z0:0.25, x1:2.45, z1:0.60, face:'s' },
  { type:'wardrobe',   room:'hab1',   x0:0.30, z0:3.60, x1:1.80, z1:4.15, face:'n' },
  // Habitación 2
  { type:'bed',        room:'hab2',   x0:5.35, z0:0.25, x1:6.75, z1:2.15, face:'s', color:'peach' },
  { type:'night',      room:'hab2',   x0:4.95, z0:0.25, x1:5.32, z1:0.60, face:'s' },
  { type:'night',      room:'hab2',   x0:6.78, z0:0.25, x1:7.15, z1:0.60, face:'s' },
  { type:'wardrobe',   room:'hab2',   x0:6.10, z0:3.10, x1:7.70, z1:3.65, face:'n' },
  // Habitación 3
  { type:'bed1',       room:'hab3',   x0:6.75, z0:3.85, x1:7.75, z1:5.75, face:'s', color:'green' },
  { type:'desk',       room:'hab3',   x0:5.60, z0:3.85, x1:6.60, z1:4.35, face:'s' },
  { type:'chair',      room:'hab3',   x0:5.90, z0:4.40, x1:6.32, z1:4.82, face:'n' },
  { type:'wardrobe',   room:'hab3',   x0:5.10, z0:6.30, x1:6.40, z1:6.85, face:'n' },
  // Cocina (en U)
  { type:'fridge',     room:'cocina', x0:7.10, z0:7.05, x1:7.80, z1:7.75, face:'w' },
  { type:'basecab',    room:'cocina', x0:7.20, z0:7.75, x1:7.80, z1:8.25, face:'w', upper:true },
  { type:'stove',      room:'cocina', x0:7.20, z0:8.25, x1:7.80, z1:8.85, face:'w' },
  { type:'sinkunit',   room:'cocina', x0:7.20, z0:8.85, x1:7.80, z1:9.80, face:'w' },
  { type:'basecab',    room:'cocina', x0:5.50, z0:9.20, x1:7.20, z1:9.80, face:'n', run:1.7 },
  { type:'basecab',    room:'cocina', x0:5.50, z0:7.00, x1:7.10, z1:7.55, face:'s', run:1.6, upper:true },
  // Baño
  { type:'toilet',     room:'bano',   x0:3.25, z0:0.20, x1:3.65, z1:0.85, face:'s' },
  { type:'shower',     room:'bano',   x0:3.90, z0:0.20, x1:4.80, z1:1.10, face:'s' },
  { type:'lavabo',     room:'bano',   x0:3.00, z0:1.50, x1:3.45, z1:2.00, face:'e' },
];

// Zonas de giro de las puertas (cuadro donde barre la hoja) – para verificar que no choquen con muebles
export const DOOR_SWING = [
  { id:'puerta-hab1', room:'hab1', x0:2.15, z0:3.0, x1:2.9,  z1:3.8 },
  { id:'puerta-hab2', room:'hab2', x0:4.9,  z0:2.8, x1:5.65, z1:3.6 },
  { id:'puerta-hab3', room:'hab3', x0:4.9,  z0:4.6, x1:5.65, z1:5.4 },
  { id:'puerta-bano', room:'pasillo', x0:3.5,  z0:2.7,x1:4.3,  z1:3.5 },
  { id:'puerta-principal', room:'sala', x0:1.72, z0:8.95, x1:2.68, z1:9.8 },
];
