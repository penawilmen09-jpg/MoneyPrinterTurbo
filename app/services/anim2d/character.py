"""Personaje vectorial por capas para KING DRAMA (estilo manhwa + modo chibi).

Todo el personaje se dibuja en código como SVG (rutas Bézier, degradados y
trazos), sin imágenes externas. ``draw(pose)`` devuelve un grupo SVG; el
renderizador lo rasteriza con Cairo en cada fotograma.

Espacio de coordenadas del personaje: origen en el centro de la cara, +x a la
derecha de la pantalla, +y hacia abajo, unidades en píxeles (escala 1 = cabeza
de ~430 px de alto).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional


def f(v: float) -> str:
    return f"{v:.1f}"


# --------------------------------------------------------------------------
# Paleta
# --------------------------------------------------------------------------
SKIN = "#F8DABF"
SKIN_SH = "#EDBB9B"
SKIN_DK = "#D79877"
SKIN_LINE = "#8A4F3A"
HAIR = "#15171F"
HAIR_HI = "#5667A6"
SUIT = "#DCC6A3"
SUIT_SH = "#BFA47C"
SUIT_HI = "#EFE0C4"
SUIT_LINE = "#7C6140"
SHIRT = "#FFFFFF"
SHIRT_SH = "#DDE2EE"
TIE = "#74432A"
TIE_DK = "#4C2A19"
TIE_HI = "#A06B49"
GOLD = "#E8BC4C"
GOLD_DK = "#A87B1E"
PANTS = "#5B4532"


@dataclass
class Arm:
    target: tuple = (0.0, 0.0)  # muñeca, en espacio del personaje
    hand: str = "rest"
    rot: float = 0.0  # grados; relativo al antebrazo, o absoluto si abs_rot
    abs_rot: bool = False
    hscale: float = 1.0
    bend: int = 1  # lado del codo (+1 hacia abajo-fuera, -1 hacia arriba)
    cup: Optional[dict] = None  # {"tilt":deg, "level":0..1, "side":1/-1}
    watch: bool = False
    width: float = 1.0  # multiplicador del grosor de la manga (perspectiva)
    visible: bool = True


@dataclass
class Pose:
    # cabeza / cuerpo
    head_dx: float = 0.0
    head_dy: float = 0.0
    head_rot: float = 0.0
    head_scale: float = 1.0
    body_dx: float = 0.0
    body_dy: float = 0.0
    body_scale: float = 1.0
    lean: float = 0.0  # inclinación del torso (grados)
    breath: float = 0.0  # -1..1
    hair_lag: float = 0.0  # desfase del flequillo (grados)
    chibi: float = 0.0  # 0 manhwa .. 1 chibi
    # ojos
    eye_l: float = 1.0
    eye_r: float = 1.0
    squint_l: float = 0.0
    squint_r: float = 0.0
    eye_mode_l: str = "open"  # open | arc | cry | x
    eye_mode_r: str = "open"
    look_x: float = 0.0
    look_y: float = 0.0
    sparkle: float = 0.0  # ojos brillantes
    # cejas
    brow_y_l: float = 0.0
    brow_y_r: float = 0.0
    brow_tilt_l: float = 0.0  # + = interior hacia abajo (enojo)
    brow_tilt_r: float = 0.0
    brow_arch_l: float = 0.0
    brow_arch_r: float = 0.0
    # boca
    m_open: float = 0.0
    m_width: float = 1.0
    m_round: float = 0.0
    m_smile: float = 0.1
    m_teeth: float = 0.0
    m_tongue: float = 0.0
    m_smirk: float = 0.0
    m_cat: float = 0.0  # boca de gato :3
    # extras
    blush: float = 0.0
    sweat: float = 0.0
    vein: float = 0.0
    tears: float = 0.0
    shade: float = 0.0  # sombra oscura sobre los ojos (indignación)
    # brazos
    arm_l: Arm = field(default_factory=Arm)  # lado izquierdo de la pantalla
    arm_r: Arm = field(default_factory=Arm)  # lado derecho de la pantalla (reloj)
    tie_tug: float = 0.0
    pants: bool = False


# --------------------------------------------------------------------------
# Utilidades de trazo
# --------------------------------------------------------------------------
def cap(x1, y1, x2, y2, w, fill, line, lw=3.0):
    """Cápsula con contorno (dedos, mangas)."""
    return (
        f'<path d="M{f(x1)},{f(y1)} L{f(x2)},{f(y2)}" stroke="{line}" '
        f'stroke-width="{f(w + lw * 2)}" stroke-linecap="round" fill="none"/>'
        f'<path d="M{f(x1)},{f(y1)} L{f(x2)},{f(y2)}" stroke="{fill}" '
        f'stroke-width="{f(w)}" stroke-linecap="round" fill="none"/>'
    )


def ease(t):
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------
# Definiciones (degradados)
# --------------------------------------------------------------------------
def defs(u: str) -> str:
    return f"""
<linearGradient id="{u}skin" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#FFE6CF"/><stop offset="0.55" stop-color="{SKIN}"/>
  <stop offset="1" stop-color="{SKIN_SH}"/></linearGradient>
<linearGradient id="{u}neck" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{SKIN_DK}"/><stop offset="0.35" stop-color="{SKIN_SH}"/>
  <stop offset="1" stop-color="{SKIN}"/></linearGradient>
<linearGradient id="{u}suit" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{SUIT_SH}"/><stop offset="0.28" stop-color="{SUIT}"/>
  <stop offset="0.5" stop-color="{SUIT_HI}"/><stop offset="0.72" stop-color="{SUIT}"/>
  <stop offset="1" stop-color="{SUIT_SH}"/></linearGradient>
<linearGradient id="{u}suitv" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{SUIT_HI}"/><stop offset="1" stop-color="{SUIT}"/></linearGradient>
<linearGradient id="{u}sleeve" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{SUIT_HI}"/><stop offset="1" stop-color="{SUIT}"/></linearGradient>
<linearGradient id="{u}hair" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#2B3254"/><stop offset="0.45" stop-color="#171A27"/>
  <stop offset="1" stop-color="#0C0D14"/></linearGradient>
<linearGradient id="{u}tie" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{TIE_DK}"/><stop offset="0.45" stop-color="{TIE_HI}"/>
  <stop offset="1" stop-color="{TIE_DK}"/></linearGradient>
<linearGradient id="{u}gold" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#FFF0A8"/><stop offset="0.5" stop-color="{GOLD}"/>
  <stop offset="1" stop-color="{GOLD_DK}"/></linearGradient>
<radialGradient id="{u}iris" cx="0.5" cy="0.62" r="0.62">
  <stop offset="0" stop-color="#B9773F"/><stop offset="0.35" stop-color="#5A3320"/>
  <stop offset="0.78" stop-color="#1D1010"/><stop offset="1" stop-color="#0A0606"/></radialGradient>
<radialGradient id="{u}blush" cx="0.5" cy="0.5" r="0.5">
  <stop offset="0" stop-color="#FF7A8A" stop-opacity="0.75"/>
  <stop offset="1" stop-color="#FF7A8A" stop-opacity="0"/></radialGradient>
<radialGradient id="{u}cheek" cx="0.5" cy="0.5" r="0.5">
  <stop offset="0" stop-color="#FFB7A5" stop-opacity="0.55"/>
  <stop offset="1" stop-color="#FFB7A5" stop-opacity="0"/></radialGradient>
<linearGradient id="{u}lip" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#C9707A"/><stop offset="1" stop-color="#E58E94"/></linearGradient>
<linearGradient id="{u}shade" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#2A0E22" stop-opacity="0.85"/>
  <stop offset="1" stop-color="#2A0E22" stop-opacity="0"/></linearGradient>
<linearGradient id="{u}pants" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#46341F"/><stop offset="0.5" stop-color="{PANTS}"/>
  <stop offset="1" stop-color="#46341F"/></linearGradient>
"""


# --------------------------------------------------------------------------
# Cabello
# --------------------------------------------------------------------------
def hair_back(u):
    return (
        f'<path d="M-166,60 C-200,-90 -150,-262 0,-268 C150,-262 200,-90 166,60 '
        f'C160,84 140,96 120,92 L-120,92 C-140,96 -160,84 -166,60 Z" '
        f'fill="url(#{u}hair)" stroke="#07080D" stroke-width="3"/>'
    )


def hair_front(u, lag=0.0):
    """Flequillo peinado hacia un lado, con mechones y brillos."""
    main = (
        "M-152,50 C-188,-70 -154,-232 -20,-262 C 40,-278 112,-258 152,-196 "
        "C 188,-140 176,-50 154,50 "
        "C 152,10 150,-30 142,-54 "          # sien derecha
        "C 132,-76 120,-88 112,-94 "         # mechón D
        "C 106,-100 96,-108 90,-114 "
        "C 80,-100 66,-94 52,-98 "           # mechón C
        "C 44,-108 36,-116 30,-124 "
        "C 22,-96 4,-70 -12,-54 "            # mechón fino central
        "C -22,-72 -28,-100 -30,-126 "
        "C -46,-108 -66,-98 -84,-100 "       # mechón A
        "C -96,-106 -100,-112 -104,-122 "
        "C -118,-104 -128,-86 -134,-66 "
        "C -142,-38 -150,10 -152,50 Z"
    )
    out = f'<g transform="rotate({f(lag)} 0 -170)">'
    out += f'<path d="{main}" fill="url(#{u}hair)" stroke="#07080D" stroke-width="3" stroke-linejoin="round"/>'
    # brillos de mechones
    hi = [
        "M-120,-196 C-80,-236 -10,-244 40,-234",
        "M-150,-120 C-132,-170 -100,-196 -70,-208",
        "M30,-236 C90,-224 138,-190 156,-130",
        "M-96,-98 C-70,-130 -40,-150 -10,-160",
        "M 58,-170 C 80,-150 96,-130 104,-108",
    ]
    for i, d in enumerate(hi):
        out += (
            f'<path d="{d}" fill="none" stroke="{HAIR_HI}" stroke-width="{6 - i % 2 * 2}" '
            f'stroke-linecap="round" opacity="{0.55 - i * 0.05:.2f}"/>'
        )
    # líneas de mechón
    strands = [
        "M-60,-250 C-80,-190 -92,-140 -90,-60",
        "M-10,-262 C-20,-200 -30,-150 -26,-100",
        "M44,-262 C40,-200 42,-150 30,-90",
        "M110,-236 C100,-190 90,-150 84,-90",
        "M-130,-210 C-142,-160 -150,-110 -140,-50",
        "M150,-200 C156,-150 150,-90 138,-60",
    ]
    for d in strands:
        out += f'<path d="{d}" fill="none" stroke="#06070C" stroke-width="2.2" opacity="0.7" stroke-linecap="round"/>'
    out += "</g>"
    return out


# --------------------------------------------------------------------------
# Rostro
# --------------------------------------------------------------------------
FACE_PATH = (
    "M-148,-70 C-156,30 -142,110 -104,166 C-84,192 -56,224 -26,238 Q0,246 26,238 "
    "C56,224 84,192 104,166 C142,110 156,30 148,-70 C138,-196 -138,-196 -148,-70 Z"
)


def eye_shape(h_up, h_lo):
    # ojo derecho de la pantalla; interior en x=-40, exterior en x=+46
    return (
        f"M-40,5 C-20,{f(-1.05 * h_up - 3)} 20,{f(-1.15 * h_up - 5)} 46,-3 "
        f"C28,{f(0.55 * h_lo + 1)} -18,{f(0.62 * h_lo + 2)} -40,5 Z"
    )


def eye(u, side, open_, squint, mode, look, sparkle, uid_n, tears=0.0):
    """side: +1 ojo derecho de pantalla, -1 izquierdo (espejado)."""
    x = 68 * side
    out = f'<g transform="translate({f(x)},10) scale({f(1.17 * side)},1.17)">'
    if mode == "arc":  # ^ ^ feliz
        out += (
            '<path d="M-40,9 Q3,-34 48,4" fill="none" stroke="#150C0C" stroke-width="8" stroke-linecap="round"/>'
            '<path d="M-30,17 Q6,-8 40,12" fill="none" stroke="#C98F73" stroke-width="2.5" stroke-linecap="round" opacity="0.7"/>'
        )
        out += "</g>"
        return out
    if mode == "x":  # > <
        out += (
            '<path d="M-34,-20 L26,2 L-34,24" fill="none" stroke="#150C0C" stroke-width="9" '
            'stroke-linecap="round" stroke-linejoin="round" transform="scale(-1,1) translate(-6,0)"/>'
        )
        out += "</g>"
        return out
    if mode == "cry" or open_ < 0.1:  # cerrado (curva)
        sag = 14 if mode == "cry" else 11
        out += (
            f'<path d="M-40,3 Q4,{sag + 2} 48,-4" fill="none" stroke="#150C0C" stroke-width="7.5" stroke-linecap="round"/>'
            f'<path d="M44,-4 L58,-12" stroke="#150C0C" stroke-width="5" stroke-linecap="round"/>'
            '<path d="M-30,-12 Q6,-24 40,-18" fill="none" stroke="#C98F73" stroke-width="2.2" opacity="0.6" stroke-linecap="round"/>'
        )
        out += "</g>"
        return out

    h_up = 36 * min(open_, 1.25)
    h_lo = 34 * (1 - 0.45 * squint)
    cid = f"{u}ec{uid_n}"
    shp = eye_shape(h_up, h_lo)
    out += f'<clipPath id="{cid}"><path d="{shp}"/></clipPath>'
    out += f'<path d="{shp}" fill="#FFFFFF"/>'
    lx, ly = look
    cx, cy = 3 + lx * 11, 1 + ly * 9
    out += f'<g clip-path="url(#{cid})">'
    out += f'<circle cx="{f(cx)}" cy="{f(cy)}" r="31" fill="url(#{u}iris)"/>'
    out += f'<circle cx="{f(cx)}" cy="{f(cy)}" r="13" fill="#050303"/>'
    # sombra del párpado sobre el iris
    out += (
        f'<path d="M-46,-60 L56,-60 L56,{f(-0.2 * h_up - 2)} C 20,{f(-0.52 * h_up + 4)} -20,{f(-0.5 * h_up + 4)} -46,{f(-0.2 * h_up)} Z" '
        'fill="#000" opacity="0.18"/>'
    )
    # brillos manhwa
    out += f'<ellipse cx="{f(cx - 9)}" cy="{f(cy - 9)}" rx="8.5" ry="9.5" fill="#fff" opacity="0.97"/>'
    out += f'<circle cx="{f(cx + 10)}" cy="{f(cy + 10)}" r="4.2" fill="#fff" opacity="0.9"/>'
    out += f'<path d="M{f(cx - 14)},{f(cy + 13)} Q{f(cx)},{f(cy + 22)} {f(cx + 14)},{f(cy + 13)}" stroke="#E8A56A" stroke-width="3" fill="none" opacity="0.55"/>'
    if sparkle > 0.05:
        s = 0.7 + sparkle * 0.7
        out += (
            f'<g transform="translate({f(cx + 4)},{f(cy - 2)}) scale({s:.2f})" fill="#fff" opacity="{min(1, sparkle):.2f}">'
            '<path d="M0,-17 L3.5,-3.5 L17,0 L3.5,3.5 L0,17 L-3.5,3.5 L-17,0 L-3.5,-3.5 Z"/></g>'
        )
    out += "</g>"
    # pestaña superior gruesa con aleta
    up = (
        f"M-42,5 C-20,{f(-1.05 * h_up - 3)} 20,{f(-1.15 * h_up - 5)} 46,-3 "
        f"C60,-8 62,-16 66,-22 C58,-12 52,-12 47,-10 "
        f"C20,{f(-1.15 * h_up - 14)} -22,{f(-1.05 * h_up - 12)} -42,-1 Z"
    )
    out += f'<path d="{up}" fill="#120A0B" stroke="#120A0B" stroke-width="2.2" stroke-linejoin="round"/>'
    out += (
        f'<path d="M-40,5 C-18,{f(0.62 * h_lo + 3)} 28,{f(0.55 * h_lo + 2)} 46,-2" fill="none" '
        'stroke="#5A3328" stroke-width="2.4" stroke-linecap="round" opacity="0.8"/>'
    )
    # pliegue del párpado
    out += (
        f'<path d="M-34,{f(-1.0 * h_up - 12)} C-8,{f(-1.35 * h_up - 18)} 24,{f(-1.35 * h_up - 18)} 46,{f(-1.0 * h_up - 12)}" '
        'fill="none" stroke="#B9806A" stroke-width="2.2" stroke-linecap="round" opacity="0.65"/>'
    )
    out += "</g>"
    return out


def brow(u, side, lift, tilt, arch):
    x = 70 * side
    y = -66 - lift
    # forma de ceja afilada: interior grueso, exterior fino
    a = 6 + arch * 16
    d = (
        f"M-40,4 Q-4,{f(-14 - a)} 50,{f(-6 + arch * 3)} "
        f"Q 2,{f(-4 - a * 0.5)} -40,12 Z"
    )
    return (
        f'<g transform="translate({f(x)},{f(y)}) rotate({f(tilt * side)}) scale({side},1)">'
        f'<path d="{d}" fill="#14141C" stroke="#14141C" stroke-width="5" stroke-linejoin="round"/></g>'
    )


def mouth(u, p: Pose):
    o, w, rnd, sm = p.m_open, p.m_width, p.m_round, p.m_smile
    hw = 30 * w * (1 - 0.5 * rnd) + 4
    cy = 0.0
    sk = p.m_smirk
    cl_y = cy - sm * 13  # esquina izquierda
    cr_y = cy - sm * 13 - sk * 12
    out = '<g transform="translate(0,150)">'
    if o < 0.06:
        # boca cerrada
        mid = cy + 3 + sm * 12 + p.m_cat * 6
        out += (
            f'<path d="M{f(-hw)},{f(cl_y)} Q{f(-hw * 0.45)},{f(mid + 4)} 0,{f(mid)} Q{f(hw * 0.45)},{f(mid + 4)} {f(hw)},{f(cr_y)}" '
            f'fill="none" stroke="#A9525C" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        # labio inferior suave
        out += (
            f'<path d="M{f(-hw * 0.55)},{f(mid + 14)} Q0,{f(mid + 22 + sm * 3)} {f(hw * 0.55)},{f(mid + 14)}" '
            f'fill="none" stroke="{SKIN_DK}" stroke-width="3" stroke-linecap="round" opacity="0.6"/>'
        )
        if sm > 0.5:
            out += f'<path d="M{f(-hw - 6)},{f(cl_y - 4)} q-3,6 2,12" stroke="{SKIN_DK}" stroke-width="2.5" fill="none" stroke-linecap="round"/>'
            out += f'<path d="M{f(hw + 6)},{f(cr_y - 4)} q3,6 -2,12" stroke="{SKIN_DK}" stroke-width="2.5" fill="none" stroke-linecap="round"/>'
        out += "</g>"
        return out
    depth = o * 40 * (0.8 + 0.4 * rnd)
    top_c = -9 - 3 * o - 0.0
    outer = (
        f"M{f(-hw)},{f(cl_y)} C{f(-hw * 0.7)},{f(top_c + cl_y * 0.3)} {f(-hw * 0.28)},{f(top_c - 3)} 0,{f(top_c + 1)} "
        f"C{f(hw * 0.28)},{f(top_c - 3)} {f(hw * 0.7)},{f(top_c + cr_y * 0.3)} {f(hw)},{f(cr_y)} "
        f"C{f(hw * 0.95)},{f(cr_y + depth * 1.05 + 3)} {f(hw * 0.4)},{f(cy + depth * 1.18 + 5)} 0,{f(cy + depth * 1.18 + 5)} "
        f"C{f(-hw * 0.4)},{f(cy + depth * 1.18 + 5)} {f(-hw * 0.95)},{f(cl_y + depth * 1.05 + 3)} {f(-hw)},{f(cl_y)} Z"
    )
    cid = f"{u}mc"
    out += f'<clipPath id="{cid}"><path d="{outer}"/></clipPath>'
    out += f'<path d="{outer}" fill="#5E1823"/>'
    out += f'<g clip-path="url(#{cid})">'
    out += f'<ellipse cx="0" cy="{f(cy + depth * 1.2 + 4)}" rx="{f(hw * 0.7)}" ry="{f(10 + depth * 0.5 + p.m_tongue * 8)}" fill="#E6727F"/>'
    out += f'<path d="M{f(-hw * 0.5)},{f(cy + depth * 0.95)} Q0,{f(cy + depth * 0.75)} {f(hw * 0.5)},{f(cy + depth * 0.95)}" stroke="#C4505F" stroke-width="2.5" fill="none"/>'
    if p.m_teeth > 0.02:
        th = 6 + p.m_teeth * 16 + o * 5
        out += (
            f'<path d="M{f(-hw * 0.88)},{f(top_c - 6)} L{f(hw * 0.88)},{f(top_c - 6)} L{f(hw * 0.8)},{f(top_c - 6 + th)} '
            f'Q0,{f(top_c - 3 + th * 1.18)} {f(-hw * 0.8)},{f(top_c - 6 + th)} Z" fill="#FFFFFF"/>'
            f'<path d="M{f(-hw * 0.4)},{f(top_c)} L{f(-hw * 0.4)},{f(top_c + th * 0.9)} M0,{f(top_c)} L0,{f(top_c + th)} M{f(hw * 0.4)},{f(top_c)} L{f(hw * 0.4)},{f(top_c + th * 0.9)}" '
            'stroke="#D9DDE8" stroke-width="1.6"/>'
        )
        if o > 0.55:  # dientes inferiores
            out += f'<path d="M{f(-hw * 0.7)},{f(cy + depth * 1.18 + 2)} Q0,{f(cy + depth * 1.18 - 14)} {f(hw * 0.7)},{f(cy + depth * 1.18 + 2)} L{f(hw * 0.7)},{f(cy + depth * 1.18 + 8)} L{f(-hw * 0.7)},{f(cy + depth * 1.18 + 8)} Z" fill="#F4F4F8" opacity="0.9"/>'
    out += "</g>"
    out += f'<path d="{outer}" fill="none" stroke="#7A2B38" stroke-width="3.2" stroke-linejoin="round"/>'
    # labio superior / inferior
    out += (
        f'<path d="M{f(-hw * 0.62)},{f(cy + depth * 1.18 + 12)} Q0,{f(cy + depth * 1.18 + 20)} {f(hw * 0.62)},{f(cy + depth * 1.18 + 12)}" '
        f'fill="none" stroke="{SKIN_DK}" stroke-width="3" stroke-linecap="round" opacity="0.55"/>'
    )
    out += "</g>"
    return out


def face(u, p: Pose):
    out = f'<path d="{FACE_PATH}" fill="url(#{u}skin)" stroke="{SKIN_LINE}" stroke-width="3.6" stroke-linejoin="round"/>'
    # orejas
    for s in (-1, 1):
        out += (
            f'<g transform="translate({152 * s},28) scale({s},1)">'
            f'<path d="M-4,-34 C26,-38 34,16 8,48 C2,56 -6,52 -6,46 Z" fill="{SKIN_SH}" stroke="{SKIN_LINE}" stroke-width="3"/>'
            f'<path d="M6,-14 C16,-12 18,12 6,26" fill="none" stroke="{SKIN_DK}" stroke-width="2.5"/></g>'
        )
    # volver a pintar la cara sobre las orejas
    out += f'<path d="{FACE_PATH}" fill="url(#{u}skin)" stroke="{SKIN_LINE}" stroke-width="3.6" stroke-linejoin="round"/>'
    # sombreado de mandíbula
    out += (
        f'<path d="M-146,20 C-140,110 -112,176 -64,214 Q-90,150 -100,70 Z" fill="{SKIN_DK}" opacity="0.28"/>'
        f'<path d="M146,20 C140,110 112,176 64,214 Q90,150 100,70 Z" fill="{SKIN_DK}" opacity="0.18"/>'
    )
    # sombra del flequillo sobre la frente
    out += f'<path d="M-148,-70 C-100,-60 -40,-52 20,-62 C80,-70 120,-70 150,-70 L150,-110 L-148,-110 Z" fill="{SKIN_DK}" opacity="0.30"/>'
    # rubor
    b = p.blush
    if b > 0.01:
        for s in (-1, 1):
            out += f'<ellipse cx="{98 * s}" cy="96" rx="52" ry="30" fill="url(#{u}blush)" opacity="{min(1, b):.2f}"/>'
    out += f'<ellipse cx="-96" cy="96" rx="46" ry="26" fill="url(#{u}cheek)"/><ellipse cx="96" cy="96" rx="46" ry="26" fill="url(#{u}cheek)"/>'
    # nariz
    out += (
        f'<path d="M7,48 Q14,78 3,92 Q-2,98 -10,93" fill="none" stroke="{SKIN_DK}" stroke-width="3.4" stroke-linecap="round"/>'
        f'<path d="M-3,100 Q-14,98 -16,90" fill="none" stroke="{SKIN_LINE}" stroke-width="2.6" stroke-linecap="round" opacity="0.8"/>'
        f'<path d="M7,98 Q14,97 15,90" fill="none" stroke="{SKIN_LINE}" stroke-width="2.6" stroke-linecap="round" opacity="0.8"/>'
        f'<ellipse cx="-1" cy="88" rx="6" ry="4" fill="#fff" opacity="0.35"/>'
    )
    # ojos
    out += eye(u, -1, p.eye_l, p.squint_l, p.eye_mode_l, (p.look_x, p.look_y), p.sparkle, "L", p.tears)
    out += eye(u, 1, p.eye_r, p.squint_r, p.eye_mode_r, (p.look_x, p.look_y), p.sparkle, "R", p.tears)
    # sombra de indignación sobre los ojos
    if p.shade > 0.02:
        out += f'<path d="M-146,-80 L146,-80 L146,10 C100,40 -100,40 -146,10 Z" fill="url(#{u}shade)" opacity="{min(1, p.shade) * 0.6:.2f}"/>'
    out += mouth(u, p)
    # sombra bajo labio inferior / mentón
    out += f'<path d="M-30,206 Q0,220 30,206" fill="none" stroke="{SKIN_DK}" stroke-width="3" opacity="0.35" stroke-linecap="round"/>'
    # lágrimas
    if p.tears > 0.02:
        t = p.tears
        for s in (-1, 1):
            out += (
                f'<path d="M{64 * s},44 C{(64 + 26) * s},{44 + 40 * t} {(64 + 50) * s},{44 + 120 * t} {(64 + 78) * s},{44 + 220 * t} '
                f'L{(64 + 34) * s},{44 + 200 * t} C{(64 + 20) * s},{44 + 110 * t} {(64 + 8) * s},{44 + 60 * t} {64 * s},44 Z" '
                f'fill="#7FD0FF" opacity="0.92" stroke="#2E8FD0" stroke-width="3"/>'
            )
            out += f'<ellipse cx="{(64 + 6) * s}" cy="{56 + 20 * t}" rx="26" ry="9" fill="#BFEAFF" opacity="0.9"/>'
    return out


# --------------------------------------------------------------------------
# Torso y ropa
# --------------------------------------------------------------------------
def torso(u, p: Pose):
    out = ""
    pants_y = 1060
    if p.pants:
        out += (
            f'<path d="M-290,{pants_y - 40} L-300,1700 L300,1700 L290,{pants_y - 40} Z" fill="url(#{u}pants)" stroke="#2B2013" stroke-width="4"/>'
            f'<rect x="-296" y="{pants_y - 70}" width="592" height="46" rx="8" fill="#3A2A18" stroke="#1D140B" stroke-width="3"/>'
            f'<rect x="-30" y="{pants_y - 66}" width="60" height="38" rx="6" fill="url(#{u}gold)" stroke="{GOLD_DK}" stroke-width="3"/>'
            f'<rect x="-16" y="{pants_y - 56}" width="32" height="18" rx="3" fill="#3A2A18"/>'
        )
    body = (
        "M-88,258 C-150,276 -236,292 -296,346 C-332,384 -342,480 -348,600 "
        f"L-356,{pants_y} Q0,{pants_y + 26} 356,{pants_y} L348,600 "
        "C342,480 332,384 296,346 C236,292 150,276 88,258 Z"
    )
    out += f'<path d="{body}" fill="url(#{u}suit)" stroke="{SUIT_LINE}" stroke-width="4.5" stroke-linejoin="round"/>'
    # camisa (V)
    out += (
        f'<path d="M-92,258 L-72,312 L-30,{pants_y - 40} L30,{pants_y - 40} L72,312 L92,258 Z" '
        f'fill="{SHIRT}" stroke="#9AA0B5" stroke-width="3"/>'
        f'<path d="M-40,420 L-30,{pants_y - 40} L-8,{pants_y - 40} L-12,420 Z" fill="{SHIRT_SH}" opacity="0.7"/>'
    )
    # botonadura
    for by in (860, 960):
        out += f'<circle cx="0" cy="{by}" r="9" fill="url(#{u}gold)" stroke="{GOLD_DK}" stroke-width="2"/>'
    return out


def collar_tie_lapels(u, p: Pose):
    tug = p.tie_tug
    out = ""
    # cuello (piel) con sombra
    out += (
        f'<path d="M-66,170 C-64,230 -66,262 -86,290 L86,290 C66,262 64,230 66,170 Z" fill="url(#{u}neck)" '
        f'stroke="{SKIN_LINE}" stroke-width="3.4" stroke-linejoin="round"/>'
        f'<path d="M-62,200 Q0,268 62,200 L62,150 L-62,150 Z" fill="{SKIN_DK}" opacity="0.5"/>'
    )
    # cuello de camisa
    out += (
        f'<path d="M-82,248 L-10,300 L-30,352 L-110,316 Z" fill="{SHIRT}" stroke="#9AA0B5" stroke-width="3" stroke-linejoin="round"/>'
        f'<path d="M82,248 L10,300 L30,352 L110,316 Z" fill="{SHIRT}" stroke="#9AA0B5" stroke-width="3" stroke-linejoin="round"/>'
        f'<path d="M-82,248 L-96,276 L-110,316" fill="none" stroke="{SHIRT_SH}" stroke-width="5"/>'
    )
    # corbata
    ky = 312 + tug * 8
    blade_end = 790 - tug * 20
    out += (
        f'<path d="M-24,{f(ky + 24)} L-52,{f(blade_end - 40)} L0,{f(blade_end + 24)} L52,{f(blade_end - 40)} L24,{f(ky + 24)} Z" '
        f'fill="url(#{u}tie)" stroke="{TIE_DK}" stroke-width="3.4" stroke-linejoin="round"/>'
    )
    for i in range(1, 9):  # rayas diagonales
        yy = ky + 60 + i * 56
        if yy < blade_end - 30:
            out += f'<path d="M-{36 + i * 1.4:.0f},{f(yy)} L{36 + i * 1.4:.0f},{f(yy - 26)}" stroke="{TIE_HI}" stroke-width="5" opacity="0.5" stroke-linecap="round"/>'
    out += (
        f'<path d="M-30,{f(ky - 16)} L30,{f(ky - 16)} L38,{f(ky + 14)} L-38,{f(ky + 14)} Z" fill="url(#{u}tie)" '
        f'stroke="{TIE_DK}" stroke-width="3.4" stroke-linejoin="round"/>'
        f'<path d="M-24,{f(ky + 14)} Q0,{f(ky + 36)} 24,{f(ky + 14)} L26,{f(ky + 30)} L-26,{f(ky + 30)} Z" fill="{TIE_DK}" opacity="0.85"/>'
        f'<path d="M-22,{f(ky - 10)} Q-4,{f(ky - 2)} -6,{f(ky + 12)}" fill="none" stroke="{TIE_HI}" stroke-width="3.2" opacity="0.7"/>'
    )
    # solapas
    lap = (
        "M-92,262 L-182,370 L-140,402 L-200,520 L-34,770 L-22,730 L-70,520 L-86,330 Z"
    )
    out += f'<path d="{lap}" fill="url(#{u}suitv)" stroke="{SUIT_LINE}" stroke-width="4" stroke-linejoin="round"/>'
    out += f'<path d="{lap}" transform="scale(-1,1)" fill="url(#{u}suitv)" stroke="{SUIT_LINE}" stroke-width="4" stroke-linejoin="round"/>'
    for s in (-1, 1):
        out += (
            f'<path d="M{-170 * s},392 L{-188 * s},508 L{-46 * s},730" fill="none" stroke="{SUIT_LINE}" stroke-width="2.2" '
            f'stroke-dasharray="7 6" opacity="0.7"/>'
            f'<path d="M{-100 * s},300 Q{-150 * s},350 {-176 * s},372" fill="none" stroke="{SUIT_HI}" stroke-width="5" opacity="0.8" stroke-linecap="round"/>'
        )
    # pañuelo de bolsillo y pin dorado
    out += (
        f'<path d="M150,540 L226,530 L232,566 L158,578 Z" fill="#FFFFFF" stroke="#9AA0B5" stroke-width="2.6"/>'
        f'<path d="M156,540 L170,520 L186,538 L204,516 L222,532" fill="#F4F6FB" stroke="#9AA0B5" stroke-width="2.6" stroke-linejoin="round"/>'
        f'<circle cx="-150" cy="470" r="9" fill="url(#{u}gold)" stroke="{GOLD_DK}" stroke-width="2"/>'
        f'<path d="M-152,462 l-3,-3" stroke="#fff" stroke-width="2"/>'
    )
    return out


# --------------------------------------------------------------------------
# Manos
# --------------------------------------------------------------------------
def _hand_parts(u, kind: str):
    sk, ln = f"url(#{u}skin)", SKIN_LINE
    fl = SKIN
    out = ""

    def fing(x1, y1, x2, y2, w=21):
        return cap(x1, y1, x2, y2, w, fl, ln, 2.6)

    def palm(path):
        return f'<path d="{path}" fill="{sk}" stroke="{ln}" stroke-width="3" stroke-linejoin="round"/>'

    if kind in ("rest", "open", "palm"):
        # palma abierta, dedos hacia arriba, pulgar a la izquierda
        out += fing(-27, -76, -31, -126, 20)
        out += fing(-9, -84, -10, -140, 21)
        out += fing(10, -84, 12, -136, 21)
        out += fing(28, -76, 34, -118, 19)
        out += fing(-38, -26, -66, -62, 22)
        out += palm("M-38,2 C-48,-30 -44,-66 -34,-90 L34,-90 C46,-60 46,-26 36,2 Z")
        out += f'<path d="M-22,-30 Q0,-20 22,-34" fill="none" stroke="{SKIN_DK}" stroke-width="2.5" opacity="0.6"/>'
    elif kind == "fist":
        out += palm("M-40,4 C-50,-28 -46,-64 -36,-84 L38,-84 C50,-60 50,-24 38,4 Z")
        for i, x in enumerate((-24, -8, 8, 24)):
            out += cap(x - 6, -62 - (i % 2) * 2, x + 6, -62 - (i % 2) * 2, 22, fl, ln, 2.4)
        out += cap(-34, -22, 14, -44, 24, fl, ln, 2.6)
    elif kind == "point":
        out += palm("M-40,4 C-50,-28 -46,-56 -36,-70 L38,-70 C50,-52 50,-24 38,4 Z")
        out += fing(-22, -66, -22, -150, 23)
        out += f'<ellipse cx="-22" cy="-146" rx="8" ry="11" fill="#FFE9DA" stroke="{SKIN_DK}" stroke-width="2"/>'
        for i, x in enumerate((-4, 12, 28)):
            out += cap(x - 4, -50 - i * 2, x + 6, -50 - i * 2, 20, fl, ln, 2.4)
        out += cap(-34, -20, 10, -40, 22, fl, ln, 2.6)
    elif kind == "tie":  # pellizco en la corbata
        out += palm("M-40,4 C-50,-28 -46,-60 -34,-76 L38,-76 C50,-56 50,-24 38,4 Z")
        out += fing(-18, -70, -6, -112, 20)
        out += cap(-34, -36, -2, -100, 20, fl, ln, 2.6)
        for i, x in enumerate((8, 22, 34)):
            out += cap(x - 4, -56 - i * 2, x + 4, -56 - i * 2, 19, fl, ln, 2.4)
    elif kind == "heart":  # corazón coreano con los dedos
        out += palm("M-40,4 C-50,-28 -46,-56 -34,-70 L36,-70 C48,-52 50,-24 38,4 Z")
        for i, x in enumerate((-2, 14, 30)):
            out += cap(x - 4, -52 - i * 1.5, x + 4, -52 - i * 1.5, 18, fl, ln, 2.3)
        out += fing(-26, -64, 10, -128, 20)   # índice cruzado
        out += fing(-44, -30, -4, -112, 20)   # pulgar cruzado
        out += (
            '<g transform="translate(-10,-136) scale(1.0)">'
            '<path d="M0,16 C-30,-6 -26,-34 -8,-30 C-2,-29 0,-24 0,-20 C0,-24 2,-29 8,-30 C26,-34 30,-6 0,16 Z" '
            'fill="#FF4F7B" stroke="#C21F4E" stroke-width="3" stroke-linejoin="round"/>'
            '<path d="M-14,-18 q4,-8 10,-6" stroke="#FFD0DC" stroke-width="4" fill="none" stroke-linecap="round"/></g>'
        )
    elif kind == "cup":  # agarre de asa (el pulgar y el índice pellizcan)
        out += palm("M-34,6 C-44,-24 -40,-48 -30,-62 L30,-62 C42,-44 42,-20 32,6 Z")
        for i, x in enumerate((-18, -2, 14)):
            out += cap(x - 6, -46 - i * 2, x + 10, -46 - i * 2, 19, fl, ln, 2.4)
        out += cap(-26, -22, 20, -60, 20, fl, ln, 2.6)
    return out


def cup_svg(u, tilt=0.0, level=0.8, steam=0.0, t=0.0):
    """Taza de porcelana con borde dorado; origen en el centro del cuerpo."""
    out = f'<g transform="rotate({f(tilt)})">'
    # asa (a la izquierda)
    out += (
        '<path d="M-60,-22 C-108,-30 -108,28 -56,26" fill="none" stroke="#9AA0B5" stroke-width="20" stroke-linecap="round"/>'
        '<path d="M-60,-22 C-108,-30 -108,28 -56,26" fill="none" stroke="#FFFFFF" stroke-width="13" stroke-linecap="round"/>'
    )
    out += (
        '<path d="M-72,-44 L72,-44 C72,40 40,66 0,66 C-40,66 -72,40 -72,-44 Z" fill="#FFFFFF" stroke="#9AA0B5" stroke-width="4" stroke-linejoin="round"/>'
        '<path d="M-60,-6 C-40,40 -10,60 20,58 C-20,66 -60,40 -66,-6 Z" fill="#E4E8F2"/>'
        f'<path d="M-70,-28 L70,-28" stroke="{GOLD}" stroke-width="6"/>'
        f'<path d="M-68,-40 L68,-40" stroke="{GOLD}" stroke-width="3" opacity="0.8"/>'
        '<ellipse cx="0" cy="-44" rx="72" ry="14" fill="#F6F8FC" stroke="#9AA0B5" stroke-width="4"/>'
        f'<ellipse cx="0" cy="-43" rx="62" ry="10" fill="#4A2A18"/>'
        f'<ellipse cx="-10" cy="-45" rx="40" ry="5" fill="#8B5A3A" opacity="0.8"/>'
    )
    out += f'<path d="M46,-20 C54,6 46,30 30,44" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity="0.8"/>'
    out += "</g>"
    return out


def saucer_svg():
    return (
        '<ellipse cx="0" cy="62" rx="118" ry="26" fill="#FFFFFF" stroke="#9AA0B5" stroke-width="4"/>'
        f'<ellipse cx="0" cy="58" rx="112" ry="22" fill="#F1F4FA"/>'
        f'<ellipse cx="0" cy="58" rx="114" ry="23" fill="none" stroke="{GOLD}" stroke-width="3"/>'
    )


def watch_svg(u):
    return (
        # pulsera
        f'<rect x="-44" y="-16" width="88" height="34" rx="9" fill="url(#{u}gold)" stroke="{GOLD_DK}" stroke-width="3"/>'
        + "".join(f'<path d="M{x},-14 L{x},16" stroke="{GOLD_DK}" stroke-width="1.6" opacity="0.8"/>' for x in (-30, -16, 16, 30))
        + f'<circle cx="0" cy="0" r="34" fill="url(#{u}gold)" stroke="{GOLD_DK}" stroke-width="3.4"/>'
        f'<circle cx="0" cy="0" r="27" fill="#101A33" stroke="#F7E7A4" stroke-width="2.4"/>'
        + "".join(
            f'<path d="M{22 * math.sin(a):.1f},{-22 * math.cos(a):.1f} L{26 * math.sin(a):.1f},{-26 * math.cos(a):.1f}" stroke="#F7E7A4" stroke-width="2.4"/>'
            for a in [i * math.pi / 6 for i in range(12)]
        )
        + '<path d="M0,0 L9,-13" stroke="#F7E7A4" stroke-width="3" stroke-linecap="round"/>'
        '<path d="M0,0 L-5,-19" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/>'
        '<circle cx="0" cy="0" r="3" fill="#F7E7A4"/>'
        '<path d="M-14,-18 Q0,-26 18,-14" stroke="#fff" stroke-width="3" fill="none" opacity="0.5" stroke-linecap="round"/>'
        f'<rect x="31" y="-4" width="9" height="8" rx="2" fill="{GOLD_DK}"/>'
    )


def arm_geom(shoulder, arm: Arm, side: int):
    """IK de dos huesos. arm.target = origen de la mano; devuelve geometría."""
    sx, sy = shoulder
    L1, L2 = 205.0, 195.0
    hs = arm.hscale * 1.22
    hx, hy = arm.target
    wx, wy = hx, hy
    fa = math.pi / 2
    for _ in range(4):
        dx, dy = wx - sx, wy - sy
        dist = math.hypot(dx, dy) or 1.0
        d = max(60.0, min(dist, L1 + L2 - 2))
        base = math.atan2(dy, dx)
        cosA = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
        A = math.acos(max(-1.0, min(1.0, cosA)))
        # codo natural: siempre del lado de abajo / hacia afuera de la línea hombro-muñeca
        best = None
        for sg in (1, -1):
            an = base + sg * A
            cx_, cy_ = sx + L1 * math.cos(an), sy + L1 * math.sin(an)
            sc = (cy_ - sy) + 0.6 * side * (cx_ - sx)
            if best is None or sc > best[0]:
                best = (sc, an, cx_, cy_)
        _, ang, ex, ey = best
        cwx, cwy = sx + dx / dist * d, sy + dy / dist * d
        fa = math.atan2(cwy - ey, cwx - ex)
        wx, wy = hx - math.cos(fa) * 40 * hs, hy - math.sin(fa) * 40 * hs
    dx, dy = wx - sx, wy - sy
    dist = math.hypot(dx, dy) or 1.0
    d = max(60.0, min(dist, L1 + L2 - 2))
    wx, wy = sx + dx / dist * d, sy + dy / dist * d
    return {"E": (ex, ey), "W": (wx, wy), "fa": fa, "H": (wx + math.cos(fa) * 40 * hs, wy + math.sin(fa) * 40 * hs), "hs": hs}


def arm_svg(u, shoulder, arm: Arm, side: int, tnow: float = 0.0):
    if not arm.visible:
        return ""
    sx, sy = shoulder
    g = arm_geom(shoulder, arm, side)
    ex, ey = g["E"]
    wx, wy = g["W"]
    fa = g["fa"]
    hs = g["hs"]
    out = ""
    k = arm.width
    wS, wE, wW = 84 * k, 70 * k, 58 * k  # hombro, codo, muñeca (manga cónica)

    def limb(x0, y0, x1, y1, w0, w1_, grow=0.0):
        ddx, ddy = x1 - x0, y1 - y0
        ln = math.hypot(ddx, ddy) or 1.0
        px, py = -ddy / ln, ddx / ln
        a0, a1 = (w0 + grow) / 2, (w1_ + grow) / 2
        return (f'M{f(x0 + px * a0)},{f(y0 + py * a0)} L{f(x1 + px * a1)},{f(y1 + py * a1)} '
                f'L{f(x1 - px * a1)},{f(y1 - py * a1)} L{f(x0 - px * a0)},{f(y0 - py * a0)}Z')

    def joints(grow):
        return (f'<circle cx="{f(sx)}" cy="{f(sy)}" r="{f((wS + grow) / 2)}"/>'
                f'<circle cx="{f(ex)}" cy="{f(ey)}" r="{f((wE + grow) / 2)}"/>'
                f'<circle cx="{f(wx)}" cy="{f(wy)}" r="{f((wW + grow) / 2)}"/>')

    d_all = limb(sx, sy, ex, ey, wS, wE) + limb(ex, ey, wx, wy, wE, wW)
    d_out = limb(sx, sy, ex, ey, wS, wE, 9) + limb(ex, ey, wx, wy, wE, wW, 9)
    out += f'<g fill="{SUIT_LINE}" stroke="{SUIT_LINE}" stroke-width="0"><path d="{d_out}"/>{joints(9)}</g>'
    out += f'<g fill="{SUIT}"><path d="{d_all}"/>{joints(0)}</g>'
    # sombreado inferior (lado de la sombra) y brillo superior, siguiendo cada hueso
    for (x0, y0, x1, y1, w0, w1_) in ((sx, sy, ex, ey, wS, wE), (ex, ey, wx, wy, wE, wW)):
        ddx, ddy = x1 - x0, y1 - y0
        ln = math.hypot(ddx, ddy) or 1.0
        px, py = -ddy / ln, ddx / ln
        if py < 0:
            px, py = -px, -py  # normal hacia abajo
        for sign, col, fr, wd, op in ((1, SUIT_SH, 0.30, 0.28, 0.9), (-1, SUIT_HI, 0.30, 0.22, 0.85)):
            o0, o1 = sign * w0 * fr, sign * w1_ * fr
            out += (f'<path d="M{f(x0 + px * o0)},{f(y0 + py * o0)} L{f(x1 + px * o1)},{f(y1 + py * o1)}" stroke="{col}" '
                    f'stroke-width="{f(w1_ * wd)}" stroke-linecap="round" fill="none" opacity="{op}"/>')
    # arruga suave en el codo
    nx, ny = -math.sin(fa), math.cos(fa)
    out += (f'<path d="M{f(ex - 18)},{f(ey - 4)} q9,14 28,18" stroke="{SUIT_LINE}" stroke-width="2.6" fill="none" opacity="0.5" stroke-linecap="round"/>')
    deg = math.degrees(fa)
    out += f'<g transform="translate({f(wx)},{f(wy)}) rotate({f(deg)})">'
    out += (
        f'<rect x="-6" y="{f(-36 * arm.width)}" width="{f(28 * hs / 1.22)}" height="{f(72 * arm.width)}" rx="8" fill="#FFFFFF" stroke="#9AA0B5" stroke-width="3.4"/>'
        f'<circle cx="14" cy="{f(-22 * arm.width)}" r="4.2" fill="{GOLD}" stroke="{GOLD_DK}" stroke-width="1.5"/>'
    )
    out += "</g>"
    if arm.watch:
        out += (
            f'<g transform="translate({f(wx + math.cos(fa) * 38 * hs / 1.22)},{f(wy + math.sin(fa) * 38 * hs / 1.22)}) rotate({f(deg - 90)}) scale({f(0.95 * arm.width)})">'
            f'{watch_svg(u)}</g>'
        )
    hx, hy = g["H"]
    hrot = (arm.rot if arm.abs_rot else deg + 90 + arm.rot)
    out += f'<g transform="translate({f(hx)},{f(hy)}) rotate({f(hrot)}) scale({f(hs)})">'
    if arm.cup is not None:
        c = arm.cup
        side_c = c.get("side", 1)
        out += f'<g transform="translate({f(side_c * 92)},{f(-34)}) rotate({f(c.get("tilt", 0))}) scale({side_c},1)">{cup_svg(u)}</g>'
    out += _hand_parts(u, arm.hand)
    out += "</g>"
    return out


# --------------------------------------------------------------------------
# Personaje completo
# --------------------------------------------------------------------------
def draw(p: Pose, uid: str = "a", with_defs: bool = True, layer: str = "all") -> str:
    u = uid + "_"
    c = p.chibi
    # escala chibi: cabeza más grande, cuerpo más pequeño
    hs = p.head_scale * (1 + 0.5 * c)
    bs = p.body_scale * (1 - 0.46 * c)
    out = f"<g>"
    if with_defs:
        out += f"<defs>{defs(u)}</defs>"
    breath = 1 + 0.008 * p.breath
    if layer == "arms":
        sh_l = (-282 * bs + p.body_dx, 362 * bs + p.body_dy + c * 150)
        sh_r = (282 * bs + p.body_dx, 362 * bs + p.body_dy + c * 150)
        out += arm_svg(u, sh_l, p.arm_l, -1) + arm_svg(u, sh_r, p.arm_r, 1) + "</g>"
        return out
    # --- cuerpo ---
    out += (
        f'<g transform="translate({f(p.body_dx)},{f(p.body_dy + (c * 150))}) rotate({f(p.lean)} 0 700) '
        f'scale({f(bs)},{f(bs * breath)})">'
    )
    out += torso(u, p)
    out += collar_tie_lapels(u, p)
    out += "</g>"
    # --- cabeza ---
    out += (
        f'<g transform="translate({f(p.head_dx + p.body_dx * bs)},{f(p.head_dy + p.body_dy + c * 150 * 0.4)}) '
        f'rotate({f(p.head_rot)} 0 190) translate(0,{f(190 * (1 - hs) * 0)}) scale({f(hs)})">'
    )
    out += hair_back(u)
    out += face(u, p)
    out += hair_front(u, p.hair_lag)
    out += brow(u, -1, p.brow_y_l, p.brow_tilt_l, p.brow_arch_l)
    out += brow(u, 1, p.brow_y_r, p.brow_tilt_r, p.brow_arch_r)
    # venas de enojo / sudor
    if p.vein > 0.02:
        v = p.vein
        out += (
            f'<g transform="translate(118,-150) rotate(-12) scale({0.6 + 0.5 * v:.2f})" opacity="{min(1, v * 1.5):.2f}">'
            '<path d="M-26,-6 C-8,-4 -6,-22 -8,-30 M26,-6 C8,-4 6,-22 8,-30 M-26,6 C-8,4 -6,22 -8,30 M26,6 C8,4 6,22 8,30" '
            'stroke="#E5253C" stroke-width="9" fill="none" stroke-linecap="round"/></g>'
        )
    if p.sweat > 0.02:
        s = p.sweat
        out += (
            f'<g transform="translate(-150,-110) scale({0.7 + 0.5 * s:.2f})" opacity="{min(1, s * 2):.2f}">'
            '<path d="M0,-34 C22,-4 24,16 0,22 C-24,16 -22,-4 0,-34 Z" fill="#8FD8FF" stroke="#2E8FD0" stroke-width="4"/>'
            '<ellipse cx="-7" cy="6" rx="5" ry="8" fill="#fff" opacity="0.8"/></g>'
        )
    out += "</g>"
    if layer == "body":
        return out + "</g>"
    # --- brazos (siempre por delante) ---
    sh_l = (-282 * bs + p.body_dx, 362 * bs + p.body_dy + c * 150)
    sh_r = (282 * bs + p.body_dx, 362 * bs + p.body_dy + c * 150)
    out += arm_svg(u, sh_l, p.arm_l, -1)
    out += arm_svg(u, sh_r, p.arm_r, 1)
    out += "</g>"
    return out
