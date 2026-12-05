"""Generic modern submarine (side view) with a ballast-tank cutaway, in metres.

Not a specific class: proportions are typical of an attack submarine
(~60 m long, ~8 m beam). Local frame: x from stern (0) to bow (L), y up,
hull centreline at y = 0. Drawn through ``vehicles.M``-style mappers.
"""

from __future__ import annotations

import math

from .draw import hexc, mix, shade, clamp, lerp, hash01

L = 60.0
R = 4.0
HULL = hexc("2c3440")
HULL_L = hexc("4a5666")
HULL_D = hexc("1a2028")
OUT = hexc("0c1016")
WATER = (40, 150, 235)
AIR = (235, 245, 255)
GLOW = (90, 210, 255)

# main ballast tanks (outside the pressure hull, at both ends)
BOW_TANK = (L - 12.5, L - 2.2)
STERN_TANK = (3.2, 8.2)
PH = (8.6, L - 13.0)  # pressure hull extent
PH_R = 3.15
SAIL = (L - 25.0, L - 16.5)


def h(x):
    """Half-height of the outer hull at x."""
    if x <= 0 or x >= L:
        return 0.0
    if x > L - 11:
        u = (x - (L - 11)) / 11
        return R * math.sqrt(max(0.0, 1 - u * u))
    if x < 13:
        u = x / 13
        return R * (0.08 + 0.92 * math.sqrt(1 - (1 - u) ** 2))
    return R


def hull_poly(x0=0.0, x1=L, n=60):
    xs = [lerp(x0, x1, i / n) for i in range(n + 1)]
    top = [(x, h(x)) for x in xs]
    bot = [(x, -h(x)) for x in reversed(xs)]
    return top + bot


def _P(m, pts):
    return [m.p(*p) for p in pts]


def tank_poly(x0, x1, inset=0.25, n=24):
    xs = [lerp(x0, x1, i / n) for i in range(n + 1)]
    top = [(x, max(0.0, h(x) - inset)) for x in xs]
    bot = [(x, -max(0.0, h(x) - inset)) for x in reversed(xs)]
    return top + bot


def water_poly(x0, x1, level, t=0.0, inset=0.25, n=24):
    """Water inside a tank filling from the bottom; level 0..1 (flat surface)."""
    if level <= 0.005:
        return None
    yw = -R + level * 2 * R
    xs = [lerp(x0, x1, i / n) for i in range(n + 1)]
    top, bot = [], []
    for x in xs:
        hh = max(0.0, h(x) - inset)
        wave = 0.12 * math.sin(x * 1.3 + t * 6) * (1 - level) * (level > 0.02)
        y = min(hh, yw + wave)
        if y <= -hh:
            y = -hh
        top.append((x, y))
        bot.append((x, -hh))
    return top + list(reversed(bot))


def propeller(cv, m, t, rpm=1.0):
    c = m.p(-0.6, 0)
    cv.circle(c[0], c[1], m.l(0.5), HULL_D)
    for k in range(7):
        a = t * 8 * rpm + k * 2 * math.pi / 7
        ln = math.cos(a) * 2.3
        p = m.p(-0.6 - 0.25 * math.sin(a), ln)
        cv.line([c, p], shade(HULL_L, 0.9 + 0.3 * math.sin(a)), max(2, m.l(0.55) * (0.5 + 0.5 * abs(math.sin(a)))))


def submarine(cv, m, t=0.0, planes=0.0, rpm=1.0, xray=0.0, bow_level=0.0, stern_level=0.0,
              vents_open=0.0, floods_open=0.0, air_flow=0.0, labels=False, wet=True, rim=0.3):
    """Draw the submarine. xray 0..1 reveals tanks, pressure hull and air bottles."""
    k = clamp(xray)
    ol = max(1.5, m.l(0.08))
    # rudder (upper/lower) + stern planes (seen edge-on as a fin)
    for sg in (1, -1):
        cv.poly(_P(m, [(1.0, 0), (5.2, sg * 0.4), (4.4, sg * 3.6), (1.4, sg * 3.3)]), HULL_D)
        cv.line(_P(m, [(1.0, 0), (5.2, sg * 0.4), (4.4, sg * 3.6), (1.4, sg * 3.3), (1.0, 0)]), OUT, ol)
    # stern plane rotates about x=3
    sp = [(0.6, 0.0), (5.0, 0.0)]
    a = planes * 0.35
    sp = [(3 + (x - 3) * math.cos(a), (x - 3) * math.sin(a)) for x, _ in sp]
    cv.line(_P(m, sp), shade(HULL_D, 1.4), max(3, m.l(0.55)))
    propeller(cv, m, t, rpm)
    # sail
    s0, s1 = SAIL
    sail = [(s0, R - 0.4), (s0 + 0.8, R + 5.2), (s1 - 0.4, R + 5.4), (s1, R - 0.4)]
    cv.poly(_P(m, sail), HULL)
    cv.line(_P(m, sail + [sail[0]]), OUT, ol)
    # masts
    for mx, mh in ((s0 + 3.0, 1.6), (s0 + 4.6, 2.4)):
        cv.line(_P(m, [(mx, R + 5.3), (mx, R + 5.3 + mh)]), HULL_D, max(2, m.l(0.3)))
    # fairwater (sail) planes rotate about their root
    fx = s0 + 3.2
    a = -planes * 0.35
    fp = [(fx - 1.6 * math.cos(a), R + 3.0 - 1.6 * math.sin(a)), (fx + 1.9 * math.cos(a), R + 3.0 + 1.9 * math.sin(a))]
    cv.line(_P(m, fp), shade(HULL_D, 1.4), max(3, m.l(0.5)))
    # hull
    hp = _P(m, hull_poly())
    body = mix(HULL, hexc("0d1a28"), k * 0.75)
    cv.poly(hp, body)
    if k < 0.98:
        # top highlight band (rim light from the surface)
        hi = _P(m, [(x, h(x) * 0.9) for x in [lerp(2, L - 1, i / 40) for i in range(41)]])
        cv.line(hi, mix(HULL_L, (150, 190, 220), rim), max(2, m.l(0.35)) * (1 - k))
        # limber holes / free-flood slots
        for i in range(10):
            x = 14 + i * 3.0
            a0, b0 = m.p(x, -R + 0.6), m.p(x + 1.4, -R + 0.9)
            cv.rect(a0[0], b0[1], b0[0], a0[1], mix(HULL_D, body, k))
    if k > 0:
        _cutaway(cv, m, t, k, bow_level, stern_level, vents_open, floods_open, air_flow)
    cv.line(hp + [hp[0]], mix(OUT, GLOW, k * 0.8), ol)


def _cutaway(cv, m, t, k, bow_level, stern_level, vents_open, floods_open, air_flow):
    ol = max(1.5, m.l(0.07))
    # pressure hull
    p0, p1 = PH
    ph = []
    for i in range(41):
        x = lerp(p0, p1, i / 40)
        e = min(1.0, (x - p0) / 1.2, (p1 - x) / 1.2)
        ph.append((x, PH_R * math.sqrt(max(0.0, e * (2 - e)))))
    ph = ph + [(x, -y) for x, y in reversed(ph)]
    cv.poly(_P(m, ph), mix(hexc("0d1a28"), hexc("1d2c3c"), k))
    cv.line(_P(m, ph + [ph[0]]), mix(OUT, hexc("6f8aa3"), k), ol)
    # decks and a few frames
    cv.line(_P(m, [(p0 + 1, -1.2), (p1 - 1, -1.2)]), mix(OUT, hexc("3d5268"), k), max(1, m.l(0.12)))
    for i in range(12):
        x = p0 + 2 + i * (p1 - p0 - 4) / 11
        cv.line(_P(m, [(x, -PH_R + 0.3), (x, PH_R - 0.3)]), mix(OUT, hexc("24364a"), k), max(1, m.l(0.06)))
    # HP compressed-air bottles
    for i in range(4):
        x = p1 - 8.5 + i * 1.4
        a, b = m.p(x, -2.9), m.p(x + 1.1, -1.5)
        glow = air_flow > 0
        cv.rect(a[0], b[1], b[0], a[1], mix(OUT, hexc("2f8f5a"), k), mix(OUT, hexc("9ff0c0") if glow else hexc("5fae80"), k),
                max(1, m.l(0.06)))
    # tanks
    for (x0, x1), lev in ((BOW_TANK, bow_level), (STERN_TANK, stern_level)):
        tp = tank_poly(x0, x1)
        cv.poly(_P(m, tp), mix(hexc("0d1a28"), hexc("22384f"), k))
        wp = water_poly(x0, x1, lev, t)
        if wp:
            cv.poly(_P(m, wp), mix(hexc("0d1a28"), (34, 120, 200), k))
            surf = wp[: len(wp) // 2]
            cv.line(_P(m, surf), mix(OUT, (140, 215, 255), k), max(1.5, m.l(0.12)))
        # air pocket hint
        cv.line(_P(m, tp + [tp[0]]), mix(OUT, GLOW, k), max(2, m.l(0.14)))
        # flood openings at the bottom
        for j in range(3):
            fx = lerp(x0 + 1.0, x1 - 1.0, j / 2)
            c = m.p(fx, -h(fx) + 0.05)
            w = m.l(0.5)
            col = mix(OUT, (120, 210, 255) if floods_open > 0.5 else hexc("5c6c7c"), k)
            cv.rect(c[0] - w, c[1] - m.l(0.25), c[0] + w, c[1] + m.l(0.08), col)
        # vent valve + pipe at the top
        vx = (x0 + x1) / 2
        top = h(vx)
        a, b = m.p(vx, top - 0.4), m.p(vx, top + 0.15)
        cv.line([a, b], mix(OUT, hexc("c9d3dd"), k), max(2, m.l(0.3)))
        vc = m.p(vx, top - 0.5)
        ang = vents_open * math.pi / 2
        cv.line([(vc[0] - math.cos(ang) * m.l(0.45), vc[1] - math.sin(ang) * m.l(0.45)),
                 (vc[0] + math.cos(ang) * m.l(0.45), vc[1] + math.sin(ang) * m.l(0.45))],
                mix(OUT, hexc("ffb347"), k), max(2, m.l(0.18)))
    # air lines from the bottles to both tanks
    p_air = [[(p1 - 8.5, -2.2), (p1 - 9.5, -2.2), (p1 - 9.5, 2.4), (BOW_TANK[0] + 0.6, 2.4)],
             [(p1 - 8.5, -2.2), (p1 - 9.5, -2.2), (p1 - 9.5, 2.4), (STERN_TANK[1] - 0.4, 2.4)]]
    p_air[0] = [(p1 - 3.0, -2.2), (p1 - 2.2, -2.2), (p1 - 2.2, 2.4), (BOW_TANK[0] + 0.6, 2.4)]
    for path in p_air:
        sp = _P(m, path)
        cv.line(sp, mix(OUT, hexc("7fdca8") if air_flow > 0 else hexc("3d6b55"), k), max(1.5, m.l(0.16)))
        if air_flow > 0:
            Ls = [math.dist(sp[i], sp[i + 1]) for i in range(len(sp) - 1)]
            tot = sum(Ls)
            for q in range(8):
                s = ((t * 0.9 + q / 8) % 1.0) * tot
                acc = 0
                for i, d in enumerate(Ls):
                    if acc + d >= s:
                        u = (s - acc) / d if d else 0
                        px, py = lerp(sp[i][0], sp[i + 1][0], u), lerp(sp[i][1], sp[i + 1][1], u)
                        cv.circle(px, py, m.l(0.22), (230, 255, 240))
                        cv.glow(px, py, m.l(0.8), (120, 255, 180), 0.5 * air_flow * k)
                        break
                    acc += d


def tank_centers():
    return [((BOW_TANK[0] + BOW_TANK[1]) / 2, 0.0), ((STERN_TANK[0] + STERN_TANK[1]) / 2, 0.0)]


def bubbles(cv, m, t, x, y, rate=1.0, rise=6.0, spread=0.6, life=1.6, size=0.25, seed=0, alpha=1.0):
    """Stream of air bubbles from local (x, y) rising (local up)."""
    n = int(14 * rate)
    for i in range(n):
        ph = (t / life + hash01(seed, i)) % 1.0
        wob = math.sin(t * 5 + i) * spread * ph
        px, py = m.p(x + wob + (hash01(i, seed, 3) - 0.5) * spread, y + ph * rise)
        r = m.l(size * (0.6 + hash01(i, 5) * 0.9) * (0.7 + ph))
        a = int(220 * alpha * math.sin(math.pi * min(1.0, ph * 1.2)))
        cv.circle(px, py, max(1.5, r), None, AIR, max(1, r * 0.35))
