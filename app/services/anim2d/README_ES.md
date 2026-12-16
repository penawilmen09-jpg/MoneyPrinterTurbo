# KING DRAMA – proyecto de animación 2D (editable)

Video vertical 9:16, 1080×1920, 30 fps, 30 s (3 escenas de 10 s), generado 100 % por código.

## Cómo regenerarlo
```bash
pip install cairosvg pillow numpy scipy piper-tts loguru        # + ffmpeg con rubberband
python scripts/make_king_drama.py --out output/king_drama
```
La voz Piper `es_MX-claude-high` (local, gratuita) se descarga sola la primera vez.

## Estructura
- `app/services/anim2d/character.py` – personaje vectorial por capas (SVG): cabello trasero/frontal, cara, ojos (iris, brillos,
  pestañas), cejas, boca paramétrica por visemas, orejas, cuello, camisa, corbata, solapas, saco, reloj de lujo, brazos con
  cinemática inversa y manos (abierta, puño, señalar, pellizco, corazón coreano, taza). Modo chibi (`Pose.chibi`).
- `app/services/anim2d/art.py` – fondos (café nocturno, drama, rosa-dorado), mesa, utilería, corazones, íconos, líneas de velocidad.
- `app/services/anim2d/tts_piper.py` – Piper TTS + tono/tempo (rubberband) + envolvente y línea de tiempo fonema→visema.
- `app/services/anim2d/script.py` – guion, ritmo de las frases y subtítulos (una sola línea; palabras clave en amarillo con `*…*`).
- `app/services/anim2d/timeline.py` – keyframes, expresiones aditivas y las 3 escenas.
- `app/services/anim2d/sfx.py` – efectos cómicos y música, sintetizados con numpy (sin muestras externas).
- `app/services/anim2d/render.py` / `pipeline.py` – composición de fotogramas (Cairo + Pillow), mezcla y codificación (FFmpeg).
- `svg/` – hoja de personaje con 6 expresiones, editable en Inkscape/Illustrator.
- `audio/` – mezcla final y capas separadas (voz, efectos, música).
- `subtitulos.srt`, `linea_de_tiempo.json` – subtítulos y tiempos de fonemas/visemas/efectos.

## Cómo editar
- Textos y ritmo de voz: `script.py` (`SCRIPT`). Las palabras entre `*asteriscos*` salen en amarillo.
- Gestos y efectos de cada escena: clases `Scene1/2/3` en `timeline.py`.
- Diseño del personaje: `character.py` (colores al inicio del archivo).
