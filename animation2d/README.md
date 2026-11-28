# animation2d — producción de animación 2D local

Pipeline 100% local (sin servicios de pago): Python + Pillow/numpy + FFmpeg + Piper (voz es_MX) + faster-whisper (análisis).

- `script.py`  guion extraído del video de referencia (ASR) · `voice.py` voz masculina es_MX ajustada a cada línea
- `rig.py` / `cast.py` rig 2D (ojos, parpadeo, visemas, brazos, orejas) y reparto con diseños fijos
- `backgrounds.py` fondos por capas con parallax · `story.py` escenas, cámara y gestos
- `render.py` cuadros 1080x1920@30 + subtítulos + etalonaje · `audio.py` música/SFX sintetizados + ducking
- `build_video.py` orquesta todo y genera `video_2d_final.mp4`

Modelo de voz (no incluido): `es_MX-claude-high` de rhasspy/piper-voices → `assets/voices/`.
