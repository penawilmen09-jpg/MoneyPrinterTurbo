"""Scenes for "¿Cómo se hunde y sube un submarino?" (ballast tanks explained)."""

from __future__ import annotations

import math

from PIL import Image

from ..draw import SS, Canvas, W, H, hexc, mix, shade, smooth, prog, ease_out, ease_in_out, vgradient, clamp, lerp, \
    hash01
from ..characters import joints, draw_person, walk_pose, stand_pose, Look, Pose
from ..vehicles import M
from .. import submarine as S
from .belaz_scenes import title, chip, plate_title, _shake, GOLD, INK, ID
from .gran_muralla_s1 import draw_logo

CREW = [Look("Capitana", skin=hexc("c98f62"), tunic=hexc("1f2f4a"), trousers=hexc("1a2436"), sash=hexc("0f1622"),
             hat="band", hat_color=hexc("101826")),
        Look("Timonel", skin=hexc("a86f48"), tunic=hexc("31476b"), trousers=hexc("1a2436"), sash=hexc("0f1622"),
             hat="band", hat_color=hexc("2a3a55")),
        Look("Sonar", skin=hexc("d8a47a"), tunic=hexc("2b3f5f"), trousers=hexc("1a2436"), sash=hexc("0f1622"),
             hat="topknot", hat_color=hexc("2b2420"))]
RED = hexc("e2453c")
BLUE = (60, 170, 255)
WHITE = (255, 255, 255)
DEEP = hexc("06182c")


# ----------------------------------------------------------------- ocean
def water_col(d):
    """Water colour at depth d (m, positive down)."""
    u = clamp(math.log1p(max(0.0, d) / 6) / math.log1p(320 / 6))
    if u < 0.5:
        return mix(hexc("3fa6d8"), hexc("10507f"), u / 0.5)
    return mix(hexc("10507f"), hexc("030d1c"), (u - 0.5) / 0.5)


def sky_col(hgt, dusk):
    u = clamp(hgt / 60)
    day = mix(hexc("cfe6f2"), hexc("4f8fc6"), u)
    eve = mix(hexc("ffc07a"), hexc("5a4a7e"), u)
    return mix(day, eve, dusk)


def ocean(cv, m, t, dusk=0.0, rays=1.0, snow=1.0, camx=0.0):
    step = 16
    for sy in range(0, H, step):
        wy = (m.oy - (sy + step / 2)) / m.k
        cv.rect(0, sy, W, sy + step, sky_col(wy, dusk) if wy > 0 else mix(water_col(-wy), hexc("5a3a5a"), dusk * 0.35))
    ys = m.p(0, 0)[1]
    if -200 < ys < H + 200:
        if dusk > 0:
            cv.glow(W * 0.72, ys - 30, 260, (255, 190, 110), 0.55 * dusk)
            cv.circle(W * 0.72, ys - 40, 70, (255, 226, 170))
        # light shafts from the surface
        if rays > 0:
            for i in range(7):
                x0 = (i * 190 + 60 - camx * m.k * 0.3) % (W + 300) - 150
                sw = math.sin(t * 0.6 + i * 1.7) * 30
                cv.soft_poly([(x0, ys), (x0 + 70, ys), (x0 + 260 + sw, ys + 1300), (x0 + 120 + sw, ys + 1300)],
                             (200, 235, 255, int(46 * rays)))
            cv.flush_soft(18)
    elif rays > 0 and ys > -1800:
        k = rays * clamp(1 - (-ys) / 1800)
        for i in range(6):
            x0 = (i * 220 + 40 - camx * m.k * 0.3) % (W + 300) - 150
            cv.soft_poly([(x0, 0), (x0 + 80, 0), (x0 + 300, H), (x0 + 140, H)], (190, 230, 255, int(36 * k)))
        cv.flush_soft(18)
    if snow > 0:
        for i in range(70):
            x = (hash01(i, 1) * (W + 200) - camx * m.k * 0.5) % (W + 200) - 100
            y = (hash01(i, 2) * (H + 200) + m.oy * 0.5 - t * 12) % (H + 200) - 100
            wy = (m.oy - y) / m.k
            if wy < 0:
                c = mix(water_col(-wy), (200, 225, 240), 0.35 + 0.3 * hash01(i, 3))
                cv.circle(x, y, 1.5 + 2.5 * hash01(i, 4), c)


def surface_line(cv, m, t, dusk=0.0, tint=True):
    """Waterline + translucent water over anything already drawn below it."""
    ys = m.p(0, 0)[1]
    if not (-60 < ys < H + 60):
        return
    pts = [(x, ys + 7 * math.sin(x * 0.012 + t * 2.2) + 4 * math.sin(x * 0.031 - t * 3.1)) for x in range(-20, W + 40, 20)]
    if tint:
        cv.soft_poly(pts + [(W + 40, H + 10), (-20, H + 10)], (*mix(hexc("1d6fa6"), hexc("51385a"), dusk * 0.5), 95))
        cv.flush_soft(2)
    cv.line(pts, mix((235, 248, 255), (255, 214, 170), dusk), 5)


def fish(cv, m, t, n=9, seed=1, x0=0.0, y0=-20.0, spread=14.0, col=(30, 70, 100)):
    for i in range(n):
        fx = x0 + ((hash01(seed, i) * 60 + t * (2.5 + hash01(i, 7))) % 70) - 35
        fy = y0 + (hash01(i, seed, 2) - 0.5) * spread + math.sin(t * 2 + i) * 0.6
        p = m.p(fx, fy)
        s = m.l(0.9 + hash01(i, 9) * 0.6)
        tail = math.sin(t * 9 + i) * s * 0.25
        cv.poly([(p[0] + s, p[1]), (p[0], p[1] - s * 0.35), (p[0] - s * 0.7, p[1]), (p[0], p[1] + s * 0.35)], col)
        cv.poly([(p[0] - s * 0.6, p[1]), (p[0] - s * 1.1, p[1] - s * 0.35 + tail), (p[0] - s * 1.1, p[1] + s * 0.35 + tail)],
                col)


def depth_hud(cv, d, k=1.0, label="PROFUNDIDAD"):
    if k <= 0:
        return
    x0, y0 = W - 330, 120 - (1 - k) * 30
    cv.d.rounded_rectangle((x0 * SS, y0 * SS, (W - 40) * SS, (y0 + 120) * SS), radius=20 * SS, fill=(6, 20, 36),
                           outline=BLUE, width=int(3 * SS))
    cv.text(x0 + 145, y0 + 30, label, 26, (150, 210, 255))
    cv.text(x0 + 145, y0 + 78, f"{int(round(max(0.0, d)))} m", 54, WHITE)


def force_arrows(cv, m, cx, peso, empuje, k=1.0, scale=1.0):
    """Weight (down, red) vs buoyancy (up, blue); lengths in metres."""
    if k <= 0:
        return
    c = m.p(cx, 0)
    for val, col, sg, lab in ((peso, RED, 1, "PESO"), (empuje, BLUE, -1, "EMPUJE")):
        ln = m.l(val * scale) * ease_out(k)
        x = c[0] + (-70 if sg > 0 else 70)
        y0 = c[1] + sg * m.l(S.R + 0.8)
        y1 = y0 + sg * ln
        cv.line([(x, y0), (x, y1)], col, 16)
        cv.poly([(x - 30, y1), (x + 30, y1), (x, y1 + sg * 42)], col)
        cv.text(x + (-120 if sg > 0 else 125), (y0 + y1) / 2, lab, 40, WHITE, stroke=6, stroke_fill=INK)


def leader(cv, p, q, txt, k, color=BLUE, size=44, fill=None):
    if k <= 0:
        return
    e = ease_out(k)
    cv.line([p, (lerp(p[0], q[0], e), lerp(p[1], q[1], e))], color, 4)
    cv.circle(p[0], p[1], 10, color)
    if fill is None:
        cv.text(q[0], q[1] + (1 - e) * 16, txt, size * (0.85 + 0.15 * e), WHITE, stroke=6, stroke_fill=INK, max_w=W - 60)
    else:
        chip(cv, q[0], q[1], txt, size, e, fill=fill)


def split(t, a, f0, f1, xf=0.5):
    """Internal cut at time a with a crossfade."""
    if t < a - xf / 2:
        return f0(t)
    if t > a + xf / 2:
        return f1(t - a)
    u = smooth((t - (a - xf / 2)) / xf)
    return Image.blend(f0(t), f1(max(0.0, t - a)), u)


def sub_mapper(cx_screen, cy_screen, ppm, pitch=0.0):
    """Mapper that puts the sub's centre (L/2, 0) at a screen point."""
    return M(cx_screen - S.L / 2 * ppm, cy_screen, ppm, rot=pitch, pivot=(S.L / 2, 0.0))


def vent_bubbles(cv, m, t, k, rise=8.0):
    for j, (x0, x1) in enumerate((S.BOW_TANK, S.STERN_TANK)):
        vx = (x0 + x1) / 2
        S.bubbles(cv, m, t, vx, S.h(vx) + 0.2, rate=k, rise=rise, spread=1.0, seed=j + 3, size=0.32)


def flood_particles(cv, m, t, k, out=False):
    """Water entering (up) or leaving (down) through the flood openings."""
    for (x0, x1) in (S.BOW_TANK, S.STERN_TANK):
        for j in range(3):
            fx = lerp(x0 + 1.0, x1 - 1.0, j / 2)
            for q in range(4):
                ph = (t * 1.6 + q / 4 + j * 0.3) % 1.0
                yb = -S.h(fx)
                y = (yb - 2.5 + ph * 3.2) if not out else (yb + 0.6 - ph * 3.4)
                p = m.p(fx, y)
                s = m.l(0.42)
                sg = -1 if not out else 1
                col = (120, 210, 255)
                cv.line([(p[0] - s, p[1] - sg * s * 0.6), (p[0], p[1]), (p[0] + s, p[1] - sg * s * 0.6)], col,
                        max(2, m.l(0.16)) * k)


# ------------------------------------------------------------------ HOOK
def hook(t, D):
    """Surface -> crash dive -> plunge into the dark; depth counter racing."""
    x = 9.0 * t
    dive = smooth(prog(t, 0.9, 4.5))
    depth = 1.6 + 70 * dive ** 1.6 + 190 * smooth(prog(t, 4.0, D)) ** 1.3
    pitch = -0.2 * smooth(prog(t, 0.8, 1.8)) * (1 - 0.6 * smooth(prog(t, 4.5, 6.5)))
    ppm = lerp(15, 12, smooth(prog(t, 0, D)))
    follow = smooth(prog(t, 1.0, 3.2))
    camy = lerp(-1.0, -depth + 3.0, follow)
    sx, sy = _shake(t, (0.05,), 24)
    sx += 3 * math.sin(t * 31)
    m = M(W / 2 - x * ppm + sx, 960 + camy * ppm + sy, ppm)
    cv = Canvas((0, 0, 0))
    ocean(cv, m, t, camx=x)
    fish(cv, m, t, 10, 2, x + 8, -45, 16)
    ms = sub_mapper(m.p(x, 0)[0], m.p(0, -depth)[1], ppm, pitch)
    open_v = smooth(prog(t, 0.8, 1.2))
    S.submarine(cv, ms, t, planes=-1.0 * smooth(prog(t, 0.8, 1.5)) * (1 - smooth(prog(t, 4.0, 5.5))), rpm=1.4,
                rim=0.3 + 0.6 * clamp((depth - 40) / 200))
    if depth < 6:
        # spray from the vents as the tanks flood
        for j, (x0, x1) in enumerate((S.BOW_TANK, S.STERN_TANK)):
            vx = (x0 + x1) / 2
            p = ms.p(vx, S.h(vx))
            for q in range(10):
                ph = (t * 2 + q / 10) % 1
                cv.soft_ellipse(p[0] + (hash01(q, j) - 0.5) * 60, p[1] - ph * 140, 20 + ph * 50, 20 + ph * 40,
                                (240, 250, 255, int(200 * (1 - ph) * open_v * (1 - prog(depth, 3, 6)))))
        cv.flush_soft(8)
    vent_bubbles(cv, ms, t, open_v * (1 - prog(t, 5.0, 6.0)), rise=10)
    surface_line(cv, m, t)
    # streaks while plunging
    sp = smooth(prog(t, 3.5, 5.0)) * (1 - smooth(prog(t, 7.5, D)))
    if sp > 0.02:
        for i in range(16):
            px = hash01(i, 4) * W
            py = (hash01(i, 8) * H - t * 900) % H
            cv.soft_rect(px - 3, py - 120 * sp, px + 3, py + 120 * sp, (190, 230, 255, int(90 * sp)))
        cv.flush_soft(3)
    # vignette darkens as we go deep
    dk = clamp((depth - 40) / 220)
    if dk > 0:
        cv.soft_rect(0, 0, W, H, (2, 6, 14, int(105 * dk)))
        cv.flush_soft(0)
    kt = prog(t, 0.05, 0.4) * (1 - prog(t, 3.4, 3.8))
    plate_title(cv, [("¿CÓMO SE HUNDE", WHITE), ("Y VUELVE A SUBIR?", GOLD)], 300, 96, kt, sx * 0.4, sy * 0.4)
    depth_hud(cv, depth - 1.6, ease_out(prog(t, 3.0, 3.5)))
    kc = ease_out(prog(t, 5.0, 5.4))
    if kc > 0:
        cv.text(W / 2, 440, "CIENTOS DE METROS", 74 * (0.85 + 0.15 * kc), WHITE, stroke=8, stroke_fill=INK)
        cv.text(W / 2, 525, "BAJO EL OCÉANO", 64 * (0.85 + 0.15 * kc), GOLD, stroke=8, stroke_fill=INK)
    for i, (txt, at) in enumerate((("SIN ALAS", 7.0), ("NO FLOTA COMO UN BARCO", 7.9))):
        k = ease_out(prog(t, at, at + 0.35))
        if k > 0:
            chip(cv, W / 2, 680 + i * 110, txt, 52, k, fill=RED)
            y = 680 + i * 110
            w = 40 + (len(txt) * 16)
            cv.line([(W / 2 - w, y + 4), (W / 2 + w, y - 4)], WHITE, 6 * k)
    return cv.finish()


# --------------------------------------------------------------- SCENE 1
def scene1(t, D):
    """Surfaced sub in cutaway: the ballast tanks light up."""
    ppm = lerp(16.5, 17.5, t / D)
    m = M(W / 2 - 0.0, 900, ppm)
    cv = Canvas((0, 0, 0))
    ocean(cv, m, t, camx=t * 2)
    ms = sub_mapper(W / 2 + 10, m.p(0, -1.6)[1] + 2 * math.sin(t * 1.3), ppm)
    xr = smooth(prog(t, 0.2, 1.0))
    S.submarine(cv, ms, t, xray=xr, rpm=0.5)
    pulse = 0.5 + 0.5 * math.sin(t * 6)
    if xr > 0.5:
        for (x0, x1) in (S.BOW_TANK, S.STERN_TANK):
            p = ms.p((x0 + x1) / 2, 0)
            cv.glow(p[0], p[1], ms.l(5.5), (90, 210, 255), 0.25 + 0.2 * pulse)
        cv.flush_soft(14)
    surface_line(cv, m, t)
    k = prog(t, 0.9, 1.4)
    for i, (x0, x1) in enumerate((S.BOW_TANK, S.STERN_TANK)):
        p = ms.p((x0 + x1) / 2, -S.R)
        q = (lerp(780, 300, i), 1220)
        leader(cv, p, q, "TANQUE DE LASTRE", prog(t, 1.0 + i * 0.25, 1.5 + i * 0.25), size=36, fill=hexc("1e7fb8"))
    kt = ease_out(prog(t, 0.3, 0.8))
    title(cv, 330, "EL SECRETO:", 64, WHITE, kt)
    title(cv, 430, "TANQUES DE LASTRE", 96, GOLD, ease_out(prog(t, 1.2, 1.7)))
    return cv.finish()


# --------------------------------------------------------------- SCENE 2
F_OPEN, W0, W1 = 2.0, 2.8, 8.6


def scene2(t, D):
    """Flooding: valves open, water in from below, air out through the vents."""
    lev = smooth(prog(t, W0, W1))
    sink = 1.6 + 6.5 * lev ** 1.5
    ppm = 17.5
    m = M(W / 2, 880 - 3.5 * lev * ppm, ppm)
    cv = Canvas((0, 0, 0))
    ocean(cv, m, t, camx=t * 2)
    ms = sub_mapper(W / 2 + 10, m.p(0, -sink)[1], ppm, -0.02 * lev)
    op = smooth(prog(t, F_OPEN, F_OPEN + 0.4))
    S.submarine(cv, ms, t, xray=1.0, bow_level=lev, stern_level=lev, vents_open=op, floods_open=op, rpm=0.5)
    if op > 0 and lev < 0.99:
        flood_particles(cv, ms, t, op * (1 - prog(t, W1 - 0.4, W1)))
        vent_bubbles(cv, ms, t, op * (1 - prog(t, W1 - 0.3, W1 + 0.3)))
    surface_line(cv, m, t)
    # valve callout
    p = ms.p(S.BOW_TANK[0] + 1.0, -S.h(S.BOW_TANK[0] + 1.0))
    leader(cv, p, (640, 1230), "SE ABREN VÁLVULAS", prog(t, F_OPEN, F_OPEN + 0.5), size=38, fill=hexc("d38b00"))
    kk = ease_out(prog(t, 3.6, 4.1))
    if kk > 0:
        title(cv, 330, "EL AGUA ENTRA", 92, (120, 210, 255), kk)
    k2 = ease_out(prog(t, 6.3, 6.8))
    if k2 > 0:
        title(cv, 440, "Y EL AIRE SALE", 92, WHITE, k2)
        vx = sum(S.BOW_TANK) / 2
        leader(cv, ms.p(vx, S.h(vx) + 0.6), (820, 620), "TUBERÍAS DE VENTILACIÓN", prog(t, 6.6, 7.1), size=30,
               fill=hexc("1e7fb8"))
    return cv.finish()


# --------------------------------------------------------------- SCENE 3
def scene3(t, D):
    return split(t, 4.5, lambda u: _s3_descend(u), lambda u: _s3_control(u, D - 4.5))


def _s3_descend(t):
    depth = 30 + 14 * t
    ppm = 12.5
    m = M(W / 2 - 10, 960 - depth * ppm, ppm)
    cv = Canvas((0, 0, 0))
    ocean(cv, m, t, camx=t * 3)
    fish(cv, m, t, 12, 5, 10, -depth - 18, 10)
    ms = sub_mapper(W / 2 - 10, 960, ppm, -0.07)
    S.submarine(cv, ms, t, xray=0.35, bow_level=1, stern_level=1, rpm=0.8)
    force_arrows(cv, ms, S.L / 2, 13, 8, prog(t, 0.3, 0.9), scale=1.0)
    title(cv, 320, "PESA MÁS...", 90, WHITE, ease_out(prog(t, 0.2, 0.7)))
    title(cv, 420, "Y DESCIENDE", 90, GOLD, ease_out(prog(t, 1.2, 1.7)))
    depth_hud(cv, depth, 1.0)
    chip(cv, W / 2, 1270, "PERO NO SE HUNDE SIN CONTROL", 40, ease_out(prog(t, 3.0, 3.4)), fill=hexc("1e7fb8"))
    return cv.finish()


def _s3_control(t, D):
    depth = 93 + 8 * math.sin(t * 0.9)
    planes = math.sin(t * 1.5) * smooth(prog(t, 0.6, 1.4))
    pitch = -0.09 * math.sin(t * 1.5 - 0.6) * smooth(prog(t, 0.6, 1.4))
    ppm = lerp(19, 16, smooth(prog(t, 0, D)))
    m = M(W / 2, 1000 - depth * ppm, ppm)
    cv = Canvas((0, 0, 0))
    ocean(cv, m, t, camx=t * 6)
    fish(cv, m, t * 1.5, 10, 9, 0, -depth + 12, 8)
    ms = sub_mapper(W / 2 + 60, 1000, ppm, pitch)
    S.submarine(cv, ms, t, planes=planes, rpm=2.0)
    # propeller wash
    c = ms.p(-1.0, 0)
    for q in range(14):
        ph = (t * 1.8 + q / 14) % 1
        cv.soft_ellipse(c[0] - ph * 380, c[1] + math.sin(q * 2.1) * 40 * ph, 14 + ph * 40, 10 + ph * 30,
                        (200, 235, 255, int(120 * (1 - ph))))
    cv.flush_soft(6)
    leader(cv, ms.p(-0.6, -1.6), (230, 1270), "MOTOR Y HÉLICE", prog(t, 0.4, 0.9), size=38, fill=hexc("d38b00"))
    sx = S.SAIL[0] + 3.2
    leader(cv, ms.p(sx, S.R + 3.0), (640, 640), "SUPERFICIES DE CONTROL", prog(t, 1.5, 2.0), size=38,
           fill=hexc("1e7fb8"))
    leader(cv, ms.p(3.0, 0), (330, 760), "", prog(t, 1.7, 2.2))
    title(cv, 330, "AVANZA Y AJUSTA", 84, WHITE, ease_out(prog(t, 2.4, 2.9)))
    title(cv, 425, "LA PROFUNDIDAD", 84, GOLD, ease_out(prog(t, 2.6, 3.1)))
    depth_hud(cv, depth, 1.0)
    return cv.finish()


# --------------------------------------------------------------- SCENE 4
A_ON, B0, B1 = 2.7, 4.2, 7.6


def scene4(t, D):
    """Blowing the tanks: compressed air pushes the water out."""
    lev = 1 - smooth(prog(t, B0, B1))
    depth = 110 - 6 * smooth(prog(t, 5.5, D))
    ppm = 17.5
    m = M(W / 2, 1000 - depth * ppm, ppm)
    cv = Canvas((0, 0, 0))
    ocean(cv, m, t, camx=t * 2)
    ms = sub_mapper(W / 2 + 10, 1000, ppm, 0.03 * (1 - lev))
    af = smooth(prog(t, A_ON, A_ON + 0.4))
    S.submarine(cv, ms, t, xray=1.0, bow_level=lev, stern_level=lev, floods_open=af, air_flow=af, rpm=0.6)
    if af > 0:
        p = ms.p(S.PH[1] - 6.5, -2.2)
        cv.glow(p[0], p[1], ms.l(5), (120, 255, 180), 0.35 * af)
        cv.flush_soft(12)
    if t > B0 - 0.3 and lev > 0.01:
        flood_particles(cv, ms, t, smooth(prog(t, B0 - 0.3, B0 + 0.2)), out=True)
    kq = prog(t, 0.05, 0.4) * (1 - prog(t, 2.6, 3.0))
    plate_title(cv, [("¿Y CÓMO", WHITE), ("VUELVE A SUBIR?", GOLD)], 300, 100, kq)
    leader(cv, ms.p(S.PH[1] - 6.5, -2.9), (560, 1280), "AIRE COMPRIMIDO", prog(t, A_ON, A_ON + 0.5), size=40,
           fill=hexc("2e9e4f"))
    title(cv, 340, "EL AIRE EMPUJA", 88, (160, 255, 200), ease_out(prog(t, 3.4, 3.9)))
    title(cv, 440, "EL AGUA HACIA AFUERA", 76, (120, 210, 255), ease_out(prog(t, 5.2, 5.7)))
    depth_hud(cv, depth, 1.0)
    return cv.finish()


# --------------------------------------------------------------- SCENE 5
def scene5(t, D):
    return split(t, 4.6, lambda u: _s5_ascend(u), lambda u: _s5_inside(u, D - 4.6))


def _s5_ascend(t):
    depth = 100 - 17 * t
    ppm = 12.5
    m = M(W / 2, 960 - depth * ppm, ppm)
    cv = Canvas((0, 0, 0))
    ocean(cv, m, t, camx=t * 3)
    fish(cv, m, t, 12, 3, 8, -depth + 16, 10, col=(40, 90, 120))
    ms = sub_mapper(W / 2 - 10, 960, ppm, 0.08)
    S.submarine(cv, ms, t, xray=0.35, rpm=0.8)
    force_arrows(cv, ms, S.L / 2, 8, 13, prog(t, 0.3, 0.9))
    title(cv, 320, "PIERDE PESO...", 88, WHITE, ease_out(prog(t, 0.2, 0.7)))
    title(cv, 420, "¡Y ASCIENDE!", 96, GOLD, ease_out(prog(t, 1.8, 2.3)))
    depth_hud(cv, depth, 1.0)
    chip(cv, W / 2, 1270, "RECUPERA FLOTABILIDAD", 42, ease_out(prog(t, 1.2, 1.6)), fill=hexc("1e7fb8"))
    return cv.finish()


def _gauge(cv, x, y, label, k, kind, t):
    if k <= 0:
        return
    e = ease_out(k)
    w, hgt = 300, 250
    y = y + (1 - e) * 40
    cv.d.rounded_rectangle(((x - w / 2) * SS, (y - hgt / 2) * SS, (x + w / 2) * SS, (y + hgt / 2) * SS),
                           radius=22 * SS, fill=(6, 22, 38), outline=(90, 210, 255), width=int(4 * SS))
    cv.text(x, y - hgt / 2 + 36, label, 34, (150, 220, 255))
    cy = y + 30
    if kind == "dial":
        cv.circle(x, cy, 70, (12, 34, 56), (90, 210, 255), 4)
        for i in range(9):
            a = math.pi * (0.75 + i * 1.5 / 8)
            cv.line([(x + math.cos(a) * 58, cy + math.sin(a) * 58), (x + math.cos(a) * 68, cy + math.sin(a) * 68)],
                    (150, 220, 255), 3)
        a = math.pi * (0.75 + 1.5 * (0.45 + 0.04 * math.sin(t * 2)))
        cv.line([(x, cy), (x + math.cos(a) * 56, cy + math.sin(a) * 56)], GOLD, 6)
        cv.circle(x, cy, 8, GOLD)
    elif kind == "depth":
        d = max(5, 40 - 5 * t)
        cv.text(x, cy - 10, f"{int(d)} m", 64, WHITE)
        cv.text(x, cy + 52, "SUBIENDO", 28, (120, 255, 170))
    else:
        cv.d.rounded_rectangle(((x - 110) * SS, (cy - 22) * SS, (x + 110) * SS, (cy + 22) * SS), radius=12 * SS,
                               fill=(12, 34, 56), outline=(90, 210, 255), width=int(3 * SS))
        fl = 0.82 + 0.03 * math.sin(t * 1.5)
        cv.d.rounded_rectangle(((x - 104) * SS, (cy - 16) * SS, (x - 104 + 208 * fl) * SS, (cy + 16) * SS),
                               radius=9 * SS, fill=(80, 220, 140))
        cv.text(x, cy + 58, "OK", 34, (120, 255, 170))


def _s5_inside(t, D):
    """Control room inside the pressure hull, crew at the consoles."""
    cv = Canvas(vgradient(((0.0, hexc("1b2733")), (1.0, hexc("0c131b")))))
    # curved hull ribs and pipes
    for i in range(8):
        x = -60 + i * 170 - (t * 10) % 170
        cv.line([(x, 0), (x + 40, 700), (x, 1400)], hexc("26323f"), 14)
    for j, y in enumerate((150, 190, 230)):
        cv.line([(0, y), (W, y + 10)], (hexc("8a5a2b"), hexc("3d6b55"), hexc("4a5666"))[j], 12)
    floor = 1330
    cv.rect(0, floor, W, H, hexc("1a222c"))
    for i in range(12):
        x = i * 100 - (t * 10) % 100
        cv.line([(x, floor), (x - 60, H)], hexc("232d39"), 3)
    # consoles with blinking screens
    for i, cx in enumerate((200, 540, 880)):
        cv.poly([(cx - 150, floor), (cx + 150, floor), (cx + 130, floor - 230), (cx - 130, floor - 230)], hexc("2c3a48"))
        cv.rect(cx - 110, floor - 210, cx + 110, floor - 120, hexc("08202e"), hexc("5fb9e0"), 3)
        for r in range(4):
            on = hash01(i, r, int(t * 3)) > 0.4
            cv.rect(cx - 95 + r * 50, floor - 100, cx - 65 + r * 50, floor - 80, (90, 230, 140) if on else hexc("163020"))
        # sweeping sonar/trace line
        pts = [(cx - 100 + u * 2, floor - 165 + 25 * math.sin(u * 0.08 + t * 3 + i)) for u in range(0, 101, 5)]
        cv.line(pts, (90, 210, 255), 3)
    # crew
    s = 2.0
    poses = [stand_pose("neutral", (0.55, 0.65)), stand_pose("alert", (0.5, 0.75)), walk_pose(t * 6)]
    xs = [240, 600, lerp(860, 760, smooth(prog(t, 0, D)))]
    for i, (lk, ps, x) in enumerate(zip(CREW, poses, xs)):
        ps.head = 0.05 * math.sin(t * 1.3 + i)
        J = joints(x, floor + 2, ps, f=-1 if i == 2 else 1, s=s)
        draw_person(cv, ID, J, lk, ps, t)
    cv.soft_rect(0, 0, W, H, (40, 120, 180, 30))
    cv.flush_soft(0)
    title(cv, 300, "SISTEMAS DE CONTROL", 80, WHITE, ease_out(prog(t, 0.3, 0.8)))
    for i, (lab, kind, at) in enumerate((("PRESIÓN", "dial", 1.7), ("PROFUNDIDAD", "depth", 2.6),
                                         ("OXÍGENO", "bar", 3.6))):
        _gauge(cv, 190 + i * 350, 560, lab, prog(t, at, at + 0.45), kind, t)
    chip(cv, W / 2, 760, "PARA LA TRIPULACIÓN", 40, ease_out(prog(t, 4.6, 5.0)), fill=hexc("2e9e4f"))
    return cv.finish()


# --------------------------------------------------------------- SCENE 6
def scene6(t, D, logo_at):
    a, b = 4.4, 8.6
    return split(t, a, lambda u: _s6_cruise(u),
                 lambda u: split(u, b - a, lambda v: _s6_balance(v), lambda v: _s6_surface(v, D - b, logo_at - b)))


def _s6_cruise(t):
    depth = 60
    ppm = 9.5
    x = 7 * t
    m = M(W / 2 - x * ppm, 960 - depth * ppm, ppm)
    cv = Canvas((0, 0, 0))
    ocean(cv, m, t, camx=x)
    fish(cv, m, t, 16, 11, x + 10, -depth + 14, 14)
    ms = sub_mapper(m.p(x, 0)[0], m.p(0, -depth)[1], ppm)
    S.submarine(cv, ms, t, rpm=1.2)
    fish(cv, m, t * 1.2, 8, 13, x - 5, -depth - 10, 8, col=(20, 50, 80))
    title(cv, 330, "NO LUCHA", 96, WHITE, ease_out(prog(t, 0.3, 0.8)))
    title(cv, 430, "CONTRA EL OCÉANO", 84, GOLD, ease_out(prog(t, 0.6, 1.1)))
    return cv.finish()


def _tank_icon(cv, x, y, fill_w, k, t, label, sub, arrow):
    e = ease_out(k)
    if e <= 0:
        return
    w, hgt = 300 * (0.8 + 0.2 * e), 420 * (0.8 + 0.2 * e)
    y = y + (1 - e) * 50
    x0, y0, x1, y1 = x - w / 2, y - hgt / 2, x + w / 2, y + hgt / 2
    cv.d.rounded_rectangle((x0 * SS, y0 * SS, x1 * SS, y1 * SS), radius=50 * SS, fill=(20, 34, 50))
    wl = y1 - (hgt - 20) * fill_w
    if fill_w > 0:
        pts = [(xx, wl + 8 * math.sin(xx * 0.05 + t * 4)) for xx in range(int(x0 + 10), int(x1 - 9), 10)]
        cv.poly(pts + [(x1 - 10, y1 - 10), (x0 + 10, y1 - 10)], (34, 120, 200))
    for q in range(8):  # air bubbles in the air part
        ph = (t * 0.5 + q / 8) % 1
        by = lerp(y1 - 20, y0 + 30, ph)
        if by < wl - 10 or fill_w < 0.05:
            cv.circle(x0 + 40 + hash01(q, 2) * (w - 80), by, 10, None, AIR_C, 3)
    cv.d.rounded_rectangle((x0 * SS, y0 * SS, x1 * SS, y1 * SS), radius=50 * SS, outline=(90, 210, 255), width=int(6 * SS))
    cv.text(x, y0 - 50, label, 58, WHITE, stroke=6, stroke_fill=INK)
    ay = y1 + 90
    sg = 1 if arrow == "down" else -1
    col = RED if arrow == "down" else (80, 220, 140)
    cv.line([(x, ay - sg * 50), (x, ay + sg * 40)], col, 18)
    cv.poly([(x - 36, ay + sg * 40), (x + 36, ay + sg * 40), (x, ay + sg * 90)], col)
    cv.text(x, ay + (150 if sg > 0 else -150) * 0 + 150, sub, 54, col, stroke=6, stroke_fill=INK)


AIR_C = (235, 245, 255)


def _s6_balance(t):
    cv = Canvas(vgradient(((0.0, hexc("0a2944")), (1.0, hexc("041222")))))
    for i in range(40):
        x = hash01(i, 1) * W
        y = (hash01(i, 2) * H - t * 30) % H
        cv.circle(x, y, 2 + 3 * hash01(i, 3), (60, 110, 150))
    title(cv, 260, "SOLO CONTROLA", 80, WHITE, ease_out(prog(t, 0.1, 0.6)))
    title(cv, 350, "AGUA Y AIRE", 92, GOLD, ease_out(prog(t, 0.3, 0.8)))
    _tank_icon(cv, 290, 760, 0.85, prog(t, 0.6, 1.1), t, "AGUA", "BAJA", "down")
    _tank_icon(cv, 790, 760, 0.12, prog(t, 1.6, 2.1), t, "AIRE", "SUBE", "up")
    return cv.finish()


def _s6_surface(t, D, logo_at):
    """Sub breaks the surface at sunset; then the logo."""
    rise = smooth(prog(t, 0.0, 2.6))
    depth = lerp(28, 1.6, rise)
    pitch = 0.16 * smooth(prog(t, 0.2, 1.6)) * (1 - smooth(prog(t, 2.2, 3.4)))
    ppm = 13
    x = 5 * t
    m = M(W / 2 - x * ppm, 1020, ppm)
    cv = Canvas((0, 0, 0))
    ocean(cv, m, t, dusk=1.0, camx=x, snow=0.4)
    ms = sub_mapper(m.p(x, 0)[0], m.p(0, -depth)[1], ppm, pitch)
    S.submarine(cv, ms, t, rpm=1.0, rim=0.8)
    # breaching splash
    sp = prog(t, 1.8, 3.4)
    if 0 < sp < 1:
        bow = ms.p(S.L - 6, S.R)
        for q in range(26):
            a = math.pi * (0.15 + 0.7 * hash01(q, 4))
            d = 260 * ease_out(sp) * (0.4 + hash01(q, 5))
            px = bow[0] + math.cos(a) * d - 120
            py = m.p(0, 0)[1] - math.sin(a) * d * (1 - sp) * 1.4
            cv.soft_ellipse(px, py, 18 + 30 * sp, 18 + 30 * sp, (255, 240, 225, int(220 * (1 - sp))))
        cv.flush_soft(6)
    surface_line(cv, m, t, dusk=1.0)
    kt = ease_out(prog(t, 2.4, 2.9)) * (1 - prog(t, logo_at - 0.4, logo_at))
    title(cv, 360, "Y REGRESA", 96, WHITE, kt)
    title(cv, 460, "A LA SUPERFICIE", 88, GOLD, kt)
    if t >= logo_at:
        draw_logo(cv, t - logo_at)
    return cv.finish()
