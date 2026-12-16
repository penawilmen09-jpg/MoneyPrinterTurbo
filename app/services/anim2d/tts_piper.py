"""Síntesis de voz local con Piper TTS + análisis para sincronía labial.

Cada frase se sintetiza por separado (control del ritmo cómico), se le aplica
un ajuste de tono/tempo con FFmpeg (rubberband) y se analiza: envolvente de
energía y línea de tiempo de fonemas -> visemas.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import wave
from dataclasses import dataclass, field

import numpy as np

SR = 22050

# visema -> (abertura, ancho, redondez, dientes, lengua)
VISEMES = {
    "REST": (0.0, 1.0, 0.0, 0.0, 0.0),
    "M": (0.0, 0.95, 0.0, 0.0, 0.0),
    "A": (1.0, 1.05, 0.0, 0.35, 0.3),
    "E": (0.55, 1.28, 0.0, 0.75, 0.2),
    "I": (0.32, 1.35, 0.0, 0.9, 0.1),
    "O": (0.75, 0.62, 0.95, 0.0, 0.2),
    "U": (0.38, 0.5, 1.0, 0.0, 0.0),
    "F": (0.18, 1.05, 0.0, 1.0, 0.0),
    "T": (0.3, 1.18, 0.0, 0.85, 0.8),
    "C": (0.34, 1.05, 0.25, 0.4, 0.3),
    "SH": (0.3, 0.8, 0.7, 0.5, 0.0),
}

PH2V = {}
for ch in "aɑæ":
    PH2V[ch] = "A"
for ch in "eɛ":
    PH2V[ch] = "E"
for ch in "iɪj":
    PH2V[ch] = "I"
for ch in "oɔ":
    PH2V[ch] = "O"
for ch in "uʊw":
    PH2V[ch] = "U"
for ch in "mbp":
    PH2V[ch] = "M"
for ch in "fv":
    PH2V[ch] = "F"
for ch in "tdðθszlnɾrɲʎ":
    PH2V[ch] = "T"
for ch in "kgɣxŋβʝ":
    PH2V[ch] = "C"
for ch in "ʃʧ":
    PH2V[ch] = "SH"

VOWELS = set("aɑæeɛiɪoɔuʊ")


@dataclass
class Phrase:
    text: str
    audio: np.ndarray  # float32 mono @ SR, ya recortado
    start: float = 0.0  # inicio absoluto en la escena (s)
    speech_t0: float = 0.0  # inicio de habla dentro del audio
    speech_t1: float = 0.0
    phonemes: list = field(default_factory=list)  # [(t_abs, t_abs_end, viseme, stress, ph)]
    words: list = field(default_factory=list)  # [(word, t0_abs, t1_abs)]


def _rubberband(audio: np.ndarray, pitch_st: float, tempo: float) -> np.ndarray:
    if abs(pitch_st) < 0.01 and abs(tempo - 1) < 0.005:
        return audio
    with tempfile.TemporaryDirectory() as td:
        a, b = os.path.join(td, "a.wav"), os.path.join(td, "b.wav")
        with wave.open(a, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
        ratio = 2 ** (pitch_st / 12.0)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-af",
             f"rubberband=pitch={ratio:.5f}:tempo={tempo:.5f}:formant=preserved", b],
            check=True,
        )
        with wave.open(b, "rb") as w:
            raw = w.readframes(w.getnframes())
        return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def envelope(audio: np.ndarray, hop: float = 0.01, win: float = 0.025):
    n = int(win * SR)
    h = int(hop * SR)
    if len(audio) < n:
        return np.zeros(1), hop
    frames = np.lib.stride_tricks.sliding_window_view(audio, n)[::h]
    rms = np.sqrt((frames ** 2).mean(axis=1))
    return rms, hop


def _viseme_for(ph: str) -> str:
    return PH2V.get(ph[-1] if ph else "", "C")


def phrase_timeline(voice, text: str, audio: np.ndarray):
    """Devuelve (t0, t1, fonemas[(ta, tb, visema, estres)], palabras[(w, ta, tb)])."""
    rms, hop = envelope(audio)
    thr = max(rms.max() * 0.06, 1e-4)
    idx = np.where(rms > thr)[0]
    t0 = idx[0] * hop if len(idx) else 0.0
    t1 = (idx[-1] + 1) * hop if len(idx) else len(audio) / SR

    sentences = voice.phonemize(text)
    seq = []
    for sent in sentences:
        stress = False
        for ph in sent:
            if ph in "ˈ":
                stress = True
                continue
            if ph in "ˌ":
                continue
            if ph in ",.;:!?¡¿…—-\"“”":
                continue
            if ph == " ":
                seq.append((" ", False))
                continue
            seq.append((ph, stress and ph in VOWELS))
            if ph in VOWELS:
                stress = False
    weights = []
    for ph, st in seq:
        if ph == " ":
            weights.append(0.25)
        elif ph in VOWELS:
            weights.append(1.55 if st else 1.0)
        elif ph in "mbpdtkgʧ":
            weights.append(0.55)
        else:
            weights.append(0.7)
    weights = np.array(weights)
    cum = np.concatenate([[0], np.cumsum(weights)])
    tot = cum[-1]
    span = t1 - t0
    phones = []
    for i, (ph, st) in enumerate(seq):
        a = t0 + span * cum[i] / tot
        b = t0 + span * cum[i + 1] / tot
        v = "REST" if ph == " " else _viseme_for(ph)
        phones.append((a, b, v, st))

    # palabras (para subtítulos): proporcional a letras
    ws = text.replace("…", " ").split()
    lens = np.array([max(1, len([c for c in w if c.isalnum()])) + 1.0 for w in ws])
    wc = np.concatenate([[0], np.cumsum(lens)])
    words = [(w, t0 + span * wc[i] / wc[-1], t0 + span * wc[i + 1] / wc[-1]) for i, w in enumerate(ws)]
    return t0, t1, phones, words


class Speaker:
    def __init__(self, model_path: str):
        from piper import PiperVoice  # type: ignore

        self.voice = PiperVoice.load(model_path)
        self.sr = self.voice.config.sample_rate
        assert self.sr == SR

    def say(self, text, length=0.9, noise=0.667, noise_w=0.8, pitch=0.0, tempo=1.0, gain=1.0):
        from piper import SynthesisConfig  # type: ignore

        cfg = SynthesisConfig(length_scale=length, noise_scale=noise, noise_w_scale=noise_w)
        chunks = [c.audio_float_array for c in self.voice.synthesize(text, cfg)]
        a = np.concatenate(chunks).astype(np.float32)
        a = _rubberband(a, pitch, tempo)
        # recorta silencios de borde dejando 40ms
        rms, hop = envelope(a)
        thr = max(rms.max() * 0.05, 1e-4)
        idx = np.where(rms > thr)[0]
        if len(idx):
            s = max(0, int(idx[0] * hop * SR) - int(0.04 * SR))
            e = min(len(a), int((idx[-1] + 1) * hop * SR) + int(0.06 * SR))
            a = a[s:e]
        peak = np.abs(a).max()
        a = a / peak * 0.9 * gain if peak > 0 else a
        t0, t1, ph, words = phrase_timeline(self.voice, text, a)
        return a, t0, t1, ph, words
