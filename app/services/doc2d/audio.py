"""Procedural audio: cinematic score + synced sound effects (numpy only).

Everything is synthesised locally, so no paid music/SFX service is needed.
"""

from __future__ import annotations

import math
import subprocess
import wave

import numpy as np

SR = 44100


def secs(n):
    return int(round(n * SR))


def note_hz(name):
    names = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7,
             "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
    p, o = name[:-1], int(name[-1])
    midi = 12 * (o + 1) + names[p]
    return 440.0 * 2 ** ((midi - 69) / 12)


_RNG = np.random.default_rng(1234)


def noise(n):
    return _RNG.standard_normal(n).astype(np.float32)


def fft_filter(x, lo=None, hi=None, sr=SR):
    """Zero-phase band filter with soft (1-octave-ish) edges."""
    n = len(x)
    if n == 0:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / sr)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi:
        g *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, n).astype(np.float32)


def env_ad(n, attack, decay_tau):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return (a * np.exp(-np.maximum(t - attack, 0) / decay_tau)).astype(np.float32)


def env_asr(n, attack, release):
    t = np.arange(n) / SR
    dur = n / SR
    e = np.clip(t / max(attack, 1e-4), 0, 1) * np.clip((dur - t) / max(release, 1e-4), 0, 1)
    return (e ** 1.5).astype(np.float32)


# ----------------------------------------------------------- instruments
def pluck(freq, dur, bright=0.5, decay=0.996):
    """Karplus-Strong string (guzheng/pipa-like), block-vectorised."""
    N = max(2, int(SR / freq))
    total = secs(dur)
    buf = fft_filter(noise(N * 4), hi=2000 + 6000 * bright)[:N]
    buf /= np.abs(buf).max() + 1e-6
    out = np.zeros(total + N, np.float32)
    out[:N] = buf
    prev = buf
    pos = N
    while pos < total:
        shifted = np.concatenate(([prev[-1]], prev[:-1]))
        blk = decay * 0.5 * (prev + shifted)
        m = min(N, total + N - pos)
        out[pos : pos + m] = blk[:m]
        prev = blk
        pos += N
    y = out[:total]
    y *= env_ad(total, 0.002, dur * 0.45)
    return y


def taiko(dur=1.2, pitch=70.0, gain=1.0):
    n = secs(dur)
    t = np.arange(n) / SR
    f = pitch * (1 + 1.6 * np.exp(-t / 0.03))
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.35)
    skin = fft_filter(noise(n), 80, 900) * np.exp(-t / 0.05) * 0.6
    return (gain * (body + skin)).astype(np.float32)


def saw(freq, n, detune=0.0):
    t = np.arange(n) / SR
    f = freq * (1 + detune)
    return (2 * ((t * f) % 1.0) - 1).astype(np.float32)


def pad(freqs, dur, cutoff=1800, attack=1.2, release=1.5):
    n = secs(dur)
    y = np.zeros(n, np.float32)
    for f in freqs:
        for d in (-0.004, 0.0, 0.005):
            y += saw(f, n, d) * 0.33
    y = fft_filter(y, 60, cutoff)
    t = np.arange(n) / SR
    y *= 1 + 0.08 * np.sin(2 * np.pi * 0.25 * t)
    return y * env_asr(n, attack, release) / max(1, len(freqs))


def flute(freq, dur, gain=1.0):
    """Bamboo-flute (dizi-like): sine + harmonics, vibrato and breath."""
    n = secs(dur)
    t = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / 0.4, 0, 1)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    y = np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    breath = fft_filter(noise(n), freq * 0.8, freq * 4) * 0.12
    return (gain * (y + breath) * env_asr(n, 0.08, min(0.4, dur * 0.4))).astype(np.float32)


def reverb(x, seconds=2.6, mix=0.3, seed=0):
    """Stereo convolution reverb with a synthetic decaying-noise IR."""
    rng = np.random.default_rng(seed)
    n = secs(seconds)
    t = np.arange(n) / SR
    outs = []
    for ch in range(2):
        ir = rng.standard_normal(n).astype(np.float32) * np.exp(-t / (seconds / 6.5))
        ir = fft_filter(ir, 120, 7000)
        ir[: secs(0.012)] = 0
        ir /= np.sqrt((ir ** 2).sum()) + 1e-9
        L = len(x) + n
        nfft = 1 << (L - 1).bit_length()
        y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[: len(x)]
        outs.append(y.astype(np.float32))
    dry = np.stack([x, x], 1)
    wet = np.stack(outs, 1)
    return dry * (1 - mix) + wet * mix * 2.2


# ----------------------------------------------------------------- SFX
def sfx(kind, gain=1.0):
    g = gain
    if kind == "step":
        n = secs(0.12)
        t = np.arange(n) / SR
        y = fft_filter(noise(n), 60, 1400) * np.exp(-t / 0.025) * 0.5
        y += np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.03) * 0.5
    elif kind == "pick":
        n = secs(0.35)
        t = np.arange(n) / SR
        y = fft_filter(noise(n), 1500, 9000) * np.exp(-t / 0.012) * 0.8
        y += (np.sin(2 * np.pi * 2350 * t) + 0.5 * np.sin(2 * np.pi * 3710 * t)) * np.exp(-t / 0.06) * 0.35
        y += np.sin(2 * np.pi * 110 * t) * np.exp(-t / 0.05) * 0.6
    elif kind == "dirt":
        n = secs(0.5)
        t = np.arange(n) / SR
        grains = (noise(n) * (np.random.default_rng(5).random(n) > 0.985)).astype(np.float32)
        y = fft_filter(grains * 6 + noise(n) * 0.3, 300, 3500) * np.exp(-t / 0.15) * 0.5
    elif kind == "creak":
        n = secs(0.45)
        t = np.arange(n) / SR
        f = 260 + 80 * np.sin(2 * np.pi * 3 * t) + 30 * np.sin(2 * np.pi * 37 * t)
        ph = 2 * np.pi * np.cumsum(f) / SR
        y = fft_filter((2 * ((ph / (2 * np.pi)) % 1) - 1).astype(np.float32), 200, 2500)
        y *= env_asr(n, 0.08, 0.15) * 0.18
    elif kind in ("thud_far", "ram"):
        n = secs(0.5)
        t = np.arange(n) / SR
        f = 58 * (1 + 0.8 * np.exp(-t / 0.02))
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)
        y += fft_filter(noise(n), 60, 700) * np.exp(-t / 0.04) * 0.7
        if kind == "thud_far":
            y = fft_filter(y.astype(np.float32), 40, 400) * 0.6
    elif kind == "pour":
        n = secs(0.9)
        t = np.arange(n) / SR
        grains = (noise(n) * (np.random.default_rng(9).random(n) > 0.97)).astype(np.float32)
        y = fft_filter(grains * 4 + noise(n) * 0.5, 250, 4000) * env_asr(n, 0.05, 0.35) * 0.45
    elif kind in ("brick", "stone"):
        n = secs(0.18)
        t = np.arange(n) / SR
        f1, f2 = (980, 1510) if kind == "brick" else (420, 690)
        y = (np.sin(2 * np.pi * f1 * t) + 0.6 * np.sin(2 * np.pi * f2 * t)) * np.exp(-t / 0.018) * 0.4
        y += fft_filter(noise(n), 600, 6000) * np.exp(-t / 0.008) * 0.5
        y += np.sin(2 * np.pi * 130 * t) * np.exp(-t / 0.03) * 0.4
    elif kind == "whoosh":
        n = secs(0.8)
        t = np.arange(n) / SR
        lo = fft_filter(noise(n), 150, 900)
        hi = fft_filter(noise(n), 900, 5000)
        k = t / t[-1]
        y = (lo * (1 - k) + hi * k) * np.sin(np.pi * k) ** 2 * 0.7
    elif kind == "ignite":
        n = secs(2.4)
        t = np.arange(n) / SR
        wh = fft_filter(noise(n), 200, 2500) * np.exp(-t / 0.35) * np.clip(t / 0.08, 0, 1) * 0.8
        rng = np.random.default_rng(int(g * 1000))
        cr = np.zeros(n, np.float32)
        for c in rng.integers(0, n - 800, 70):
            cr[c : c + 400] += rng.standard_normal(400).astype(np.float32) * np.exp(-np.arange(400) / 60)
        cr = fft_filter(cr, 1200, 9000) * 0.5 * np.clip(t / 0.3, 0, 1) * np.exp(-t / 1.6)
        y = wh + cr
    elif kind == "drum":
        y = taiko(1.4, 62, 0.9)
    elif kind == "wind_gust":
        n = secs(3.0)
        y = fft_filter(noise(n), 200, 1200) * env_asr(n, 1.0, 1.6) * 0.35
    elif kind == "boom":
        n = secs(3.0)
        t = np.arange(n) / SR
        y = np.sin(2 * np.pi * np.cumsum(45 * (1 + np.exp(-t / 0.05))) / SR) * np.exp(-t / 0.9)
        y += fft_filter(noise(n), 30, 300) * np.exp(-t / 0.3) * 0.6
    elif kind == "riser":
        n = secs(1.6)
        t = np.arange(n) / SR
        k = t / t[-1]
        y = fft_filter(noise(n), 800, 9000) * k ** 2.5 * 0.35
    else:
        raise ValueError(kind)
    return (np.asarray(y, np.float32) * g)


def place(buf, y, t, gain=1.0, pan=0.0):
    """Mix mono ``y`` into stereo ``buf`` at time t."""
    i = secs(t)
    if i >= len(buf) or i + len(y) <= 0:
        return
    if i < 0:
        y = y[-i:]
        i = 0
    m = min(len(y), len(buf) - i)
    l = math.cos((pan + 1) * math.pi / 4)
    r = math.sin((pan + 1) * math.pi / 4)
    buf[i : i + m, 0] += y[:m] * gain * l * 1.414
    buf[i : i + m, 1] += y[:m] * gain * r * 1.414


def ambience_wind(n, level=1.0, seed=3):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n).astype(np.float32)
    y = fft_filter(x, 120, 900)
    t = np.arange(n) / SR
    mod = 0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t) * np.sin(2 * np.pi * 0.047 * t + 1.0)
    return y * mod * level


def envelope_follow(x, win=0.08):
    """Smoothed amplitude envelope of a mono signal (0..1)."""
    k = secs(win)
    a = np.abs(x)
    c = np.cumsum(np.concatenate(([0.0], a)))
    e = (c[k:] - c[:-k]) / k
    e = np.concatenate((e, np.full(len(a) - len(e), e[-1] if len(e) else 0)))
    e = e / (e.max() + 1e-9)
    # release smoothing
    k2 = secs(0.25)
    c2 = np.cumsum(np.concatenate(([0.0], e)))
    e2 = (c2[k2:] - c2[:-k2]) / k2
    e2 = np.concatenate((np.full(len(e) - len(e2), e2[0]), e2))
    return np.maximum(e, e2).astype(np.float32)


def load_audio(path):
    """Decode any audio file to mono float32 at SR via ffmpeg."""
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(out, np.float32).copy()


def write_wav(path, stereo):
    pk = np.abs(stereo).max()
    if pk > 0.99:
        stereo = stereo / pk * 0.99
    data = (stereo * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
