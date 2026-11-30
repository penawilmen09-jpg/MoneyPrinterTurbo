"""Scene 5: watchtowers and smoke signals relayed between towers."""

from __future__ import annotations

import math

from ..draw import Canvas, Cam, W, H, hexc, mix, smooth, prog, ease_in_out, ease_out, lerp, vgradient, shade, hash01
from ..env import ridge, sun, clouds, fire, smoke, birds
from ..characters import SOLDIER, Pose, joints, draw_person, draw_spear

SKY = ((0.0, hexc("2f3b6b")), (0.3, hexc("8c6b8e")), (0.48, hexc("e7957a")), (0.56, hexc("f6bd7c")),
       (1.0, hexc("c98a6e")))
TOP_Y = 1150  # near tower platform
T1_X0, T1_X1 = 700, 1130
BEACON = (1035, TOP_Y)
T2 = (-560, 0.62)
T3 = (-1480, 0.45)
IGNITE = (0.24, 0.55, 0.78)


def mid_ridge(x):
    return 1150 + 70 * math.sin(x / 380 + 0.6) + 30 * math.sin(x / 150) - 0.05 * x


def near_hill(x):
    return 1430 + 120 * math.sin(x / 520 + 2.0) + 0.12 * (x - 700)


def camera(t, D):
    u = t / D
    k1 = ease_in_out(prog(u, 0.26, 0.6))
    k2 = ease_in_out(prog(u, 0.66, 1.0))
    x = lerp(lerp(900, -250, k1), -620, k2)
    y = lerp(lerp(1030, 1060, k1), 1080, k2)
    z = lerp(lerp(1.3, 0.8, k1), 0.6, k2)
    return Cam(x, y, z, W / 2, 900)


def _par(cam, p, ya=950):
    return Cam(cam.x * p, ya + (cam.y - ya) * p, 1 + (cam.z - 1) * p, cam.sx, cam.sy)


def _rider(cv, x, y, k, ph):
    """Tiny galloping horse + rider silhouette, facing right."""
    c = hexc("33232f")
    b = math.sin(ph) * 1.2 * k
    cv.ellipse(x, y - 9 * k + b, 8 * k, 3.6 * k, c)
    cv.line([(x + 6 * k, y - 10 * k + b), (x + 10 * k, y - 15 * k + b)], c, 2.6 * k)
    cv.ellipse(x + 11 * k, y - 15 * k + b, 2.6 * k, 1.6 * k, c)
    for j, off in enumerate((0.0, 1.6, 3.1, 4.7)):
        lx = x + (-5 if j < 2 else 5) * k
        sw = math.sin(ph + off) * 3.5 * k
        cv.line([(lx, y - 8 * k + b), (lx + sw, y)], c, 1.4 * k)
    cv.line([(x + 1 * k, y - 11 * k + b), (x + 2 * k, y - 18 * k + b)], c, 2.6 * k)
    cv.circle(x + 2.5 * k, y - 20 * k + b, 1.8 * k, c)
    cv.line([(x - 1 * k, y - 20 * k + b), (x + 1 * k, y - 27 * k + b)], c, 0.9 * k)


def _tower(cv, cam, x, y, w, h, lit_t, t, scale):
    """Distant watchtower standing on the ridge at (x, y)."""
    col, dark = hexc("9a7f6e"), hexc("6e5650")
    cv.rect(*cam.p(x - w / 2, y - h), *cam.p(x + w / 2, y + 10), dark)
    cv.rect(*cam.p(x - w / 2, y - h), *cam.p(x - w * 0.05, y + 10), col)
    mw = w / 7
    for i in range(4):
        mx = x - w / 2 + i * 2 * mw
        cv.rect(*cam.p(mx, y - h - mw * 1.2), *cam.p(mx + mw, y - h), col)
    cv.rect(*cam.p(x - w * 0.1, y - h * 0.6), *cam.p(x + w * 0.1, y - h * 0.4), hexc("3a2a2a"))
    if t >= lit_t:
        k = smooth(prog(t, lit_t, lit_t + 0.5))
        fx, fy = cam.p(x + w * 0.25, y - h - mw * 1.2)
        fire(cv, fx, fy, cam.l(16 * scale), t, k)
        smoke(cv, fx, fy - cam.l(10), t, lit_t, rate=8, rise=cam.l(95), drift=cam.l(16), size=cam.l(16 * scale),
              color=(60, 56, 58), alpha=0.85, life=6.5)


def scene5(t, D):
    u = t / D
    cam = camera(t, D)
    cv = Canvas(vgradient(SKY))
    sun(cv, 260 - (cam.x - 900) * 0.05, 840, 46, (255, 236, 190), (255, 170, 100), 0.75)
    clouds(cv, t, 51, 4, 220, 640, color=(255, 190, 170), alpha=0.4, speed=6)
    cv.flush_soft(12)
    # far ridges
    for p, col, base, amp, sd in ((0.15, hexc("8d6f86"), 900, 200, 61), (0.3, hexc("6f5670"), 980, 220, 62)):
        pc = _par(cam, p)
        pts = []
        for sx in range(-20, W + 41, 20):
            wx = pc.x + (sx - pc.sx) / pc.z
            pts.append((sx, pc.p(wx, base - ridge(wx / 260, sd, 1.0) * amp)[1]))
        cv.poly(pts + [(W + 40, H + 40), (-40, H + 40)], col)
    # steppe beyond the wall + riders' dust (possible invasion)
    pc = _par(cam, 0.45)
    hy = pc.p(0, 1020)[1]
    cv.poly([(-40, hy), (W + 40, hy), (W + 40, H + 40), (-40, H + 40)], hexc("8a6672"))
    dx = 20 + 26 * t
    for i in range(6):
        rx = dx + i * 34 + (i % 2) * 10
        sx, sy = pc.p(rx, 1030 + (i % 3) * 6)
        _rider(cv, sx, sy, pc.l(1.0), t * 11 + i * 1.3)
        cv.soft_ellipse(sx - pc.l(30), sy - pc.l(6), pc.l(44), pc.l(12), (205, 160, 140, 150))
    cv.flush_soft(10)
    # mid ridge with wall and distant towers
    pts = []
    for sx in range(-20, W + 41, 12):
        wx = cam.x + (sx - cam.sx) / cam.z
        pts.append((sx, cam.p(wx, mid_ridge(wx))[1]))
    cv.poly(pts + [(W + 40, H + 40), (-40, H + 40)], hexc("4f3b4d"))
    top, bot = [], []
    for wx in range(-2600, 900, 14):
        y = mid_ridge(wx)
        top.append(cam.p(wx, y - 26))
        bot.append(cam.p(wx, y + 4))
    cv.poly(top + bot[::-1], hexc("8a6a62"))
    cv.line(top, hexc("c49580"), cam.l(3))
    for wx in range(-2600, 900, 22):
        if (wx // 22) % 2 == 0:
            y = mid_ridge(wx)
            cv.rect(*cam.p(wx, y - 34), *cam.p(wx + 10, y - 25), hexc("8a6a62"))
    _tower(cv, cam, T2[0], mid_ridge(T2[0]), 110, 150, IGNITE[1] * D, t, 1.25)
    _tower(cv, cam, T3[0], mid_ridge(T3[0]), 80, 112, IGNITE[2] * D, t, 0.95)
    cv.flush_soft(5)
    # nearer hill with a wall section climbing to the near tower
    pts = []
    for sx in range(-20, W + 41, 12):
        wx = cam.x + (sx - cam.sx) / cam.z
        pts.append((sx, cam.p(wx, near_hill(wx))[1]))
    cv.poly(pts + [(W + 40, H + 40), (-40, H + 40)], hexc("3b2b3a"))
    for i in range(70):
        wx = -2400 + i * 46 + hash01(i, 1) * 30
        y = near_hill(wx) + 20 + hash01(i, 2) * 260
        sx, sy = cam.p(wx, y)
        th = cam.l(26 + 26 * hash01(i, 3))
        cv.poly([(sx - th * 0.4, sy), (sx + th * 0.4, sy), (sx, sy - th * 1.3)], hexc("2b1f2c"))
    top, bot = [], []
    for wx in range(-2400, T1_X0 + 1, 14):
        y = near_hill(wx)
        top.append(cam.p(wx, y - 48))
        bot.append(cam.p(wx, y + 6))
    cv.poly(top + bot[::-1], hexc("7a5a56"))
    cv.line(top, hexc("c49580"), cam.l(4))
    for wx in range(-2400, T1_X0 - 20, 30):
        if (wx // 30) % 2 == 0:
            y = near_hill(wx)
            cv.rect(*cam.p(wx, y - 62), *cam.p(wx + 15, y - 47), hexc("7a5a56"))
    # near tower (foreground)
    brick, brick_d = hexc("a7836e"), hexc("6b4f4a")
    cv.rect(*cam.p(T1_X0, TOP_Y), *cam.p(T1_X1, TOP_Y + 1400), brick_d)
    cv.rect(*cam.p(T1_X0, TOP_Y), *cam.p(T1_X0 + 250, TOP_Y + 1400), brick)
    for r in range(40):
        y = TOP_Y + 30 + r * 28
        cv.line([cam.p(T1_X0, y), cam.p(T1_X1, y)], shade(brick_d, 0.85), cam.l(2))
        off = 30 if r % 2 else 0
        for c in range(9):
            x = T1_X0 + off + c * 60
            if x < T1_X1:
                cv.line([cam.p(x, y), cam.p(x, y + 28)], shade(brick_d, 0.85), cam.l(2))
    cv.rect(*cam.p(T1_X0 + 150, TOP_Y + 120), *cam.p(T1_X0 + 210, TOP_Y + 220), hexc("2e2024"))
    # beacon on the platform + soldier lighting it
    lit = IGNITE[0] * D
    bx, by = BEACON
    cv.rect(*cam.p(bx - 60, by - 80), *cam.p(bx + 60, by), brick_d, hexc("3a2a2a"), cam.l(2))
    cv.rect(*cam.p(bx - 60, by - 80), *cam.p(bx - 10, by), brick)
    by = by - 80
    heap = [cam.p(bx - 40, by), cam.p(bx - 20, by - 34), cam.p(bx + 8, by - 44), cam.p(bx + 34, by - 28), cam.p(bx + 44, by)]
    cv.poly(heap, hexc("5b4330"))
    for i in range(6):
        a = -0.9 + i * 0.35
        cv.line([cam.p(bx, by - 8), cam.p(bx + math.sin(a) * 50, by - 8 - math.cos(a) * 40)], hexc("7a5a3a"), cam.l(4))
    # soldier B with torch
    reach = smooth(prog(t, lit - 1.0, lit - 0.1)) * (1 - smooth(prog(t, lit + 0.6, lit + 1.4)))
    pB = Pose(lean=0.1 + 0.35 * reach, face="alert")
    pB.thigh = [-0.1, 0.2 + 0.2 * reach]
    pB.bend = [0.1, 0.2 + 0.3 * reach]
    pB.arm = [0.3, 0.9 + 0.7 * reach]
    pB.elbow = [0.3, 0.3]
    JB = joints(bx - 130 + 20 * reach, TOP_Y, pB, 1)

    def torch(J):
        hx, hy = J["hand1"]
        tx, ty = hx + 26, hy - 22
        cv.line([cam.p(hx - 8, hy + 8), cam.p(tx, ty)], hexc("5a3c22"), cam.l(6))
        if t < lit + 1.6:
            fire(cv, *cam.p(tx, ty), cam.l(7), t, 1.0)

    draw_person(cv, cam, JB, SOLDIER, pB, t + 1.3, front=torch)
    if t >= lit:
        k = smooth(prog(t, lit, lit + 0.6))
        fire(cv, *cam.p(bx, by - 8), cam.l(38), t, k)
        smoke(cv, *cam.p(bx + 4, by - 70), t, lit + 0.2, rate=10, rise=cam.l(120), drift=cam.l(26),
              size=cam.l(26), color=(54, 50, 52), alpha=0.9, life=7)
    # soldier A watching the horizon (hand at the brow)
    pA = Pose(lean=0.06, face="alert")
    pA.thigh = [-0.08, 0.12]
    pA.bend = [0.04, 0.06]
    pA.arm = [0.25, 1.9]
    pA.elbow = [0.2, 1.88]
    pA.head = -0.1 + 0.04 * math.sin(t * 0.8)
    JA = joints(780, TOP_Y, pA, -1)
    draw_person(cv, cam, JA, SOLDIER, pA, t, behind=lambda J: draw_spear(cv, cam, J))
    # front parapet (crenellations) of the near tower
    for i in range(6):
        x = T1_X0 + i * 76
        cv.rect(*cam.p(x, TOP_Y - 66), *cam.p(x + 46, TOP_Y + 30), brick if i < 3 else brick_d)
        cv.rect(*cam.p(x, TOP_Y - 66), *cam.p(x + 46, TOP_Y - 58), shade(brick, 1.12))
    cv.rect(*cam.p(T1_X0, TOP_Y - 4), *cam.p(T1_X1, TOP_Y + 30), brick_d)
    birds(cv, t, 55, 4, 300 - (cam.x - 900) * 0.2, 520, spread=180, size=10, color=(50, 30, 40), vx=-20)
    cv.flush_soft(10)
    return cv.finish()


def events(D):
    ev = [(0.1, "wind_gust", 0.6)]
    for i, u in enumerate(IGNITE):
        g = (1.0, 0.6, 0.45)[i]
        ev.append((u * D, "ignite", g))
        ev.append((u * D + 0.15, "drum", g))
    return ev
