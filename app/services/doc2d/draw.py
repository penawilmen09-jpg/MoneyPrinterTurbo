"""Drawing primitives for the procedural 2D renderer.

Every frame is drawn as vectors (polygons, strokes, ellipses) at ``SS``x
supersampling and reduced to the output size, so camera moves re-draw the
scene instead of zooming a still picture. Translucent/soft effects (mist,
smoke, glow) go to a quarter-resolution RGBA layer that is blurred and
composited on ``flush_soft``.
"""

from __future__ import annotations

import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
SS = 2  # supersampling factor
SOFT_DIV = 4  # soft layer resolution = (W*SS/SOFT_DIV, H*SS/SOFT_DIV)

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
FONT_BOLD = os.path.join(_ROOT, "resource", "fonts", "BeVietnamPro-Bold.ttf")
FONT_MED = os.path.join(_ROOT, "resource", "fonts", "BeVietnamPro-Medium.ttf")


# --------------------------------------------------------------- math utils
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def prog(t, a, b):
    """0..1 progress of t inside [a, b]."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return clamp((t - a) / (b - a))


def mix(c1, c2, t):
    t = clamp(t)
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def shade(c, k):
    """k<1 darker, k>1 lighter (towards white)."""
    if k <= 1:
        return tuple(int(v * k) for v in c[:3])
    return mix(c, (255, 255, 255), k - 1)


def hash01(*args):
    """Deterministic pseudo random in [0,1)."""
    x = 0
    for a in args:
        x = (x * 1000003) ^ int(a * 9973 + 7919)
    x = (x ^ (x >> 13)) * 1274126177 & 0xFFFFFFFF
    return (x & 0xFFFFFF) / float(0x1000000)


def bezier(p0, p1, p2, p3, n=16):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append(
            (
                u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
                u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1],
            )
        )
    return out


def polyline_length(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def partial_polyline(pts, frac):
    """First ``frac`` (0..1) of a polyline, by length."""
    if frac >= 1:
        return list(pts)
    if frac <= 0 or len(pts) < 2:
        return pts[:1]
    total = polyline_length(pts)
    target = total * frac
    out = [pts[0]]
    acc = 0.0
    for i in range(len(pts) - 1):
        seg = math.dist(pts[i], pts[i + 1])
        if acc + seg >= target:
            k = (target - acc) / seg if seg else 0
            out.append((lerp(pts[i][0], pts[i + 1][0], k), lerp(pts[i][1], pts[i + 1][1], k)))
            return out
        acc += seg
        out.append(pts[i + 1])
    return out


# ----------------------------------------------------------------- caches
@lru_cache(maxsize=64)
def font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_MED, max(6, int(size)))


@lru_cache(maxsize=32)
def vgradient(stops, w=W * SS, h=H * SS):
    """Vertical gradient. stops = ((pos, (r,g,b)), ...) with pos 0..1."""
    ys = np.linspace(0, 1, h)
    cols = np.zeros((h, 3), np.float32)
    pos = [s[0] for s in stops]
    for ch in range(3):
        cols[:, ch] = np.interp(ys, pos, [s[1][ch] for s in stops])
    arr = np.repeat(cols[:, None, :], w, axis=1)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")


@lru_cache(maxsize=4)
def _vignette_mask(strength):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2) / (W / 2)
    ny = (yy - H / 2) / (H / 2)
    r = np.sqrt(nx * nx * 0.9 + ny * ny * 0.55)
    m = 1 - strength * np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6
    return m[..., None]


@lru_cache(maxsize=1)
def _grain_bank():
    rng = np.random.default_rng(7)
    return [rng.normal(0, 4.0, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(6)]


def post_process(img: Image.Image, frame_index: int, vignette=0.35) -> Image.Image:
    arr = np.asarray(img, dtype=np.float32)
    arr = arr * _vignette_mask(vignette)
    g = _grain_bank()[frame_index % 6]
    g = np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)
    arr = arr + g
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")


# ------------------------------------------------------------------ canvas
class Canvas:
    """Coordinates are always output pixels (1080x1920 space)."""

    def __init__(self, background: Image.Image | tuple):
        if isinstance(background, Image.Image):
            self.img = background.copy()
        else:
            self.img = Image.new("RGB", (W * SS, H * SS), background)
        self.d = ImageDraw.Draw(self.img)
        self._new_soft()

    def _new_soft(self):
        self.soft = Image.new("RGBA", (W * SS // SOFT_DIV, H * SS // SOFT_DIV), (0, 0, 0, 0))
        self.sd = ImageDraw.Draw(self.soft, "RGBA")
        self.soft_dirty = False

    # -- sharp layer
    @staticmethod
    def _p(pts):
        return [(x * SS, y * SS) for x, y in pts]

    def poly(self, pts, fill, outline=None, width=0):
        if len(pts) < 3:
            return
        self.d.polygon(self._p(pts), fill=fill)
        if outline is not None and width > 0:
            self.line(list(pts) + [pts[0]], outline, width)

    def rect(self, x0, y0, x1, y1, fill, outline=None, width=0):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        self.d.rectangle((x0 * SS, y0 * SS, x1 * SS, y1 * SS), fill=fill,
                         outline=outline, width=int(width * SS) if outline else 0)

    def ellipse(self, cx, cy, rx, ry, fill, outline=None, width=0):
        rx, ry = abs(rx), abs(ry)
        self.d.ellipse(((cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS),
                       fill=fill, outline=outline, width=int(width * SS) if outline else 0)

    def circle(self, cx, cy, r, fill, outline=None, width=0):
        self.ellipse(cx, cy, r, r, fill, outline, width)

    def line(self, pts, fill, width, round_caps=True):
        if len(pts) < 2:
            return
        w = max(1, int(width * SS))
        self.d.line(self._p(pts), fill=fill, width=w, joint="curve")
        if round_caps and w > 3:
            r = width / 2
            for x, y in (pts[0], pts[-1]):
                self.circle(x, y, r, fill)

    def limb(self, a, b, width, fill, outline, ow=3):
        """Thick capsule with an outline (used for cartoon limbs)."""
        self.line([a, b], outline, width + 2 * ow)
        self.line([a, b], fill, width)

    def text(self, x, y, s, size, fill, anchor="mm", stroke=0, stroke_fill=(0, 0, 0), bold=True, max_w=None):
        if max_w:
            tw = self.d.textlength(s, font=font(size * SS, bold)) / SS
            if tw > max_w:
                k = max_w / tw
                size, stroke = size * k, stroke * k
        self.d.text((x * SS, y * SS), s, font=font(size * SS, bold), fill=fill, anchor=anchor,
                    stroke_width=int(stroke * SS), stroke_fill=stroke_fill)

    # -- soft layer
    def _sp(self, v):
        return v * SS / SOFT_DIV

    def soft_ellipse(self, cx, cy, rx, ry, rgba):
        k = SS / SOFT_DIV
        self.sd.ellipse(((cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k), fill=rgba)
        self.soft_dirty = True

    def soft_poly(self, pts, rgba):
        k = SS / SOFT_DIV
        self.sd.polygon([(x * k, y * k) for x, y in pts], fill=rgba)
        self.soft_dirty = True

    def soft_rect(self, x0, y0, x1, y1, rgba):
        k = SS / SOFT_DIV
        self.sd.rectangle((x0 * k, y0 * k, x1 * k, y1 * k), fill=rgba)
        self.soft_dirty = True

    def flush_soft(self, blur=6):
        if not self.soft_dirty:
            return
        layer = self.soft.convert("RGBa")  # premultiplied: no dark halos when blurring
        if blur:
            layer = layer.filter(ImageFilter.GaussianBlur(blur))
        layer = layer.resize(self.img.size, Image.BILINEAR).convert("RGBA")
        self.img.paste(layer.convert("RGB"), (0, 0), layer.getchannel("A"))
        self._new_soft()

    def glow(self, cx, cy, r, color, alpha):
        self.soft_ellipse(cx, cy, r, r, (*color, int(clamp(alpha, 0, 1) * 255)))

    def finish(self) -> Image.Image:
        self.flush_soft()
        return self.img.reduce(SS)


class Cam:
    """2D camera: world -> screen with zoom around a world focus point."""

    def __init__(self, x, y, zoom=1.0, sx=W / 2, sy=H / 2, rot=0.0):
        self.x, self.y, self.z, self.sx, self.sy = x, y, zoom, sx, sy
        self.c, self.s = math.cos(rot), math.sin(rot)

    def p(self, x, y):
        dx, dy = (x - self.x) * self.z, (y - self.y) * self.z
        return (self.sx + dx * self.c - dy * self.s, self.sy + dx * self.s + dy * self.c)

    def ps(self, pts):
        return [self.p(x, y) for x, y in pts]

    def l(self, v):
        return v * self.z


def blend(a: Image.Image, b: Image.Image, t: float) -> Image.Image:
    return Image.blend(a, b, clamp(t))
