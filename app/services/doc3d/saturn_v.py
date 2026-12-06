"""Explora Ciencia 360 - "EL COHETE QUE LLEVÓ AL HOMBRE A LA LUNA" (Saturn V)

Vertical (1080x1920, 30 fps) 3D documentary, ~60 s.

The six shots are real 3D scenes rendered with Blender (Eevee) by ``saturn_v_blender.py``
into storage/explora/saturno_v/frames/sN/. This module does the rest with the existing
doc2d toolkit: ElevenLabs narration, timeline, crossfades, titles/labels, subtitles, logo,
score + real SFX (ducked under the voice) and the final H.264 encode.

Usage (from the repo root):
    python -m app.services.doc3d.saturn_v --tts       # narration via ElevenLabs (cached)
    python -m app.services.doc3d.saturn_v --frames 3,20,40
    python -m app.services.doc3d.saturn_v --render    # composite + audio -> MP4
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

from app.services.doc2d import audio as A
from app.services.doc2d.draw import W, H, SS, Canvas, post_process, smooth, ease_out, prog, clamp, hexc
from app.services.doc2d.subtitles import time_cues, srt, draw_subtitle
from app.services.doc2d.episodes.belaz_scenes import chip, plate_title, GOLD
from app.services.doc2d.episodes.gran_muralla_s1 import draw_logo
from app.services.doc2d.episodes.belaz import _kick, _bass, _brass

FPS = 30
VOICE_ID = "851ejYcv2BoNPjrkw93G"
MODEL_ID = "eleven_multilingual_v2"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "storage", "explora", "saturno_v")
FRAMES = os.path.join(OUT, "frames")

NARRATION = [
    "¡Este monstruo medía más de 110 metros y tenía una misión imposible: llevar seres humanos hasta la Luna! "
    "Pero ¿cómo pudo una máquina tan gigantesca abandonar la Tierra?",
    "Se llamaba Saturn V y fue desarrollado por la NASA para el programa Apolo. Era una de las máquinas más "
    "poderosas jamás construidas.",
    "Tenía tres etapas principales. Cada una utilizaba sus motores para impulsar el cohete y después se separaba "
    "cuando terminaba su trabajo.",
    "Sus cinco motores F-1 producían un empuje gigantesco. Durante el lanzamiento, miles de toneladas de "
    "combustible se consumían para vencer la gravedad.",
    "Después de abandonar la atmósfera terrestre, las etapas se separaban y la nave continuaba su viaje hacia la "
    "Luna.",
    "En 1969, la misión Apolo 11 logró llevar a los primeros seres humanos hasta la superficie lunar. ¡La "
    "ingeniería había cambiado la historia para siempre! Síguenos en Explora Ciencia 360.",
]
N = len(NARRATION)
LEAD = [0.6, 0.3, 0.3, 0.3, 0.3, 0.25]
TAIL = [0.3, 0.3, 0.3, 0.3, 0.3, 1.4]
XFADE = 0.5
SFX = {k: os.path.join(OUT, "sfx", f"{k}.mp3") for k in
       ("launch_rumble", "blastoff", "space_drone", "separation", "ignition", "venting", "thruster")}
RED = hexc("e2453c")
BLUE = hexc("1f6fb8")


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
    # logo when "Síguenos" is spoken (last cue of the last scene)
    logo_at = cues[-1][0] - starts[N - 1] - 0.1
    return dict(starts=starts, durs=durs, total=t, cues=cues, logo_at=logo_at)


TL = None


# ------------------------------------------------------------------ 3D plates
def plate(shot, t):
    d = os.path.join(FRAMES, f"s{shot}")
    n = len([f for f in os.listdir(d) if f.endswith(".jpg")])
    f = int(clamp(round(t * FPS), 0, n - 1))
    im = Image.open(os.path.join(d, f"{f:04d}.jpg")).convert("RGB")
    return im.resize((W * SS, H * SS), Image.BICUBIC)


def label(cv, y, s, k, size=50, fill=BLUE):
    chip(cv, W / 2, y, s, size, ease_out(k), fill=fill)


def overlays(cv, i, t, D):
    if i == 0:  # title slam, then the height counter
        k = prog(t, 0.15, 0.55) * (1 - prog(t, 3.6, 4.0))
        plate_title(cv, [("EL COHETE QUE LLEVÓ", (255, 255, 255)), ("AL HOMBRE A LA LUNA", GOLD)], 170, 84, k)
        kc = prog(t, 4.2, 4.6) * (1 - prog(t, D - 0.6, D - 0.2))
        if kc > 0:
            h = 110.6 * smooth(prog(t, 4.2, 8.6))
            label(cv, 230, f"ALTURA: {h:.0f} m".replace(".", ","), kc, 62, RED)
    elif i == 1:
        label(cv, 200, "SATURN V", prog(t, 0.3, 0.7), 70, RED)
        label(cv, 310, "NASA · PROGRAMA APOLO", prog(t, 1.0, 1.4), 48)
        label(cv, 420, "PERSONA: 1,8 m", prog(t, 1.2, 1.6) * (1 - prog(t, 3.8, 4.2)), 44, hexc("2a2f3a"))
        k2 = prog(t, 4.6, 5.0)
        label(cv, 420, "EDIFICIO DE 30 PISOS ≈ 100 m", k2, 44, hexc("2a2f3a"))
        label(cv, 520, "SATURN V: 110,6 m", prog(t, 5.6, 6.0), 44, RED)
    elif i == 2:
        label(cv, 200, "3 ETAPAS PRINCIPALES", prog(t, 0.3, 0.7), 56, RED)
        label(cv, 310, "1ª ETAPA · S-IC", prog(t, 1.8, 2.2), 46)
        label(cv, 410, "2ª ETAPA · S-II", prog(t, 3.3, 3.7), 46)
        label(cv, 510, "3ª ETAPA · S-IVB", prog(t, 4.6, 5.0), 46)
    elif i == 3:
        label(cv, 200, "5 MOTORES F-1", prog(t, 0.5, 0.9) * (1 - prog(t, 5.0, 5.3)), 64, RED)
        label(cv, 200, "¡DESPEGUE!", prog(t, 5.3, 5.7), 64, RED)
    elif i == 4:
        label(cv, 200, "SEPARACIÓN DE ETAPAS", prog(t, 0.6, 1.0) * (1 - prog(t, 3.4, 3.7)), 54, RED)
        label(cv, 200, "RUMBO A LA LUNA", prog(t, 3.9, 4.3), 58)
    elif i == 5:
        la = TL["logo_at"]
        label(cv, 200, "APOLO 11 · 1969", prog(t, 0.4, 0.8) * (1 - prog(t, la - 0.5, la - 0.1)), 64, RED)
        label(cv, 310, "MÓDULO LUNAR", prog(t, 1.4, 1.8) * (1 - prog(t, la - 0.5, la - 0.1)), 46)
        if t >= la:
            draw_logo(cv, t - la)


def _scene(i, t):
    t = max(0.0, t)
    cv = Canvas(plate(i, t))
    overlays(cv, i, t, TL["durs"][i])
    return cv.finish()


def frame_at(t, fi):
    st = TL["starts"]
    i = max(k for k in range(N) if st[k] <= t + 1e-9)
    if i > 0 and t - st[i] < XFADE / 2:
        img = Image.blend(_scene(i - 1, t - st[i - 1]), _scene(i, t - st[i]),
                          smooth((t - (st[i] - XFADE / 2)) / XFADE))
    elif i < N - 1 and st[i + 1] - t < XFADE / 2:
        img = Image.blend(_scene(i, t - st[i]), _scene(i + 1, 0.0), smooth((t - (st[i + 1] - XFADE / 2)) / XFADE))
    else:
        img = _scene(i, t - st[i])
    img = post_process(img, fi, vignette=0.22)
    for a, b, text in TL["cues"]:
        if a - 0.05 <= t < b:
            draw_subtitle(img, text, t - a + 0.05)
            break
    # fade in from black / out at the very end
    k = min(1.0, t / 0.25, (TL["total"] - t) / 0.4)
    if k < 1:
        img = Image.blend(Image.new("RGB", img.size), img, max(0.0, k))
    return img


def _render_one(fi):
    return frame_at(fi / FPS, fi).tobytes()


def _init_worker(tl):
    global TL
    TL = tl


# ------------------------------------------------------------------- music
BPM = 84
BEAT = 60 / BPM
CH = {"Dm": ["D3", "F3", "A3", "D4"], "Bb": ["Bb2", "D3", "F3", "Bb3"], "F": ["F2", "A2", "C3", "F3"],
      "C": ["C3", "E3", "G3", "C4"], "Gm": ["G2", "Bb2", "D3", "G3"], "A": ["A2", "C#3", "E3", "A3"]}
ROOTS = {"Dm": "D2", "Bb": "Bb1", "F": "F2", "C": "C2", "Gm": "G1", "A": "A1"}
PROG = ["Dm", "Bb", "F", "C", "Dm", "Gm", "Bb", "A"]


def _timpani(dur=1.2):
    n = A.secs(dur)
    t = np.arange(n) / A.SR
    f = 62 * (1 + 0.25 * np.exp(-t / 0.05))
    y = np.sin(2 * np.pi * np.cumsum(f) / A.SR) * np.exp(-t / 0.45)
    y += A.fft_filter(A.noise(n), 80, 900) * np.exp(-t / 0.04) * 0.4
    return (y * 0.9).astype(np.float32)


def score(tl):
    """Epic orchestral-style cue: low pads + brass swells, timpani building to the launch."""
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

    kick, timp = _kick(), _timpani()
    inten = [0.7, 0.5, 0.65, 1.0, 0.7, 0.85]
    bar = BEAT * 4
    for b in range(int(total / bar) + 1):
        t0 = b * bar
        s = max(k for k in range(N) if st[k] <= t0 + 1e-6)
        ch = PROG[b % len(PROG)]
        I = inten[s]
        put(A.pad([A.note_hz(x) for x in CH[ch]], bar + 1.4, 700 + 1600 * I, attack=0.9, release=1.4), t0 - 0.3,
            0.32 + 0.12 * I)
        for e in range(4):
            put(_bass(ROOTS[ch], BEAT * 0.9), t0 + e * BEAT, 0.2 * I)
        if s >= 2:  # brass swell on each bar once the stages/launch start
            put(_brass([CH[ch][0], CH[ch][2]], bar * 0.9), t0, 0.12 * I)
        if s in (0, 3) or (s == 2 and b % 2):
            put(timp, t0, 0.35 * I)
            put(timp, t0 + 2.5 * BEAT, 0.2 * I)
        if s == 3 and t0 < st[4] - 0.2:
            for q in range(4):
                put(kick, t0 + q * BEAT, 0.35)
    put(_brass(["D2", "A2", "D3"], 3.0), 0.05, 0.3)
    put(timp, 0.05, 0.5)
    put(_brass(["D2", "A2", "D3", "F3"], 3.2), st[3] + 3.9, 0.3)  # liftoff
    put(_brass(["D2", "A2", "D3", "F#3"], 4.0), la, 0.32)  # final major chord with the logo
    put(timp, la, 0.45)
    fo = A.secs(1.6)
    mus[-fo:] *= np.linspace(1, 0, fo)
    return A.reverb(mus, 3.0, 0.32, seed=33)


# --------------------------------------------------------------------- SFX
_CACHE = {}


def _clip(name, a, b, fade=0.3, norm=0.1):
    if name not in _CACHE:
        _CACHE[name] = A.load_audio(SFX[name])
    src = _CACHE[name]
    y = src[A.secs(a) : A.secs(b)].copy()
    if len(y) < A.secs(b - a):  # loop short sources
        reps = int(np.ceil(A.secs(b - a) / max(1, len(src))))
        y = np.tile(src, (reps + 1,) + (1,) * (src.ndim - 1))[A.secs(a) % len(src):][: A.secs(b - a)].copy()
    y = y / (np.sqrt(np.mean(y ** 2)) + 1e-9) * norm
    f = min(len(y) // 3, A.secs(fade))
    if f:
        ramp = np.linspace(0, 1, f)
        if y.ndim > 1:
            ramp = ramp[:, None]
        y[:f] *= ramp
        y[-f:] *= ramp[::-1]
    return y


def sound_effects(tl, env):
    n = A.secs(tl["total"] + 0.6)
    bed = np.zeros((n, 2), np.float32)
    hit = np.zeros((n, 2), np.float32)
    st, du = tl["starts"], tl["durs"]
    # pad atmosphere: LOX venting hiss under the hook and the comparison shot
    A.place(bed, _clip("venting", 2.5, 2.5 + st[2] + 0.3, fade=1.0), 0.0, 0.55)
    # stages shot: each stage lights up, then the S-IC drops away
    A.place(hit, _clip("ignition", 0.0, 2.8, fade=0.2, norm=0.08), st[2] + 1.8, 0.7, pan=-0.2)
    A.place(hit, _clip("ignition", 0.0, 2.5, fade=0.2, norm=0.06), st[2] + 3.3, 0.6, pan=0.2)
    A.place(hit, _clip("separation", 0.0, 3.0, fade=0.3), st[2] + 5.3, 0.6)
    # launch: F-1 ignition sequence, blast-off and the long rumble into the climb
    A.place(hit, _clip("ignition", 0.0, 3.0, fade=0.2), st[3] + 0.3, 1.0)
    A.place(hit, _clip("blastoff", 0.8, 8.0, fade=0.5), st[3] + 1.0, 1.0)
    rum = _clip("launch_rumble", 1.0, 1.0 + du[3] + 1.2, fade=0.8)
    lv = np.interp(np.arange(len(rum)) / A.SR, [0, 1.0, 3.5, du[3] - 0.5, du[3] + 1.2], [0.2, 0.8, 1.0, 1.0, 0])
    A.place(bed, rum * (lv[:, None] if rum.ndim > 1 else lv), st[3] + 0.4, 1.0)
    # space: staging thump, J-2 burn, then the quiet drone of space through the landing
    A.place(hit, _clip("separation", 0.0, 3.5, fade=0.3), st[4] + 0.5, 0.9)
    A.place(bed, _clip("thruster", 2.0, 5.0, fade=0.5), st[4] + 1.2, 0.5)
    A.place(bed, _clip("space_drone", 4.0, 4.0 + tl["total"] - st[4] - 3.0, fade=1.5), st[4] + 3.4, 0.55)
    # LM descent engine (soft) until touchdown at ~8.6 s into the last shot
    A.place(bed, _clip("thruster", 6.0, 14.5, fade=1.0, norm=0.06), st[5] + 0.3, 0.5)
    for b in st[1:]:
        A.place(bed, A.sfx("whoosh"), b - 0.45, 0.25)
    bed *= (1 - 0.9 * env)[:, None]
    hit *= (1 - 0.95 * env)[:, None]
    return bed + hit


def build_audio(tl, out_wav):
    n = A.secs(tl["total"] + 0.6)
    voice = np.zeros(n, np.float32)
    for i in range(N):
        y = A.load_audio(voice_path(i))
        if y.ndim > 1:
            y = y.mean(1)
        y = y / (np.abs(y).max() + 1e-9) * 0.9
        i0 = A.secs(tl["starts"][i] + LEAD[i])
        m = min(len(y), n - i0)
        voice[i0 : i0 + m] += y[:m]
    env = A.envelope_follow(voice)
    mus = score(tl)[:n]
    mus *= 0.5 / (np.abs(mus).max() + 1e-9)
    if mus.ndim == 1:
        mus = np.stack([mus, mus], 1)
    fx = sound_effects(tl, env)[:n]
    fx *= 0.55 / (np.abs(fx).max() + 1e-9)
    mix = np.stack([voice, voice], 1) + mus * (1 - 0.72 * env)[:, None] * 0.42 + fx * 0.7
    A.write_wav(out_wav, mix)


def render(tl, out_mp4, workers=4):
    nframes = int(math.ceil(tl["total"] * FPS))
    raw_v = out_mp4.replace(".mp4", "_video.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", raw_v]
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
                    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "16M", "-bufsize", "32M",
                    "-pix_fmt", "yuv420p", "-r", str(FPS), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4], check=True)


def main():
    global TL
    ap = argparse.ArgumentParser()
    ap.add_argument("--tts", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--remux", action="store_true")
    ap.add_argument("--frames", type=str, default="")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    if a.tts:
        run_tts()
    TL = build_timeline()
    os.makedirs(os.path.join(OUT, "preview"), exist_ok=True)
    with open(os.path.join(OUT, "saturno_v.srt"), "w", encoding="utf-8") as f:
        f.write(srt(TL["cues"]))
    with open(os.path.join(OUT, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(TL, f, ensure_ascii=False, indent=1)
    print(f"total {TL['total']:.2f}s  scenes {[round(d, 2) for d in TL['durs']]}  logo_at {TL['logo_at']:.2f}")
    if a.frames:
        for x in [float(v) for v in a.frames.split(",")]:
            frame_at(x, int(x * FPS)).save(os.path.join(OUT, "preview", f"f_{x:05.2f}.jpg"), quality=90)
    out = os.path.join(OUT, "explora_ciencia_360_saturno_v.mp4")
    if a.remux:
        mux(TL, out)
    if a.render:
        render(TL, out, a.workers)


if __name__ == "__main__":
    main()
