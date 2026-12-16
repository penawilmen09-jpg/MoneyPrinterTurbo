"""Guion v2 (video único con gancho): ElevenLabs + línea de tiempo continua."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .tts_eleven import OUT_SR, ElevenSpeaker
from .tts_piper import SR, Phrase

# (id, subtítulo con *clave*, pausa previa en s)
PHRASES = [
    ("hook", "¡*Espera*, no pases de largo!", 0.25),
    ("hola", "¡Hola a todos los seguidores de *King Drama*!", 0.30),
    ("hoy", "Hoy quiero tomarme unos segundos", 0.20),
    ("gracias", "para agradecerles por todo el *cariño* y el *apoyo* que nos brindan.", 0.06),
    ("sabemos", "Sabemos que muchas páginas solamente suben la *primera parte*", 1.00),
    ("intriga", "y los dejan con la *intriga*.", 0.16),
    ("aqui", "Aquí siempre les traemos *todos los capítulos*", 0.55),
    ("final", "hasta el *final*.", 0.14),
    ("dramas", "Cada día subimos *dramas nuevos*: historias de *amor*, *venganza* y mucho *misterio*.", 0.75),
    ("coment", "Y cuéntennos en los *comentarios* cuál es su *drama favorito*, porque los leemos *todos*.", 0.55),
    ("sigue", "No olviden *seguir la página* y activar las *notificaciones*, para ser los *primeros* en enterarse.", 0.55),
    ("porEso", "Por eso, les pido *de corazón*", 1.00),
    ("megusta", "que nos apoyen dando *me gusta*", 0.12),
    ("videos", "y compartiendo nuestros *videos*.", 0.06),
    ("familia", "¡Gracias por ser parte de la *familia King Drama*!", 0.55),
]
TAIL = 4.4  # despedida tras la última palabra


@dataclass
class Film:
    phrases: list = field(default_factory=list)
    names: dict = field(default_factory=dict)
    voice: np.ndarray = None  # mono @44100
    length: float = 0.0
    end: float = 0.0


def build_film(piper_voice, cache_dir: Path) -> Film:
    sp = ElevenSpeaker(piper_voice, cache_dir)
    texts = [s.replace("*", "") for _, s, _ in PHRASES]
    f = Film()
    parts = []
    t = 0.4
    for i, (name, sub, gap) in enumerate(PHRASES):
        text = texts[i]
        a22, a44, s0, s1, ph, words = sp.say(text, prev=texts[i - 1] if i else "", nxt=texts[i + 1] if i + 1 < len(texts) else "")
        t += gap
        P = Phrase(text=text, audio=a22, start=t, speech_t0=s0, speech_t1=s1)
        P.phonemes = [(t + x, t + y, v, st) for (x, y, v, st) in ph]
        P.words = [(w, t + x, t + y) for (w, x, y) in words]
        P.sub, P.name = sub, name
        f.phrases.append(P)
        f.names[name] = (t + s0, t + s1)
        parts.append((t, a44))
        t += len(a22) / SR
    f.end = t
    f.length = float(np.ceil((t + TAIL) * 30) / 30)
    v = np.zeros(int(f.length * OUT_SR) + OUT_SR, dtype=np.float32)
    for ts, a in parts:
        i0 = int(round(ts * OUT_SR))
        v[i0:i0 + len(a)] += a
    f.voice = v[: int(f.length * OUT_SR)]
    return f
