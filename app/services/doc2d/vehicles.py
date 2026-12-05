"""Vector models of heavy mining machinery, built in real metres.

BelAZ 75710 reference figures used for proportions (manufacturer data as
widely reported): length 20.6 m, height ~8.16 m, width ~9.87 m, 8 tyres
(two axles at the front and two at the rear), empty weight ~360 t,
payload 450 t. Drawing details are a simplified illustration.

All functions take a ``Cam``-like mapper ``m`` with ``p(x, y)`` (world metres,
y up) and ``l(len)`` returning pixels.
"""

from __future__ import annotations

import math

from .draw import hexc, shade, mix, lerp, clamp, hash01

YEL = hexc("f2b316")
YEL_D = hexc("c98a0c")
YEL_L = hexc("ffd45a")
STEEL = hexc("3b3f45")
STEEL_D = hexc("23262b")
TIRE = hexc("1d1d20")
TIRE_L = hexc("3a3a3f")
GLASS = hexc("2f4d63")
OUT = hexc("15161a")

LENGTH, HEIGHT, WIDTH = 20.6, 8.16, 9.87
TIRE_R = 2.02
AXLES = (3.4, 7.7, 13.2, 17.4)  # rear tandem + front tandem
PIVOT = (1.6, 3.75)


class M:
    """World(metres, y-up) -> screen mapper."""

    def __init__(self, ox, oy, ppm, flip=False, rot=0.0, pivot=(0.0, 0.0)):
        self.ox, self.oy, self.k, self.flip = ox, oy, ppm, flip
        self.rot, self.pivot = rot, pivot
        self.c, self.s = math.cos(rot), math.sin(rot)

    def p(self, x, y):
        if self.rot:
            px, py = self.pivot
            dx, dy = x - px, y - py
            x, y = px + dx * self.c - dy * self.s, py + dx * self.s + dy * self.c
        return (self.ox + (-x if self.flip else x) * self.k, self.oy - y * self.k)

    def l(self, v):
        return v * self.k


def _rot(pt, c, a):
    s, co = math.sin(a), math.cos(a)
    x, y = pt[0] - c[0], pt[1] - c[1]
    return (c[0] + x * co - y * s, c[1] + x * s + y * co)


def _poly(cv, m, pts, fill, ol=OUT, w=0.06):
    sp = [m.p(*p) for p in pts]
    cv.poly(sp, fill)
    if ol is not None:
        cv.line(sp + [sp[0]], ol, max(1.0, m.l(w)))


def wheel(cv, m, x, y, r, angle, steer=0.0, blueprint=None):
    c = m.p(x, y)
    R = m.l(r)
    if blueprint:
        cv.circle(c[0], c[1], R, None, blueprint, max(1.5, m.l(0.06)))
        cv.circle(c[0], c[1], R * 0.42, None, blueprint, max(1.2, m.l(0.04)))
        return
    cv.circle(c[0], c[1], R, TIRE, OUT, max(1, m.l(0.05)))
    # tread blocks rotate with the wheel
    n = 22
    for i in range(n):
        a = angle + i * 2 * math.pi / n
        a2 = a + math.pi / n * 0.9
        p1 = (c[0] + math.cos(a) * R, c[1] + math.sin(a) * R)
        p2 = (c[0] + math.cos(a2) * R, c[1] + math.sin(a2) * R)
        p3 = (c[0] + math.cos(a2) * R * 0.86, c[1] + math.sin(a2) * R * 0.86)
        p4 = (c[0] + math.cos(a) * R * 0.86, c[1] + math.sin(a) * R * 0.86)
        cv.poly([p1, p2, p3, p4], TIRE_L)
    cv.circle(c[0], c[1], R * 0.8, hexc("26262a"))
    cv.circle(c[0], c[1], R * 0.47, hexc("8d9096"), OUT, max(1, m.l(0.04)))
    cv.circle(c[0], c[1], R * 0.38, hexc("b7babf"))
    for i in range(10):  # rim bolts rotate
        a = angle * 1.0 + i * math.pi / 5
        cv.circle(c[0] + math.cos(a) * R * 0.3, c[1] + math.sin(a) * R * 0.3, R * 0.03, STEEL_D)
    cv.circle(c[0], c[1], R * 0.16, hexc("5d6168"))
    # highlight arc (cinematic rim light)
    cv.line([(c[0] + math.cos(a) * R * 0.95, c[1] + math.sin(a) * R * 0.95)
             for a in [-2.4 + k * 0.08 for k in range(12)]], hexc("55555c"), max(1, m.l(0.07)))


def truck_side(cv, m, wheel_angle=0.0, susp=0.0, tilt=0.0, load=0.0, blueprint=None, xray=0.0,
               dust_cb=None, label=True):
    """BelAZ 75710 side view, facing right. Origin: ground under the rear end.

    susp: frame drop in metres (compression); tilt: dump body angle (rad);
    load: 0..1 fill of the body; xray: 0..1 fades body to reveal drivetrain.
    """
    bp = blueprint
    fy = -susp

    def F(x, y):
        return (x, y + fy)

    def P(pts, fill, ol=OUT, w=0.06):
        if bp:
            sp = [m.p(*p) for p in pts]
            cv.line(sp + [sp[0]], bp, max(1.2, m.l(0.05)))
        else:
            _poly(cv, m, pts, fill, ol, w)

    # rear wheels behind body are drawn first (far side omitted, side view)
    # frame / chassis
    P([F(1.2, 2.35), F(19.9, 2.35), F(19.9, 3.55), F(1.2, 3.55)], STEEL)
    # suspension struts
    for ax in AXLES:
        top = m.p(ax - 0.9, 3.4 + fy)
        bot = m.p(ax - 0.4, TIRE_R)
        if not bp:
            cv.limb(top, bot, m.l(0.42), hexc("c9a33a"), OUT, m.l(0.05))
            cv.limb(m.p(ax - 0.85, 3.2 + fy), m.p(ax - 0.62, 2.7 + fy * 0.5), m.l(0.62), hexc("8b8f96"), OUT, m.l(0.04))
    # front deck / engine housing
    deck = [F(13.9, 3.5), F(20.35, 3.5), F(20.55, 4.0), F(20.55, 5.85), F(13.9, 5.85)]
    P(deck, YEL_D if not xray else mix(YEL_D, hexc("10141c"), xray))
    if not bp and xray < 0.5:
        # radiator grille
        g0, g1 = m.p(19.75, 3.75 + fy), m.p(20.45, 5.65 + fy)
        cv.rect(g0[0], g1[1], g1[0], g0[1], STEEL_D)
        for k in range(9):
            yy = lerp(3.85, 5.55, k / 8) + fy
            cv.line([m.p(19.8, yy), m.p(20.4, yy)], hexc("5c6067"), max(1, m.l(0.05)))
        # access panels
        for x0 in (14.4, 16.2, 18.0):
            a, b = m.p(x0, 3.75 + fy), m.p(x0 + 1.5, 5.5 + fy)
            cv.rect(a[0], b[1], b[0], a[1], None, shade(YEL_D, 0.8), max(1, m.l(0.04)))
        # exhaust stacks
        for x0 in (14.6, 15.4):
            a, b = m.p(x0, 5.85 + fy), m.p(x0 + 0.35, 6.9 + fy)
            cv.rect(a[0], b[1], b[0], a[1], STEEL_D)
    # cab
    cab = [F(15.0, 5.85), F(18.7, 5.85), F(18.9, 7.35), F(15.0, 7.35)]
    if xray < 0.6:
        P(cab, hexc("f4f1e8") if not bp else None)
        if not bp:
            _poly(cv, m, [F(15.5, 6.3), F(17.0, 6.3), F(17.0, 7.1), F(15.5, 7.1)], GLASS, OUT, 0.03)
            _poly(cv, m, [F(17.3, 6.3), F(18.55, 6.3), F(18.7, 7.1), F(17.3, 7.1)], GLASS, OUT, 0.03)
            cv.line([m.p(15.7, 7.0 + fy), m.p(16.6, 6.45 + fy)], hexc("6f8ea6"), max(1, m.l(0.06)))
    # railings + diagonal stairway
    if not bp and xray < 0.6:
        rail = hexc("e9e4d4")
        cv.line([m.p(13.9, 6.75 + fy), m.p(20.4, 6.75 + fy)], rail, max(1, m.l(0.07)))
        for x0 in (13.95, 15.0, 18.9, 19.7, 20.4):
            cv.line([m.p(x0, 5.85 + fy), m.p(x0, 6.75 + fy)], rail, max(1, m.l(0.06)))
        cv.line([m.p(20.65, 0.7), m.p(19.2, 5.85 + fy)], STEEL_D, max(1, m.l(0.12)))
        cv.line([m.p(20.95, 0.75), m.p(19.5, 5.9 + fy)], rail, max(1, m.l(0.06)))
        for k in range(10):
            u = k / 9
            cv.line([m.p(lerp(20.65, 19.2, u), lerp(0.7, 5.85 + fy, u)), m.p(lerp(20.95, 19.5, u), lerp(0.75, 5.9 + fy, u))],
                    STEEL_D, max(1, m.l(0.04)))
        # headlights
        for yy in (4.2, 4.6):
            c = m.p(20.5, yy + fy)
            cv.circle(c[0], c[1], m.l(0.13), hexc("fff3c4"))
    # dump body (rotates about the rear pivot)
    piv = F(*PIVOT)

    def B(pts):
        return [_rot((x, y + fy), piv, tilt) for x, y in pts]

    if tilt > 0.01 and not bp:
        # hoist cylinders
        a = m.p(9.0, 3.3 + fy)
        b = m.p(*_rot((9.6, 4.0 + fy), piv, tilt))
        cv.limb(a, b, m.l(0.45), hexc("c4c7cc"), OUT, m.l(0.05))
        cv.limb(a, m.p(lerp(9.0, _rot((9.6, 4.0 + fy), piv, tilt)[0], 0.45), lerp(3.3 + fy, _rot((9.6, 4.0 + fy), piv, tilt)[1], 0.45)),
                m.l(0.62), STEEL, OUT, m.l(0.05))
    side = [(0.15, 6.55), (0.0, 5.6), (1.0, 3.75), (13.9, 3.95), (13.9, 7.4), (14.0, 7.55), (19.95, 7.62),
            (19.95, 8.16), (13.7, 8.16), (13.5, 7.55)]
    body_col = YEL if not xray else mix(YEL, hexc("10141c"), xray * 0.85)
    if load > 0 and not bp:
        h = 1.9 * load
        heap = [(0.4, 6.55)]
        for k in range(13):
            u = k / 12
            x = lerp(0.6, 13.3, u)
            y = lerp(6.6, 7.3, u) + h * math.sin(u * math.pi) ** 0.7 + 0.18 * hash01(k, 7) * load
            heap.append((x, y))
        heap.append((13.4, 7.35))
        _poly(cv, m, B(heap), hexc("8a5a3c"), OUT, 0.05)
        for k in range(26):
            u = hash01(k, 1)
            x = lerp(1.0, 12.8, u)
            ytop = lerp(6.6, 7.3, u) + h * math.sin(u * math.pi) ** 0.7
            y = lerp(6.7, ytop - 0.15, hash01(k, 2))
            r = 0.15 + 0.25 * hash01(k, 3)
            c = m.p(*_rot((x, y + fy), piv, tilt))
            cv.circle(c[0], c[1], m.l(r), shade(hexc("a06e4a"), 0.8 + 0.4 * hash01(k, 4)))
    P(B(side), body_col)
    if not bp and xray < 0.7:
        # body ribs, lower band and lit top rim
        for x0 in (2.4, 4.6, 6.8, 9.0, 11.2):
            cv.line([m.p(*p) for p in B([(x0, 3.95), (x0 - 0.15, 6.7)])], YEL_D, max(1, m.l(0.16)))
        cv.poly([m.p(*p) for p in B([(1.0, 3.75), (13.9, 3.95), (13.9, 4.45), (0.75, 4.25)])], shade(YEL_D, 0.85))
        cv.line([m.p(*p) for p in B([(0.15, 6.55), (13.5, 7.55)])], YEL_L, max(1, m.l(0.09)))
        cv.line([m.p(*p) for p in B([(13.7, 8.16), (19.95, 8.16)])], YEL_L, max(1, m.l(0.08)))
        # canopy underside shadow
        cv.poly([m.p(*p) for p in B([(13.9, 7.4), (19.95, 7.62), (19.95, 7.75), (13.9, 7.6)])], shade(YEL_D, 0.7))
        if label:
            bx, by = m.p(*_rot((6.9, 5.2 + fy), piv, tilt))
            cv.text(bx, by, "BELAZ", m.l(1.0), hexc("1f2a44"), bold=True)
    # fenders + wheels
    for ax in AXLES:
        if not bp:
            fen = [F(ax - 2.3, 3.6), F(ax - 2.05, 4.15), F(ax + 2.05, 4.15), F(ax + 2.3, 3.6)]
            if ax > 10:
                _poly(cv, m, fen, YEL_D)
        wheel(cv, m, ax, TIRE_R, TIRE_R, wheel_angle, blueprint=bp)
        if dust_cb:
            dust_cb(ax)
    if xray > 0:
        drivetrain(cv, m, xray, fy, wheel_angle)


def drivetrain(cv, m, a, fy, phase):
    """Diesel-electric schematic: 2 x 16-cyl diesel -> generators -> 4 traction motors."""
    k = clamp(a)
    glow = (80, 200, 255)
    eng = [(14.2, 3.75), (17.05, 3.75)]
    for i, (x0, y0) in enumerate(eng):
        x1 = x0 + 2.55
        a0, b0 = m.p(x0, y0 + fy), m.p(x1, y0 + 1.7 + fy)
        cv.rect(a0[0], b0[1], b0[0], a0[1], mix(hexc("10141c"), hexc("5a6270"), k), mix(hexc("10141c"), hexc("aab3c2"), k),
                max(1, m.l(0.05)))
        # 8 visible cylinder heads (V16: 8 per bank) with pistons pumping
        for c in range(8):
            cx = x0 + 0.2 + c * 0.3
            ph = phase * 3 + c * 0.785 + i
            yy = y0 + 1.7 + 0.12 + 0.12 * math.sin(ph) + fy
            p1, p2 = m.p(cx, yy), m.p(cx + 0.22, yy + 0.35)
            cv.rect(p1[0], p2[1], p2[0], p1[1], mix(hexc("10141c"), hexc("c9ced6"), k))
        # generator coupled at the rear of each engine block
        g = m.p(x0 - 0.05, y0 + 0.85 + fy)
        cv.circle(g[0], g[1], m.l(0.62), mix(hexc("10141c"), hexc("2d6f99"), k), mix(hexc("10141c"), glow, k), max(1, m.l(0.06)))
        cv.glow(g[0], g[1], m.l(1.4), glow, 0.35 * k)
    # cables to four traction motors (one per axle)
    for j, ax in enumerate((3.4, 7.7, 13.2, 17.4)):
        path = [m.p(14.1, 4.6 + fy), m.p(13.0, 3.0 + fy), m.p(ax, 3.0 + fy), m.p(ax, TIRE_R)]
        cv.line(path, mix(hexc("10141c"), hexc("1e7fb8"), k), max(1.5, m.l(0.12)))
        # travelling energy pulses
        L = sum(math.dist(path[i], path[i + 1]) for i in range(3))
        for q in range(4):
            s = ((phase * 0.55 + q / 4 + j * 0.1) % 1.0) * L
            acc = 0
            for i in range(3):
                d = math.dist(path[i], path[i + 1])
                if acc + d >= s:
                    u = (s - acc) / d if d else 0
                    px = lerp(path[i][0], path[i + 1][0], u)
                    py = lerp(path[i][1], path[i + 1][1], u)
                    cv.circle(px, py, m.l(0.16), mix(hexc("10141c"), (220, 250, 255), k))
                    cv.glow(px, py, m.l(0.6), glow, 0.6 * k)
                    break
                acc += d
        c = m.p(ax, TIRE_R)
        cv.circle(c[0], c[1], m.l(0.7), mix(hexc("10141c"), hexc("1b4f73"), k), mix(hexc("10141c"), glow, k), max(1, m.l(0.07)))
        for s in range(3):
            aa = phase * 2 + s * 2.094
            cv.line([c, (c[0] + math.cos(aa) * m.l(0.55), c[1] + math.sin(aa) * m.l(0.55))], mix(hexc("10141c"), glow, k),
                    max(1, m.l(0.06)))
        cv.glow(c[0], c[1], m.l(1.5), glow, 0.4 * k)


def truck_front(cv, m, susp=0.0, blueprint=None):
    """Front view, centred on x=0. Width ~9.87 m, height ~8.16 m."""
    bp = blueprint
    fy = -susp

    def P(pts, fill, w=0.06):
        if bp:
            sp = [m.p(*p) for p in pts]
            cv.line(sp + [sp[0]], bp, max(1.2, m.l(0.05)))
        else:
            _poly(cv, m, pts, fill, OUT, w)

    for sx in (-1, 1):  # tyres (one per side visible from the front)
        x0, x1 = sx * 3.45, sx * 4.93
        P([(x0, 0.05), (x1, 0.05), (x1, 4.0), (x0, 4.0)], TIRE)
        if not bp:
            for k in range(9):
                yy = 0.3 + k * 0.42
                cv.line([m.p(x0 + sx * 0.1, yy), m.p(x1 - sx * 0.1, yy + 0.1)], TIRE_L, max(1, m.l(0.12)))
    P([(-3.4, 2.2 + fy), (3.4, 2.2 + fy), (3.4, 3.6 + fy), (-3.4, 3.6 + fy)], STEEL)
    P([(-3.2, 3.5 + fy), (3.2, 3.5 + fy), (3.2, 5.85 + fy), (-3.2, 5.85 + fy)], YEL_D)
    if not bp:
        g0, g1 = m.p(-1.6, 3.7 + fy), m.p(1.6, 5.6 + fy)
        cv.rect(g0[0], g1[1], g1[0], g0[1], STEEL_D)
        for k in range(10):
            xx = lerp(-1.5, 1.5, k / 9)
            cv.line([m.p(xx, 3.8 + fy), m.p(xx, 5.5 + fy)], hexc("5c6067"), max(1, m.l(0.05)))
        for sx in (-1, 1):
            for yy in (4.2, 4.7):
                c = m.p(sx * 2.6, yy + fy)
                cv.circle(c[0], c[1], m.l(0.2), hexc("fff3c4"), OUT, max(1, m.l(0.03)))
                cv.glow(c[0], c[1], m.l(0.8), (255, 240, 190), 0.4)
    # cab (left side seen from the front) + railings
    P([(1.1, 5.85 + fy), (3.9, 5.85 + fy), (3.9, 7.35 + fy), (1.1, 7.35 + fy)], hexc("f4f1e8"))
    if not bp:
        _poly(cv, m, [(1.35, 6.3 + fy), (3.65, 6.3 + fy), (3.65, 7.1 + fy), (1.35, 7.1 + fy)], GLASS, OUT, 0.03)
        rail = hexc("e9e4d4")
        cv.line([m.p(-3.2, 6.75 + fy), m.p(1.1, 6.75 + fy)], rail, max(1, m.l(0.07)))
        for xx in (-3.2, -1.6, 0.0):
            cv.line([m.p(xx, 5.85 + fy), m.p(xx, 6.75 + fy)], rail, max(1, m.l(0.06)))
        # diagonal stairway across the front
        cv.line([m.p(-3.1, 0.6), m.p(1.0, 5.85 + fy)], STEEL_D, max(1, m.l(0.14)))
        cv.line([m.p(-2.8, 0.6), m.p(1.3, 5.85 + fy)], rail, max(1, m.l(0.06)))
    # canopy and body front wall
    P([(-4.75, 7.4 + fy), (4.75, 7.4 + fy), (4.93, 8.16 + fy), (-4.93, 8.16 + fy)], YEL)
    if not bp:
        cv.line([m.p(-4.93, 8.16 + fy), m.p(4.93, 8.16 + fy)], YEL_L, max(1, m.l(0.08)))
        cv.text(*m.p(0, 7.78 + fy), "BELAZ", m.l(0.48), hexc("1f2a44"))


def truck_top(cv, m, heading, steer=0.0, wheel_phase=0.0, load=0.0, shadow=True):
    """Aerial (top-down) view. m maps metres; heading in radians (0 = +x)."""
    ch, sh = math.cos(heading), math.sin(heading)

    def T(x, y):  # truck-local (x forward from rear, y left) -> world
        x -= LENGTH / 2
        return m.p(x * ch - y * sh, x * sh + y * ch)

    def TP(pts):
        return [T(*p) for p in pts]

    if shadow:
        cv.soft_poly([(x + m.l(1.2), y + m.l(1.6)) for x, y in TP([(0, -4.9), (20.6, -4.9), (20.6, 4.9), (0, 4.9)])],
                     (20, 12, 6, 120))
        cv.flush_soft(6)
    # tyres (front tandem steer)
    for ax in AXLES:
        a = steer if ax > 10 else 0.0
        for sy in (-1, 1):
            cx, cy = ax, sy * 4.2
            pts = []
            for dx, dy in ((-2.0, -0.74), (2.0, -0.74), (2.0, 0.74), (-2.0, 0.74)):
                rx = dx * math.cos(a) - dy * math.sin(a)
                ry = dx * math.sin(a) + dy * math.cos(a)
                pts.append((cx + rx, cy + ry))
            cv.poly(TP(pts), TIRE, OUT, 1)
            for k in range(6):  # tread lines scroll with motion
                u = ((k / 6 + wheel_phase) % 1.0)
                dx = -2.0 + 4.0 * u
                l1 = (cx + dx * math.cos(a) + 0.7 * math.sin(a), cy + dx * math.sin(a) - 0.7 * math.cos(a))
                l2 = (cx + dx * math.cos(a) - 0.7 * math.sin(a), cy + dx * math.sin(a) + 0.7 * math.cos(a))
                cv.line(TP([l1, l2]), TIRE_L, max(1, m.l(0.18)))
    # chassis peeking out, deck, cab, body + canopy
    cv.poly(TP([(1.0, -3.3), (20.3, -3.3), (20.3, 3.3), (1.0, 3.3)]), STEEL, OUT, 1)
    cv.poly(TP([(19.9, -3.2), (20.6, -3.2), (20.6, 3.2), (19.9, 3.2)]), YEL_D, OUT, 1)
    body = [(0.0, -4.6), (13.9, -4.75), (19.95, -4.85), (19.95, 4.85), (13.9, 4.75), (0.0, 4.6)]
    cv.poly(TP(body), YEL, OUT, max(1, m.l(0.06)))
    if load > 0:
        cv.poly(TP([(0.8, -3.9), (13.2, -4.0), (13.2, 4.0), (0.8, 3.9)]), hexc("8a5a3c"))
        for k in range(30):
            x = lerp(1.2, 12.8, hash01(k, 1))
            y = lerp(-3.6, 3.6, hash01(k, 2))
            c = T(x, y)
            cv.circle(c[0], c[1], m.l(0.25 + 0.3 * hash01(k, 3)), shade(hexc("a06e4a"), 0.8 + 0.4 * hash01(k, 4)))
    else:
        cv.poly(TP([(0.8, -3.9), (13.2, -4.0), (13.2, 4.0), (0.8, 3.9)]), YEL_D)
        for x0 in (3, 6, 9, 12):
            cv.line(TP([(x0, -3.9), (x0, 3.9)]), shade(YEL_D, 0.85), max(1, m.l(0.12)))
    cv.line(TP([(13.9, -4.75), (13.9, 4.75)]), YEL_L, max(1, m.l(0.12)))
    cv.line(TP([(16.2, -4.8), (16.2, 4.8)]), shade(YEL, 0.9), max(1, m.l(0.06)))


# ------------------------------------------------------------- props
def car(cv, m, x, color=hexc("c8302a"), wheel_angle=0.0):
    """Compact sedan, ~4.5 m long and ~1.45 m tall (side view)."""
    body = [(0, 0.35), (4.5, 0.35), (4.5, 0.85), (3.6, 0.95), (2.95, 1.45), (1.35, 1.45), (0.75, 0.95), (0, 0.85)]
    _poly(cv, m, [(x + a, b) for a, b in body], color, OUT, 0.03)
    _poly(cv, m, [(x + a, b) for a, b in [(1.5, 0.98), (2.15, 0.98), (2.15, 1.36), (1.55, 1.36)]], GLASS, None)
    _poly(cv, m, [(x + a, b) for a, b in [(2.3, 0.98), (3.45, 0.98), (2.9, 1.36), (2.3, 1.36)]], GLASS, None)
    for wx in (0.95, 3.6):
        c = m.p(x + wx, 0.33)
        cv.circle(c[0], c[1], m.l(0.33), TIRE)
        cv.circle(c[0], c[1], m.l(0.17), hexc("c0c3c8"))


def pickup(cv, m, x, color=hexc("eeeeea")):
    body = [(0, 0.45), (5.3, 0.45), (5.3, 1.1), (4.3, 1.2), (3.9, 1.9), (2.4, 1.9), (2.2, 1.2), (0, 1.2)]
    _poly(cv, m, [(x + a, b) for a, b in body], color, OUT, 0.03)
    _poly(cv, m, [(x + a, b) for a, b in [(2.5, 1.25), (3.75, 1.25), (3.65, 1.8), (2.6, 1.8)]], GLASS, None)
    c = m.p(x + 0.2, 1.95)
    cv.rect(c[0], c[1], c[0] + m.l(0.3), c[1] + m.l(0.6), hexc("f08a1c"))
    for wx in (1.0, 4.3):
        c = m.p(x + wx, 0.42)
        cv.circle(c[0], c[1], m.l(0.42), TIRE)
        cv.circle(c[0], c[1], m.l(0.2), hexc("c0c3c8"))


def road_truck(cv, m, x):
    """Conventional road tipper truck, ~8 m long, ~3.3 m tall."""
    _poly(cv, m, [(x + a, b) for a, b in [(0, 1.1), (5.6, 1.1), (5.6, 2.9), (0.2, 3.2), (0, 2.6)]], hexc("6c8aa6"), OUT, 0.03)
    _poly(cv, m, [(x + a, b) for a, b in [(5.8, 1.0), (8.0, 1.0), (8.0, 2.2), (7.6, 3.3), (5.8, 3.3)]], hexc("e8e6df"), OUT, 0.03)
    _poly(cv, m, [(x + a, b) for a, b in [(6.6, 2.3), (7.7, 2.3), (7.45, 3.05), (6.6, 3.05)]], GLASS, None)
    cv.line([m.p(x, 1.0), m.p(x + 8, 1.0)], STEEL, max(1, m.l(0.25)))
    for wx in (1.3, 2.5, 6.9):
        c = m.p(x + wx, 0.52)
        cv.circle(c[0], c[1], m.l(0.52), TIRE)
        cv.circle(c[0], c[1], m.l(0.24), hexc("9a9ea5"))


def excavator(cv, m, x, boom=0.0, stick=0.0, bucket=0.0, swing_open=0.0, facing=-1):
    """Large mining hydraulic shovel (side view). Returns bucket tip world pos.

    boom/stick/bucket are joint angles in radians relative to a rest pose.
    """
    f = facing
    O = hexc("e8a317")
    D = hexc("b07a0c")

    def X(a):
        return x + f * a

    # tracks
    _poly(cv, m, [(X(-4.2), 0.0), (X(4.2), 0.0), (X(4.8), 1.0), (X(4.2), 2.2), (X(-4.2), 2.2), (X(-4.8), 1.0)], STEEL_D, OUT, 0.06)
    for k in range(9):
        c = m.p(X(-3.8 + k * 0.95), 1.1)
        cv.circle(c[0], c[1], m.l(0.42), STEEL, OUT, max(1, m.l(0.03)))
    # upper house
    _poly(cv, m, [(X(-5.0), 2.4), (X(3.2), 2.4), (X(3.2), 6.0), (X(-4.6), 6.4), (X(-5.0), 5.2)], O, OUT, 0.06)
    _poly(cv, m, [(X(0.8), 6.0), (X(3.0), 6.0), (X(3.0), 8.2), (X(0.9), 8.2)], hexc("f4f1e8"), OUT, 0.05)
    _poly(cv, m, [(X(1.1), 6.6), (X(2.8), 6.6), (X(2.8), 7.9), (X(1.1), 7.9)], GLASS, None)
    cv.line([m.p(X(-4.6), 4.3), m.p(X(2.8), 4.3)], D, max(1, m.l(0.12)))
    # boom from (2.5, 4.2)
    b0 = (X(2.5), 4.2)
    a1 = 0.55 + boom
    L1 = 9.5
    b1 = (b0[0] + f * math.cos(a1) * L1, b0[1] + math.sin(a1) * L1)
    a2 = a1 - 1.75 + stick
    L2 = 6.5
    b2 = (b1[0] + f * math.cos(a2) * L2, b1[1] + math.sin(a2) * L2)
    cv.limb(m.p(*b0), m.p(*b1), m.l(1.25), O, OUT, m.l(0.06))
    cv.limb(m.p(*b1), m.p(*b2), m.l(0.95), O, OUT, m.l(0.06))
    # hydraulic cylinders
    cv.limb(m.p(X(1.2), 3.0), m.p(b0[0] + f * math.cos(a1) * 4.5, b0[1] + math.sin(a1) * 4.5 - 0.5), m.l(0.45),
            hexc("cfd3d8"), OUT, m.l(0.04))
    # bucket (opens its rear door when dumping)
    a3 = a2 - 0.6 + bucket
    bx, by = b2
    pts = [(0, 0.4), (2.6, 0.5), (3.1, -1.6), (1.0, -2.6), (-0.3, -1.4)]
    out = []
    for px, py in pts:
        rx = px * math.cos(a3) - py * math.sin(a3)
        ry = px * math.sin(a3) + py * math.cos(a3)
        out.append((bx + f * rx, by + ry))
    _poly(cv, m, out, D, OUT, 0.06)
    # teeth
    for k in range(4):
        u = k / 3
        tx = lerp(out[2][0], out[3][0], u)
        ty = lerp(out[2][1], out[3][1], u)
        c = m.p(tx, ty)
        cv.circle(c[0], c[1], m.l(0.16), hexc("8f9399"))
    cx = sum(p[0] for p in out) / len(out)
    cy = sum(p[1] for p in out) / len(out)
    return (cx, cy), out
