"""Genera el video KING DRAMA (30 s, 9:16, 1080x1920, 30 fps) con el módulo anim2d.

Uso (desde la raíz del repositorio):
    python scripts/make_king_drama.py --out output/king_drama

Requisitos: ffmpeg (con rubberband), cairosvg, pillow, numpy, scipy, piper-tts, loguru.
La voz (Piper es_MX-claude-high) se descarga sola la primera vez.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from loguru import logger  # noqa: E402

from app.services.anim2d import pipeline, script  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "output" / "king_drama"))
    ap.add_argument("--voice-dir", default=str(ROOT / "resource" / "voices"))
    ap.add_argument("--procs", type=int, default=None)
    ap.add_argument("--frames", type=int, default=None, help="solo para pruebas: fotogramas por escena")
    args = ap.parse_args()

    out = Path(args.out)
    work = out / "_work"
    work.mkdir(parents=True, exist_ok=True)

    model = pipeline.ensure_voice(Path(args.voice_dir))
    logger.info("sintetizando voz con Piper TTS (local)")
    sds = script.build_all(str(model))
    scenes = {sid: cls(sds[sid]) for sid, cls in pipeline.SCENES.items()}
    for sid, sd in sds.items():
        logger.info(f"escena {sid}: la voz termina en {sd.end:.2f}s")

    logger.info("mezclando audio (voz + efectos + música + ducking)")
    mix, stems = pipeline.build_audio(sds, scenes, work)

    logger.info("renderizando fotogramas 1080x1920 @30fps")
    vids = pipeline.render_video(sds, scenes, work, only_frames=args.frames, procs=args.procs)

    # audio por escena y mux
    final = {}
    for sid in (1, 2, 3):
        wav = work / f"audio_scene{sid}.wav"
        pipeline._slice_wav(mix, sid, wav)
        mp4 = out / f"KING_DRAMA_escena{sid}_10s.mp4"
        pipeline.mux(vids[sid], wav, mp4)
        final[sid] = mp4
    full_wav = work / "audio_full.wav"
    pipeline._wav_write(full_wav, mix, pipeline.OUT_SR)
    full = out / "KING_DRAMA_completo_30s.mp4"
    pipeline.concat_videos([vids[1], vids[2], vids[3]], full_wav, full, work)

    # proyecto editable
    proj = out / "_proyecto"
    (proj / "audio").mkdir(parents=True, exist_ok=True)
    pipeline._wav_write(proj / "audio" / "mezcla_30s.wav", mix, pipeline.OUT_SR)
    for k, v in stems.items():
        pipeline._wav_write(proj / "audio" / f"capa_{k}.wav", v, pipeline.OUT_SR)
    subs = {sid: script.subtitle_chunks(sds[sid]) for sid in sds}
    pipeline.export_srt(subs, proj / "subtitulos.srt")
    pipeline.export_character_svgs(proj / "svg")
    tl = {
        sid: {
            "frases": [
                {"id": P.name, "texto": P.text, "inicio": round(P.start, 3),
                 "fonemas_visemas": [[round(a, 3), round(b, 3), v] for a, b, v, _ in P.phonemes]}
                for P in sds[sid].phrases
            ],
            "efectos": scenes[sid].sfx(),
            "subtitulos": [[round(a, 3), round(b, 3), " ".join(w for w, _ in ws)] for a, b, ws in subs[sid]],
        }
        for sid in sds
    }
    (proj / "linea_de_tiempo.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    readme = (ROOT / "app" / "services" / "anim2d" / "README_ES.md")
    extras = {
        "README.md": readme,
        "audio/mezcla_30s.wav": proj / "audio" / "mezcla_30s.wav",
        "audio/capa_voz.wav": proj / "audio" / "capa_voz.wav",
        "audio/capa_efectos.wav": proj / "audio" / "capa_efectos.wav",
        "audio/capa_musica.wav": proj / "audio" / "capa_musica.wav",
        "subtitulos.srt": proj / "subtitulos.srt",
        "linea_de_tiempo.json": proj / "linea_de_tiempo.json",
    }
    for p in sorted((proj / "svg").glob("*.svg")):
        extras[f"svg/{p.name}"] = p
    pipeline.make_zip(ROOT, out / "KING_DRAMA_proyecto_editable.zip", extras)
    logger.success(f"listo: {out}")


if __name__ == "__main__":
    main()
