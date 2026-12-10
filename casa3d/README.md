# Casa familiar de 4 habitaciones — reconstrucción 3D

Reconstrucción en 3D de la casa del plano de referencia (`referencia/plano_referencia.jpg`).
Todo se generó con herramientas gratuitas y de código abierto (Three.js, Chromium/WebGL, ffmpeg). No se usó ningún servicio de pago.

## Qué hay en cada carpeta

| Carpeta / archivo | Contenido |
|---|---|
| `dist/casa3d_interactivo.html` | **Versión interactiva** para el móvil (un solo archivo, funciona sin internet). |
| `video/casa_3d_recorrido.mp4` | **Video** 1920×1080, 30 fps, 58 s, H.264 (compatible con Android). |
| `modelo/casa_4_habitaciones.glb` | **Modelo 3D** exportado (Blender, visores 3D, etc.). |
| `src/house.js` | Código del modelo: paredes, puertas, ventanas, techo, muebles. Todas las medidas salen del plano en píxeles (escala 0,02 m/px). |
| `src/textures.js` | Texturas procedurales y materiales. |
| `src/main.js`, `src/index.template.html` | App interactiva. |
| `src/video.js` | Línea de tiempo y cámaras del video (10 escenas). |
| `tools/` | Scripts de render (`render.mjs`), codificación (`encode.sh`), exportación GLB y pruebas. |
| `referencia/` | Imagen original usada como referencia. |

## Cómo verlo en el Samsung S23 Ultra

1. Copia `dist/casa3d_interactivo.html` al teléfono (cable USB, Drive, WhatsApp a ti mismo, etc.).
2. Ábrelo desde **Mis archivos** con **Chrome** (o Samsung Internet). No necesita internet.
   - Si Android pregunta con qué abrirlo, elige Chrome.
3. Controles:
   - **Un dedo**: girar la casa · **Pellizco**: acercar/alejar · **Dos dedos**: desplazar.
   - **Techo**: oculta/muestra el techo (el techo se levanta con animación).
   - **Planta**: vista cenital con el techo oculto.
   - **Exterior**: vuelve a la vista general.
   - **Recorrer**: modo primera persona. Joystick a la izquierda = caminar; arrastrar en el resto de la pantalla = mirar. Hay colisiones con paredes y muebles.
   - **Cuartos**: te lleva directo a la sala, cocina, comedor, cada habitación, baños, terraza, etc.
   - **Tocar una puerta** la abre o la cierra (también se abren solas cuando te acercas en modo recorrido).

## Distribución modelada (según la imagen)

- 4 habitaciones: Hab. 1 principal (arriba-izquierda, con vestidor), Hab. 2 (arriba-derecha), Hab. 3 (centro-derecha), Hab. 4 (abajo-derecha).
- 2 baños completos en la zona derecha central (Baño 1 entre las hab. 2 y 3; Baño 2 entre las hab. 3 y 4), con ducha, inodoro, bidé y lavamanos.
- Cocina independiente con nevera, estufa, fregadero, gabinetes e isla con 3 taburetes, más cuarto de lavandería.
- Sala amplia (sofá en L, mesa de centro, sillón, TV con mueble, alfombra) y comedor de 6 sillas conectado a la cocina.
- Terraza delantera con barandas, plantas, banca y escalones a la cubierta inferior; entrada principal por el descanso con escalones.

Construcción: una sola planta, bloque de 20 cm (exteriores) y 12 cm (interiores), losa a 40 cm del terreno, cerámica, puertas de madera, ventanas de aluminio, techo de lámina de zinc a dos aguas, ventanas altas en baños para ventilación cruzada. Sin piscina, garaje ni segundo piso.

### Nota sobre el aseo extra
La imagen de referencia muestra **un tercer cuarto sanitario pequeño** junto al vestidor de la habitación principal (arriba, con inodoro). Para respetar el plano lo mantuve, pero lo modelé como **aseo (medio baño: inodoro + lavamanos)**, de modo que los **2 baños completos** quedan donde pediste, en la zona derecha central. Si prefieres eliminarlo, basta con quitar la pared/puerta del aseo en `src/house.js` (sección «ASEO»).

### Interpretaciones donde el plano no era 100 % claro
- Medidas aproximadas a partir de la perspectiva de la imagen (la casa queda de unos 12 × 16 m).
- El «comedor» se resolvió con una mesa de 6 sillas a la derecha de la isla (además de la barra con taburetes del plano).
- La columna gris junto a la sala se modeló como columna de bloque.
- Los muebles son sencillos y de bajo costo, como pediste (no son modelos de catálogo).

## Cómo regenerar todo

```bash
npm install
node build.mjs                      # genera dist/ y render/
node tools/render.mjs               # fotogramas (WORKERS=4 FPS=30)
bash tools/encode.sh                # MP4
node tools/export_glb.mjs           # modelo GLB
```
