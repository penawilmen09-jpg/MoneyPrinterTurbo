"""Scenes 1 and 6: aerial fly-over of the wall over the mountains."""

from __future__ import annotations

import math

from ..draw import SS, Canvas, W, H, hexc, mix, smooth, prog, ease_out, vgradient, clamp, lerp, font
from ..env import Flyover, sun, clouds, birds

FLY = Flyover(n=12, seed=5)

PAL1 = dict(near=hexc("2c4a40"), haze=hexc("b7c9c8"), wall=hexc("dcc69b"), wall_shadow=hexc("9a8263"),
            rim=hexc("f6e2b2"))
SKY1 = ((0.0, hexc("3f749e")), (0.22, hexc("86afc4")), (0.37, hexc("dcd8c2")), (0.4, hexc("c4d2cc")),
        (1.0, hexc("b7c9c8")))

PAL6 = dict(near=hexc("3a2f45"), haze=hexc("d79c84"), wall=hexc("f2bf86"), wall_shadow=hexc("8e5f52"),
            rim=hexc("ffd18a"))
SKY6 = ((0.0, hexc("2b3561")), (0.18, hexc("6c5a86")), (0.3, hexc("d88c78")), (0.37, hexc("ffc27a")),
        (0.39, hexc("f2ae7c")), (1.0, hexc("d79c84")))


def _mist(cv, t, y, color, alpha):
    for i in range(7):
        x = (i * 190 + t * 18) % (W + 400) - 200
        cv.soft_ellipse(x, y + math.sin(i * 1.7) * 18, 260, 34, (*color, int(alpha * 255)))


def _title(cv, t, lines, y0, appear=0.25, color=hexc("ffd23f"), size=86):
    a = ease_out(prog(t, appear, appear + 0.55))
    if a <= 0:
        return
    for i, s in enumerate(lines):
        k = ease_out(prog(t, appear + i * 0.18, appear + i * 0.18 + 0.5))
        if k <= 0:
            continue
        y = y0 + i * size * 1.12 + (1 - k) * 40
        sz = size * (0.85 + 0.15 * k)
        c = mix((255, 255, 255), color, 1.0) if i == len(lines) - 1 else (255, 255, 255)
        cv.text(W / 2, y, s, sz, c, stroke=7, stroke_fill=(18, 14, 10), max_w=W - 90)


def scene1(t, D):
    cv = Canvas(vgradient(SKY1))
    horizon = 730
    sun(cv, 790, 655, 34, (255, 248, 226), (255, 226, 170), 0.6)
    clouds(cv, t, 1, 6, 180, 600, alpha=0.55, speed=9, size=1.1)
    cv.flush_soft(10)
    travel = 1.3 * t
    camX = 0.4 * t + 0.5 * math.sin(t * 0.45)
    camY = 3.7 - 0.35 * smooth(t / D)
    f = 900 + 60 * smooth(t / D)

    def mid(c):
        _mist(c, t, horizon + 70, (226, 232, 228), 0.55)
        _mist(c, t * 1.4, horizon + 190, (220, 228, 226), 0.4)
        c.flush_soft(18)

    FLY.draw(cv, t, camX, camY, f, horizon, travel, PAL1, wall_front=camX - 4.0 + 3.2 * t, soft_after=(7.0, mid))
    birds(cv, t, 3, 5, 260, 520, spread=200, size=11, color=(35, 40, 48), vx=30)
    # flying through clouds at the start, then wisps passing the lens
    cover = 0.75 * (1 - smooth(prog(t, 0.0, 1.1)))
    if cover > 0:
        for i in range(9):
            x = (i % 3) * 420 + 120 + (i // 3 - 1) * 90 + (1 if i % 2 else -1) * t * 260
            y = 450 + (i // 3) * 520
            cv.soft_ellipse(x, y, 420, 300, (244, 246, 246, int(235 * cover)))
    for i in range(3):
        ph = (t * 0.22 + i / 3) % 1
        x = -400 + ph * (W + 800) if i != 1 else W + 400 - ph * (W + 800)
        cv.soft_ellipse(x, 1200 + i * 200, 380, 120, (240, 244, 244, int(120 * math.sin(ph * math.pi))))
    cv.flush_soft(16)
    _title(cv, t, ["¿CÓMO CONSTRUYERON", "LA GRAN MURALLA?"], 250, appear=0.35)
    return cv.finish()


def scene6(t, D, logo_at):
    cv = Canvas(vgradient(SKY6))
    horizon = 720
    rise = smooth(t / D)
    sun(cv, 540, horizon - 20 - 90 * rise, 70, (255, 244, 214), (255, 190, 110), 0.8)
    # god rays
    for i in range(9):
        a = -math.pi / 2 + (i - 4) * 0.28 + math.sin(t * 0.3 + i) * 0.03
        x0, y0 = 540, horizon - 20 - 90 * rise
        x1, y1 = x0 + math.cos(a) * 1600, y0 + math.sin(a) * 1600
        x2, y2 = x0 + math.cos(a + 0.07) * 1600, y0 + math.sin(a + 0.07) * 1600
        cv.soft_poly([(x0, y0), (x1, y1), (x2, y2)], (255, 214, 150, 38))
    clouds(cv, t, 8, 5, 200, 560, color=(255, 196, 170), alpha=0.45, speed=6, size=1.2)
    cv.flush_soft(14)
    travel = 40 + 0.35 * t
    camX = 3.0 + 0.15 * t
    camY = 3.4 + 1.6 * smooth(t / D)
    f = 1150 - 380 * smooth(t / D)

    def mid(c):
        _mist(c, t, horizon + 60, (255, 205, 170), 0.45)
        c.flush_soft(18)

    FLY.draw(cv, t, camX, camY, f, horizon, travel, PAL6, soft_after=(8.0, mid))
    birds(cv, t, 9, 6, 360, 560, spread=260, size=12, color=(50, 30, 40), vx=-24)
    cv.flush_soft(10)
    if t >= logo_at:
        draw_logo(cv, t - logo_at)
    return cv.finish()


def draw_logo(cv: Canvas, a):
    """Explora Ciencia 360 brand mark: orbit ring + globe, then wordmark."""
    k = ease_out(prog(a, 0.0, 0.7))
    if k <= 0:
        return
    cx, cy = W / 2, 560
    # backdrop glow for legibility
    cv.soft_rect(0, 0, W, 1150, (25, 18, 40, int(70 * k)))
    cv.soft_ellipse(cx, cy + 130, 600, 380, (30, 20, 45, int(80 * k)))
    cv.flush_soft(40)
    R = 120 * (0.6 + 0.4 * k)
    cv.circle(cx, cy, R, hexc("1f6f8b"), (255, 255, 255), 6)
    # globe meridians/parallels
    for i in (-0.55, 0, 0.55):
        cv.line([(cx - R * math.sqrt(max(0, 1 - i * i)), cy + i * R), (cx + R * math.sqrt(max(0, 1 - i * i)), cy + i * R)],
                hexc("8fd3e8"), 4)
    cv.ellipse(cx, cy, R * 0.45, R, None, hexc("8fd3e8"), 4)
    # continents hint
    cv.poly([(cx - R * 0.5, cy - R * 0.3), (cx - R * 0.1, cy - R * 0.55), (cx + R * 0.05, cy - R * 0.2),
             (cx - R * 0.25, cy + R * 0.1)], hexc("6cc08a"))
    cv.poly([(cx + R * 0.2, cy + R * 0.05), (cx + R * 0.6, cy - R * 0.05), (cx + R * 0.45, cy + R * 0.5)], hexc("6cc08a"))
    # orbit ring with spinning dot (360)
    ang = a * 2.4
    pts = []
    for i in range(61):
        th = i / 60 * 2 * math.pi
        x = math.cos(th) * R * 1.55
        y = math.sin(th) * R * 0.48
        rx = x * math.cos(-0.35) - y * math.sin(-0.35)
        ry = x * math.sin(-0.35) + y * math.cos(-0.35)
        pts.append((cx + rx, cy + ry))
    cv.line(pts, hexc("ffd23f"), 8)
    th = ang
    x, y = math.cos(th) * R * 1.55, math.sin(th) * R * 0.48
    cv.circle(cx + x * math.cos(-0.35) - y * math.sin(-0.35), cy + x * math.sin(-0.35) + y * math.cos(-0.35), 14,
              (255, 255, 255), hexc("ffd23f"), 4)
    kt = ease_out(prog(a, 0.35, 0.95))
    if kt > 0:
        cv.text(cx, cy + R + 95 + (1 - kt) * 30, "EXPLORA", 92 * (0.9 + 0.1 * kt), (255, 255, 255), stroke=7,
                stroke_fill=(20, 14, 24))
        cv.text(cx, cy + R + 195 + (1 - kt) * 30, "CIENCIA 360", 92 * (0.9 + 0.1 * kt), hexc("ffd23f"), stroke=7,
                stroke_fill=(20, 14, 24))
    ks = ease_out(prog(a, 0.8, 1.3))
    if ks > 0:
        y = cy + R + 290
        cv.d.rounded_rectangle(((cx - 250) * SS, (y - 38) * SS, (cx + 250) * SS, (y + 38) * SS), radius=38 * SS,
                               fill=hexc("e2453c"))
        cv.text(cx, y, "SÍGUENOS", 46, (255, 255, 255))
