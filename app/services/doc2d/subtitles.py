"""Subtitle timing (aligned to the narration's real pauses) and rendering."""

from __future__ import annotations

import re
import subprocess

from PIL import Image, ImageDraw

from .draw import W, font


def detect_silences(path, noise_db=-32, min_d=0.12):
    """Return [(start, end)] of pauses in an audio file (ffmpeg silencedetect)."""
    err = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", path, "-af", f"silencedetect=noise={noise_db}dB:d={min_d}", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return list(zip(starts, ends))


def speech_bounds(silences, duration):
    s0, s1 = 0.0, duration
    if silences and silences[0][0] < 0.05:
        s0 = silences[0][1]
    if silences and silences[-1][1] >= duration - 0.05:
        s1 = silences[-1][0]
    return s0, s1


def _weight(s):
    # spoken-time proxy: letters + extra for digits ("360" is long when read)
    return len(re.sub(r"[^\wáéíóúñü]", "", s, flags=re.I)) + 6 * len(re.findall(r"\d+", s)) + 2


def split_phrases(text):
    parts = re.findall(r"[^,.;:?!]+[,.;:?!]*", text)
    return [p.strip() for p in parts if p.strip()]


_WEAK = {"el", "la", "los", "las", "un", "una", "de", "del", "y", "e", "en", "a", "al", "con", "sin", "para",
         "por", "que", "se", "es", "más", "ni", "muy", "su", "sus", "lo", "no"}
_KEEP = ("Explora Ciencia 360", "Gran Muralla", "dinastía Ming", "tierra apisonada", "BelAZ 75710",
         "450 toneladas", "360 toneladas", "16 cilindros", "20 metros",
         "110 metros", "Saturn V", "programa Apolo", "motores F-1", "Apolo 11", "miles de toneladas")


def chunk_phrase(p, max_chars=32):
    """Balanced split at word boundaries; never end a chunk on a weak word."""
    for k in _KEEP:
        p = p.replace(k, k.replace(" ", "\u00a0"))

    def split(words):
        txt = " ".join(words)
        if len(txt) <= max_chars or len(words) < 2:
            return [txt]
        best, best_cost = 1, 1e9
        for i in range(1, len(words)):
            l, r = " ".join(words[:i]), " ".join(words[i:])
            cost = max(len(l), len(r)) + abs(len(l) - len(r)) * 0.25
            if words[i - 1].lower().strip("¿¡,") in _WEAK:
                cost += 14
            if cost < best_cost:
                best, best_cost = i, cost
        return split(words[:best]) + split(words[best:])

    return [c.replace("\u00a0", " ") for c in split([w for w in p.split(" ") if w])]


def time_cues(text, audio_path, duration, offset):
    """Cues [(start, end, text)] in global time for one narration clip."""
    sil = detect_silences(audio_path)
    s0, s1 = speech_bounds(sil, duration)
    inner = [((a + b) / 2, b - a) for a, b in sil if a > s0 + 0.05 and b < s1 - 0.05]
    phrases = split_phrases(text)
    w = [_weight(p) for p in phrases]
    total = sum(w)
    # proportional estimate of each phrase boundary, snapped to a nearby pause
    bounds = [s0]
    acc = 0
    used = set()
    for i in range(len(phrases) - 1):
        acc += w[i]
        est = s0 + (s1 - s0) * acc / total
        best = None
        for j, (m, d) in enumerate(inner):
            if j in used:
                continue
            if abs(m - est) < 0.75 and (best is None or abs(m - est) < abs(inner[best][0] - est)):
                best = j
        if best is not None:
            used.add(best)
            est = inner[best][0]
        bounds.append(max(est, bounds[-1] + 0.3))
    bounds.append(s1)
    cues = []
    for i, p in enumerate(phrases):
        a, b = bounds[i], bounds[i + 1]
        chunks = chunk_phrase(p)
        cw = [_weight(c) for c in chunks]
        ct = sum(cw)
        x = a
        for c, wc in zip(chunks, cw):
            d = (b - a) * wc / ct
            cues.append([offset + x, offset + x + d, c])
            x += d
    # merge very short cues forward
    out = []
    for c in cues:
        if out and (out[-1][1] - out[-1][0]) < 0.55 and len(out[-1][2]) + len(c[2]) < 40:
            out[-1] = [out[-1][0], c[1], out[-1][2] + " " + c[2]]
        else:
            out.append(c)
    return [tuple(c) for c in out]


def srt(cues):
    def ts(x):
        ms = int(round(x * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    lines = []
    for i, (a, b, t) in enumerate(cues, 1):
        lines += [str(i), f"{ts(a)} --> {ts(b)}", t, ""]
    return "\n".join(lines)


def _wrap(text, f, d, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if cur and d.textlength(trial, font=f) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def draw_subtitle(img: Image.Image, text: str, appear: float, y_center=1575, size=66):
    """Big mobile-friendly caption with a translucent plate."""
    if not text:
        return img
    d0 = ImageDraw.Draw(img)
    f = font(size)
    lines = _wrap(text.upper(), f, d0, W - 150)
    lh = int(size * 1.18)
    widths = [d0.textlength(l, font=f) for l in lines]
    bw = max(widths) + 70
    bh = lh * len(lines) + 40
    k = min(1.0, appear / 0.12)
    sc = 0.92 + 0.08 * k
    x0, y0 = (W - bw * sc) / 2, y_center - bh * sc / 2 + (1 - k) * 12
    plate = Image.new("RGBA", (int(bw * sc) + 2, int(bh * sc) + 2), (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle((0, 0, plate.width - 1, plate.height - 1), radius=int(26 * sc),
                                            fill=(12, 10, 14, int(150 * k)))
    img.paste(plate, (int(x0), int(y0)), plate)
    d = ImageDraw.Draw(img)
    fs = font(size * sc)
    for i, l in enumerate(lines):
        yy = y0 + 20 * sc + lh * sc * (i + 0.5)
        d.text((W / 2, yy), l, font=fs, fill=(255, 255, 255, int(255 * k)), anchor="mm", stroke_width=4,
               stroke_fill=(0, 0, 0))
    return img
