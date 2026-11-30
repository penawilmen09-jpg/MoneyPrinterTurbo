"""Scene 4: how it was built - rammed earth (hangtu), then Ming brick and stone."""

from __future__ import annotations

import math

from PIL import Image

from ..draw import (Canvas, Cam, W, H, hexc, mix, smooth, prog, ease_out, ease_in_out, lerp, vgradient, shade,
                    hash01, clamp)
from ..env import ridge, clouds
from ..characters import LIANG, WEI, CHEN, HU, BO, Pose, joints, draw_person, ram_pose, draw_rammer

SKY = ((0.0, hexc("79a6c2")), (0.45, hexc("cfd6c8")), (0.6, hexc("ead6ad")), (1.0, hexc("e0c493")))
BASE_Y = 1500
SPLIT = 0.5  # fraction of the scene for rammed earth

# ---------------------------------------------------------------- hangtu
LAYER_H, LOOSE_H, N0 = 30.0, 46.0, 4
LAYER_T, LAYER_T0, POUR = 1.5, 0.15, 0.4
RAM_P = 0.72
RAMMERS = [(CHEN, 445, 1, 0.0), (WEI, 640, -1, 0.5)]


def _half_w(h):
    return 300 - h * 0.22


def hangtu_state(t):
    """(n_compacted, current_layer_progress) -> top height and loose height."""
    k = max(0.0, (t - LAYER_T0) / LAYER_T)
    n_done = int(k)
    c = k - n_done
    if t < LAYER_T0:
        return N0, 0.0, 0.0
    pour = clamp(c * LAYER_T / POUR)
    ram = clamp((c * LAYER_T - POUR) / (LAYER_T - POUR))
    cur_h = pour * LOOSE_H - (LOOSE_H - LAYER_H) * smooth(ram)
    return N0 + n_done, cur_h, pour if ram <= 0 else 1.0 + ram


def _background(cv, cam, t):
    for p, col, base, amp, sd in ((0.2, hexc("a5b7b5"), 1150, 260, 41), (0.4, hexc("8aa093"), 1260, 220, 42)):
        pts = []
        for sx in range(-20, W + 41, 20):
            wx = sx / 1.0 + cam.x * p
            wy = base - ridge(wx / 240, sd, 1.0) * amp
            pts.append((sx, cam.sy + (wy - cam.y) * (1 + (cam.z - 1) * p)))
        cv.poly(pts + [(W + 40, H + 40), (-40, H + 40)], col)


def _ground(cv, cam):
    gy = cam.p(0, BASE_Y)[1]
    cv.rect(-10, gy, W + 10, H + 10, hexc("8c6a45"))
    cv.line([(-10, gy), (W + 10, gy)], hexc("a98458"), cam.l(6))
    for i in range(60):
        x = -400 + i * 37
        y = BASE_Y + 30 + hash01(i, 1) * 600
        sx, sy = cam.p(x + hash01(i, 2) * 30, y)
        cv.ellipse(sx, sy, cam.l(6 + 10 * hash01(i, 3)), cam.l(4 + 5 * hash01(i, 4)), hexc("74573a"))


def _callout(cv, x, y, tx, ty, text, a, size=34, color=(255, 255, 255)):
    if a <= 0:
        return
    ex, ey = lerp(tx, x, a), lerp(ty, y, a)
    cv.line([(tx, ty), (ex, ey)], (30, 22, 16), 8)
    cv.line([(tx, ty), (ex, ey)], (255, 255, 255), 4)
    cv.circle(x, y, 9 * a, hexc("ffd23f"), (40, 30, 20), 3)
    cv.text(tx, ty + 30, text, size * (0.8 + 0.2 * a), mix((60, 50, 40), color, a), stroke=5, stroke_fill=(30, 22, 16),
            max_w=560)


def _title(cv, s, sub, a, y=250):
    if a <= 0:
        return
    cv.text(W / 2, y + (1 - a) * 30, s, 80, mix((80, 70, 60), hexc("ffd23f"), a), stroke=7, stroke_fill=(20, 14, 10),
            max_w=W - 80)
    if sub:
        cv.text(W / 2, y + 78 + (1 - a) * 30, sub, 40, mix((80, 70, 60), (255, 255, 255), a), stroke=5,
                stroke_fill=(20, 14, 10), max_w=W - 80)


def part_hangtu(t, D):
    tl = t
    u = clamp(t / (D * SPLIT))
    n, cur, phase = hangtu_state(tl)
    top_h = n * LAYER_H + cur
    top_y = BASE_Y - top_h
    k = ease_in_out(prog(u, 0.0, 0.75))
    cam = Cam(lerp(600, 540, k), lerp(top_y - 40, 1300, k), lerp(1.75, 1.2, k), W / 2, 1000)
    cv = Canvas(vgradient(SKY))
    clouds(cv, t, 41, 3, 150, 480, alpha=0.5, speed=8)
    cv.flush_soft(10)
    _background(cv, cam, t)
    _ground(cv, cam)
    # wall body (cross-section)
    cols = [hexc("b88d5c"), hexc("a98050"), hexc("c19a67"), hexc("ad8556")]
    for i in range(n):
        y0 = BASE_Y - i * LAYER_H
        y1 = y0 - LAYER_H
        h0, h1 = _half_w(i * LAYER_H), _half_w((i + 1) * LAYER_H)
        q = [cam.p(540 - h0, y0), cam.p(540 + h0, y0), cam.p(540 + h1, y1), cam.p(540 - h1, y1)]
        cv.poly(q, cols[i % 4])
        for j in range(14):
            px = 540 - h1 + (j + hash01(i, j)) * (2 * h1) / 14
            py = y0 - LAYER_H * (0.25 + 0.5 * hash01(i, j, 2))
            cv.circle(*cam.p(px, py), cam.l(2.2), shade(cols[i % 4], 0.8))
        cv.line([cam.p(540 - h1, y1), cam.p(540 + h1, y1)], shade(cols[i % 4], 0.78), cam.l(2.5))
    # current (loose -> rammed) layer
    if cur > 0:
        y0 = BASE_Y - n * LAYER_H
        h0 = _half_w(n * LAYER_H)
        loose = phase <= 1.0
        col = mix(hexc("d4b07c"), cols[n % 4], clamp(phase - 1.0))
        pts = [cam.p(540 - h0, y0)]
        for j in range(21):
            x = 540 - h0 + j * 2 * h0 / 20
            bump = (1 - clamp(phase - 1.0)) * 7 * math.sin(j * 1.7 + n)
            pts.append(cam.p(x, y0 - cur - bump))
        pts.append(cam.p(540 + h0, y0))
        cv.poly(pts, col)
        if loose:
            for j in range(26):
                x = 540 - h0 + hash01(n, j) * 2 * h0
                cv.circle(*cam.p(x, y0 - cur * hash01(n, j, 1)), cam.l(3.5), hexc("b48d5a"))
    # formwork: boards + posts on both sides
    for side in (-1, 1):
        hw = _half_w(top_h) + 12
        for b in range(3):
            yb = top_y + 34 - b * 30
            x0 = 540 + side * hw
            cv.rect(*cam.p(x0 - 9, yb - 26), *cam.p(x0 + 9, yb), hexc("8f6538"), hexc("3b2616"), cam.l(2))
        for px in (0,):
            x = 540 + side * (hw + 16)
            cv.line([cam.p(x, BASE_Y), cam.p(x, top_y - 120)], hexc("6b4a2a"), cam.l(10))
            cv.line([cam.p(x - side * 20, top_y - 40), cam.p(x + side * 10, top_y - 50)], hexc("caa66a"), cam.l(4))
    # rammers
    for look, x, f, off in RAMMERS:
        p, lift = ram_pose(tl / RAM_P + off)
        if phase <= 1.0 and cur > 0:  # wait while earth is poured
            p, lift = ram_pose(0.6)
        J = joints(x, top_y - (cur if cur > 0 else 0) * 0, p, f)
        draw_person(cv, cam, J, look, p, t, front=lambda J, l=lift: draw_rammer(cv, cam, J, l, top_y))
        c = (tl / RAM_P + off) % 1.0
        if 0.75 <= c < 0.95 and not (phase <= 1.0 and cur > 0):
            a = (c - 0.75) / 0.2
            fx = (J["hand0"][0] + J["hand1"][0]) / 2
            for i in range(6):
                ang = math.pi * (0.1 + 0.8 * i / 5)
                cv.soft_ellipse(*cam.p(fx + math.cos(ang) * 40 * a, top_y - math.sin(ang) * 18 * a - 4),
                                cam.l(10 + 12 * a), cam.l(7 + 8 * a), (205, 175, 130, int(170 * (1 - a))))
    # Liang tipping a basket of earth from the right scaffold
    sx = 540 + _half_w(top_h) + 70
    plat_y = top_y - 6
    cv.rect(*cam.p(sx - 70, plat_y), *cam.p(sx + 90, plat_y + 14), hexc("8f6538"), hexc("3b2616"), cam.l(2))
    cv.line([cam.p(sx + 80, plat_y), cam.p(sx + 80, BASE_Y)], hexc("6b4a2a"), cam.l(9))
    pc = ((tl - LAYER_T0) % LAYER_T) / LAYER_T if tl > LAYER_T0 else 0.9
    tip = smooth(prog(pc, 0.0, 0.08)) * (1 - smooth(prog(pc, 0.3, 0.42)))
    p = Pose(lean=0.25 + 0.35 * tip, face="strain")
    p.thigh = [-0.1, 0.2]
    p.bend = [0.15, 0.3]
    p.arm = [1.2 + 0.4 * tip, 1.0 + 0.4 * tip]
    p.elbow = [0.4, 0.5]
    J = joints(sx + 10, plat_y, p, -1)

    def basket(J):
        hx = (J["hand0"][0] + J["hand1"][0]) / 2
        hy = (J["hand0"][1] + J["hand1"][1]) / 2
        ang = -0.2 - 1.3 * tip
        pts = []
        for (dx, dy) in ((-30, -8), (30, -8), (22, 30), (-22, 30)):
            rx = dx * math.cos(ang) - dy * math.sin(ang)
            ry = dx * math.sin(ang) + dy * math.cos(ang)
            pts.append(cam.p(hx - 18 + rx, hy + 4 + ry))
        cv.poly(pts, hexc("b48a4a"), hexc("2a1d16"), cam.l(2))
        if 0.02 < pc < 0.36:
            for i in range(16):
                fy = (i / 16 + tl * 3.0) % 1.0
                x = hx - 40 - fy * 30 + math.sin(i * 3.7) * 8
                y = hy + fy * (top_y - hy + 10)
                cv.circle(*cam.p(x, y), cam.l(4.5), hexc("c49c66"))

    draw_person(cv, cam, J, LIANG, p, t, front=basket)
    cv.flush_soft(8)
    # titles and callouts
    _title(cv, "TIERRA APISONADA", "primeras épocas", ease_out(prog(t, 0.25, 0.85)))
    a1 = ease_out(prog(u, 0.55, 0.75))
    lx, ly = cam.p(540 - _half_w(LAYER_H * 2) + 60, BASE_Y - LAYER_H * 2.5)
    _callout(cv, lx, ly, 250, 1300, "capas compactadas", a1)
    a2 = ease_out(prog(u, 0.68, 0.88))
    bx, by = cam.p(540 - _half_w(top_h) - 12, top_y + 10)
    _callout(cv, bx, by, 800, 1330, "molde de tablas", a2)
    return cv.finish()


# ----------------------------------------------------------------- Ming
X0, X1 = 170, 910
STONE_H, STONE_N = 62, 2
BR_H, BR_L = 34, 92
PRE_COURSES = 4
LAY_P = 0.42
BUILDERS = [(HU, 300, 1, 0.0), (CHEN, 540, 1, 0.33), (BO, 780, -1, 0.66)]


def _bricks_in_course(c):
    out = []
    off = (BR_L / 2) if c % 2 else 0
    x = X0 - off
    while x < X1:
        a, b = max(X0, x), min(X1, x + BR_L)
        out.append((a, b))
        x += BR_L
    return out


def ming_progress(tb):
    """Number of bricks placed after ``tb`` seconds of brick laying."""
    return int(max(0.0, tb) / LAY_P * len(BUILDERS))


def _brick_list():
    lst = []
    for c in range(PRE_COURSES, 40):
        bricks = _bricks_in_course(c)
        lst.extend((c, a, b) for a, b in bricks)
    return lst


BRICKS = _brick_list()


def part_ming(t, D):
    tb = t - D * SPLIT
    u = clamp(tb / (D * (1 - SPLIT)))
    placed = ming_progress(tb - 0.5)
    stone_top = BASE_Y - STONE_H * STONE_N
    full = PRE_COURSES + placed // max(1, len(_bricks_in_course(0)))
    rows_done = PRE_COURSES
    # top of current course
    if placed > 0:
        rows_done = BRICKS[min(placed, len(BRICKS)) - 1][0]
    top_y = stone_top - (rows_done) * BR_H
    k = ease_in_out(prog(u, 0.0, 1.0))
    cam = Cam(540, lerp(1360, 1290, k), lerp(1.3, 1.08, k), W / 2, 1000)
    cv = Canvas(vgradient(SKY))
    clouds(cv, t, 42, 3, 150, 480, alpha=0.5, speed=8)
    cv.flush_soft(10)
    _background(cv, cam, t)
    _ground(cv, cam)
    # stone foundation
    mortar = hexc("d9d3c4")
    cv.rect(*cam.p(X0 - 8, stone_top), *cam.p(X1 + 8, BASE_Y), mortar)
    for r in range(STONE_N):
        y1 = BASE_Y - r * STONE_H
        off = 60 if r % 2 else 0
        x = X0 - 8 - off
        while x < X1 + 8:
            a, b = max(X0 - 8, x), min(X1 + 8, x + 120)
            col = mix(hexc("9b978e"), hexc("b5b0a5"), hash01(r, int(x)))
            cv.rect(*cam.p(a + 3, y1 - STONE_H + 3), *cam.p(b - 3, y1 - 3), col)
            cv.line([cam.p(a + 6, y1 - STONE_H + 7), cam.p(b - 6, y1 - STONE_H + 7)], shade(col, 1.12), cam.l(3))
            x += 120
    # pre-built brick courses
    def brick(a, b, y_bot, c, dy=0.0):
        col = mix(hexc("8e8a86"), hexc("a29d97"), hash01(c, int(a)))
        cv.rect(*cam.p(a + 2.5, y_bot - BR_H + 2.5 + dy), *cam.p(b - 2.5, y_bot - 2.5 + dy), col)
        cv.line([cam.p(a + 5, y_bot - BR_H + 6 + dy), cam.p(b - 5, y_bot - BR_H + 6 + dy)], shade(col, 1.1), cam.l(2.5))

    cv.rect(*cam.p(X0, stone_top - PRE_COURSES * BR_H), *cam.p(X1, stone_top), mortar)
    for c in range(PRE_COURSES):
        for a, b in _bricks_in_course(c):
            brick(a, b, stone_top - c * BR_H, c)
    # animated bricks
    n_show = min(placed + len(BUILDERS), len(BRICKS))
    for i in range(n_show):
        c, a, b = BRICKS[i]
        tp = (i // len(BUILDERS)) * LAY_P + 0.5
        drop = 1 - ease_out(prog(tb, tp - 0.05, tp + LAY_P * 0.6))
        if i >= placed:
            continue
        y_bot = stone_top - c * BR_H
        cv.rect(*cam.p(a, y_bot - BR_H), *cam.p(b, y_bot), mortar)
        brick(a, b, y_bot, c, -drop * 40)
    # crenellations appear at the end
    am = ease_out(prog(u, 0.86, 1.0))
    if am > 0:
        y = top_y
        for i in range(8):
            x = X0 + i * (X1 - X0) / 8 + 10
            w = (X1 - X0) / 16
            hgt = 52 * am
            cv.rect(*cam.p(x, y - hgt), *cam.p(x + w, y), hexc("98938c"), hexc("5c5852"), cam.l(2))
    # builders standing on the wall top
    for look, x, f, off in BUILDERS:
        c = (tb / LAY_P + off) % 1.0
        bend = math.sin(c * math.pi)
        p = Pose(lean=0.12 + 0.6 * bend, face="strain")
        p.thigh = [-0.1 + 0.35 * bend, 0.15 + 0.55 * bend]
        p.bend = [0.15 + 0.9 * bend, 0.2 + 1.1 * bend]
        p.arm = [0.15 + 0.15 * bend, 0.05 + 0.25 * bend]
        p.elbow = [0.35, 0.3]
        J = joints(x, top_y, p, f, s=0.85)

        def held(J, c=c, look=look):
            if c < 0.55:
                hx, hy = J["hand1"]
                cv.rect(*cam.p(hx - 20, hy - 6), *cam.p(hx + 20, hy + 9), hexc("9a958f"), hexc("3b3632"), cam.l(1.5))

        draw_person(cv, cam, J, look, p, t, front=held)
        # brick stack + mortar bucket beside the builder
        sx = x - f * 70
        for r in range(3):
            cv.rect(*cam.p(sx - 26, top_y - 11 * (r + 1)), *cam.p(sx + 26, top_y - 11 * r), hexc("8e8a86"),
                    hexc("3b3632"), cam.l(1.5))
    # titles/callouts
    _title(cv, "DINASTÍA MING", "1368 – 1644", ease_out(prog(tb, 0.1, 0.6)))
    a1 = ease_out(prog(u, 0.3, 0.5))
    sx, sy = cam.p(X0 + 90, BASE_Y - STONE_H * 0.6)
    _callout(cv, sx, sy, 250, 1310, "base de piedra", a1)
    a2 = ease_out(prog(u, 0.45, 0.65))
    bx, by = cam.p(X1 - 120, stone_top - BR_H * 2.5)
    _callout(cv, bx, by, 760, 1370, "ladrillo y mortero de cal", a2, size=32)
    return cv.finish()


def scene4(t, D):
    tsplit = D * SPLIT
    tr = 0.45
    if t < tsplit - tr / 2:
        return part_hangtu(t, D)
    if t > tsplit + tr / 2:
        return part_ming(t, D)
    a = part_hangtu(t, D)
    b = part_ming(t, D)
    return Image.blend(a, b, smooth((t - (tsplit - tr / 2)) / tr))


def events(D):
    ev = []
    tsplit = D * SPLIT
    # pours and rams
    k = 0
    while True:
        t0 = LAYER_T0 + k * LAYER_T
        if t0 > tsplit:
            break
        ev.append((t0 + 0.05, "pour", 0.8))
        k += 1
    for look, x, f, off in RAMMERS:
        i = 0
        while True:
            tk = (i + 0.75 - off) * RAM_P
            i += 1
            if tk > tsplit + 0.2:
                break
            if tk < 0:
                continue
            n, cur, phase = hangtu_state(tk)
            if phase <= 1.0 and cur > 0:
                continue
            ev.append((tk, "ram", 1.0))
    # bricks
    tb = 0.5
    i = 0
    while tsplit + tb + i * LAY_P < D:
        for j in range(len(BUILDERS)):
            ev.append((tsplit + tb + i * LAY_P + LAY_P * 0.55 + j * 0.04, "brick", 0.75))
        i += 1
    ev.append((tsplit + 0.05, "whoosh", 0.8))
    ev.append((tsplit + D * (1 - SPLIT) * 0.86, "stone", 0.7))
    return ev
