"""Explora Ciencia 360 - "¿Cómo construyeron la Gran Muralla China?"

Vertical (1080x1920) animated 2D documentary, ~60 s.

Usage (from the repo root):
    python -m app.services.doc2d.episodes.gran_muralla --tts      # narration via ElevenLabs (cached)
    python -m app.services.doc2d.episodes.gran_muralla --render   # frames + audio -> MP4
    python -m app.services.doc2d.episodes.gran_muralla --preview  # contact sheet only
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image

from .. import audio as A
from ..draw import W, H, post_process, smooth, clamp
from ..subtitles import time_cues, srt, draw_subtitle
from . import gran_muralla_s1 as S1, gran_muralla_s2 as S2, gran_muralla_s3 as S3, gran_muralla_s4 as S4
from . import gran_muralla_s5 as S5

FPS = 30
VOICE_ID = "851ejYcv2BoNPjrkw93G"
VOICE_RATE = 1.1  # same voice/model/speed for every scene
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "storage", "explora", "gran_muralla")

NARRATION = [
    "Una construcción gigantesca atraviesa montañas, valles y desiertos. Pero, ¿cómo lograron construirla hace "
    "tantos siglos, sin grúas ni maquinaria moderna?",
    "La Gran Muralla no se construyó de una sola vez. Diferentes reinos levantaron murallas defensivas, y siglos "
    "después, varias dinastías las ampliaron y conectaron.",
    "Miles de soldados, campesinos y trabajadores participaron en una tarea agotadora. Transportaban materiales a "
    "mano y trabajaban en condiciones extremadamente difíciles.",
    "En las primeras épocas utilizaron tierra apisonada y otros materiales locales. Durante la dinastía Ming se "
    "construyeron muchos tramos con ladrillos y piedra, creando estructuras más resistentes.",
    "También construyeron torres de vigilancia para detectar posibles invasiones y transmitir señales de alarma "
    "entre diferentes puntos.",
    "La Gran Muralla es el resultado de siglos de trabajo y generaciones enteras. Una de las obras más "
    "impresionantes de la historia humana. Síguenos en Explora Ciencia 360 para descubrir más.",
]
LEAD = [0.35, 0.3, 0.3, 0.3, 0.3, 0.3]
TAIL = [0.35, 0.35, 0.35, 0.35, 0.45, 1.6]
XFADE = 0.5


def voice_path(i):
    return os.path.join(OUT, "voice", f"s{i + 1}.mp3")


def duration(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


# --------------------------------------------------------------------- TTS
def run_tts(force=False):
    from app.services import voice  # existing ElevenLabs integration

    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    for i, text in enumerate(NARRATION):
        p = voice_path(i)
        if os.path.exists(p) and not force:
            continue
        r = voice.elevenlabs_tts(text, VOICE_ID, p, voice_rate=VOICE_RATE)
        if r is None:
            raise SystemExit(f"ElevenLabs TTS failed for scene {i + 1}")


# ---------------------------------------------------------------- timeline
def build_timeline():
    starts, durs, cues = [], [], []
    t = 0.0
    for i, text in enumerate(NARRATION):
        ad = duration(voice_path(i))
        D = LEAD[i] + ad + TAIL[i]
        starts.append(t)
        durs.append(D)
        cues += time_cues(text, voice_path(i), ad, t + LEAD[i])
        t += D
    s6_follow = next(c for c in cues if c[2].startswith("Síguenos"))
    logo_at = s6_follow[0] - starts[5] - 0.15
    return dict(starts=starts, durs=durs, total=t, cues=cues, logo_at=logo_at)


TL = None


def _scene(i, t):
    D = TL["durs"][i]
    if i == 0:
        return S1.scene1(t, D)
    if i == 1:
        return S2.scene2(t, D)
    if i == 2:
        return S3.scene3(t, D)
    if i == 3:
        return S4.scene4(t, D)
    if i == 4:
        return S5.scene5(t, D)
    return S1.scene6(t, D, TL["logo_at"])


def frame_at(t, fi):
    st, du = TL["starts"], TL["durs"]
    i = max(k for k in range(6) if st[k] <= t + 1e-9)
    img = None
    # crossfade around boundaries
    if i > 0 and t - st[i] < XFADE / 2:
        a = _scene(i - 1, t - st[i - 1])
        b = _scene(i, max(0.0, t - st[i]))
        img = Image.blend(a, b, smooth((t - (st[i] - XFADE / 2)) / XFADE))
    elif i < 5 and st[i + 1] - t < XFADE / 2:
        a = _scene(i, t - st[i])
        b = _scene(i + 1, 0.0)
        img = Image.blend(a, b, smooth((t - (st[i + 1] - XFADE / 2)) / XFADE))
    else:
        img = _scene(i, t - st[i])
    img = post_process(img, fi)
    for a, b, text in TL["cues"]:
        if a - 0.05 <= t < b:
            draw_subtitle(img, text, t - a + 0.05)
            break
    return img


def _render_one(fi):
    t = fi / FPS
    return frame_at(t, fi).tobytes()


def _init_worker(tl):
    global TL
    TL = tl


# ------------------------------------------------------------------- audio
CHORDS = {
    "Dm": ["D3", "F3", "A3", "D4"], "Bb": ["Bb2", "D3", "F3", "Bb3"], "C": ["C3", "E3", "G3", "C4"],
    "F": ["F2", "A2", "C3", "F3"], "Gm": ["G2", "Bb2", "D3", "G3"], "A": ["A2", "C#3", "E3", "A3"],
    "D": ["D3", "F#3", "A3", "D4"], "Am": ["A2", "C3", "E3", "A3"],
}
PROG = [
    ["Dm", "Dm", "Bb", "Am"],
    ["Dm", "Bb", "C", "Dm"],
    ["Dm", "Bb", "F", "C"],
    ["Dm", "Bb", "F", "C", "Dm"],
    ["Gm", "Dm", "A"],
    ["Bb", "F", "C", "D", "D"],
]
BEAT = 0.75


def score(tl):
    total = tl["total"] + 0.5
    n = A.secs(total)
    mus = np.zeros(n, np.float32)
    st, du = tl["starts"], tl["durs"]

    def put(y, t, g=1.0):
        i = A.secs(t)
        if i < 0:
            y, i = y[-i:], 0
        if i >= n:
            return
        m = min(len(y), n - i)
        mus[i : i + m] += y[:m] * g

    # drone (D + A), swelling with the story
    t = np.arange(n) / A.SR
    lvl = np.interp(t, [0, st[1], st[2], st[4], st[5], tl["logo_at"] + st[5], total],
                    [0.35, 0.45, 0.55, 0.5, 0.6, 0.75, 0.5])
    drone = (np.sin(2 * np.pi * A.note_hz("D2") * t) + 0.6 * np.sin(2 * np.pi * A.note_hz("A2") * t)
             + 0.3 * A.fft_filter(A.saw(A.note_hz("D2"), n), 40, 400))
    mus += (drone * lvl * 0.16 * (1 + 0.1 * np.sin(2 * np.pi * 0.2 * t))).astype(np.float32)
    # chords
    for s in range(6):
        prog = PROG[s]
        bar = du[s] / len(prog)
        for k, ch in enumerate(prog):
            freqs = [A.note_hz(x) for x in CHORDS[ch]]
            cut = 1400 if s < 2 else 2200 if s < 5 else 3000
            g = [0.32, 0.36, 0.42, 0.42, 0.4, 0.55][s]
            put(A.pad(freqs, bar + 1.2, cut, attack=0.6, release=1.0), st[s] + k * bar - 0.3, g)
            # pluck arpeggios
            if s in (1, 2, 3):
                step = BEAT / (2 if s > 1 else 1)
                notes = [x for x in CHORDS[ch][1:]] + [CHORDS[ch][1][:-1] + str(int(CHORDS[ch][1][-1]) + 1)]
                j = 0
                tt = st[s] + k * bar
                while tt < st[s] + (k + 1) * bar - 0.05:
                    nm = notes[j % len(notes)]
                    f = A.note_hz(nm) * 2
                    put(A.pluck(f, 1.4, bright=0.6), tt, 0.16 if s > 1 else 0.12)
                    j += 1
                    tt += step
    # sparse plucks for the mysterious intro
    for tt, nm in ((0.4, "A4"), (1.9, "D5"), (3.4, "C5"), (4.6, "A4"), (6.1, "F5"), (7.3, "D5")):
        put(A.pluck(A.note_hz(nm), 2.2, bright=0.4), tt, 0.2)
    # flute themes
    for tt, nm, d in ((1.0, "A4", 1.0), (2.1, "C5", 0.6), (2.8, "D5", 1.6), (4.9, "F5", 0.8), (5.8, "D5", 0.6),
                      (6.5, "C5", 1.7)):
        put(A.flute(A.note_hz(nm), d), tt, 0.09)
    s6, la = st[5], st[5] + tl["logo_at"]
    for tt, nm, d in ((0.4, "D5", 1.0), (1.5, "F5", 0.7), (2.3, "G5", 0.7), (3.1, "A5", 1.8), (5.1, "C6", 0.7),
                      (5.9, "A5", 0.8)):
        if s6 + tt + d < la:
            put(A.flute(A.note_hz(nm), d), s6 + tt, 0.1)
    put(A.flute(A.note_hz("A5"), 2.6), la + 0.1, 0.11)
    put(A.flute(A.note_hz("F#5"), 2.0), la + 0.1, 0.05)
    # taiko
    put(A.taiko(1.6, 52, 1.0), 0.35, 0.5)
    for s in (1,):
        tt = st[s]
        while tt < st[s] + du[s]:
            put(A.taiko(1.0, 72, 0.5), tt, 0.25)
            tt += BEAT * 4
    for s in (2, 3):
        b0 = st[s]
        nb = int(du[s] / BEAT)
        for b in range(nb):
            pos = b % 4
            if pos == 0:
                put(A.taiko(1.2, 60, 1.0), b0 + b * BEAT, 0.42)
            if pos == 2:
                put(A.taiko(1.0, 66, 0.8), b0 + b * BEAT, 0.34)
            if pos in (1, 3):
                put(A.taiko(0.5, 140, 0.4), b0 + (b + 0.5) * BEAT, 0.2)
            put(A.taiko(0.25, 230, 0.2), b0 + (b + 0.75) * BEAT, 0.12)
    s = 4
    tt = st[s]
    while tt < st[s] + du[s]:
        put(A.taiko(1.0, 55, 0.7), tt, 0.32)
        put(A.taiko(1.0, 55, 0.5), tt + 0.42, 0.22)
        tt += BEAT * 2
    # build-up roll into the logo + hit
    tt = s6
    while tt < la - 0.05:
        k = (tt - s6) / max(0.1, la - s6)
        put(A.taiko(0.6, 75 + 30 * k, 0.5), tt, 0.1 + 0.3 * k ** 2)
        tt += BEAT / (1 if k < 0.5 else 2 if k < 0.8 else 4)
    put(A.taiko(2.0, 48, 1.2), la, 0.65)
    put(A.sfx("boom"), la, 0.55)
    # risers into transitions
    for b in (st[1], st[3], st[5]):
        put(A.sfx("riser"), b - 1.6, 0.25)
    # master fade-out
    fo = A.secs(1.2)
    mus[-fo:] *= np.linspace(1, 0, fo)
    return A.reverb(mus, 2.8, 0.32, seed=7)


def sound_effects(tl):
    n = A.secs(tl["total"] + 0.5)
    fx = np.zeros((n, 2), np.float32)
    st, du = tl["starts"], tl["durs"]
    # ambience: wind on the mountains (scenes 1, 5, 6), work-site bed (3-4)
    wind = A.ambience_wind(n, 0.22)
    t = np.arange(n) / A.SR
    wlev = np.interp(t, [0, st[1] - 0.2, st[1] + 0.3, st[4] - 0.3, st[4] + 0.2, tl["total"]],
                     [1.0, 1.0, 0.15, 0.25, 0.9, 1.0])
    fx[:, 0] += wind * wlev
    fx[:, 1] += np.roll(wind, 900) * wlev
    site = A.fft_filter(A.noise(n), 150, 1200) * 0.04
    slev = np.interp(t, [0, st[2] - 0.2, st[2] + 0.3, st[4] - 0.2, st[4] + 0.2, tl["total"]], [0, 0, 1, 1, 0, 0])
    fx[:, 0] += site * slev
    fx[:, 1] += np.roll(site, 1300) * slev
    # synced cues
    rng = np.random.default_rng(4)
    for mod, s in ((S3, 2), (S4, 3), (S5, 4)):
        for et, kind, g in mod.events(du[s]):
            if 0 <= et <= du[s] + 0.3:
                A.place(fx, A.sfx(kind, g), st[s] + et, 0.55, pan=float(rng.uniform(-0.35, 0.35)))
    # fire crackle bed after each ignition (scene 5)
    for k, u in enumerate(S5.IGNITE):
        t0 = st[4] + u * du[4]
        dur = max(0.5, st[5] + 0.6 - t0)
        m = A.secs(dur)
        cr = np.zeros(m, np.float32)
        for c in rng.integers(0, max(1, m - 600), int(dur * 35)):
            cr[c : c + 500] += rng.standard_normal(500).astype(np.float32) * np.exp(-np.arange(500) / 70)
        cr = A.fft_filter(cr, 1500, 9000) * A.env_asr(m, 0.3, 0.4) * (0.12, 0.06, 0.04)[k]
        A.place(fx, cr, t0, 1.0, pan=(0.3, -0.2, -0.4)[k])
    # whoosh on every transition
    for b in st[1:]:
        A.place(fx, A.sfx("whoosh"), b - 0.45, 0.5)
    # map: ink strokes when sections appear (scene 2)
    for f in (0.12, 0.17, 0.22, 0.27, 0.32, 0.37, 0.45, 0.62, 0.76):
        A.place(fx, A.sfx("whoosh", 0.35), st[1] + f * du[1], 0.5, pan=float(rng.uniform(-0.5, 0.5)))
        A.place(fx, A.sfx("stone", 0.3), st[1] + f * du[1] + 0.3, 0.4)
    return A.reverb(fx.mean(1), 1.4, 0.14, seed=3) * 0.5 + fx * 0.5


def build_audio(tl, out_wav):
    n = A.secs(tl["total"] + 0.5)
    voice = np.zeros(n, np.float32)
    for i in range(6):
        y = A.load_audio(voice_path(i))
        y = y / (np.abs(y).max() + 1e-9) * 0.9
        i0 = A.secs(tl["starts"][i] + LEAD[i])
        m = min(len(y), n - i0)
        voice[i0 : i0 + m] += y[:m]
    env = A.envelope_follow(voice)
    duck = (1 - 0.55 * env)[:, None]
    mus = score(tl)[:n]
    fx = sound_effects(tl)[:n]
    mus *= 0.55 / (np.abs(mus).max() + 1e-9)
    fx *= 0.5 / (np.abs(fx).max() + 1e-9)
    mix = np.stack([voice, voice], 1) + mus * duck * 0.62 + fx * (1 - 0.35 * env)[:, None] * 0.8
    A.write_wav(out_wav, mix)


# ------------------------------------------------------------------- main
def render(tl, out_mp4, workers=4):
    nframes = int(math.ceil(tl["total"] * FPS))
    raw_v = out_mp4.replace(".mp4", "_video.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", raw_v]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    with Pool(workers, initializer=_init_worker, initargs=(tl,)) as pool:
        for k, buf in enumerate(pool.imap(_render_one, range(nframes), chunksize=6)):
            enc.stdin.write(buf)
            if k % 150 == 0:
                print(f"frame {k}/{nframes}  {time.time() - t0:.0f}s", flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit("ffmpeg video encode failed")
    wav = out_mp4.replace(".mp4", "_mix.wav")
    build_audio(tl, wav)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw_v, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4], check=True)


def main():
    global TL
    ap = argparse.ArgumentParser()
    ap.add_argument("--tts", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--audio-only", action="store_true")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    if a.tts:
        run_tts()
    TL = build_timeline()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "gran_muralla.srt"), "w", encoding="utf-8") as f:
        f.write(srt(TL["cues"]))
    with open(os.path.join(OUT, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(TL, f, ensure_ascii=False, indent=1)
    print(f"total {TL['total']:.2f}s  scenes {[round(d, 2) for d in TL['durs']]}  logo_at {TL['logo_at']:.2f}")
    if a.preview:
        frames = [frame_at(x, int(x * FPS)) for x in np.linspace(0.2, TL["total"] - 0.1, 24)]
        w, h = 270, 480
        sheet = Image.new("RGB", (w * 8, h * 3))
        for i, f in enumerate(frames):
            sheet.paste(f.resize((w, h)), ((i % 8) * w, (i // 8) * h))
        sheet.save(os.path.join(OUT, "preview", "contact.png"))
    if a.audio_only:
        build_audio(TL, os.path.join(OUT, "mix_test.wav"))
    if a.render:
        render(TL, os.path.join(OUT, "explora_ciencia_360_gran_muralla.mp4"), a.workers)


if __name__ == "__main__":
    main()
