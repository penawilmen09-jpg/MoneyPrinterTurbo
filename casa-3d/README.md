# Casa familiar económica · 8 × 10 m (80 m²) · 3D + video

Casa de **una planta**, bloques de hormigón, techo de zinc a dos aguas, porche pequeño y distribución compacta pensada
para el clima tropical (ventilación cruzada, aleros de 55 cm, rejillas sobre las puertas, ventiladores de techo).

| Archivo | Qué es |
|---|---|
| `output/casa_familiar_recorrido.mp4` | **Video 1920×1080, 30 fps, ≈47 s** con las 9 escenas pedidas |
| `dist/casa3d-android.html` | **Versión interactiva en UN solo archivo** (sin internet ni servidor). Cópialo al Android y ábrelo con Chrome |
| `web/` | Proyecto interactivo completo (`index.html` + módulos JS). Sirve con `./servir.sh` |
| `output/planta.svg` | Planta arquitectónica acotada (generada desde los mismos datos que el modelo 3D) |
| `web/js/plan.js` | **Fuente única de verdad**: muros, puertas, ventanas, habitaciones y muebles (en metros) |
| `tools/verify-plan.mjs` | Comprueba que todo cabe en los 80 m² (áreas, solapes, muebles, giro de puertas, pasos libres) |

## Distribución (medidas interiores)

| Espacio | Medidas | Área |
|---|---|---|
| Sala | 4.60 × 3.00 | 13.8 m² |
| Comedor (integrado a la sala) | 4.60 × 2.50 | 11.5 m² |
| Cocina en U | 2.90 × 2.80 | 8.1 m² |
| Habitación 1 | 2.70 × 4.00 | 10.8 m² |
| Habitación 2 | 2.90 × 3.50 | 10.2 m² |
| Habitación 3 | 2.90 × 3.10 | 9.0 m² |
| Baño completo (inodoro, lavabo, ducha) | 1.80 × 2.40 | 4.3 m² |
| Pasillo (corto, 1.8 × 1.6) | | 2.9 m² |
| **Útil** | | **70.6 m²** (los 9.4 m² restantes son muros: 20 cm exteriores, 10 cm interiores) |

Porche frontal de 3.6 × 2.0 m (con losa de concreto y dos columnas cuadradas sencillas) **fuera** de los 8 × 10 m de la casa.

## Cómo usar la versión interactiva en el Samsung Galaxy S23 Ultra

**Opción A (la más simple):** copia `dist/casa3d-android.html` al teléfono (USB, Drive, WhatsApp, etc.) y ábrelo con Chrome
(Archivos → tocar el .html → *Abrir con Chrome*). No necesita internet.

**Opción B:** en tu PC ejecuta `./servir.sh` y abre `http://IP-DE-TU-PC:8080` en el Chrome del teléfono (misma red Wi-Fi).

Controles: un dedo gira · pellizco acerca/aleja · dos dedos desplazan. Botones: **Techo** (lo levanta y oculta, aparecen las
etiquetas con áreas), **Vistas** (frente, atrás, laterales, 3D, desde arriba), **Recorrido** (el mismo recorrido cinematográfico
en tiempo real) y las pastillas de habitaciones (Sala, Comedor, Cocina, Hab. 1-3, Baño) para entrar y mirar alrededor
(un dedo: mirar; dos dedos: caminar dentro del cuarto y zoom). **📐 Plano** muestra la planta 2D.

## Reproducir el trabajo

```bash
npm install                                   # three.js (ya está copiado en web/lib; sólo hace falta para reconstruir)
node tools/verify-plan.mjs                    # verifica la distribución
node tools/build-single.mjs                   # genera dist/casa3d-android.html
node tools/export-plan.mjs                    # genera output/planta.svg
NODE_PATH=$(npm root -g) node tools/render-video.cjs --workers 3   # renderiza los 1425 fotogramas y codifica el MP4
```

El video se renderiza con **Three.js en Chromium headless (WebGL por software, sin GPU ni servicios de pago)** y se codifica con
ffmpeg (H.264, CRF 17). No hay Blender en este entorno, por eso se usó esta alternativa; el mismo modelo alimenta el visor móvil.

## Notas honestas

* Es renderizado en tiempo real (rasterización con sombras, cielo físico y reflejos), **no** trazado de rayos: no hay iluminación
  global, por eso los interiores se iluminan con luces de relleno colocadas a mano.
* Los muebles y la vegetación son modelos procedurales sencillos (primitivas y texturas generadas por código), no escaneos.
* Medidas, espesores y alturas son realistas, pero esto es un modelo de presentación, **no** un plano estructural: antes de construir
  se necesita un proyecto firmado por un profesional (cimentación, vigas, columnas de confinamiento, eléctrico y sanitario).
