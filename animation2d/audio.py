"""Música cinematográfica discreta + efectos moderados sintetizados localmente, mezclados con la voz."""
import json, subprocess, wave
from pathlib import Path
import numpy as np
from script import TOTAL
from story import SCENES

HERE = Path(__file__).parent
B = HERE / "build"
SR = 44100
N = int(TOTAL * SR) + SR
rng = np.random.default_rng(3)


def t_arr(n): return np.arange(n) / SR


def env_ar(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, max(na, 1)); e[-nr:] *= np.linspace(1, 0, max(nr, 1)); return e


def add(buf, sig, t0, gain=1.0):
    s = int(t0 * SR); e = min(len(buf), s + len(sig))
    if s < len(buf): buf[s:e] += sig[:e - s] * gain




def pad(freqs, dur, vol=0.12):
    t = t_arr(int(dur * SR)); y = np.zeros_like(t)
    for f in freqs:
        for det in (-0.004, 0, 0.004):
            ff = f * (1 + det)
            y += (np.sin(2 * np.pi * ff * t) + 0.35 * np.sin(2 * np.pi * 2 * ff * t) + 0.12 * np.sin(2 * np.pi * 3 * ff * t))
    y *= (0.75 + 0.25 * np.sin(2 * np.pi * 0.17 * t))
    return y / max(1, len(freqs) * 3) * vol * env_ar(len(t), min(2.0, dur / 3), min(2.5, dur / 3))


def note(f): return 440 * 2 ** ((f - 69) / 12)


def music():
    m = np.zeros(N)
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]   # Am F C G
    seg = 5.1
    for i in range(int(TOTAL / seg) + 1):
        ch = chords[i % 4]
        add(m, pad([note(n) for n in ch], seg + 1.6, 0.20), i * seg)
        add(m, pad([note(ch[0] - 24)], seg + 1.2, 0.30), i * seg)
    # pulso grave suave
    t = t_arr(int(0.5 * SR))
    thump = np.sin(2 * np.pi * (52 + 40 * np.exp(-t * 18)) * t) * np.exp(-t * 7)
    k = 0.0
    while k < TOTAL:
        add(m, thump, k, 0.16); k += 1.2
    # arpegio tenue
    for i in range(int(TOTAL / seg) + 1):
        ch = chords[i % 4]
        for j in range(8):
            tt = i * seg + j * 0.6
            n = ch[j % 3] + 12
            tn = t_arr(int(0.8 * SR))
            add(m, np.sin(2 * np.pi * note(n) * tn) * np.exp(-tn * 4.5), tt, 0.05)
    # subida final (tensión) y golpe
    tr = t_arr(int(2.8 * SR))
    rise = np.sin(2 * np.pi * (80 + 260 * (tr / 2.8) ** 2) * tr) * (tr / 2.8) ** 2 * 0.5
    add(m, rise, 76.2, 0.2)
    th = t_arr(int(2.5 * SR))
    add(m, np.sin(2 * np.pi * (45 + 60 * np.exp(-th * 8)) * th) * np.exp(-th * 1.4), 78.9, 0.7)
    return m


def whoosh(dur=0.45):
    n = int(dur * SR); x = rng.normal(0, 1, n)
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    # barrido por mezcla de ruido modulado
    t = t_arr(n)
    return x * e * (0.5 + 0.5 * np.sin(2 * np.pi * (3 + 6 * t / dur) * t)) * 0.5


def thump(f0=70, dur=0.6):
    t = t_arr(int(dur * SR))
    return np.sin(2 * np.pi * (f0 + 60 * np.exp(-t * 20)) * t) * np.exp(-t * 6)


def click(dur=0.08):
    n = int(dur * SR); return rng.normal(0, 1, n) * np.exp(-np.linspace(0, 12, n))


def sfx():
    s = np.zeros(N)
    for S in SCENES[1:]:
        add(s, whoosh(), S["t0"] - 0.25, 0.22)
    for tt in (22.96, 35.62, 46.42):
        add(s, thump(60, 0.7), tt, 0.55); add(s, click(), tt, 0.25)
    add(s, thump(90, 0.4), 25.3, 0.6); add(s, click(), 25.3, 0.35)          # golpe del regulador
    for tt in (34.1, 34.5):
        add(s, thump(110, 0.3), tt, 0.4); add(s, click(0.05), tt, 0.4)        # motor pica
    t = t_arr(int(4.2 * SR)); eng = np.sin(2 * np.pi * 58 * t) + 0.5 * np.sin(2 * np.pi * 116 * t) + 0.3 * np.sin(2 * np.pi * 174 * t)
    add(s, eng * env_ar(len(t), 0.4, 0.6) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t)), 27.0, 0.08)  # zumbido de motor
    add(s, whoosh(0.25), 40.5, 0.2)                                           # página del manual
    return s


def main():
    m, s = music(), sfx()
    mix_ms = np.stack([m, s], 1)
    for name, arr in (("music_raw", m), ("sfx_raw", s)):
        a = np.clip(arr, -1, 1)
        with wave.open(str(B / f"{name}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype("<i2").tobytes())
    # música: paso bajo y volumen discreto; sfx: paso bajo suave; voz: centrada. Ducking de la música bajo la voz.
    subprocess.run(["ffmpeg", "-v", "error", "-y",
        "-i", str(B / "voice.wav"), "-i", str(B / "music_raw.wav"), "-i", str(B / "sfx_raw.wav"),
        "-filter_complex",
        "[0:a]asplit=2[v][vsc];"
        "[1:a]lowpass=f=2600,highpass=f=40,volume=0.55,aecho=0.8:0.5:420:0.25[mu];"
        "[mu][vsc]sidechaincompress=threshold=0.015:ratio=7:attack=20:release=450:makeup=1[md];"
        "[2:a]lowpass=f=5000,volume=0.8[sf];"
        "[v][md][sf]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95,"
        f"atrim=0:{TOTAL},afade=t=out:st={TOTAL-1.2}:d=1.2[a]",
        "-map", "[a]", "-ar", "44100", "-ac", "2", str(B / "audio_mix.wav")], check=True)


if __name__ == "__main__":
    main()
