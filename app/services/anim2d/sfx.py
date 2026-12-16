"""Efectos de sonido cómicos y música de fondo, sintetizados 100 % con numpy.

Sin muestras externas ni bancos de recursos: todo se genera en código.
"""

from __future__ import annotations

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(d * SR)) / SR


def env_exp(n, decay):
    return np.exp(-np.arange(n) / (decay * SR))


def fade(x, a=0.003, b=0.01):
    n = len(x)
    ia, ib = int(a * SR), int(b * SR)
    if ia:
        x[:ia] *= np.linspace(0, 1, ia)
    if ib:
        x[-ib:] *= np.linspace(1, 0, ib)
    return x


def lowpass(x, fc):
    # filtro de un polo (suficiente para dar cuerpo)
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def lp_fast(x, fc):
    from scipy.signal import butter, lfilter

    b, a = butter(2, fc / (SR / 2))
    return lfilter(b, a, x)


def bp_fast(x, lo, hi):
    from scipy.signal import butter, lfilter

    b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], btype="band")
    return lfilter(b, a, x)


def saw(freq, n, phase=0.0):
    if np.isscalar(freq):
        freq = np.full(n, freq)
    ph = (np.cumsum(freq) / SR + phase) % 1.0
    return 2 * ph - 1


def tone(freq, d, harmonics=(1.0,), decay=None):
    n = int(d * SR)
    if np.isscalar(freq):
        freq = np.full(n, float(freq))
    ph = np.cumsum(freq) / SR
    y = sum(h * np.sin(2 * np.pi * (k + 1) * ph) for k, h in enumerate(harmonics))
    if decay:
        y = y * env_exp(n, decay)
    return y


# ---------------------------------------------------------------- efectos
def clink():
    d = 0.5
    n = int(d * SR)
    t = t_(d)
    y = np.zeros(n)
    for f0, a, dec in ((2350, 1.0, 0.09), (3720, 0.7, 0.07), (5180, 0.5, 0.05), (6830, 0.3, 0.04)):
        y += a * np.sin(2 * np.pi * f0 * t) * env_exp(n, dec)
    y += 0.5 * rng.standard_normal(n) * env_exp(n, 0.004)
    return fade(y / np.abs(y).max() * 0.8)


def sip():
    d = 0.7
    n = int(d * SR)
    t = t_(d)
    nz = bp_fast(rng.standard_normal(n), 500, 2600)
    am = (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t)) * np.sin(np.pi * t / d) ** 1.5
    return fade(nz * am / np.abs(nz).max() * 0.5)


def whoosh(d=0.45, up=True):
    n = int(d * SR)
    nz = rng.standard_normal(n)
    out = np.zeros(n)
    steps = 12
    for i in range(steps):
        a, b = int(i * n / steps), int((i + 1) * n / steps)
        c = 400 + (i / steps if up else 1 - i / steps) * 4200
        out[a:b] = bp_fast(nz, c * 0.7, c * 1.3)[a:b]
    e = np.sin(np.pi * np.arange(n) / n) ** 1.4
    return fade(out * e / (np.abs(out).max() + 1e-9) * 0.8)


def pop(pitch=1.0):
    d = 0.14
    n = int(d * SR)
    f = np.linspace(260, 980, n) * pitch
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.045)
    return fade(y * 0.9)


def boing(d=0.6):
    n = int(d * SR)
    t = t_(d)
    f = 180 + 520 * np.exp(-t * 7) * (1 + 0.35 * np.sin(2 * np.pi * 14 * t))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.28)
    y += 0.3 * np.sin(2 * np.pi * np.cumsum(f * 2) / SR) * env_exp(n, 0.15)
    return fade(y * 0.8)


def thud():
    d = 0.5
    n = int(d * SR)
    t = t_(d)
    f = 90 * np.exp(-t * 6) + 42
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.16)
    y += 0.5 * lp_fast(rng.standard_normal(n), 900) * env_exp(n, 0.03)
    return fade(y / np.abs(y).max() * 0.95)


def sting(d=1.3):
    """Acorde dramático ('¡dun dun DUUN!') con metales sintéticos."""
    n = int(d * SR)
    y = np.zeros(n)

    def hit(t0, freqs, dur, amp):
        m = int(dur * SR)
        seg = np.zeros(m)
        for fq in freqs:
            seg += saw(fq, m) + 0.6 * saw(fq * 1.004, m)
        seg = lp_fast(seg, 1800)
        e = np.minimum(1, np.arange(m) / (0.012 * SR)) * env_exp(m, dur * 0.45)
        a = int(t0 * SR)
        y[a:a + m] += (seg * e * amp)[: n - a]

    hit(0.0, (110, 164.8), 0.28, 0.5)
    hit(0.26, (103.8, 155.6), 0.28, 0.55)
    hit(0.52, (98, 146.8, 196), 0.75, 0.75)
    return fade(y / np.abs(y).max() * 0.85, 0.002, 0.05)


def sad_trombone():
    notes = [(233.1, 0.42), (220.0, 0.42), (207.7, 0.42), (196.0, 0.95)]
    out = []
    for i, (fq, d) in enumerate(notes):
        n = int(d * SR)
        t = t_(d)
        vib = 1 + (0.02 * np.sin(2 * np.pi * 5.5 * t) if i == 3 else 0)
        slide = np.ones(n)
        if i == 3:
            slide = 1 - 0.07 * (t / d) ** 2
        f = fq * vib * slide
        s = saw(f, n) + 0.5 * saw(f * 1.006, n)
        lo, hi = lp_fast(s, 500), lp_fast(s, 1500)
        s = lo + (hi - lo) * (0.5 + 0.5 * np.sin(np.pi * t / d))  # efecto 'wah'
        e = np.minimum(1, np.arange(n) / (0.04 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.06 * SR))
        out.append(s * e)
    y = np.concatenate(out)
    return fade(y / np.abs(y).max() * 0.7)


def sparkle(d=1.0, base=1046.5):
    n = int(d * SR)
    y = np.zeros(n)
    for i, r in enumerate((1, 1.25, 1.5, 2, 2.5, 3)):
        a = int(i * 0.075 * SR)
        m = n - a
        tt = np.arange(m) / SR
        y[a:] += (np.sin(2 * np.pi * base * r * tt) + 0.4 * np.sin(2 * np.pi * base * r * 2.01 * tt)) * np.exp(-tt * 7) * 0.5
    return fade(y / np.abs(y).max() * 0.6)


def ding(f0=1568):
    d = 0.7
    n = int(d * SR)
    t = t_(d)
    y = np.sin(2 * np.pi * f0 * t) * env_exp(n, 0.25) + 0.4 * np.sin(2 * np.pi * f0 * 2.76 * t) * env_exp(n, 0.1)
    return fade(y * 0.7)


def squeak(f0=1400):
    d = 0.18
    n = int(d * SR)
    f = np.linspace(f0, f0 * 1.7, n)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * np.arange(n) / n)
    return fade(y * 0.6)


def mwah():
    d = 0.22
    n = int(d * SR)
    nz = bp_fast(rng.standard_normal(n), 900, 3000) * env_exp(n, 0.03)
    t = t_(d)
    f = 520 + 700 * np.exp(-t * 14)
    y = nz * 0.8 + np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.06) * 0.7
    return fade(y / np.abs(y).max() * 0.7)


def rimshot():
    out = np.zeros(int(1.2 * SR))

    def snare(t0):
        n = int(0.16 * SR)
        a = int(t0 * SR)
        nz = bp_fast(rng.standard_normal(n), 1200, 7000) * env_exp(n, 0.04)
        body = np.sin(2 * np.pi * 190 * t_(0.16)) * env_exp(n, 0.04)
        out[a:a + n] += (nz + body * 0.7) * 0.8

    snare(0.0)
    snare(0.17)
    n = int(0.7 * SR)
    a = int(0.4 * SR)
    cym = bp_fast(rng.standard_normal(n), 5000, 14000) * env_exp(n, 0.25)
    out[a:a + n] += cym * 0.7
    return fade(out / np.abs(out).max() * 0.7)


def cry_wail(d=1.2):
    """Llanto cómico agudo (vibrato + formantes) — capa extra para el mini yo."""
    n = int(d * SR)
    t = t_(d)
    f = 520 + 140 * np.sin(2 * np.pi * 6.5 * t) - 120 * (t / d)
    s = saw(f, n)
    y = bp_fast(s, 600, 1200) + 0.6 * bp_fast(s, 2200, 3200)
    am = 0.55 + 0.45 * np.sin(2 * np.pi * 3.2 * t) ** 2
    e = np.minimum(1, np.arange(n) / (0.05 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.12 * SR))
    return fade(y * am * e / np.abs(y).max() * 0.5)


# ---------------------------------------------------------------- música
NOTE = {n: 440 * 2 ** ((m - 69) / 12) for n, m in {
    "C3": 48, "D3": 50, "E3": 52, "F3": 53, "G3": 55, "A3": 57, "B3": 59,
    "C4": 60, "D4": 62, "E4": 64, "F4": 65, "G4": 67, "A4": 69, "B4": 71,
    "C5": 72, "D5": 74, "E5": 76, "F5": 77, "G5": 79, "A5": 81, "C6": 84,
}.items()}


def marimba(fq, d=0.3):
    n = int(d * SR)
    t = t_(d)
    y = np.sin(2 * np.pi * fq * t) * env_exp(n, 0.16) + 0.35 * np.sin(2 * np.pi * fq * 4 * t) * env_exp(n, 0.04)
    return y * np.minimum(1, np.arange(n) / (0.004 * SR))


def pluck_bass(fq, d=0.3):
    n = int(d * SR)
    t = t_(d)
    y = np.sin(2 * np.pi * fq * t) + 0.5 * np.sin(2 * np.pi * fq * 2 * t) * env_exp(n, 0.1)
    return y * env_exp(n, 0.14) * np.minimum(1, np.arange(n) / (0.003 * SR))


def music(duration=30.0, bpm=118):
    n = int(duration * SR)
    y = np.zeros(n)
    beat = 60.0 / bpm
    prog = [("C3", ["C4", "E4", "G4"]), ("A3", ["A3", "C4", "E4"]), ("F3", ["F3", "A3", "C4"]), ("G3", ["G3", "B3", "D4"])]
    mel = [
        # compás a compás (8 corcheas por compás de 4/4)
        ["E5", None, "G5", "E5", "D5", None, "C5", None],
        ["C5", "E5", None, "A4", "C5", None, "E5", None],
        ["A4", None, "C5", "A4", "G4", None, "F4", None],
        ["G4", "B4", "D5", None, "G5", None, "D5", None],
    ]
    bars = int(duration / (4 * beat)) + 1
    for b in range(bars):
        root, chord = prog[b % 4]
        t0 = b * 4 * beat
        # bajo pizzicato: raíz, quinta, raíz, quinta
        for k, mult in enumerate((1, 1.5, 1, 1.5)):
            a = int((t0 + k * beat) * SR)
            if a >= n:
                continue
            s = pluck_bass(NOTE[root] * mult / 2 * (1 if k % 2 == 0 else 1), 0.34)
            m = min(len(s), n - a)
            y[a:a + m] += s[:m] * 0.55
        # acordes en contratiempo (staccato)
        for k in range(4):
            a = int((t0 + k * beat + beat / 2) * SR)
            if a >= n:
                continue
            for nt in chord:
                s = marimba(NOTE[nt], 0.16) * 0.12
                m = min(len(s), n - a)
                y[a:a + m] += s[:m]
        # melodía
        for k, nt in enumerate(mel[b % 4]):
            if nt is None:
                continue
            a = int((t0 + k * beat / 2) * SR)
            if a >= n:
                continue
            s = marimba(NOTE[nt], 0.28) * 0.30
            m = min(len(s), n - a)
            y[a:a + m] += s[:m]
        # percusión suave: hi-hat en corcheas y bloque de madera en 2 y 4
        for k in range(8):
            a = int((t0 + k * beat / 2) * SR)
            if a >= n:
                continue
            m = int(0.04 * SR)
            hh = bp_fast(rng.standard_normal(m), 6000, 12000) * env_exp(m, 0.012) * (0.10 if k % 2 == 0 else 0.06)
            mm = min(m, n - a)
            y[a:a + mm] += hh[:mm]
        for k in (1, 3):
            a = int((t0 + k * beat) * SR)
            if a >= n:
                continue
            m = int(0.07 * SR)
            wb = np.sin(2 * np.pi * 900 * t_(0.07)) * env_exp(m, 0.02) * 0.22
            mm = min(m, n - a)
            y[a:a + mm] += wb[:mm]
    # eco suave
    d1 = int(0.3 * SR)
    y[d1:] += 0.22 * y[:-d1]
    fade_n = int(1.2 * SR)
    y[-fade_n:] *= np.linspace(1, 0, fade_n)
    return y / np.abs(y).max() * 0.8


def place(track, clip, t, gain=1.0):
    a = int(t * SR)
    if a >= len(track) or a < 0:
        return
    m = min(len(clip), len(track) - a)
    track[a:a + m] += clip[:m] * gain


def piano(fq, d=1.6):
    n = int(d * SR)
    t = t_(d)
    y = (np.sin(2 * np.pi * fq * t) + 0.45 * np.sin(2 * np.pi * fq * 2.001 * t) * np.exp(-t * 3)
         + 0.2 * np.sin(2 * np.pi * fq * 3.002 * t) * np.exp(-t * 5)) * np.exp(-t * 1.9)
    return y * np.minimum(1, np.arange(n) / (0.006 * SR))


def strings_pad(freqs, d):
    n = int(d * SR)
    y = np.zeros(n)
    for fq in freqs:
        for det in (0.996, 1.0, 1.004):
            y += saw(fq * det, n)
    y = lp_fast(y, 1400) / (len(freqs) * 3)
    e = np.minimum(1, np.arange(n) / (0.9 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.9 * SR))
    return y * e


def music_romantic(duration=36.0, bpm=68):
    """Piano arpegiado + cuerdas suaves, progresión romántica C–G/B–Am–F."""
    n = int(duration * SR)
    y = np.zeros(n)
    beat = 60.0 / bpm
    bar = 4 * beat
    N = NOTE
    prog = [("C3", ["C4", "E4", "G4", "C5"], ["C3", "G3", "C4"]),
            ("B2" if "B2" in N else "G3", ["B3", "D4", "G4", "B4"], ["G3", "B3", "D4"]),
            ("A3", ["A3", "C4", "E4", "A4"], ["A3", "C4", "E4"]),
            ("F3", ["A3", "C4", "F4", "A4"], ["F3", "A3", "C4"])]
    mel = [["E5", None, "G5", None, "E5", "D5", None, None], ["D5", None, "B4", None, "D5", None, "G5", None],
           ["C5", None, "E5", None, "A5", "G5", None, None], ["A5", None, "F5", None, "E5", None, "C5", None]]
    bars = int(duration / bar) + 1
    for b in range(bars):
        root, arp, padn = prog[b % 4]
        t0 = b * bar
        a = int(t0 * SR)
        if a >= n:
            break
        s = strings_pad([N[x] for x in padn], bar + 0.8) * 0.5
        m = min(len(s), n - a)
        y[a:a + m] += s[:m]
        s = piano(N[root] / 2, 2.8) * 0.5
        m = min(len(s), n - a)
        y[a:a + m] += s[:m]
        for k in range(8):
            a2 = int((t0 + k * beat / 2) * SR)
            if a2 >= n:
                break
            s = piano(N[arp[[0, 1, 2, 3, 2, 1, 2, 3][k]]], 1.3) * 0.26
            m = min(len(s), n - a2)
            y[a2:a2 + m] += s[:m]
        if b >= 1:
            for k, nt in enumerate(mel[b % 4]):
                if nt is None:
                    continue
                a2 = int((t0 + k * beat / 2) * SR)
                if a2 >= n:
                    break
                s = piano(N[nt], 1.6) * 0.30
                m = min(len(s), n - a2)
                y[a2:a2 + m] += s[:m]
    d1 = int(0.42 * SR)
    y[d1:] += 0.3 * y[:-d1]
    d2 = int(0.77 * SR)
    y[d2:] += 0.18 * y[:-d2]
    fi = int(1.5 * SR)
    y[:fi] *= np.linspace(0, 1, fi)
    fo = int(2.5 * SR)
    y[-fo:] *= np.linspace(1, 0, fo)
    return y / np.abs(y).max() * 0.8
