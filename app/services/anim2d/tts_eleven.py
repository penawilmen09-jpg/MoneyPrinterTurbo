"""Voz ElevenLabs por frase (la API inyecta la credencial vía proxy) + análisis de visemas."""

from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.request
from pathlib import Path

import numpy as np

from .tts_piper import SR, envelope, phrase_timeline

VOICE_ID = "851ejYcv2BoNPjrkw93G"
MODEL = "eleven_multilingual_v2"
OUT_SR = 44100


def _decode(mp3: Path, sr: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(mp3), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


class ElevenSpeaker:
    def __init__(self, phonemizer_voice, cache_dir: Path, voice_id=VOICE_ID):
        self.pv = phonemizer_voice  # voz Piper, solo para obtener fonemas del texto
        self.cache = Path(cache_dir)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.voice_id = voice_id

    def _fetch(self, text, prev, nxt, settings):
        key = hashlib.sha1(json.dumps([text, prev, nxt, settings, self.voice_id, MODEL], ensure_ascii=False).encode()).hexdigest()[:16]
        f = self.cache / f"{key}.mp3"
        if not f.exists():
            body = {"text": text, "model_id": MODEL, "voice_settings": settings, "seed": 360}
            if prev:
                body["previous_text"] = prev
            if nxt:
                body["next_text"] = nxt
            req = urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}?output_format=mp3_44100_128",
                data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=120) as r:
                f.write_bytes(r.read())
        return f

    def say(self, text, prev="", nxt="", stability=0.45, style=0.3, gain=1.0, **_):
        st = {"stability": stability, "similarity_boost": 0.8, "style": style, "use_speaker_boost": True, "speed": 0.96}
        mp3 = self._fetch(text, prev, nxt, st)
        a44 = _decode(mp3, OUT_SR)
        a22 = _decode(mp3, SR)
        # recorta silencios de borde (40 ms de margen)
        rms, hop = envelope(a22)
        idx = np.where(rms > max(rms.max() * 0.05, 1e-4))[0]
        s = max(0, int(idx[0] * hop * SR) - int(0.04 * SR))
        e = min(len(a22), int((idx[-1] + 1) * hop * SR) + int(0.07 * SR))
        a22 = a22[s:e]
        a44 = a44[int(s / SR * OUT_SR): int(e / SR * OUT_SR)]
        pk = np.abs(a22).max()
        a22 = a22 / pk * 0.9 * gain
        a44 = a44 / pk * 0.9 * gain
        t0, t1, ph, words = phrase_timeline(self.pv, text, a22)
        return a22, a44, t0, t1, ph, words
