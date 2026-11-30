"""Scene 3: the hardest work - crews hauling earth, stone and timber."""

from __future__ import annotations

import math

from ..draw import Canvas, Cam, W, H, hexc, mix, smooth, prog, ease_in_out, lerp, vgradient, shade, hash01, clamp
from ..env import ridge, clouds, sun
from ..characters import (LIANG, WEI, CHEN, HU, BO, SOLDIER, Look, joints, draw_person, walk_pose, walk_lift, dig_pose,
                          draw_shoulder_pole, draw_wheelbarrow, draw_pick, ram_pose, draw_rammer)

SKY = ((0.0, hexc("6f9cbc")), (0.35, hexc("b9c9c6")), (0.55, hexc("e9d5aa")), (1.0, hexc("e2c493")))
STRIDE = 150.0
GROUND_BACK, GROUND_FRONT = 1450, 1560


def hill(x):
    return 1330 - (x + 500) * 0.28 + 38 * math.sin(x / 170) + 18 * math.sin(x / 61)


# walkers: (look, x0, speed, lane, prop)
WALKERS = [
    (HU, -560, 66, "back", "pole"),
    (CHEN, -300, 58, "back", "barrow"),
    (LIANG, -60, 64, "front", "pole"),
    (SOLDIER, 330, 60, "front", "log_front"),
]
LOG_BACK = (BO, 330 - 230)  # Bo carries the back of the log with the soldier
DIGGER_X = 40.0
DIG_PERIOD = 1.35


def walker_x(x0, v, t):
    return x0 + v * t


def _parallax(cam: Cam, p, y_anchor=1000):
    return Cam(cam.x * p + 540 * (1 - p), y_anchor + (cam.y - y_anchor) * p, 1 + (cam.z - 1) * p, cam.sx, cam.sy)


def camera(t, D):
    u = t / D
    k1 = ease_in_out(prog(u, 0.0, 0.5))
    k2 = ease_in_out(prog(u, 0.55, 0.85))
    lx = walker_x(-60, 64, t)
    x = lerp(lerp(420, 600, k1), lx + 40, k2)
    y = lerp(lerp(1200, 1300, k1), GROUND_FRONT - 70, k2)
    z = lerp(lerp(0.72, 0.95, k1), 2.05, k2)
    return Cam(x, y, z, W / 2, 1080)


def scene3(t, D):
    cv = Canvas(vgradient(SKY))
    cam = camera(t, D)
    sun(cv, 820, 380, 40, (255, 246, 222), (255, 220, 160), 0.5)
    clouds(cv, t, 21, 4, 160, 520, alpha=0.5, speed=7)
    cv.flush_soft(10)
    # far mountains (parallax)
    for li, (p, col, base, amp, sd) in enumerate(((0.18, hexc("9fb2b4"), 980, 260, 31), (0.32, hexc("7f9792"), 1080, 230, 32))):
        pc = _parallax(cam, p)
        pts = []
        for sx in range(-20, W + 41, 20):
            wx = pc.x + (sx - pc.sx) / pc.z
            wy = base - ridge(wx / 260, sd, 1.0) * amp
            pts.append((sx, pc.p(wx, wy)[1]))
        cv.poly(pts + [(W + 40, H + 40), (-40, H + 40)], col)
    cv.soft_rect(0, cam.p(0, 1050)[1], W, cam.p(0, 1250)[1], (233, 214, 175, 120))
    cv.flush_soft(20)
    # hill with the half-built rammed-earth wall
    pc = _parallax(cam, 0.6, 1200)
    hp = []
    for sx in range(-20, W + 41, 16):
        wx = pc.x + (sx - pc.sx) / pc.z
        hp.append((sx, pc.p(wx, hill(wx))[1]))
    cv.poly(hp + [(W + 40, H + 40), (-40, H + 40)], hexc("8f8a5c"))
    cv.line(hp, hexc("a9a26c"), 3)
    wall_end = 820
    top, bot = [], []
    for wx in range(-900, wall_end + 1, 12):
        y = hill(wx)
        top.append(pc.p(wx, y - 62))
        bot.append(pc.p(wx, y + 6))
    cv.poly(top + bot[::-1], hexc("b48e5e"))
    for k in range(1, 6):  # rammed layers
        cv.line([pc.p(wx, hill(wx) - 62 + k * 11) for wx in range(-900, wall_end + 1, 24)], hexc("a07c50"), 1.6 * pc.z)
    cv.line(top, hexc("caa676"), 2.5 * pc.z)
    # formwork at the wall end + tiny crew ramming
    for k in range(4):
        x = wall_end + 10 + k * 38
        y = hill(x)
        cv.line([pc.p(x, y + 4), pc.p(x, y - 92)], hexc("6b4a2a"), 4 * pc.z)
    for k in range(4):
        x0, x1 = wall_end, wall_end + 125
        yy = -18 - k * 18
        cv.line([pc.p(x0, hill(x0) + yy), pc.p(x1, hill(x1) + yy)], hexc("8b6438"), 5 * pc.z)
    for i in range(3):
        x = wall_end + 30 + i * 40
        ph = t / 1.1 + i * 0.33
        p, lift = ram_pose(ph)
        J = joints(x, hill(x) - 40, p, 1 if i % 2 else -1, s=0.3)
        draw_person(cv, pc, J, [WEI, CHEN, HU][i], p, t, front=lambda J, l=lift, x=x: draw_rammer(cv, pc, J, l, hill(x) - 40))
    # column of tiny workers carrying earth up the slope ("miles")
    for i in range(9):
        x = ((t * 22 + i * 140) % 1300) - 520
        y = hill(x) + 18
        ph = x / 60 * math.tau
        p = walk_pose(ph, 0.8)
        J = joints(x, y, p, 1, s=0.27, lift=walk_lift(ph) * 0.27)
        look = [LIANG, HU, CHEN, WEI][i % 4]
        draw_person(cv, pc, J, look, p, t, front=lambda J, ph=ph: draw_shoulder_pole(cv, pc, J, ph))
    cv.soft_rect(0, cam.p(0, 1300)[1], W, cam.p(0, 1480)[1], (230, 205, 160, 70))
    cv.flush_soft(18)
    # ground
    gy0 = cam.p(0, GROUND_BACK - 40)[1]
    cv.poly([(-40, gy0)] + [(sx, gy0 + 6 * math.sin(sx / 90)) for sx in range(0, W + 41, 40)] + [(W + 40, H + 40), (-40, H + 40)],
            hexc("b08d5e"))
    for i in range(40):  # stones/pebbles
        wx = -900 + i * 61 + hash01(i, 1) * 40
        wy = GROUND_BACK + hash01(i, 2) * 260
        sx, sy = cam.p(wx, wy)
        r = cam.l(4 + 8 * hash01(i, 3))
        cv.ellipse(sx, sy, r * 1.3, r * 0.7, hexc("8d7048"))
    # path tracks
    cv.line([cam.p(-1200, GROUND_FRONT + 30), cam.p(2200, GROUND_FRONT + 30)], hexc("9c7a4d"), cam.l(10))
    # back lane walkers
    _walkers(cv, cam, t, "back")
    # digger + dirt pile
    pile = [cam.p(DIGGER_X + 70, GROUND_FRONT - 10), cam.p(DIGGER_X + 125, GROUND_FRONT - 58),
            cam.p(DIGGER_X + 185, GROUND_FRONT - 64), cam.p(DIGGER_X + 260, GROUND_FRONT - 8)]
    cv.poly(pile, hexc("8a6740"))
    cv.ellipse(*cam.p(DIGGER_X + 58, GROUND_FRONT + 2), cam.l(70), cam.l(14), hexc("6e5232"))
    ph = t / DIG_PERIOD + 0.2
    p, sw = dig_pose(ph)
    J = joints(DIGGER_X, GROUND_FRONT, p, 1)
    draw_person(cv, cam, J, WEI, p, t, front=lambda J: draw_pick(cv, cam, J, sw, 1))
    c = ph % 1.0
    if c < 0.25 and t > 0.1:
        a = c / 0.25
        for i in range(8):
            ang = math.pi * (0.15 + 0.7 * hash01(int(ph), i))
            d = 90 * a * (0.5 + hash01(int(ph), i, 2))
            x = DIGGER_X + 72 + math.cos(ang) * d
            y = GROUND_FRONT - math.sin(ang) * d * 1.2 + 260 * a * a
            sx, sy = cam.p(x, y)
            cv.circle(sx, sy, cam.l(5), hexc("6e5232"))
            cv.soft_ellipse(sx, sy - cam.l(10), cam.l(26 * a + 6), cam.l(18 * a + 5), (190, 160, 120, int(150 * (1 - a))))
    # front lane walkers
    _walkers(cv, cam, t, "front")
    cv.flush_soft(8)
    _foreground(cv, cam, t)
    return cv.finish()


def _foreground(cv, cam, t):
    """Closer props with stronger parallax (depth)."""
    fc = _parallax(cam, 1.35, GROUND_FRONT)
    gy = GROUND_FRONT + 230
    for bx in (-260, 980, 1500):
        for r in range(3):
            for c in range(3 - r):
                x = bx + c * 96 + r * 48
                y = gy - r * 52
                q = [fc.p(x, y - 50), fc.p(x + 92, y - 50), fc.p(x + 92, y), fc.p(x, y)]
                cv.poly(q, mix(hexc("9a948a"), hexc("7d776d"), hash01(bx, r, c)), hexc("3b3128"), fc.l(2.5))
                cv.line([fc.p(x + 4, y - 46), fc.p(x + 88, y - 46)], hexc("b7b1a6"), fc.l(3))
    for bx in (420, 1240):
        x, y = bx, gy + 10
        basket = [fc.p(x - 40, y - 60), fc.p(x + 40, y - 60), fc.p(x + 30, y), fc.p(x - 30, y)]
        cv.poly([fc.p(x - 38, y - 58), fc.p(x - 10, y - 84), fc.p(x + 14, y - 80), fc.p(x + 38, y - 58)], hexc("8a6740"))
        cv.poly(basket, hexc("b48a4a"), hexc("2a1d16"), fc.l(2.5))
        for k in range(1, 5):
            cv.line([fc.p(x - 38 + k * 2, y - 60 + k * 12), fc.p(x + 38 - k * 2, y - 60 + k * 12)], hexc("8b6534"), fc.l(2))
    for i in range(-6, 30):
        x = i * 150 + hash01(i, 5) * 90
        y = gy + 60 + hash01(i, 6) * 120
        if hash01(i, 7) > 0.45:
            for k in range(5):
                a = -0.9 + k * 0.45
                cv.line([fc.p(x, y), fc.p(x + math.sin(a) * 40, y - math.cos(a) * 46 - k % 2 * 10)], hexc("8a7a3e"), fc.l(4))
        else:
            r = 16 + 18 * hash01(i, 8)
            cv.ellipse(*fc.p(x, y), fc.l(r * 1.4), fc.l(r * 0.8), hexc("8f8577"), hexc("3b3128"), fc.l(2))
    # shovel leaning on the stones
    cv.limb(fc.p(1090, gy - 160), fc.p(1180, gy - 10), fc.l(8), hexc("a97b45"), hexc("2a1d16"), fc.l(2))
    cv.poly([fc.p(1168, gy - 30), fc.p(1200, gy - 40), fc.p(1210, gy + 10), fc.p(1185, gy + 18)], hexc("7c7f84"),
            hexc("2a1d16"), fc.l(2))


def _walkers(cv, cam, t, lane):
    gy = GROUND_BACK if lane == "back" else GROUND_FRONT
    s = 0.82 if lane == "back" else 1.0
    for look, x0, v, ln, prop in WALKERS:
        if ln != lane:
            continue
        x = walker_x(x0, v, t)
        ph = x / (STRIDE * s) * math.tau
        load = 1.0
        p = walk_pose(ph, load)
        if prop == "barrow":
            p.lean = 0.32
            p.arm = [-0.55, -0.6]
            p.elbow = [0.25, 0.25]
            J = joints(x, gy, p, 1, s=s, lift=walk_lift(ph) * s)
            draw_person(cv, cam, J, look, p, t)
            draw_wheelbarrow(cv, cam, x + 120 * s, gy, 1, x / (30 * s), s=s)
            continue
        if prop == "log_front":
            xb = x - 230
            phb = xb / STRIDE * math.tau
            pb = walk_pose(phb, 1.0)
            pb.arm = [0.6, 0.85]
            pb.elbow = [2.0, 1.9]
            Jb = joints(xb, gy, pb, 1, s=s, lift=walk_lift(phb))
            p.arm = [0.6, 0.85]
            p.elbow = [2.0, 1.9]
            J = joints(x, gy, p, 1, s=s, lift=walk_lift(ph))
            a = (Jb["shoulder"][0] - 60, Jb["shoulder"][1] - 10)
            b = (J["shoulder"][0] + 70, J["shoulder"][1] - 10)
            cv.limb(cam.p(*a), cam.p(*b), cam.l(24), hexc("8a5a30"), hexc("2a1d16"), cam.l(2.5))
            cv.circle(*cam.p(*b), cam.l(12), hexc("c79a62"), hexc("2a1d16"), cam.l(2.5))
            for k in range(6):
                xx = lerp(a[0], b[0], (k + 0.5) / 6)
                cv.line([cam.p(xx, a[1] - 6), cam.p(xx + 30, a[1] - 7)], hexc("6e4524"), cam.l(2))
            draw_person(cv, cam, Jb, BO, pb, t + 0.3)
            draw_person(cv, cam, J, look, p, t)
            continue
        p.arm = [0.5 * math.sin(ph), 0.75]
        p.elbow = [0.3, 1.75]
        J = joints(x, gy, p, 1, s=s, lift=walk_lift(ph) * s)
        draw_person(cv, cam, J, look, p, t + x0, front=lambda J, ph=ph: draw_shoulder_pole(cv, cam, J, ph))


def events(D):
    """SFX cues synced with the animation: (time, kind, gain)."""
    ev = []
    for look, x0, v, lane, prop in WALKERS:
        s = 0.82 if lane == "back" else 1.0
        g = 0.55 if lane == "back" else 0.9
        k = 0
        while True:
            xk = (math.pi / 2 + k * math.pi) / math.tau * STRIDE * s
            tk = (xk - x0) / v
            k += 1
            if tk > D + 1:
                break
            if tk >= 0:
                ev.append((tk, "step", g))
        if prop == "barrow":
            for i in range(int(D / 1.6) + 1):
                ev.append((0.4 + i * 1.6, "creak", 0.5))
    tk = (1.0 - 0.2) * DIG_PERIOD
    while tk < D + 1:
        ev.append((tk, "pick", 1.0))
        ev.append((tk + 0.05, "dirt", 0.6))
        tk += DIG_PERIOD
    for i in range(3):
        tk = (1 - i * 0.33) * 1.1
        while tk < D + 1:
            if tk >= 0:
                ev.append((tk, "thud_far", 0.35))
            tk += 1.1
    return ev
