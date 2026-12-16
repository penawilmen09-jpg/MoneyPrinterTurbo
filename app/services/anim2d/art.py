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


# ===================================================================== RESTAURANTE DE LUJO
def _rose(x, y, r, c1, c2):
    return (
        f'<g transform="translate({f(x)},{f(y)})"><circle r="{r}" fill="{c1}" stroke="{c2}" stroke-width="3"/>'
        f'<path d="M0,{-r*0.7:.1f} C{r*0.8:.1f},{-r*0.6:.1f} {r*0.7:.1f},{r*0.5:.1f} 0,{r*0.6:.1f} C{-r*0.6:.1f},{r*0.5:.1f} {-r*0.5:.1f},{-r*0.3:.1f} {r*0.2:.1f},{-r*0.2:.1f}" fill="none" stroke="{c2}" stroke-width="3"/>'
        f'<circle r="{r*0.35:.1f}" fill="none" stroke="{c2}" stroke-width="2.5"/></g>'
    )


def restaurant_bg() -> Image.Image:
    r = random.Random(4)
    s = """
<defs>
<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A2230"/><stop offset="0.6" stop-color="#6B3040"/><stop offset="1" stop-color="#3A1A26"/></linearGradient>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6A4C93"/><stop offset="0.45" stop-color="#FF8A8A"/><stop offset="0.8" stop-color="#FFC27A"/><stop offset="1" stop-color="#FFE3A8"/></linearGradient>
<linearGradient id="curt" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFF4E6" stop-opacity="0.85"/><stop offset="0.5" stop-color="#FFE9D0" stop-opacity="0.55"/><stop offset="1" stop-color="#FFF4E6" stop-opacity="0.9"/></linearGradient>
<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#FFE3A0" stop-opacity="0.9"/><stop offset="0.5" stop-color="#FFC25A" stop-opacity="0.28"/><stop offset="1" stop-color="#FFC25A" stop-opacity="0"/></radialGradient>
<radialGradient id="vig" cx="0.5" cy="0.45" r="0.75"><stop offset="0.55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#1a0a10" stop-opacity="0.55"/></radialGradient>
</defs>
<rect width="1080" height="1920" fill="url(#wall)"/>
"""
    # molduras de la pared
    for x in (0, 540):
        s += f'<rect x="{x + 30}" y="1010" width="480" height="900" rx="10" fill="none" stroke="#8A4A55" stroke-width="4" opacity="0.7"/>'
    s += '<rect x="0" y="996" width="1080" height="22" fill="#C9A24A" opacity="0.9"/>'
    # dos ventanales grandes con arco
    for wx in (40, 560):
        ww, top, bot = 480, 170, 1000
        s += (
            f'<path d="M{wx},{bot} L{wx},{top + 200} Q{wx},{top} {wx + ww / 2},{top} Q{wx + ww},{top} {wx + ww},{top + 200} L{wx + ww},{bot} Z" fill="url(#sky)"/>'
        )
        # siluetas de árboles y luces lejanas (recortadas a la ventana)
        cid = f"wc{wx}"
        s += (f'<clipPath id="{cid}"><path d="M{wx},{bot} L{wx},{top + 200} Q{wx},{top} {wx + ww / 2},{top} Q{wx + ww},{top} {wx + ww},{top + 200} L{wx + ww},{bot} Z"/></clipPath>'
              f'<g clip-path="url(#{cid})">')
        for i in range(7):
            cx = wx + r.uniform(20, ww - 20)
            s += f'<ellipse cx="{cx:.0f}" cy="{bot + 10}" rx="{r.uniform(40, 80):.0f}" ry="{r.uniform(60, 130):.0f}" fill="#4A3560" opacity="0.85"/>'
        for i in range(40):
            cx, cy = wx + r.uniform(20, ww - 20), r.uniform(560, 960)
            s += f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r.uniform(8, 30):.0f}" fill="{r.choice(["#FFE08A", "#FFB36B", "#FFFFFF", "#FF9EBD"])}" opacity="{r.uniform(0.25, 0.7):.2f}"/>'
        s += "</g>"
        s += f'<circle cx="{wx + ww * 0.7}" cy="640" r="150" fill="url(#glow)"/>'
        s += (
            f'<path d="M{wx},{bot} L{wx},{top + 200} Q{wx},{top} {wx + ww / 2},{top} Q{wx + ww},{top} {wx + ww},{top + 200} L{wx + ww},{bot}" fill="none" stroke="#F3E3C0" stroke-width="16"/>'
            f'<path d="M{wx + ww / 2},{top} L{wx + ww / 2},{bot} M{wx},{600} L{wx + ww},{600}" stroke="#F3E3C0" stroke-width="9"/>'
        )
    # cortinas
    for x0, w0 in ((0, 90), (990, 90), (500, 80)):
        s += f'<rect x="{x0}" y="0" width="{w0}" height="1000" fill="url(#curt)"/>'
        for k in range(5):
            s += f'<path d="M{x0 + k * w0 / 5 + 6},0 L{x0 + k * w0 / 5 + 12},1000" stroke="#FFFFFF" stroke-width="3" opacity="0.25"/>'
    # candelabro (lámparas colgantes laterales)
    for x, ln in ((300, 230), (780, 230)):
        s += f'<circle cx="{x}" cy="{ln + 40}" r="210" fill="url(#glow)"/>'
        s += f'<path d="M{x},0 L{x},{ln}" stroke="#C9A24A" stroke-width="5"/>'
        s += f'<path d="M{x - 52},{ln + 60} Q{x},{ln - 20} {x + 52},{ln + 60} Z" fill="#E8C468" stroke="#A87B1E" stroke-width="4"/>'
        for k in range(-2, 3):
            s += f'<path d="M{x + k * 20},{ln + 62} L{x + k * 20},{ln + 100 + abs(k) * 8}" stroke="#FFF1C4" stroke-width="3" opacity="0.8"/><circle cx="{x + k * 20}" cy="{ln + 106 + abs(k) * 8}" r="6" fill="#FFF8E0"/>'
    # arreglo floral grande al fondo (derecha) y plantas
    for i, (cx, cy, rr, c1, c2) in enumerate([(930, 930, 46, "#F9C3D0", "#D87A92"), (990, 880, 40, "#FFFFFF", "#C9C0CF"), (880, 870, 38, "#E94F6C", "#A32847"),
                                              (950, 820, 42, "#F7A6BA", "#C95F7A"), (1010, 940, 36, "#FFE6EC", "#D89AAA"), (900, 790, 34, "#FFFFFF", "#C9C0CF")]):
        s += _rose(cx, cy, rr, c1, c2)
    for i in range(7):
        s += f'<ellipse cx="{900 + i * 26}" cy="990" rx="22" ry="64" fill="#3F7A55" transform="rotate({-40 + i * 14} {900 + i * 26} 990)" opacity="0.9"/>'
    s += '<path d="M900,1000 L1030,1000 L1010,1100 L920,1100 Z" fill="#E8D9B8"/>'
    s += '<rect width="1080" height="1920" fill="url(#vig)"/>'
    img = svg_to_pil(wrap(s)).convert("RGB")
    return img.filter(ImageFilter.GaussianBlur(4.5))


def table_cloth_svg() -> str:
    """Mesa con mantel blanco, centro floral, vela y copa."""
    s = '''
<defs><linearGradient id="cl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E9E1EE"/></linearGradient>
<linearGradient id="cl2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4EEF6"/><stop offset="1" stop-color="#CFC6D6"/></linearGradient></defs>
<path d="M40,1262 L1040,1262 L1180,1430 L-100,1430 Z" fill="url(#cl)" stroke="#CFC6D6" stroke-width="3"/>
<path d="M-100,1430 L1180,1430 L1180,1920 L-100,1920 Z" fill="url(#cl2)"/>
<path d="M-100,1430 Q540,1462 1180,1430" fill="none" stroke="#C9A24A" stroke-width="7"/>
'''
    for k in range(-1, 12):
        x = k * 105
        s += f'<path d="M{x},1440 Q{x + 22},1650 {x - 8},1920" stroke="#C4B9CE" stroke-width="4" fill="none" opacity="0.6"/>'
    # centro floral (derecha-centro) -- jarrón de cristal con rosas
    s += '<ellipse cx="860" cy="1352" rx="74" ry="14" fill="#000" opacity="0.14"/>'
    s += '<path d="M826,1346 C812,1300 822,1270 832,1246 L890,1246 C902,1270 912,1300 898,1346 Z" fill="#CFEAF2" opacity="0.8" stroke="#8FBCCB" stroke-width="3"/>'
    for i in range(6):
        s += f'<path d="M{846 + i * 8},1250 L{820 + i * 14},{1170 - (i % 2) * 20}" stroke="#2F7A55" stroke-width="5"/>'
    for (cx, cy, rr, c1, c2) in [(822, 1150, 40, "#F9C3D0", "#D87A92"), (880, 1126, 44, "#E94F6C", "#A32847"), (934, 1156, 38, "#FFFFFF", "#C9C0CF"),
                                  (850, 1196, 34, "#F7A6BA", "#C95F7A"), (905, 1194, 34, "#FFE6EC", "#D89AAA")]:
        s += _rose(cx, cy, rr, c1, c2)
    s += '<path d="M800,1180 q-30,-20 -22,-50 q34,10 22,50 Z M950,1190 q34,-16 30,-52 q-36,12 -30,52 Z" fill="#2F7A55"/>'
    # vela y copa a la izquierda
    s += '<ellipse cx="200" cy="1350" rx="60" ry="12" fill="#000" opacity="0.14"/><rect x="180" y="1270" width="40" height="76" rx="6" fill="#FFF4DD" stroke="#D9C8A0" stroke-width="3"/>'
    s += '<path d="M200,1230 C188,1250 190,1268 200,1272 C210,1268 212,1250 200,1230 Z" fill="#FFC94A" stroke="#FF8A2A" stroke-width="3"/>'
    s += '<circle cx="200" cy="1250" r="60" fill="url(#cg)" opacity="0.6"/><defs><radialGradient id="cg"><stop offset="0" stop-color="#FFE9A8"/><stop offset="1" stop-color="#FFE9A8" stop-opacity="0"/></radialGradient></defs>'
    s += '<path d="M290,1300 C290,1340 310,1344 330,1344 C350,1344 370,1340 370,1300 Z" fill="#FFFFFF" opacity="0.55" stroke="#B9B2C4" stroke-width="3"/><path d="M330,1344 L330,1386 M300,1388 L360,1388" stroke="#B9B2C4" stroke-width="4"/>'
    s += '<path d="M292,1312 C310,1322 350,1322 368,1312 L368,1300 L292,1300 Z" fill="#8E1F3A" opacity="0.85"/>'
    return s
