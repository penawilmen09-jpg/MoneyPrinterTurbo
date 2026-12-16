"""KING DRAMA – video único con gancho (voz ElevenLabs, animación 2D por código).

    python scripts/make_king_drama_final.py --out output/king_drama_final [--frames N]
"""

import argparse
import multiprocessing as mp
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from loguru import logger  # noqa: E402

from app.services.anim2d import pipeline, render, script, script2, sfx  # noqa: E402
from app.services.anim2d.timeline import FPS  # noqa: E402
from app.services.anim2d.timeline2 import Film2  # noqa: E402

SR = pipeline.OUT_SR
_G = {}


def _job(fi):
    return render.compose(_G["scene"], fi / FPS, fi, _G["subs"]).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "output" / "king_drama_final"))
    ap.add_argument("--frames", type=int, default=None)
    a = ap.parse_args()
    out = Path(a.out)
    work = out / "_work"
    work.mkdir(parents=True, exist_ok=True)

    from piper import PiperVoice

    model = pipeline.ensure_voice(ROOT / "resource" / "voices")  # solo se usa para obtener los fonemas del texto
    film = script2.build_film(PiperVoice.load(str(model)), work / "tts")
    scene = Film2(film)
    subs = script.subtitle_chunks(film)
    L = film.length
    logger.info(f"duración total {L:.2f}s; la voz termina en {film.end:.2f}s")

    # ---------- audio
    n = int(L * SR)
    voice = film.voice[:n]
    fx = np.zeros(n, dtype=np.float32)
    cache = {}
    for name, t, g in scene.sfx():
        if g > 0:
            cache.setdefault(name, pipeline.SFX_MAP[name]().astype(np.float32))
            sfx.place(fx, cache[name], t, g * 0.5)
    mus = sfx.music_romantic(L).astype(np.float32)
    env = np.convolve(np.abs(voice), np.ones(int(0.06 * SR)) / int(0.06 * SR), mode="same")
    env = np.clip(env / (np.percentile(env[env > 0.01], 90) + 1e-6), 0, 1)
    env = np.convolve(env, np.ones(int(0.2 * SR)) / int(0.2 * SR), mode="same")
    mix = voice * 0.95 + fx * (1 - 0.3 * env) + mus * (1 - 0.55 * np.clip(env, 0, 1)) * 0.22
    fo = int(0.5 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo)
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    pipeline._wav_write(work / "mix_raw.wav", mix, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(work / "mix_raw.wav"), "-af",
                    "highpass=f=60,acompressor=threshold=0.2:ratio=2.5:attack=8:release=120:makeup=1.4,alimiter=limit=0.93",
                    "-ar", str(SR), "-ac", "1", str(work / "mix.wav")], check=True)

    # ---------- video
    _G["scene"], _G["subs"] = scene, subs
    nfr = int(round(L * FPS)) if a.frames is None else a.frames
    vid = work / "video.mp4"
    enc = subprocess.Popen(pipeline._enc_cmd(vid), stdin=subprocess.PIPE)
    t0 = time.time()
    with mp.get_context("fork").Pool(max(2, mp.cpu_count())) as pool:
        for k, data in enumerate(pool.imap(_job, range(nfr), chunksize=2)):
            enc.stdin.write(data)
            if k % 90 == 0:
                logger.info(f"fotograma {k}/{nfr} ({time.time() - t0:.0f}s)")
    enc.stdin.close()
    enc.wait()
    final = out / "KING_DRAMA_FINAL.mp4"
    pipeline.mux(vid, work / "mix.wav", final)
    srt = out / "KING_DRAMA_FINAL.srt"
    lines = []
    for i, (s, e, ws) in enumerate(subs, 1):
        lines += [str(i), f"{pipeline.srt_time(s)} --> {pipeline.srt_time(min(e, L))}", " ".join(w for w, _ in ws), ""]
    srt.write_text("\n".join(lines), encoding="utf-8")
    logger.success(f"listo: {final}")


if __name__ == "__main__":
    main()
