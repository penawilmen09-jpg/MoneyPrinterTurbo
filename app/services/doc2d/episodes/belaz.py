"""Explora Ciencia 360 - "El camión más grande del mundo: ¡450 toneladas de fuerza!" (BelAZ 75710)

Vertical (1080x1920) animated 2D engineering documentary, ~60 s.

Usage (from the repo root):
    python -m app.services.doc2d.episodes.belaz --tts      # narration via ElevenLabs (cached) + tempo fit
    python -m app.services.doc2d.episodes.belaz --preview  # contact sheet only
    python -m app.services.doc2d.episodes.belaz --render   # frames + audio -> MP4

Real machinery recordings are expected in storage/explora/belaz/sfx/ (see SFX below).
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
from . import belaz_scenes as S

FPS = 30
VOICE_ID = "851ejYcv2BoNPjrkw93G"
MODEL_ID = "eleven_multilingual_v2"
TEMPO = 1.045  # pitch-preserving fit of the same take to ~60 s
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "storage", "explora", "belaz")

NARRATION = [
    "¡Este monstruo pesa más que un avión comercial vacío y puede transportar 450 toneladas de roca en un solo "
    "viaje! Pero lo más increíble es cómo consigue moverse.",
    "Se llama BelAZ 75710 y fue fabricado en Bielorrusia para trabajar en las minas más exigentes del planeta.",
    "Mide más de 20 metros de largo y, vacío, pesa unas 360 toneladas. ¡Es prácticamente un edificio sobre ocho "
    "ruedas!",
    "Su secreto está en sus dos motores diésel de 16 cilindros, que generan electricidad para impulsar sus cuatro "
    "motores eléctricos.",
    "Puede transportar hasta 450 toneladas de material en un solo viaje. Una capacidad de carga verdaderamente "
    "extraordinaria.",
    "Y aunque parece imposible de controlar, fue diseñado para transportar cargas gigantescas en terrenos mineros "
    "extremos.",
    "Ahora que conoces este gigante de la ingeniería, dime: ¿te atreverías a conducir una máquina de semejante "
    "tamaño? Síguenos en Explora Ciencia 360 para descubrir más maravillas de la tecnología.",
]
N = len(NARRATION)
LEAD = [0.7, 0.2, 0.2, 0.2, 0.2, 0.2, 0.2]
TAIL = [0.3, 0.25, 0.25, 0.25, 0.3, 0.25, 1.5]
XFADE = 0.5

SFX = {k: os.path.join(OUT, "sfx", f"{k}.mp3") for k in ("dumper_pass", "bucket_dump", "excavator_engine",
                                                           "diesel_idle")}


def raw_voice(i):
    return os.path.join(OUT, "voice", f"s{i}.mp3")


def voice_path(i):
    return os.path.join(OUT, "voice", f"f{i}.wav")


def duration(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


# --------------------------------------------------------------------- TTS
def run_tts(force=False):
    from app.services import voice  # existing ElevenLabs integration

    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    for i, text in enumerate(NARRATION):
        p = raw_voice(i)
        if force or not os.path.exists(p):
            r = voice.elevenlabs_tts(text, VOICE_ID, p, voice_rate=1.0, model_id=MODEL_ID)
            if r is None:
                raise SystemExit(f"ElevenLabs TTS failed for scene {i}")
        if force or not os.path.exists(voice_path(i)):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", p, "-af", f"atempo={TEMPO}", "-ar", "44100",
                            "-c:a", "pcm_s16le", voice_path(i)], check=True)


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
    follow = next(c for c in cues if c[2].startswith("Síguenos"))
    logo_at = follow[0] - starts[N - 1] - 0.1
    return dict(starts=starts, durs=durs, total=t, cues=cues, logo_at=logo_at)


TL = None


def _scene(i, t):
    D = TL["durs"][i]
    return (S.hook, S.scene1, S.scene2, S.scene3, S.scene4, S.scene5)[i](t, D) if i < N - 1 else \
        S.scene6(t, D, TL["logo_at"])


def frame_at(t, fi):
    st = TL["starts"]
    i = max(k for k in range(N) if st[k] <= t + 1e-9)
    if i > 0 and t - st[i] < XFADE / 2:
        a = _scene(i - 1, t - st[i - 1])
        b = _scene(i, max(0.0, t - st[i]))
        img = Image.blend(a, b, smooth((t - (st[i] - XFADE / 2)) / XFADE))
    elif i < N - 1 and st[i + 1] - t < XFADE / 2:
        a = _scene(i, t - st[i])
        b = _scene(i + 1, 0.0)
        img = Image.blend(a, b, smooth((t - (st[i + 1] - XFADE / 2)) / XFADE))
    else:
        img = _scene(i, t - st[i])
    img = post_process(img, fi, vignette=0.3)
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
BPM = 100
BEAT = 60 / BPM
CH = {
    "Dm": ["D3", "F3", "A3", "D4"], "Bb": ["Bb2", "D3", "F3", "Bb3"], "C": ["C3", "E3", "G3", "C4"],
    "F": ["F2", "A2", "C3", "F3"], "Gm": ["G2", "Bb2", "D3", "G3"], "A": ["A2", "C#3", "E3", "A3"],
}
ROOTS = {"Dm": "D2", "Bb": "Bb1", "C": "C2", "F": "F2", "Gm": "G1", "A": "A1"}
PROG = ["Dm", "Bb", "F", "C", "Dm", "Bb", "Gm", "A"]


def _kick():
    n = A.secs(0.4)
    t = np.arange(n) / A.SR
    f = 48 * (1 + 2.2 * np.exp(-t / 0.03))
    return (np.sin(2 * np.pi * np.cumsum(f) / A.SR) * np.exp(-t / 0.16)).astype(np.float32)


def _hat(open_=False):
    n = A.secs(0.25 if open_ else 0.06)
    t = np.arange(n) / A.SR
    return (A.fft_filter(A.noise(n), 6000, 16000) * np.exp(-t / (0.08 if open_ else 0.012)) * 0.5).astype(np.float32)


def _snare():
    n = A.secs(0.3)
    t = np.arange(n) / A.SR
    y = A.fft_filter(A.noise(n), 900, 8000) * np.exp(-t / 0.07) * 0.6
    y += np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.5
    return y.astype(np.float32)


def _bass(note, dur):
    n = A.secs(dur)
    f = A.note_hz(note)
    y = A.saw(f, n) * 0.6 + np.sin(2 * np.pi * f * np.arange(n) / A.SR) * 0.6
    y = A.fft_filter(y.astype(np.float32), 30, 420)
    return (y * A.env_ad(n, 0.005, dur * 0.45)).astype(np.float32)


def _brass(notes, dur):
    n = A.secs(dur)
    y = sum(A.saw(A.note_hz(x), n, detune=0.003) for x in notes) / len(notes)
    y = A.fft_filter(y.astype(np.float32), 60, 1600)
    return (y * A.env_asr(n, 0.12, 0.6)).astype(np.float32)


def score(tl):
    total = tl["total"] + 0.6
    n = A.secs(total)
    mus = np.zeros(n, np.float32)
    st, du = tl["starts"], tl["durs"]
    la = st[N - 1] + tl["logo_at"]

    def put(y, t, g=1.0):
        i = A.secs(t)
        if i < 0:
            y, i = y[-i:], 0
        if i >= n:
            return
        m = min(len(y), n - i)
        mus[i : i + m] += y[:m] * g

    kick, snare, hat, ohat = _kick(), _snare(), _hat(), _hat(True)
    # intensity per scene: 0 hook ... 6 close
    inten = [0.8, 0.6, 0.55, 0.75, 0.9, 0.85, 0.7]
    bar = BEAT * 4
    nb = int(total / bar) + 1
    for b in range(nb):
        t0 = 0.0 + b * bar
        s = max(k for k in range(N) if st[k] <= t0 + 1e-6)
        ch = PROG[b % len(PROG)]
        I = inten[s]
        # pads (always)
        put(A.pad([A.note_hz(x) for x in CH[ch]], bar + 1.0, 1500 + 1200 * I, attack=0.5, release=0.9), t0 - 0.2,
            0.22 + 0.12 * I)
        # driving 8th-note bass pulse
        for e in range(8):
            put(_bass(ROOTS[ch] if e % 4 else ROOTS[ch], BEAT / 2 * 0.9), t0 + e * BEAT / 2, 0.3 * I)
        # drums: kick 1 & 3 (+ syncopation), snare 2 & 4, hats 8ths
        if t0 < la - 0.1 and s != 2:
            for q, g in ((0, 1.0), (2, 0.9), (2.5, 0.5 * I)):
                put(kick, t0 + q * BEAT, 0.55 * g * I)
            if s >= 3 or s == 0:
                for q in (1, 3):
                    put(snare, t0 + q * BEAT, 0.28 * I)
            for e in range(8):
                put(ohat if e % 4 == 3 else hat, t0 + e * BEAT / 2, 0.12 * I)
        # low brass stabs on big moments
        if s in (0, 4) and b % 2 == 0:
            put(_brass([CH[ch][0], CH[ch][2]], bar * 0.9), t0, 0.2)
    # cinematic hits
    put(A.sfx("boom"), 0.05, 0.6)
    put(_brass(["D2", "A2", "D3"], 2.4), 0.05, 0.35)
    put(A.sfx("riser"), 0.4, 0.25)  # tension under the close-up
    put(A.sfx("boom"), 1.9, 0.4)  # whip pull-back reveal
    put(A.sfx("boom"), 4.92, 0.3)  # "450 t" slam (ducked with the music under the voice)
    for b in st[1:]:
        put(A.sfx("riser"), b - 1.4, 0.2)
    # scene 2 (blueprint) has a lighter, ticking texture
    tt = st[2]
    while tt < st[3]:
        put(A.pluck(A.note_hz("A5"), 0.4, bright=0.8), tt, 0.06)
        tt += BEAT / 2
    # build-up into the logo + hit
    put(A.sfx("riser"), la - 1.6, 0.35)
    put(A.sfx("boom"), la, 0.55)
    put(_brass(["D2", "A2", "D3", "F3"], 3.0), la, 0.35)
    fo = A.secs(1.4)
    mus[-fo:] *= np.linspace(1, 0, fo)
    return A.reverb(mus, 2.2, 0.22, seed=11)


# ---------------------------------------------------------------------- SFX
_CACHE = {}


def _clip(name, a, b):
    if name not in _CACHE:
        _CACHE[name] = A.load_audio(SFX[name])
    y = _CACHE[name][A.secs(a) : A.secs(b)].copy()
    rms = np.sqrt(np.mean(y ** 2)) + 1e-9
    y = y / rms * 0.1
    f = min(len(y) // 4, A.secs(0.4))
    y[:f] *= np.linspace(0, 1, f)
    y[-f:] *= np.linspace(1, 0, f)
    return y


def _bed(name, a, t0, t1, fade=0.5):
    y = _clip(name, a, a + (t1 - t0))
    f = min(len(y) // 3, A.secs(fade))
    y[:f] *= np.linspace(0, 1, f)
    y[-f:] *= np.linspace(1, 0, f)
    return y


def sound_effects(tl, env):
    """Real machinery recordings (Epidemic Sound) placed per scene, kept under the voice."""
    n = A.secs(tl["total"] + 0.6)
    fx = np.zeros((n, 2), np.float32)
    trans = np.zeros((n, 2), np.float32)  # transients: gated harder by the voice
    st, du = tl["starts"], tl["durs"]
    # hook: haul truck pass-by (loud section) + rumble
    A.place(fx, _bed("dumper_pass", 9.5, 0, du[0] + 0.3, 0.05), 0.0, 1.0, pan=-0.2)
    # scene 1: idling diesel
    A.place(fx, _bed("diesel_idle", 5.0, 0, du[1] + 0.4), st[1] - 0.2, 0.55)
    # scene 2 blueprint: very low idle
    A.place(fx, _bed("diesel_idle", 20.0, 0, du[2] + 0.4), st[2] - 0.2, 0.25)
    # scene 3: engines (drivetrain)
    A.place(fx, _bed("diesel_idle", 30.0, 0, du[3] + 0.4), st[3] - 0.2, 0.7)
    # scene 4: excavator engine + rock dumps into the body
    A.place(fx, _bed("excavator_engine", 6.0, 0, du[4] + 0.4), st[4] - 0.2, 0.7, pan=-0.3)
    for k, et in enumerate(S.scene4_events(du[4])):
        A.place(trans, _clip("bucket_dump", 2.0 + k * 6.0, 4.0 + k * 6.0), st[4] + et, 1.0, pan=0.2)
    # scene 5: loaded truck climbing (second pass-by)
    A.place(fx, _bed("dumper_pass", 78.0, 0, du[5] + 0.4), st[5] - 0.2, 0.9)
    # scene 6: truck driving away into the sunset (fading)
    y = _bed("dumper_pass", 18.0, 0, 4.5, 1.5)
    A.place(fx, y, st[6] - 0.2, 0.6, pan=0.3)
    A.place(fx, A.sfx("whoosh"), 1.55, 0.6)  # reveal whip
    # transitions
    for b in st[1:]:
        A.place(fx, A.sfx("whoosh"), b - 0.45, 0.25)
    # ducking: beds sit well under the words, transients nearly vanish under speech
    fx *= (1 - 0.9 * env)[:, None]
    trans *= (1 - 0.95 * env)[:, None]
    return fx + trans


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


# -------------------------------------------------------------------- main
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
    mux(tl, out_mp4)


def mux(tl, out_mp4):
    raw_v = out_mp4.replace(".mp4", "_video.mp4")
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
    ap.add_argument("--frames", type=str, default="")
    ap.add_argument("--audio-only", action="store_true")
    ap.add_argument("--remux", action="store_true", help="rebuild the audio mix onto the rendered video")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    if a.tts:
        run_tts()
    TL = build_timeline()
    os.makedirs(os.path.join(OUT, "preview"), exist_ok=True)
    with open(os.path.join(OUT, "belaz.srt"), "w", encoding="utf-8") as f:
        f.write(srt(TL["cues"]))
    with open(os.path.join(OUT, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(TL, f, ensure_ascii=False, indent=1)
    print(f"total {TL['total']:.2f}s  scenes {[round(d, 2) for d in TL['durs']]}  logo_at {TL['logo_at']:.2f}")
    if a.frames:
        for x in [float(v) for v in a.frames.split(",")]:
            frame_at(x, int(x * FPS)).save(os.path.join(OUT, "preview", f"f_{x:05.2f}.png"))
    if a.preview:
        frames = [frame_at(x, int(x * FPS)) for x in np.linspace(0.4, TL["total"] - 0.1, 32)]
        w, h = 270, 480
        sheet = Image.new("RGB", (w * 8, h * 4))
        for i, f in enumerate(frames):
            sheet.paste(f.resize((w, h)), ((i % 8) * w, (i // 8) * h))
        sheet.save(os.path.join(OUT, "preview", "contact.png"))
    if a.audio_only:
        build_audio(TL, os.path.join(OUT, "mix_test.wav"))
    if a.remux:
        mux(TL, os.path.join(OUT, "explora_ciencia_360_belaz_75710.mp4"))
    if a.render:
        render(TL, os.path.join(OUT, "explora_ciencia_360_belaz_75710.mp4"), a.workers)


if __name__ == "__main__":
    main()
