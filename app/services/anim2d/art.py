"""Fondos, utilería y efectos vectoriales (SVG + Pillow) para KING DRAMA."""

from __future__ import annotations

import io
import math
import random

import cairosvg
from PIL import Image, ImageFilter

W, H = 1080, 1920


def f(v):
    return f"{v:.1f}"


def svg_to_pil(svg: str, w=W, h=H) -> Image.Image:
    png = cairosvg.svg2png(bytestring=svg.encode("utf-8"), output_width=w, output_height=h)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def wrap(inner: str, w=W, h=H) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{inner}</svg>'


# --------------------------------------------------------------------- fondos
def cafe_bg() -> Image.Image:
    r = random.Random(11)
    s = """
<defs>
<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d4a50"/><stop offset="0.55" stop-color="#143a40"/><stop offset="1" stop-color="#0c2226"/></linearGradient>
<linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1230"/><stop offset="0.6" stop-color="#2b2c6e"/><stop offset="1" stop-color="#6a3f7a"/></linearGradient>
<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#FFE3A0" stop-opacity="0.85"/><stop offset="0.5" stop-color="#FFC25A" stop-opacity="0.25"/><stop offset="1" stop-color="#FFC25A" stop-opacity="0"/></radialGradient>
<linearGradient id="wood" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#4a2c19"/><stop offset="0.5" stop-color="#6a4126"/><stop offset="1" stop-color="#4a2c19"/></linearGradient>
<radialGradient id="vig" cx="0.5" cy="0.45" r="0.75"><stop offset="0.55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.55"/></radialGradient>
</defs>
<rect width="1080" height="1920" fill="url(#wall)"/>
"""
    # paneles de la pared
    for x in range(0, 1080, 135):
        s += f'<rect x="{x + 8}" y="1000" width="119" height="920" fill="none" stroke="#2c5a60" stroke-width="3" opacity="0.7"/>'
    s += '<rect x="0" y="990" width="1080" height="26" fill="url(#wood)"/>'
    s += '<rect x="0" y="1016" width="1080" height="904" fill="#173c42" opacity="0.8"/>'
    # ventana nocturna
    s += '<rect x="40" y="170" width="520" height="800" rx="26" fill="url(#night)"/>'
    for _ in range(60):
        x, y = r.uniform(60, 540), r.uniform(560, 950)
        rad = r.uniform(10, 42)
        col = r.choice(["#FFD27A", "#FF9F5A", "#8FD3FF", "#FFEFB0", "#FF7FA8", "#9BE7C4"])
        s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rad)}" fill="{col}" opacity="{r.uniform(0.25, 0.75):.2f}"/>'
    for _ in range(40):  # estrellas / luces lejanas
        s += f'<circle cx="{r.uniform(60, 540):.0f}" cy="{r.uniform(190, 520):.0f}" r="{r.uniform(1.5, 3.5):.1f}" fill="#fff" opacity="0.7"/>'
    s += '<path d="M60,190 L540,170 L560,260 L40,300 Z" fill="#fff" opacity="0.05"/>'
    s += '<rect x="40" y="170" width="520" height="800" rx="26" fill="none" stroke="#2b1a10" stroke-width="22"/>'
    s += '<path d="M300,170 L300,970 M40,540 L560,540" stroke="#2b1a10" stroke-width="14"/>'
    # repisa y objetos
    s += '<rect x="640" y="640" width="440" height="22" fill="url(#wood)"/>'
    for i, (x, hh, col) in enumerate([(670, 120, "#7BB3A5"), (720, 150, "#C9835B"), (772, 110, "#E7D8B5"), (830, 140, "#6B7FA8"), (890, 100, "#D9A441"), (950, 130, "#9C5C6F"), (1010, 112, "#7BB3A5")]):
        s += f'<rect x="{x}" y="{640 - hh}" width="38" height="{hh}" rx="10" fill="{col}" opacity="0.9"/>'
    s += '<rect x="640" y="800" width="440" height="22" fill="url(#wood)"/>'
    for x in (680, 770, 860, 950):
        s += f'<path d="M{x},800 l4,-46 h58 l4,46 Z" fill="#F4EEE2" opacity="0.9"/>'
    # lámparas colgantes
    for x, ln in ((640, 250), (800, 360), (960, 280)):
        s += f'<circle cx="{x}" cy="{ln + 40}" r="190" fill="url(#glow)"/>'
        s += f'<path d="M{x},0 L{x},{ln}" stroke="#E8BC4C" stroke-width="5"/>'
        s += f'<path d="M{x - 62},{ln + 66} Q{x},{ln - 30} {x + 62},{ln + 66} Z" fill="#E8BC4C" stroke="#A87B1E" stroke-width="4"/>'
        s += f'<ellipse cx="{x}" cy="{ln + 68}" rx="46" ry="14" fill="#FFF3C4"/>'
    # planta
    for i in range(9):
        ang = -80 + i * 20
        s += (
            f'<g transform="translate(1010,1030) rotate({ang})"><ellipse cx="0" cy="-130" rx="34" ry="130" fill="#2d7a58" opacity="0.95"/>'
            f'<path d="M0,0 L0,-250" stroke="#1d5a40" stroke-width="4"/></g>'
        )
    s += '<path d="M960,1010 L1060,1010 L1040,1130 L980,1130 Z" fill="#C9835B"/>'
    s += '<rect width="1080" height="1920" fill="url(#vig)"/>'
    img = svg_to_pil(wrap(s)).convert("RGB")
    return img.filter(ImageFilter.GaussianBlur(5))


def table_front_svg(shake=0.0) -> str:
    return f"""
<g transform="translate(0,{f(shake)})">
<defs>
<linearGradient id="tt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E8E1D6"/><stop offset="1" stop-color="#C9BFAF"/></linearGradient>
<linearGradient id="tw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7A4C2B"/><stop offset="1" stop-color="#3A2414"/></linearGradient>
</defs>
<path d="M60,1262 L1020,1262 L1170,1420 L-90,1420 Z" fill="url(#tt)" stroke="#9A8F7E" stroke-width="4"/>
<path d="M200,1290 q60,20 120,8 M700,1330 q80,-18 160,8 M420,1380 q40,-12 90,6" stroke="#B9AE9C" stroke-width="3" fill="none" opacity="0.7"/>
<rect x="-90" y="1420" width="1260" height="42" fill="url(#tw)" stroke="#2A190D" stroke-width="4"/>
<rect x="-90" y="1426" width="1260" height="5" fill="#E8BC4C" opacity="0.8"/>
<rect x="-90" y="1462" width="1260" height="470" fill="#24160C"/>
<path d="M120,1462 L120,1920 M960,1462 L960,1920" stroke="#3a2414" stroke-width="10"/>
</g>"""


def table_props_svg(cup_visible=True) -> str:
    """Florero con rosa y croissant sobre la mesa."""
    s = """
<g>
<ellipse cx="880" cy="1338" rx="62" ry="12" fill="#000" opacity="0.18"/>
<path d="M850,1334 C840,1280 850,1250 856,1222 L904,1222 C910,1250 920,1280 910,1334 Z" fill="#BFE6F0" opacity="0.85" stroke="#7FB4C4" stroke-width="3"/>
<path d="M880,1226 L880,1130" stroke="#2D7A58" stroke-width="8" stroke-linecap="round"/>
<path d="M880,1190 q-40,-20 -52,-48 q36,2 52,48 Z" fill="#2D7A58"/>
<circle cx="880" cy="1112" r="34" fill="#D8344F" stroke="#9A1E36" stroke-width="3"/>
<path d="M862,1108 q18,-26 34,0 q-8,22 -34,0 Z" fill="#F0607A"/>
<path d="M870,1100 q10,-10 22,2" stroke="#9A1E36" stroke-width="3" fill="none"/>
<ellipse cx="640" cy="1336" rx="96" ry="22" fill="#FFFFFF" stroke="#9AA0B5" stroke-width="3"/>
<path d="M570,1328 C575,1290 620,1272 650,1276 C690,1272 712,1296 712,1328 C690,1316 670,1334 640,1320 C610,1334 590,1316 570,1328 Z" fill="#E0A04C" stroke="#9A6A2C" stroke-width="3"/>
<path d="M610,1290 q8,16 -2,32 M640,1282 q8,18 0,36 M672,1288 q6,16 -2,30" stroke="#B87A32" stroke-width="3" fill="none"/>
</g>"""
    return s


def saucer_cup_static(cx, cy, steam_t=None, with_cup=True) -> str:
    from .character import cup_svg, saucer_svg

    s = f'<g transform="translate({f(cx)},{f(cy)})">{saucer_svg()}'
    if with_cup:
        s += f'<g transform="translate(0,-4)">{cup_svg("a_")}</g>'
    s += "</g>"
    return s


def steam_svg(x, y, t, alpha=0.5, scale=1.0):
    s = f'<g transform="translate({f(x)},{f(y)}) scale({scale})" opacity="{alpha:.2f}">'
    for i, dx in enumerate((-28, 0, 28)):
        ph = t * 2.2 + i * 1.7
        pts = []
        for k in range(0, 9):
            yy = -k * 22
            xx = dx + math.sin(ph + k * 0.7) * (6 + k * 2.2)
            pts.append((xx, yy))
        d = "M" + " L".join(f"{f(a)},{f(b)}" for a, b in pts)
        s += f'<path d="{d}" stroke="#fff" stroke-width="{7 - i}" fill="none" stroke-linecap="round" opacity="{0.55 - i * 0.1:.2f}"/>'
    return s + "</g>"


# --------------------------------------------------------------------- escenas 2 y 3
def drama_bg_svg(t: float, hue_shift=0.0) -> str:
    cx, cy = 540, 820
    s = """<defs>
<radialGradient id="dr" cx="0.5" cy="0.42" r="0.75"><stop offset="0" stop-color="#FF7AB8"/><stop offset="0.35" stop-color="#C21F8F"/><stop offset="0.7" stop-color="#6A1B9A"/><stop offset="1" stop-color="#220A45"/></radialGradient></defs>
<rect width="1080" height="1920" fill="url(#dr)"/>"""
    n = 28
    rot = t * 6
    for i in range(n):
        if i % 2:
            continue
        a0 = math.radians(rot + i * 360 / n)
        a1 = math.radians(rot + (i + 1) * 360 / n)
        R = 2600
        s += f'<path d="M{cx},{cy} L{f(cx + R * math.cos(a0))},{f(cy + R * math.sin(a0))} L{f(cx + R * math.cos(a1))},{f(cy + R * math.sin(a1))} Z" fill="#fff" opacity="0.10"/>'
    r = random.Random(5)
    for i in range(26):
        x, y = r.uniform(0, 1080), r.uniform(0, 1920)
        tw = 0.5 + 0.5 * math.sin(t * 5 + i * 1.9)
        s += star4(x, y, 10 + r.uniform(0, 22) * tw, 0, "#FFE9F6", 0.5 * tw + 0.2)
    # puntos de media tinta en las esquinas
    for gx in range(0, 12):
        for gy in range(0, 8):
            rr = max(0, 9 - (gx + gy) * 0.9)
            if rr > 0.5:
                s += f'<circle cx="{gx * 34 + 18}" cy="{gy * 34 + 18}" r="{rr:.1f}" fill="#fff" opacity="0.18"/>'
                s += f'<circle cx="{1062 - gx * 34}" cy="{1902 - gy * 34}" r="{rr:.1f}" fill="#fff" opacity="0.18"/>'
    return s


def love_bg_svg(t: float) -> str:
    s = """<defs>
<linearGradient id="lv" x1="0" y1="0" x2="0.4" y2="1"><stop offset="0" stop-color="#FFD9A0"/><stop offset="0.45" stop-color="#FF8FB5"/><stop offset="1" stop-color="#8E4FD6"/></linearGradient>
<radialGradient id="lg" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#fff" stop-opacity="0.8"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>
<rect width="1080" height="1920" fill="url(#lv)"/>
<circle cx="540" cy="760" r="560" fill="url(#lg)" opacity="0.5"/>"""
    r = random.Random(9)
    for i in range(34):
        x = r.uniform(-40, 1120)
        sp = r.uniform(40, 130)
        y = (2100 - ((t * sp + r.uniform(0, 2000)) % 2250))
        rad = r.uniform(14, 64)
        a = r.uniform(0.16, 0.42)
        col = r.choice(["#FFFFFF", "#FFE7B8", "#FFC4DD", "#E9C9FF"])
        if i % 3 == 0:
            s += heart(x, y, rad / 28, math.sin(t + i) * 18, col, a)
        else:
            s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rad)}" fill="{col}" opacity="{a:.2f}"/>'
    for i in range(18):
        x, y = r.uniform(0, 1080), r.uniform(100, 1500)
        tw = 0.5 + 0.5 * math.sin(t * 4 + i * 2.1)
        s += star4(x, y, 8 + 16 * tw, 0, "#FFFFFF", 0.35 + 0.5 * tw)
    return s


# --------------------------------------------------------------------- iconos / efectos
def heart(x, y, s=1.0, rot=0.0, color="#FF4F7B", alpha=1.0, outline="#C21F4E"):
    return (
        f'<g transform="translate({f(x)},{f(y)}) rotate({f(rot)}) scale({s:.3f})" opacity="{alpha:.2f}">'
        f'<path d="M0,26 C-46,-6 -40,-44 -14,-44 C-6,-44 0,-38 0,-32 C0,-38 6,-44 14,-44 C40,-44 46,-6 0,26 Z" '
        f'fill="{color}" stroke="{outline}" stroke-width="3.5" stroke-linejoin="round"/>'
        f'<path d="M-22,-26 q5,-10 14,-8" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" opacity="0.8"/></g>'
    )


def star4(x, y, s, rot=0.0, color="#fff", alpha=1.0):
    return (
        f'<g transform="translate({f(x)},{f(y)}) rotate({f(rot)}) scale({s / 20:.3f})" opacity="{alpha:.2f}" fill="{color}">'
        '<path d="M0,-20 C2,-6 6,-2 20,0 C6,2 2,6 0,20 C-2,6 -6,2 -20,0 C-6,-2 -2,-6 0,-20 Z"/></g>'
    )


def like_icon(x, y, s=1.0, rot=0.0, alpha=1.0):
    return (
        f'<g transform="translate({f(x)},{f(y)}) rotate({f(rot)}) scale({s:.3f})" opacity="{alpha:.2f}">'
        '<circle r="86" fill="#1877F2" stroke="#fff" stroke-width="9"/>'
        '<circle r="96" fill="none" stroke="#1877F2" stroke-width="3" opacity="0.4"/>'
        '<path d="M-44,-4 L-14,-4 L-14,44 L-44,44 Z M-6,44 L-6,-6 C10,-22 14,-44 18,-58 C34,-58 38,-40 28,-14 L58,-14 '
        'C70,-14 72,-2 66,6 C72,12 70,22 64,26 C68,34 64,42 56,44 C60,52 52,58 44,58 L-6,52 Z" '
        'fill="#fff" stroke="#fff" stroke-width="3" stroke-linejoin="round"/></g>'
    )


def share_icon(x, y, s=1.0, rot=0.0, alpha=1.0):
    return (
        f'<g transform="translate({f(x)},{f(y)}) rotate({f(rot)}) scale({s:.3f})" opacity="{alpha:.2f}">'
        '<circle r="86" fill="#25D366" stroke="#fff" stroke-width="9"/>'
        '<path d="M-48,40 C-48,-10 -10,-30 24,-30 L24,-56 L66,-6 L24,44 L24,18 C-8,16 -30,24 -48,40 Z" '
        'fill="#fff" stroke="#fff" stroke-width="4" stroke-linejoin="round"/></g>'
    )


def love_icon(x, y, s=1.0, rot=0.0, alpha=1.0):
    return (
        f'<g transform="translate({f(x)},{f(y)}) rotate({f(rot)}) scale({s:.3f})" opacity="{alpha:.2f}">'
        '<circle r="86" fill="#F33E58" stroke="#fff" stroke-width="9"/>'
        '<path d="M0,40 C-60,0 -50,-56 -18,-56 C-8,-56 0,-48 0,-40 C0,-48 8,-56 18,-56 C50,-56 60,0 0,40 Z" fill="#fff"/></g>'
    )


def coin(x, y, s=1.0, rot=0.0, alpha=1.0):
    return (
        f'<g transform="translate({f(x)},{f(y)}) rotate({f(rot)}) scale({s:.3f})" opacity="{alpha:.2f}">'
        '<circle r="40" fill="#FFD54A" stroke="#B8860B" stroke-width="5"/><circle r="30" fill="none" stroke="#FFF1A8" stroke-width="3"/>'
        '<path d="M0,-22 L0,22 M-12,-12 Q0,-24 12,-12 Q-12,2 12,12 Q0,24 -12,12" stroke="#B8860B" stroke-width="5" fill="none" stroke-linecap="round"/></g>'
    )


def crown(x, y, s=1.0):
    return (
        f'<g transform="translate({f(x)},{f(y)}) scale({s:.3f})">'
        '<path d="M-44,26 L-52,-30 L-24,-6 L0,-42 L24,-6 L52,-30 L44,26 Z" fill="#FFD54A" stroke="#B8860B" stroke-width="5" stroke-linejoin="round"/>'
        '<rect x="-46" y="26" width="92" height="14" rx="5" fill="#E8A92C" stroke="#B8860B" stroke-width="4"/>'
        '<circle cx="-52" cy="-32" r="8" fill="#FF4F7B"/><circle cx="0" cy="-46" r="9" fill="#FF4F7B"/><circle cx="52" cy="-32" r="8" fill="#FF4F7B"/></g>'
    )


def speed_lines(t, cx, cy, inner=330, color="#FFFFFF", alpha=0.85, n=64, seed=None, width_deg=1.6, outer=1700):
    r = random.Random(seed if seed is not None else int(t * 14))
    s = f'<g fill="{color}" opacity="{alpha:.2f}">'
    for i in range(n):
        a = (i + r.uniform(-0.4, 0.4)) * 2 * math.pi / n
        w = math.radians(width_deg * r.uniform(0.4, 1.6))
        r0 = inner * r.uniform(0.9, 1.5)
        r1 = outer
        s += (
            f'<path d="M{f(cx + r0 * math.cos(a - w))},{f(cy + r0 * math.sin(a - w))} '
            f'L{f(cx + r1 * math.cos(a))},{f(cy + r1 * math.sin(a))} '
            f'L{f(cx + r0 * math.cos(a + w))},{f(cy + r0 * math.sin(a + w))} Z"/>'
        )
    return s + "</g>"


def vignette(alpha=0.5, color="#000"):
    return (
        f'<defs><radialGradient id="vg{color[1:]}" cx="0.5" cy="0.5" r="0.7"><stop offset="0.5" stop-color="{color}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="{alpha:.2f}"/></radialGradient></defs>'
        f'<rect width="1080" height="1920" fill="url(#vg{color[1:]})"/>'
    )


def sparkle_burst(x, y, t, s=1.0, color="#FFF6C8"):
    out = ""
    for i in range(6):
        a = i * math.pi / 3 + 0.4
        d = (40 + 70 * t) * s
        out += star4(x + d * math.cos(a), y + d * math.sin(a), (22 - 12 * t) * s, a * 20, color, max(0, 1 - t))
    return out


def tear_drops(x, y, t, n=6, spread=1.0):
    """Chorros de lágrimas que salen disparados (mini yo llorando)."""
    out = ""
    for side in (-1, 1):
        for i in range(n):
            ph = (t * 1.6 + i / n) % 1.0
            vx = side * (160 + 90 * math.sin(i * 1.7)) * spread
            px = x + side * 34 + vx * ph
            py = y + 220 * (-ph * 0.9 + 1.6 * ph * ph) * 0.9
            sz = 1.0 - 0.4 * ph
            out += (
                f'<g transform="translate({f(px)},{f(py)}) scale({sz:.2f})" opacity="{1 - ph * 0.5:.2f}">'
                '<path d="M0,-22 C16,0 16,14 0,16 C-16,14 -16,0 0,-22 Z" fill="#7FD0FF" stroke="#2E8FD0" stroke-width="3"/></g>'
            )
    return out
