"""Guion de KING DRAMA: frases, parámetros de voz y tiempos por escena."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .tts_piper import SR, Phrase, Speaker

FPS = 30
SCENE_LEN = 10.0

# (id, texto con *palabras clave* para subtítulos, hueco previo (s), params de voz)
SCRIPT = {
    1: dict(
        start=1.72,
        phrases=[
            ("hola", "¡Hola, seguidores de *King Drama*!", 0.0, dict(length=0.82, pitch=2.2, tempo=1.10)),
            ("hablar", "Tenemos que *hablar*…", 0.12, dict(length=0.95, pitch=1.2, tempo=1.05)),
            ("como", "¿Cómo es posible que ustedes vean *cuarenta capítulos* seguidos", 0.38, dict(length=0.80, pitch=3.0, tempo=1.16)),
            ("gusta", "y no me dejen ni un *me gusta*?", 0.05, dict(length=0.84, pitch=2.4, tempo=1.12)),
        ],
    ),
    2: dict(
        start=1.15,
        phrases=[
            ("otras", "En otras páginas les suben una *sola parte*", 0.0, dict(length=0.84, pitch=2.0, tempo=1.08)),
            ("papa", "y desaparecen como el *papá del protagonista*.", 0.12, dict(length=0.88, pitch=1.6, tempo=1.05)),
            ("aqui", "¡Aquí les subimos hasta el *último capítulo*!", 0.32, dict(length=0.82, pitch=3.0, tempo=1.08)),
        ],
    ),
    3: dict(
        start=1.65,
        phrases=[
            ("asique", "Así que denle *me gusta* y *compartan* los videos.", 0.0, dict(length=0.84, pitch=2.2, tempo=1.08)),
            ("millo", "¡Que yo seré *millonario* en las novelas,", 0.14, dict(length=0.86, pitch=2.0, tempo=1.06)),
            ("apoyo", "pero en *Facebook* necesito su *apoyo*!", 0.06, dict(length=0.94, pitch=2.6, tempo=1.0)),
            ("risa", "¡*Ja, ja, ja, ja*!", 0.22, dict(length=0.9, pitch=3.5, tempo=1.28)),
        ],
    ),
}


@dataclass
class SceneData:
    sid: int
    phrases: list = field(default_factory=list)
    names: dict = field(default_factory=dict)  # nombre -> (t0, t1) de habla absolutos
    voice: np.ndarray = None  # mono @SR (22050), longitud = escena

    def t0(self, n):
        return self.names[n][0]

    def t1(self, n):
        return self.names[n][1]


def build_scene(sp: Speaker, sid: int) -> SceneData:
    cfg = SCRIPT[sid]
    sd = SceneData(sid)
    voice = np.zeros(int(SCENE_LEN * SR), dtype=np.float32)
    t = cfg["start"]
    for name, sub, gap, vp in cfg["phrases"]:
        text = sub.replace("*", "")
        a, s0, s1, ph, words = sp.say(text, **vp)
        t += gap
        i0 = int(round(t * SR))
        n = min(len(a), len(voice) - i0)
        voice[i0:i0 + n] += a[:n]
        P = Phrase(text=text, audio=a, start=t, speech_t0=s0, speech_t1=s1)
        P.phonemes = [(t + x, t + y, v, st) for (x, y, v, st) in ph]
        # palabras marcadas con * -> amarillo
        marked = []
        for w in sub.split():
            marked.append(w)
        P.words = [(w, t + x, t + y) for (w, x, y) in words]
        P.sub = sub
        P.name = name
        sd.phrases.append(P)
        sd.names[name] = (t + s0, t + s1)
        t += len(a) / SR + 0.0
    sd.voice = voice
    sd.end = t
    return sd



def _best_split(words, flags, max_chars=24, max_words=5):
    """Partición equilibrada en líneas cortas, sin partir frases clave (amarillas) si se puede."""
    import itertools

    n = len(words)
    best, best_cost = None, 1e18
    total = sum(len(w) for w in words) + n - 1
    kmin = max(1, -(-total // max_chars))
    for k in range(kmin, min(n, kmin + 2) + 1):
        for cuts in itertools.combinations(range(1, n), k - 1):
            bounds = (0,) + cuts + (n,)
            cost = 0.0
            ok = True
            for a, b in zip(bounds[:-1], bounds[1:]):
                ln = sum(len(w) for w in words[a:b]) + (b - a - 1)
                if ln > max_chars + 4 or (b - a) > max_words:
                    ok = False
                    break
                cost += (ln - total / k) ** 2
                if b - a == 1 and n > 2:
                    cost += 40  # palabra suelta
            if not ok:
                continue
            for c in cuts:
                if flags[c - 1] and flags[c]:
                    cost += 600  # parte una frase amarilla
            cost += (k - kmin) * 60
            if cost < best_cost:
                best, best_cost = bounds, cost
    if best is None:
        best = tuple(range(n + 1))
    return list(zip(best[:-1], best[1:]))


def subtitle_chunks(sd: SceneData, max_words=4, max_chars=24):
    """Una sola línea por vez: [(t0, t1, [(palabra, amarillo?), ...])]."""
    chunks = []
    for P in sd.phrases:
        toks = P.sub.split()
        # reconstruir el marcado *...* por palabra (las marcas pueden abarcar varias)
        flags, inside = [], False
        words = []
        for tk in toks:
            starts = tk.startswith("*")
            ends = tk.endswith("*") or tk.rstrip("…!?.,").endswith("*")
            if starts:
                inside = True
            clean = tk.replace("*", "")
            words.append(clean)
            flags.append(inside)
            if ends:
                inside = False
        # tiempos por palabra: reutilizar P.words (mismo orden, sin asteriscos)
        tw = P.words
        n = len(words)
        for (i, j) in _best_split(words, flags, max_chars, max_words):
            seg = list(zip(words[i:j], flags[i:j]))
            chunks.append([tw[i][1], tw[j - 1][2], seg])
    # empalmar: cada línea dura hasta el comienzo de la siguiente (máx. 0.25 s de hueco)
    for k in range(len(chunks) - 1):
        gap = chunks[k + 1][0] - chunks[k][1]
        chunks[k][1] += min(gap, 0.22)
        chunks[k + 1][0] -= min(0.04, gap)
    if chunks:
        chunks[-1][1] += 0.35
    return [tuple(c) for c in chunks]


def build_all(model_path: str):
    sp = Speaker(model_path)
    return {sid: build_scene(sp, sid) for sid in SCRIPT}
