"""Composición de fotogramas: SVG (Cairo) + Pillow (fondo, texto, subtítulos)."""

from __future__ import annotations

import functools
import io
import math
import os

import cairosvg
from PIL import Image, ImageDraw, ImageFont

from . import art
from .character import draw as draw_char
from .timeline import CS, CX, CY, FPS, H, W

FONT_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "resource", "fonts", "BeVietnamPro-Bold.ttf")
FONT_PATH = os.path.abspath(FONT_PATH)

SUB_Y = 1452  # fuera de la zona inferior de la interfaz de Facebook Reels


@functools.lru_cache(maxsize=64)
def font(size):
    return ImageFont.truetype(FONT_PATH, int(size))


_BG = {}


def cafe_bg(name="cafe"):
    if name not in _BG:
        _BG[name] = art.restaurant_bg() if name == "restaurant" else art.cafe_bg()
    return _BG[name]


def bg_transform(img, z, fy, shx, shy):
    bz = 1 + (z - 1) * 0.4
    cx, cy = 540.0, 960 + (fy - 960) * 0.4
    coeffs = (1 / bz, 0, cx - (540 + shx * 0.5) / bz, 0, 1 / bz, cy - (960 + shy * 0.5) / bz)
    return img.transform((W, H), Image.AFFINE, coeffs, resample=Image.BILINEAR)


@functools.lru_cache(maxsize=256)
def _text_img(text, size, fill, stroke, sw):
    f = font(size)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d.textbbox((0, 0), text, font=f, stroke_width=sw)
    w, h = bb[2] - bb[0] + 2 * sw + 8, bb[3] - bb[1] + 2 * sw + 8
    im = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((sw + 4 - bb[0], sw + 4 - bb[1]), text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    return im


def paste_text(base, t):
    sc = float(t.get("scale", 1.0))
    if sc <= 0.01:
        return
    im = _text_img(t["text"], int(t.get("size", 100)), t.get("fill", "#fff"), t.get("stroke", "#000"), int(t.get("sw", 8)))
    if abs(sc - 1) > 0.01:
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
    r = t.get("rot", 0)
    if r:
        im = im.rotate(r, resample=Image.BICUBIC, expand=True)
    a = t.get("alpha", 1.0)
    if a < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    base.alpha_composite(im, (int(t["x"] - im.width / 2), int(t["y"] - im.height / 2)))


@functools.lru_cache(maxsize=1)
def logo_badge():
    s = (
        '<defs><linearGradient id="lb" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2A0F3E" stop-opacity="0.92"/>'
        '<stop offset="1" stop-color="#7A1B5A" stop-opacity="0.92"/></linearGradient></defs>'
        '<rect x="4" y="4" width="552" height="132" rx="66" fill="url(#lb)" stroke="#FFD54A" stroke-width="6"/>'
        + art.crown(78, 70, 0.95)
    )
    im = art.svg_to_pil(art.wrap(s, 560, 140), 560, 140)
    d = ImageDraw.Draw(im)
    f1 = font(62)
    d.text((140, 22), "KING DRAMA", font=f1, fill="#FFE9A8", stroke_width=3, stroke_fill="#2A0F3E")
    d.text((142, 92), "CAPÍTULOS COMPLETOS", font=font(24), fill="#FFFFFF")
    return im


def subtitle_img(words, t_since, t_left):
    """Una sola línea; blanco con contorno negro, palabras clave en amarillo."""
    size = 78
    sw = 10
    maxw = 980
    while True:
        f = font(size)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        space = d.textlength(" ", font=f)
        widths = [d.textlength(w, font=f) for w, _ in words]
        total = sum(widths) + space * (len(words) - 1) + 2 * sw
        if total <= maxw or size <= 40:
            break
        size -= 3
    h = int(size * 1.5) + 2 * sw
    im = Image.new("RGBA", (int(total) + 20, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 10 + sw
    for (w, key), wd in zip(words, widths):
        col = "#FFE23A" if key else "#FFFFFF"
        d.text((x, sw + 4), w, font=f, fill=col, stroke_width=sw, stroke_fill="#000000")
        x += wd + space
    # animación de entrada: rebote corto
    u = min(1.0, max(0.0, t_since / 0.12))
    sc = 0.78 + 0.22 * (1 + 2.2 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2) if u < 1 else 1.0
    if sc != 1.0:
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
    return im


def build_svg(spec, with_bg_svg=True):
    z, fx, fy, rot, shx, shy = spec.cam
    cam = f"translate({540 + shx:.1f},{960 + shy:.1f}) rotate({rot:.2f}) scale({z:.4f}) translate({-fx:.1f},{-fy:.1f})"
    ctf = f"translate({spec.char_xy[0]:.1f},{spec.char_xy[1]:.1f}) scale({spec.char_scale:.3f})"
    body = draw_char(spec.pose, "a", True, "body")
    arms = draw_char(spec.pose, "a", False, "arms")
    out = []
    if spec.bg in ("drama", "love") and with_bg_svg:
        bz = max(1.04, 1 + (z - 1) * 0.35)
        bgsvg = art.drama_bg_svg(spec.bg_t) if spec.bg == "drama" else art.love_bg_svg(spec.bg_t)
        out.append(f'<g transform="translate(540,960) scale({bz:.3f}) translate(-540,-960)">{bgsvg}</g>')
    out.append(f'<g transform="{cam}">')
    out.append(spec.world_pre)
    out.append(f'<g transform="{ctf}">{body}</g>')
    out.append(spec.world_mid)
    out.append(f'<g transform="{ctf}">{spec.char_pre_arms}{arms}</g>')
    out.append(spec.world_post)
    out.append("</g>")
    # personajes extra (mini yo) en espacio de pantalla
    for i, ex in enumerate(spec.extras):
        out.append(ex_svg(ex, i))
    out.append(spec.screen_post)
    return art.wrap("".join(out))


def ex_svg(ex, i):
    uid = f"x{i}"
    body = draw_char(ex["pose"], uid, True, "all")
    sc = ex["scale"]
    x, y = ex["xy"]
    r = ex.get("radius", 250)
    rot = ex.get("rot", 0)
    cid = f"exclip{i}"
    s = f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({ex.get("pop", 1.0):.3f})">'
    s += (
        f'<defs><clipPath id="{cid}"><circle cx="0" cy="0" r="{r}"/></clipPath>'
        f'<radialGradient id="exbg{i}" cx="0.5" cy="0.35" r="0.8"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#C9D8FF"/></radialGradient></defs>'
        f'<circle r="{r + 16}" fill="#FFFFFF"/><circle r="{r + 8}" fill="none" stroke="#FF4F7B" stroke-width="8" stroke-dasharray="22 14"/>'
        f'<circle r="{r}" fill="url(#exbg{i})"/>'
    )
    s += f'<g clip-path="url(#{cid})">'
    # tramado de puntos azul (cómic)
    for gx in range(-8, 9):
        for gy in range(-8, 9):
            d = math.hypot(gx, gy)
            if d < 8:
                s += f'<circle cx="{gx * 34}" cy="{gy * 34}" r="{max(0.0, 5.5 - d * 0.55):.1f}" fill="#9DB4F0" opacity="0.7"/>'
    s += f'<g transform="translate({ex.get("ox", 0)},{ex.get("oy", 0)}) scale({sc})">{body}</g>'
    s += "</g>"
    s += ex.get("fx", "")
    s += "</g>"
    return s


def compose(scene, t, fi, subs):
    spec = scene.frame(t, fi)
    svg = build_svg(spec)
    png = cairosvg.svg2png(bytestring=svg.encode("utf-8"), output_width=W, output_height=H)
    layer = Image.open(io.BytesIO(png)).convert("RGBA")
    if spec.bg in ("cafe", "restaurant"):
        z, fx, fy, rot, shx, shy = spec.cam
        base = bg_transform(cafe_bg(spec.bg), z, fy, shx, shy).convert("RGBA")
        base.alpha_composite(layer)
    else:
        base = layer
    for tx in spec.texts:
        paste_text(base, tx)
    if spec.flash > 0.01:
        ov = Image.new("RGBA", (W, H), (255, 255, 255, int(255 * min(1, spec.flash))))
        base.alpha_composite(ov)
    base.alpha_composite(logo_badge(), (260, 70))
    fade = getattr(spec, "fade", 0.0)
    # subtítulo activo
    for (a, b, words) in subs:
        if a <= t < b:
            im = subtitle_img(words, t - a, b - t)
            base.alpha_composite(im, (int(540 - im.width / 2), int(SUB_Y - im.height / 2)))
            break
    out = base.convert("RGB")
    if fade > 0.01:
        out = Image.blend(out, Image.new("RGB", out.size, (0, 0, 0)), min(1.0, fade))
    return out
