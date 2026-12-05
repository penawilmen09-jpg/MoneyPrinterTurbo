"""Explora Ciencia 360 - "¿Cómo se hunde y vuelve a subir un submarino?" (tanques de lastre)

Vertical (1080x1920) animated 2D documentary, ~68 s.

Usage (from the repo root):
    python -m app.services.doc2d.episodes.submarino --tts      # narration via ElevenLabs (cached)
    python -m app.services.doc2d.episodes.submarino --preview  # contact sheet only
    python -m app.services.doc2d.episodes.submarino --render   # frames + audio -> MP4

Real recordings (Epidemic Sound) are expected in storage/explora/submarino/sfx/.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image

from .. import audio as A
from ..draw import W, H, post_process, smooth
from ..subtitles import time_cues, srt, draw_subtitle
from . import submarino_scenes as S
from .belaz import _kick, _bass, _brass, _hat

FPS = 30
VOICE_ID = "851ejYcv2BoNPjrkw93G"
MODEL_ID = "eleven_multilingual_v2"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "storage", "explora", "submarino")

NARRATION = [
    "¿Cómo puede un submarino hundirse cientos de metros bajo el océano y después regresar a la superficie sin "
    "utilizar alas ni flotar como un barco normal?",
    "El secreto está en unos depósitos especiales llamados tanques de lastre.",
    "Cuando el submarino quiere sumergirse, abre unas válvulas y deja que el agua entre en esos tanques. Al mismo "
    "tiempo, el aire que había dentro sale por unas tuberías.",
    "Ahora el submarino pesa más y comienza a descender. Pero no se hunde sin control. Sus motores y superficies de "
    "control le permiten avanzar y ajustar la profundidad.",
    "¿Y cómo vuelve a subir? Muy sencillo. Introduce aire comprimido en los tanques de lastre. Ese aire empuja el "
    "agua hacia afuera.",
    "Al perder peso, el submarino recupera flotabilidad y comienza a ascender. Mientras tanto, sus sistemas controlan "
    "la presión, la profundidad y el oxígeno necesario para la tripulación.",
    "Así que un submarino no necesita luchar contra el océano para hundirse o subir. Solo necesita controlar cuánta "
    "agua y cuánto aire lleva en sus tanques. Y así puede navegar bajo el agua y regresar a la superficie.",
]
N = len(NARRATION)
LEAD = [0.5, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3]
TAIL = [0.35, 0.45, 0.45, 0.45, 0.45, 0.45, 2.9]
XFADE = 0.5
SFX = {k: os.path.join(OUT, "sfx", f"{k}.mp3") for k in
       ("deep_ambience", "sonar", "bubbles", "air_hiss", "splash", "gushing", "propeller", "descend")}


def voice_path(i):
    return os.path.join(OUT, "voice", f"s{i}.mp3")


def duration(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


def run_tts(force=False):
    from app.services import voice  # existing ElevenLabs integration

    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    for i, text in enumerate(NARRATION):
        p = voice_path(i)
        if force or not os.path.exists(p):
            if voice.elevenlabs_tts(text, VOICE_ID, p, voice_rate=1.0, model_id=MODEL_ID) is None:
                raise SystemExit(f"ElevenLabs TTS failed for scene {i}")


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
    logo_at = cues[-1][1] - starts[N - 1] + 0.25
    return dict(starts=starts, durs=durs, total=t, cues=cues, logo_at=logo_at)


TL = None


def _scene(i, t):
    D = TL["durs"][i]
    if i == N - 1:
        return S.scene6(t, D, TL["logo_at"])
    return (S.hook, S.scene1, S.scene2, S.scene3, S.scene4, S.scene5)[i](t, D)


def frame_at(t, fi):
    st = TL["starts"]
    i = max(k for k in range(N) if st[k] <= t + 1e-9)
    if i > 0 and t - st[i] < XFADE / 2:
        img = Image.blend(_scene(i - 1, t - st[i - 1]), _scene(i, max(0.0, t - st[i])),
                          smooth((t - (st[i] - XFADE / 2)) / XFADE))
    elif i < N - 1 and st[i + 1] - t < XFADE / 2:
        img = Image.blend(_scene(i, t - st[i]), _scene(i + 1, 0.0), smooth((t - (st[i + 1] - XFADE / 2)) / XFADE))
    else:
        img = _scene(i, t - st[i])
    img = post_process(img, fi, vignette=0.32)
    for a, b, text in TL["cues"]:
        if a - 0.05 <= t < b:
            draw_subtitle(img, text, t - a + 0.05)
            break
    return img


def _render_one(fi):
    return frame_at(fi / FPS, fi).tobytes()


def _init_worker(tl):
    global TL
    TL = tl


# ------------------------------------------------------------------- music
BPM = 92
BEAT = 60 / BPM
CH = {"Dm": ["D3", "F3", "A3", "D4"], "Bb": ["Bb2", "D3", "F3", "Bb3"], "F": ["F2", "A2", "C3", "F3"],
      "C": ["C3", "E3", "G3", "C4"], "Gm": ["G2", "Bb2", "D3", "G3"], "A": ["A2", "C#3", "E3", "A3"]}
ROOTS = {"Dm": "D2", "Bb": "Bb1", "F": "F2", "C": "C2", "Gm": "G1", "A": "A1"}
PROG = ["Dm", "Bb", "F", "C", "Dm", "Gm", "Bb", "A"]


def score(tl):
    total = tl["total"] + 0.6
    n = A.secs(total)
    mus = np.zeros(n, np.float32)
    st = tl["starts"]
    la = st[N - 1] + tl["logo_at"]

    def put(y, t, g=1.0):
        i = A.secs(t)
        if i < 0:
            y, i = y[-i:], 0
        if i >= n:
            return
        m = min(len(y), n - i)
        mus[i : i + m] += y[:m] * g

    kick, hat = _kick(), _hat()
    inten = [0.75, 0.45, 0.55, 0.7, 0.6, 0.8, 0.7]
    bar = BEAT * 4
    for b in range(int(total / bar) + 1):
        t0 = b * bar
        s = max(k for k in range(N) if st[k] <= t0 + 1e-6)
        ch = PROG[b % len(PROG)]
        I = inten[s]
        put(A.pad([A.note_hz(x) for x in CH[ch]], bar + 1.2, 900 + 1400 * I, attack=0.8, release=1.2), t0 - 0.3,
            0.3 + 0.1 * I)
        for e in range(8):  # soft pulsing bass
            put(_bass(ROOTS[ch], BEAT / 2 * 0.85), t0 + e * BEAT / 2, 0.22 * I)
        # glassy "sonar" arpeggio
        notes = CH[ch][1:] + [CH[ch][1][:-1] + str(int(CH[ch][1][-1]) + 1)]
        for e in range(8):
            put(A.pluck(A.note_hz(notes[e % 4]) * 2, 1.2, bright=0.35), t0 + e * BEAT / 2, 0.07 + 0.05 * I)
        if s in (0, 3, 5) and t0 < la - 0.2:
            for q in (0, 2):
                put(kick, t0 + q * BEAT, 0.45 * I)
            for e in range(8):
                put(hat, t0 + e * BEAT / 2, 0.06 * I)
    put(A.sfx("boom"), 0.05, 0.55)
    put(_brass(["D2", "A2", "D3"], 2.6), 0.05, 0.3)
    for b in st[1:]:
        put(A.sfx("riser"), b - 1.4, 0.15)
    put(A.sfx("riser"), la - 1.6, 0.3)
    put(A.sfx("boom"), la, 0.5)
    put(_brass(["D2", "A2", "D3", "F3"], 3.0), la, 0.3)
    fo = A.secs(1.6)
    mus[-fo:] *= np.linspace(1, 0, fo)
    return A.reverb(mus, 2.8, 0.3, seed=21)


# --------------------------------------------------------------------- SFX
_CACHE = {}


def _clip(name, a, b, fade=0.3, norm=0.1):
    if name not in _CACHE:
        _CACHE[name] = A.load_audio(SFX[name])
    src = _CACHE[name]
    y = src[A.secs(a) : A.secs(b)].copy()
    if len(y) < A.secs(b - a):  # loop short sources
        reps = int(np.ceil(A.secs(b - a) / max(1, len(src))))
        y = np.tile(src, reps + 1)[A.secs(a) % len(src):][: A.secs(b - a)].copy()
    y = y / (np.sqrt(np.mean(y ** 2)) + 1e-9) * norm
    f = min(len(y) // 3, A.secs(fade))
    if f:
        y[:f] *= np.linspace(0, 1, f)
        y[-f:] *= np.linspace(1, 0, f)
    return y


def sound_effects(tl, env):
    n = A.secs(tl["total"] + 0.6)
    bed = np.zeros((n, 2), np.float32)
    hit = np.zeros((n, 2), np.float32)
    st, du = tl["starts"], tl["durs"]
    T = tl["total"]
    # continuous underwater ambience (after the dive) + propeller under the cruising shots
    amb = _clip("deep_ambience", 10.0, 10.0 + T - 1.0, fade=1.5)
    lvl = np.interp(np.arange(len(amb)) / A.SR + 1.0, [0, 2.5, 4.0, T - 6, T - 4.5, T], [0, 0, 1, 1, 0.3, 0.3])
    A.place(bed, amb * lvl, 1.0, 0.8)
    for s, g in ((0, 0.5), (3, 0.6), (6, 0.5)):
        A.place(bed, _clip("propeller", 20.0 + s * 7, 20.0 + s * 7 + min(du[s], 5.0), fade=0.8), st[s] + 0.3, g)
    # hook: surface waves, dive gurgle, sonar ping
    A.place(bed, _clip("splash", 0.0, 3.5, fade=0.4), 0.0, 0.7)
    A.place(hit, _clip("descend", 0.0, 6.0, fade=0.5), 0.9, 0.9)
    A.place(hit, _clip("sonar", 0.0, 6.0, fade=0.2, norm=0.08), 4.3, 0.9, pan=0.3)
    # scene 2: water rushing into the tanks + air bubbling out of the vents
    A.place(bed, _clip("gushing", 5.0, 5.0 + 6.0, fade=0.8), st[2] + 2.6, 0.75)
    A.place(bed, _clip("bubbles", 0.0, 6.0, fade=0.6), st[2] + 3.0, 0.7, pan=0.25)
    # scene 3: sonar ping in the deep
    A.place(hit, _clip("sonar", 0.0, 6.0, fade=0.2, norm=0.07), st[3] + 0.4, 0.8, pan=-0.3)
    # scene 4: compressed-air blow + water pushed out
    A.place(hit, _clip("air_hiss", 0.0, 4.5, fade=0.3), st[4] + 2.7, 0.9)
    A.place(bed, _clip("bubbles", 3.0, 8.0, fade=0.6), st[4] + 4.0, 0.8, pan=-0.2)
    A.place(bed, _clip("gushing", 30.0, 34.0, fade=0.8), st[4] + 4.1, 0.5)
    # scene 6: surfacing splash
    A.place(hit, _clip("splash", 5.0, 9.0, fade=0.3), st[6] + 8.6 + 1.8, 1.0)
    for b in st[1:]:
        A.place(bed, A.sfx("whoosh"), b - 0.45, 0.2)
    bed *= (1 - 0.88 * env)[:, None]
    hit *= (1 - 0.93 * env)[:, None]
    return bed + hit


def build_audio(tl, out_wav):
    n = A.secs(tl["total"] + 0.6)
    voice = np.zeros(n, np.float32)
    for i in range(N):
        y = A.load_audio(voice_path(i))
        y = y / (np.abs(y).max() + 1e-9) * 0.9
        i0 = A.secs(tl["starts"][i] + LEAD[i])
        m = min(len(y), n - i0)
        voice[i0 : i0 + m] += y[:m]
    env = A.envelope_follow(voice)
    mus = score(tl)[:n]
    mus *= 0.5 / (np.abs(mus).max() + 1e-9)
    fx = sound_effects(tl, env)[:n]
    fx *= 0.55 / (np.abs(fx).max() + 1e-9)
    mix = np.stack([voice, voice], 1) + mus * (1 - 0.72 * env)[:, None] * 0.42 + fx * 0.7
    A.write_wav(out_wav, mix)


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
            if k % 300 == 0:
                print(f"frame {k}/{nframes}  {time.time() - t0:.0f}s", flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit("ffmpeg video encode failed")
    mux(tl, out_mp4)


def mux(tl, out_mp4):
    raw_v = out_mp4.replace(".mp4", "_video.mp4")
    wav = out_mp4.replace(".mp4", "_mix.wav")
    build_audio(tl, wav)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw_v, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-maxrate", "14M", "-bufsize", "28M",
                    "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4], check=True)


def main():
    global TL
    ap = argparse.ArgumentParser()
    ap.add_argument("--tts", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--remux", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--frames", type=str, default="")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    if a.tts:
        run_tts()
    TL = build_timeline()
    os.makedirs(os.path.join(OUT, "preview"), exist_ok=True)
    with open(os.path.join(OUT, "submarino.srt"), "w", encoding="utf-8") as f:
        f.write(srt(TL["cues"]))
    with open(os.path.join(OUT, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(TL, f, ensure_ascii=False, indent=1)
    print(f"total {TL['total']:.2f}s  scenes {[round(d, 2) for d in TL['durs']]}  logo_at {TL['logo_at']:.2f}")
    if a.frames:
        for x in [float(v) for v in a.frames.split(",")]:
            frame_at(x, int(x * FPS)).save(os.path.join(OUT, "preview", f"f_{x:05.2f}.png"))
    if a.preview:
        frames = [frame_at(x, int(x * FPS)) for x in np.linspace(0.3, TL["total"] - 0.1, 32)]
        w, h = 270, 480
        sheet = Image.new("RGB", (w * 8, h * 4))
        for i, f in enumerate(frames):
            sheet.paste(f.resize((w, h)), ((i % 8) * w, (i // 8) * h))
        sheet.save(os.path.join(OUT, "preview", "contact.png"))
    out = os.path.join(OUT, "explora_ciencia_360_submarino.mp4")
    if a.remux:
        mux(TL, out)
    if a.render:
        render(TL, out, a.workers)


if __name__ == "__main__":
    main()
