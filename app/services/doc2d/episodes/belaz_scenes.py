"""Scenes for "El camión más grande del mundo" (BelAZ 75710).

Every vehicle is drawn in real metres via ``vehicles.M`` so the scale between
the truck, people, cars and machines is always correct.
"""

from __future__ import annotations

import math

from ..draw import SS, Canvas, Cam, W, H, hexc, mix, shade, smooth, prog, ease_out, ease_in_out, vgradient, clamp, \
    lerp, hash01
from ..env import smoke, sun, clouds
from ..characters import joints, draw_person, walk_pose, stand_pose, OPERATOR, Look
from .. import vehicles as V
from .gran_muralla_s1 import draw_logo

ID = Cam(0, 0, 1.0, 0, 0)
ENGINEER = Look("Ingeniera", skin=hexc("b97e54"), tunic=hexc("2f7fd0"), trousers=hexc("2a2f3a"), sash=hexc("2a2a2a"),
                hat="hardhat", hat_color=hexc("ffd23f"), stripes=True)

SKY_DAY = ((0.0, hexc("4f86b8")), (0.35, hexc("a9c6d8")), (0.55, hexc("e6dccb")), (1.0, hexc("d9c4a4")))
SKY_DUSK = ((0.0, hexc("27305a")), (0.22, hexc("6d4f7e")), (0.4, hexc("e07f5f")), (0.5, hexc("ffbf73")),
            (1.0, hexc("c98a5c")))
BP_BG = ((0.0, hexc("0d2a4a")), (1.0, hexc("08182c")))
GOLD = hexc("ffd23f")
INK = (16, 12, 8)
CYAN = (120, 220, 255)


# ------------------------------------------------------------------ helpers
def person(cv, m, x, look, pose, t=0.0, f=1, h=1.75):
    s = h * m.k / 205
    sx, gy = m.p(x, 0)
    J = joints(sx, gy, pose, f, s)
    draw_person(cv, ID, J, look, pose, t)


def title(cv, y, s, size, color=(255, 255, 255), k=1.0, stroke=8):
    if k <= 0:
        return
    cv.text(W / 2, y + (1 - k) * 36, s, size * (0.86 + 0.14 * k), color, stroke=stroke, stroke_fill=INK, max_w=W - 90)


def chip(cv, x, y, s, size, k, fill=hexc("e2453c"), color=(255, 255, 255), pad=26):
    if k <= 0:
        return
    from ..draw import font
    tw = cv.d.textlength(s, font=font(size * SS)) / SS
    sc = 0.85 + 0.15 * k
    w, h = (tw + pad * 2) * sc, size * 1.6 * sc
    yy = y + (1 - k) * 24
    cv.d.rounded_rectangle(((x - w / 2) * SS, (yy - h / 2) * SS, (x + w / 2) * SS, (yy + h / 2) * SS), radius=h / 2 * SS,
                           fill=fill, outline=(255, 255, 255), width=int(3 * SS))
    cv.text(x, yy, s, size * sc, color)


def dim_line(cv, a, b, label, k, color=CYAN, size=54, off=(0, 0), tick=18):
    """Animated dimension arrow from screen point a to b with a label."""
    if k <= 0:
        return
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    e = ease_out(k)
    pa = (lerp(mx, a[0], e), lerp(my, a[1], e))
    pb = (lerp(mx, b[0], e), lerp(my, b[1], e))
    cv.line([pa, pb], color, 5)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    for p in (pa, pb):
        cv.line([(p[0] - nx * tick, p[1] - ny * tick), (p[0] + nx * tick, p[1] + ny * tick)], color, 5)
    ux, uy = dx / L, dy / L
    for p, sg in ((pa, 1), (pb, -1)):
        cv.poly([p, (p[0] + sg * ux * 26 + nx * 11, p[1] + sg * uy * 26 + ny * 11),
                 (p[0] + sg * ux * 26 - nx * 11, p[1] + sg * uy * 26 - ny * 11)], color)
    kt = ease_out(prog(k, 0.45, 1.0))
    if kt > 0:
        cv.text(mx + off[0], my + off[1], label, size * (0.85 + 0.15 * kt), (255, 255, 255), stroke=7,
                stroke_fill=hexc("06223d"))


def counter_text(v, dec=0):
    s = f"{v:.{dec}f}".replace(".", ",")
    return s


def pit_side(cv, camx, gy, ppm, dusk=0.0, road=True, t=0.0):
    """Open-pit mine backdrop for side views: terraced benches with parallax."""
    far = mix(hexc("b89a78"), hexc("8d5d55"), dusk)
    midc = mix(hexc("a0795a"), hexc("6b4440"), dusk)
    near = mix(hexc("8a6447"), hexc("4e3233"), dusk)
    for li, (par, top, col, bw, bh, seed) in enumerate(((0.12, gy - 560, far, 150, 46, 1), (0.25, gy - 400, midc, 190, 60, 2),
                                                        (0.45, gy - 250, near, 240, 74, 3))):
        off = camx * ppm * par
        pts = [(-10, H)]
        x = -((off) % bw) - bw
        i = int(off // bw)
        while x < W + bw:
            lvl = math.sin((i + seed * 7) * 0.45) * 1.6 + math.sin((i + seed) * 0.17) * 1.2
            y = top - lvl * bh
            pts += [(x, y), (x + bw * 0.78, y), (x + bw, y + bh * 0.55 * (1 if (i % 2) else -0.4))]
            x += bw
            i += 1
        pts.append((W + 10, H))
        cv.poly(pts, col)
        # bench crest highlights
        hl = mix(col, (255, 230, 190), 0.25 - 0.1 * dusk)
        for j in range(1, len(pts) - 2, 3):
            cv.line([pts[j], pts[j + 1]], hl, 3)
        cv.soft_rect(0, top - 300, W, gy, (*mix((230, 214, 190), (230, 140, 110), dusk), 70 - li * 15))
        cv.flush_soft(20)
    if road:
        gcol = mix(hexc("9c7a58"), hexc("5a3c36"), dusk)
        cv.rect(0, gy, W, H, gcol)
        cv.rect(0, gy, W, gy + 6, shade(gcol, 1.15))
        off = camx * ppm
        for r in range(6):
            yy = gy + 30 + r * r * 24
            per = 260 + r * 90
            for k in range(-1, int(W / per) + 3):
                x0 = k * per - off * (0.6 + r * 0.3) % per
                cv.line([(x0, yy), (x0 + per * 0.45, yy)], shade(gcol, 0.86), 4 + r * 2)
            for k in range(14):
                x0 = (hash01(r, k) * 1400 - off * (0.6 + r * 0.3)) % 1300 - 110
                cv.ellipse(x0, yy + 10, 10 + r * 4, 5 + r * 2, shade(gcol, 0.75 + hash01(k, r) * 0.2))


def dust_trail(cv, m, xs, t, amount=1.0, color=(196, 164, 122)):
    for ax in xs:
        for i in range(7):
            ph = (t * 1.6 + i / 7 + ax * 0.13) % 1.0
            px = m.p(ax - V.TIRE_R * 0.7 - ph * 6.5, 0.4 + ph * 2.2)
            r = m.l(0.7 + ph * 2.4)
            cv.soft_ellipse(px[0], px[1], r, r * 0.8, (*color, int(150 * amount * (1 - ph))))


def exhaust(cv, m, t, rate=7, color=(60, 58, 58), scale=1.0, susp=0.0):
    for x0 in (14.6, 15.4):
        p = m.p(x0 + 0.17, 6.95 - susp)
        smoke(cv, p[0], p[1], t, -3.0, rate=rate, rise=m.l(1.8), drift=-m.l(1.3), size=m.l(0.35),
              color=color, alpha=0.5, life=2.6, scale=scale)


def balance_badge(cv, t, k):
    """Seesaw: truck (empty) vs. airliner (empty). No numbers on purpose."""
    if k <= 0:
        return
    cx, cy = W / 2, 470
    e = ease_out(k)
    cv.d.rounded_rectangle(((cx - 330) * SS, (cy - 150 + (1 - e) * 30) * SS, (cx + 330) * SS,
                            (cy + 150 + (1 - e) * 30) * SS), radius=34 * SS, fill=(12, 16, 24))
    yb = cy + (1 - e) * 30
    tilt = 0.16 * smooth(prog(k, 0.3, 1.0))
    cv.poly([(cx, yb + 40), (cx - 26, yb + 95), (cx + 26, yb + 95)], hexc("8d939b"))
    L = 240
    a = (cx - L * math.cos(tilt), yb + 40 - L * math.sin(-tilt))
    b = (cx + L * math.cos(tilt), yb + 40 - L * math.sin(tilt))
    cv.line([a, b], (230, 232, 236), 8)
    # airliner on the left (lighter: up)
    m1 = V.M(a[0] - 95, a[1] - 6, 3.4)
    ax, ay = a[0], a[1] - 30
    cv.poly([(ax - 90, ay), (ax + 70, ay - 6), (ax + 95, ay + 4), (ax + 70, ay + 12), (ax - 85, ay + 14)], (235, 238, 242))
    cv.poly([(ax - 10, ay + 6), (ax + 22, ay + 6), (ax - 30, ay + 44), (ax - 48, ay + 44)], (200, 205, 212))
    cv.poly([(ax - 80, ay), (ax - 62, ay), (ax - 88, ay - 34), (ax - 98, ay - 34)], (200, 205, 212))
    # truck on the right (heavier: down)
    V.truck_side(cv, V.M(b[0] - 78, b[1] - 3, 7.4), 0, label=False)
    del m1
    cv.text(cx, yb - 104, "PESA MÁS QUE UN AVIÓN", 42, (255, 255, 255))
    cv.text(cx, yb - 62, "COMERCIAL VACÍO", 42, GOLD)


# -------------------------------------------------------------------- HOOK
def _shake(t, hits, amp=26.0, decay=0.35):
    """Camera shake (dx, dy) from impacts at the given times."""
    dx = dy = 0.0
    for h in hits:
        a = t - h
        if 0 <= a < decay * 4:
            e = amp * math.exp(-a / decay)
            dx += e * math.sin(a * 61 + h)
            dy += e * math.cos(a * 47 + h * 3)
    return dx, dy


def plate_title(cv, lines, y0, size, k, sx=0.0, sy=0.0):
    """Slam-in title on a dark plate (readable over the yellow truck)."""
    if k <= 0:
        return
    sc = lerp(1.55, 1.0, ease_out(k))
    al = clamp(k * 3)
    lh = size * 1.1 * sc
    h = lh * len(lines) + 50
    cv.soft_rect(60, y0 - 40 + sy, W - 60, y0 - 40 + h + sy, (10, 10, 14, int(170 * al)))
    cv.flush_soft(14)
    for i, (txt, col) in enumerate(lines):
        cv.text(W / 2 + sx, y0 + lh * (i + 0.5) + sy - 15, txt, size * sc, col, stroke=10, stroke_fill=INK, max_w=W - 120)


def hook(t, D):
    """0-2 s wheel close-up + title slam, 2-3 s whip pull-back reveal, then a slow push-in."""
    cv = Canvas(vgradient(SKY_DAY))
    sun(cv, 860, 360, 46, (255, 250, 230), (255, 230, 180), 0.5)
    clouds(cv, t, 3, 4, 160, 420, alpha=0.4, speed=8)
    cv.flush_soft(10)
    gy = 1330
    v = 3.2  # m/s (~11 km/h)
    tx = -3.0 + v * t
    R0, R1 = 1.85, 2.9  # reveal window
    r = ease_in_out(prog(t, R0, R1))
    push = smooth(prog(t, R1, D))
    ppm = lerp(lerp(172, 158, prog(t, 0, R0)), lerp(40, 64, push), r)
    gy = lerp(1440, 1330, r)
    camx = tx + lerp(15.3, lerp(10.8, 16.5, push), r)
    sx, sy = _shake(t, (0.08, 4.95), 30)
    rum = (1 - r) * 5
    sx += rum * math.sin(t * 37)
    sy += rum * math.sin(t * 29 + 1)
    pit_side(cv, camx, gy, ppm, t=t)
    m = V.M(W / 2 - camx * ppm + sx, gy + sy, ppm)
    rumble = math.sin(t * 23) * 0.025 + math.sin(t * 7.1) * 0.02
    mt = V.M(m.ox + tx * ppm, m.oy, ppm)
    a, b = mt.p(-0.5, 0), mt.p(21.5, 0)
    cv.soft_ellipse((a[0] + b[0]) / 2, a[1] + 6, (b[0] - a[0]) / 2, 22, (30, 18, 8, 150))
    cv.flush_soft(8)
    V.truck_side(cv, mt, wheel_angle=tx / V.TIRE_R, susp=0.12 + rumble, load=1.0)
    dust_trail(cv, mt, (3.4, 7.7, 13.2, 17.4) if r < 0.5 else (3.4, 7.7), t, 0.9)
    exhaust(cv, mt, t, susp=0.12)
    cv.flush_soft(14)
    # small car driving alongside the front wheels (nearer lane)
    cx = tx + 14.2
    mc = V.M(m.ox, m.oy + ppm * 0.35, ppm * 1.03)
    V.car(cv, mc, cx, hexc("d33a2c"), wheel_angle=cx / 0.33)
    cv.flush_soft(6)
    # speed streaks while whipping back
    wk = math.sin(math.pi * prog(t, R0, R1))
    if wk > 0.02:
        for i in range(14):
            y = 200 + hash01(i, 4) * 1250
            x = hash01(i, 7) * W
            L = 260 * wk
            cv.soft_rect(x - L, y - 3, x + L, y + 3, (255, 255, 255, int(120 * wk)))
        cv.flush_soft(3)
    # 1) title slam on the close-up
    kt = prog(t, 0.05, 0.4) * (1 - prog(t, R0 - 0.1, R0 + 0.25))
    plate_title(cv, [("EL CAMIÓN MÁS GRANDE", (255, 255, 255)), ("DEL MUNDO", GOLD)], 300, 92, kt, sx * 0.5, sy * 0.5)
    if 0.3 < t < R0:  # scale callout on the car
        kc = ease_out(prog(t, 0.6, 0.95)) * (1 - prog(t, R0 - 0.3, R0))
        p = mc.p(cx + 2.25, 1.45)
        chip(cv, p[0], p[1] - 40, "UN COCHE NORMAL", 34, kc, fill=hexc("d33a2c"))
    # 2) heavier than an airliner
    balance_badge(cv, t, prog(t, R1 - 0.3, R1 + 0.4) * (1 - prog(t, 4.55, 4.9)))
    # 3) 450 t slam on "450 toneladas"
    k = ease_out(prog(t, 4.9, 5.25)) * (1 - prog(t, 7.6, 8.0))
    if k > 0:
        pulse = lerp(1.5, 1.0, ease_out(prog(t, 4.9, 5.25)))
        cv.text(W / 2 + sx * 0.6, 430 + sy * 0.6, "450 t", 240 * pulse, GOLD, stroke=12, stroke_fill=INK)
        title(cv, 600, "DE ROCA EN UN SOLO VIAJE", 58, (255, 255, 255), ease_out(prog(t, 5.6, 6.1)) * k ** 0.5)
    k2 = ease_out(prog(t, 8.0, 8.6))
    title(cv, 440, "¿CÓMO SE MUEVE?", 96, GOLD, k2)
    # impact flashes
    for h, g in ((0.0, 230), (4.92, 120)):
        fl = 1 - prog(t, h, h + 0.3)
        if 0 < fl < 1 or (t >= h and fl > 0):
            cv.soft_rect(0, 0, W, H, (255, 255, 255, int(g * fl)))
    cv.flush_soft(0)
    return cv.finish()


# ---------------------------------------------------------------- SCENE 1
def scene1(t, D):
    split = 3.9
    if t < split:
        img = _s1_front(t, split)
    else:
        img = _s1_lineup(t - split, D - split)
    if abs(t - split) < 0.25:
        o = _s1_lineup(0, D - split) if t < split else _s1_front(split, split)
        a = smooth((t - (split - 0.25)) / 0.5)
        from PIL import Image
        img = Image.blend(img, o, 1 - a) if t >= split else Image.blend(img, o, a)
    return img


def _s1_front(t, D):
    cv = Canvas(vgradient(SKY_DAY))
    gy = 1460
    k = smooth(t / D)
    ppm = lerp(70, 80, k)
    cv.rect(0, gy - 40, W, H, hexc("9c7a58"))
    # distant benches
    pit_side(cv, t * 0.6, gy - 60, 30, road=False)
    cv.rect(0, gy, W, H, hexc("957254"))
    m = V.M(W / 2 + lerp(60, -20, k), gy, ppm)
    cv.soft_ellipse(m.p(0, 0)[0], gy + 8, m.l(5.6), 30, (30, 18, 8, 160))
    cv.flush_soft(8)
    V.truck_front(cv, m, susp=0.05 * math.sin(t * 2.5))
    # headlight glow
    for sx in (-1, 1):
        p = m.p(sx * 2.4, 4.4)
        cv.glow(p[0], p[1], 60, (255, 240, 190), 0.55 + 0.1 * math.sin(t * 3))
    cv.flush_soft(10)
    # operator next to the tyre walks in, stops and looks up
    wx = lerp(-7.0, -5.5, smooth(prog(t, 0.0, 1.6)))
    walking = t < 1.6
    pose = walk_pose(t * 7) if walking else stand_pose("alert", arms=(0.1, -0.05))
    if not walking:
        pose.head = -0.35
        pose.lean = -0.04
    person(cv, m, wx, OPERATOR, pose, t, f=1)
    kk = ease_out(prog(t, 1.4, 1.9))
    if kk > 0:
        a = m.p(wx, 2.25)
        cv.text(max(a[0] + 10, 95), a[1] - 20 - (1 - kk) * 15, "1,75 m", 40, (255, 255, 255), stroke=5, stroke_fill=INK)
        b = m.p(-4.19, 4.3)
        cv.text(b[0], b[1] - 14, "≈ 4 m", 40, GOLD, stroke=5, stroke_fill=INK)
    title(cv, 270, "BelAZ 75710", 120, GOLD, ease_out(prog(t, 0.3, 0.9)))
    title(cv, 385, "CAMIÓN MINERO", 62, (255, 255, 255), ease_out(prog(t, 0.6, 1.1)))
    return cv.finish()


def _s1_lineup(t, D):
    cv = Canvas(vgradient(SKY_DAY))
    gy = 1180
    k = smooth(t / D)
    ppm = 25
    camx = lerp(8.4, 9.6, k)
    pit_side(cv, camx, gy, ppm, t=t)
    m = V.M(W / 2 - camx * ppm, gy, ppm)
    # line-up (left to right): road truck, pickup, person, BelAZ
    V.road_truck(cv, m, -9.0)
    V.pickup(cv, m, -0.6 - 0.0)
    person(cv, m, 5.4, OPERATOR, stand_pose("neutral"), t, f=1)
    mt = V.M(m.ox + 7.0 * ppm, m.oy, ppm)
    a, b = mt.p(-0.4, 0), mt.p(21.3, 0)
    cv.soft_ellipse((a[0] + b[0]) / 2, a[1] + 6, (b[0] - a[0]) / 2, 18, (30, 18, 8, 140))
    cv.flush_soft(8)
    V.truck_side(cv, mt, 0.0, susp=0.03 * math.sin(t * 3), load=0)
    exhaust(cv, mt, t + 4)
    cv.flush_soft(12)
    # height comparison tags
    for x, h, lab, at in ((-5.0, 3.3, "CAMIÓN DE CARRETERA", 0.2), (2.0, 1.9, "PICKUP", 0.5)):
        kk = ease_out(prog(t, at, at + 0.4))
        if kk > 0:
            p = m.p(x, h + 0.6)
            cv.text(p[0], p[1] - 16, lab, 26, (255, 255, 255), stroke=5, stroke_fill=INK)
    kk = ease_out(prog(t, 0.2, 0.7))
    a, b = mt.p(21.4, 0), mt.p(21.4, 8.16)
    dim_line(cv, (a[0] + 30, a[1]), (b[0] + 30, b[1]), "", kk, color=GOLD, tick=12)
    chip(cv, W / 2, 300, "HECHO EN BIELORRUSIA", 50, ease_out(prog(t, 0.9, 1.4)), fill=hexc("c8102e"))
    kf = ease_out(prog(t, 1.1, 1.6))
    if kf > 0:  # Belarus flag colours (red over green) as an accent bar
        w = 300 * kf
        cv.rect(W / 2 - w / 2, 370, W / 2 + w / 2, 386, hexc("c8102e"))
        cv.rect(W / 2 - w / 2, 386, W / 2 + w / 2, 396, hexc("007c30"))
    title(cv, 470, "PARA LAS MINAS MÁS EXIGENTES", 52, (255, 255, 255), ease_out(prog(t, 2.0, 2.5)))
    return cv.finish()


# ---------------------------------------------------------------- SCENE 2
def blueprint_bg(cv, t, shift=0.0):
    g = hexc("1b4a75")
    for i in range(0, W + 60, 60):
        x = i - (shift % 60)
        cv.line([(x, 0), (x, H)], g, 1.4)
    for j in range(0, H + 60, 60):
        cv.line([(0, j), (W, j)], g, 1.4)


def scene2(t, D):
    cv = Canvas(vgradient(BP_BG))
    blueprint_bg(cv, t, t * 6)
    BL = (150, 215, 255)
    ppm = 46
    m = V.M(W / 2 - 10.3 * ppm, 800, ppm)
    draw_k = smooth(prog(t, 0.0, 0.8))
    # solid truck fades into blueprint lines
    if draw_k < 1:
        V.truck_side(cv, m, 0, load=0)
        cv.soft_rect(0, 0, W, H, (8, 24, 44, int(255 * draw_k)))
        cv.flush_soft(0)
    V.truck_side(cv, m, 0, load=0, blueprint=BL)
    # length
    a, b = m.p(0, -0.9), m.p(20.6, -0.9)
    dim_line(cv, a, b, "20,6 m", prog(t, 0.5, 1.5), off=(0, 50), size=64)
    # height
    a, b = m.p(-0.7, 0), m.p(-0.7, 8.16)
    dim_line(cv, (a[0], a[1]), (b[0], b[1]), "", prog(t, 2.1, 2.9))
    kk = ease_out(prog(t, 2.5, 3.0))
    if kk > 0:
        cv.text(a[0] + 110, b[1] - 40, "≈ 8,2 m", 50, (255, 255, 255), stroke=6, stroke_fill=hexc("06223d"))
    # weight counter (empty)
    kw = prog(t, 1.6, 3.6)
    if kw > 0:
        v = 360 * ease_in_out(kw)
        k = ease_out(prog(t, 1.6, 2.0))
        cv.text(W / 2, 300, f"{counter_text(v)} t", 150 * (0.8 + 0.2 * k), GOLD, stroke=10, stroke_fill=INK)
        cv.text(W / 2, 410, "VACÍO", 58, (255, 255, 255), stroke=6, stroke_fill=INK)
    # building comparison (3 storeys ~ 8 m) + width inset
    kb = ease_out(prog(t, 3.2, 3.8))
    if kb > 0:
        mb = V.M(150, 1350, 34)
        bh = 8.16 * kb
        a, b = mb.p(0, 0), mb.p(6.0, bh)
        cv.rect(a[0], b[1], b[0], a[1], None, BL, 3)
        for fl in range(1, 3):
            if fl * 2.72 < bh:
                y = mb.p(0, fl * 2.72)[1]
                cv.line([(a[0], y), (b[0], y)], BL, 2)
        for fl in range(3):
            for wx in (0.8, 2.6, 4.4):
                if fl * 2.72 + 2.0 < bh:
                    p0, p1 = mb.p(wx, fl * 2.72 + 0.9), mb.p(wx + 0.9, fl * 2.72 + 2.0)
                    cv.rect(p0[0], p1[1], p1[0], p0[1], None, BL, 2)
        cv.text((a[0] + b[0]) / 2, a[1] + 34, "EDIFICIO DE 3 PISOS", 28, BL)
        mf = V.M(700, 1350, 34)
        V.truck_front(cv, mf, blueprint=BL)
        a2, b2 = mf.p(-4.93, -0.6), mf.p(4.93, -0.6)
        dim_line(cv, a2, b2, "≈ 9,9 m", prog(t, 3.8, 4.6), off=(0, 40), size=46)
        cv.text(700, 1350 - 8.6 * 34, "ANCHO", 30, BL)
    # eight wheels highlight
    kr = prog(t, 4.9, 5.6)
    if kr > 0:
        for i, ax in enumerate(V.AXLES):
            c = m.p(ax, V.TIRE_R)
            e = ease_out(prog(t, 4.9 + i * 0.12, 5.3 + i * 0.12))
            cv.circle(c[0], c[1], m.l(V.TIRE_R) * (1 + 0.15 * (1 - e)), None, GOLD, 6)
            cv.glow(c[0], c[1], m.l(2.6), (255, 210, 60), 0.35 * e)
        cv.flush_soft(10)
        chip(cv, W / 2, 1015, "8 RUEDAS GIGANTES  ·  4 POR LADO", 40, ease_out(prog(t, 5.2, 5.7)), fill=hexc("d38b00"))
    return cv.finish()


# ---------------------------------------------------------------- SCENE 3
def scene3(t, D):
    cv = Canvas(vgradient(((0.0, hexc("0b1220")), (1.0, hexc("1b2536")))))
    blueprint_bg(cv, t, 0)
    cv.soft_rect(0, 0, W, H, (8, 12, 22, 170))
    cv.flush_soft(0)
    z = smooth(prog(t, 0.0, 2.2)) * (1 - smooth(prog(t, 4.0, 5.4)))
    ppm = lerp(48, 72, z)
    focus = lerp(10.3, 15.6, z)
    m = V.M(W / 2 - focus * ppm, 1050 + 80 * z, ppm)
    xr = smooth(prog(t, 0.2, 1.2))
    phase = t * 2.4
    gy = m.p(0, 0)[1]
    cv.rect(0, gy, W, H, hexc("141a24"))
    V.truck_side(cv, m, wheel_angle=t * 0.5, xray=xr)
    cv.flush_soft(12)

    def label(txt, wx, wy, ly, at, color=CYAN, size=44):
        k = ease_out(prog(t, at, at + 0.5))
        if k <= 0:
            return
        p = m.p(wx, wy)
        q = (W / 2, ly)
        cv.line([p, (lerp(p[0], q[0], k), lerp(p[1], q[1] + 30, k))], color, 4)
        cv.circle(p[0], p[1], 9, color)
        cv.text(q[0], q[1] + (1 - k) * 20, txt, size, (255, 255, 255), stroke=6, stroke_fill=(6, 14, 26), max_w=W - 60)

    label("2 MOTORES DIÉSEL", 16.6, 5.5, 360, 1.3, size=60)
    kk = ease_out(prog(t, 1.7, 2.2))
    if kk > 0:
        cv.text(W / 2, 455, "DE 16 CILINDROS", 60 * (0.85 + 0.15 * kk), GOLD, stroke=7, stroke_fill=(6, 14, 26))
    label("GENERAN ELECTRICIDAD", 14.15, 4.6, 560, 3.0, size=46)
    if t > 4.3:
        chip(cv, W / 2, 1420 - 60, "4 MOTORES ELÉCTRICOS DE TRACCIÓN", 40, ease_out(prog(t, 4.3, 4.8)),
             fill=hexc("1e7fb8"))
    cv.text(W - 40, 1460, "esquema simplificado", 26, (150, 170, 190), anchor="rm", bold=False)
    return cv.finish()


# ---------------------------------------------------------------- SCENE 4
PASSES = 3
CYCLE0 = 0.35


def _shovel_state(t, D):
    """Excavator joint angles and the payload (0..1) delivered by time t."""
    per = (D - CYCLE0 - 0.6) / PASSES
    u = (t - CYCLE0) / per
    n = int(clamp(u, 0, PASSES - 1e-6) // 1) if u >= 0 else -1
    f = u - math.floor(u) if 0 <= u < PASSES else (1.0 if u >= PASSES else 0.0)
    # 0-0.35 dig/lift, 0.35-0.55 swing over body, 0.55-0.75 dump, 0.75-1 return
    lift = smooth(prog(f, 0.0, 0.35)) * (1 - smooth(prog(f, 0.78, 1.0)))
    dump = smooth(prog(f, 0.5, 0.62)) * (1 - smooth(prog(f, 0.72, 0.85)))
    delivered = (n + smooth(prog(f, 0.55, 0.75))) / PASSES if u >= 0 else 0.0
    if u >= PASSES:
        lift, dump, delivered = 0.0, 0.0, 1.0
    return lift, dump, clamp(delivered), f, n


def scene4(t, D):
    cv = Canvas(vgradient(SKY_DAY))
    gy = 1210
    ppm = 27
    camx = 6.0 + 0.6 * math.sin(t * 0.3)
    pit_side(cv, camx, gy, ppm, t=t)
    m = V.M(W / 2 - camx * ppm, gy, ppm)
    lift, dump, load, f, n = _shovel_state(t, D)
    # truck (body lowered, loading from the left)
    susp = 0.05 + 0.42 * load
    mt = V.M(m.ox + 1.0 * ppm, m.oy, ppm)
    V.truck_side(cv, mt, 0.0, susp=susp + 0.03 * dump * math.sin(t * 40), load=load)
    exhaust(cv, mt, t, rate=5)
    cv.flush_soft(12)
    # excavator on the left, facing the truck
    boom = lerp(-0.45, 0.33, lift)
    stick = lerp(-0.35, 0.55, lift)
    bucket = lerp(0.25, -0.15, lift) + 1.5 * dump
    (bx, by), bpoly = V.excavator(cv, m, -10.0, boom, stick, bucket, facing=1)
    # rocks falling from the bucket into the body
    if dump > 0.05:
        for i in range(26):
            ph = (t * 2.2 + hash01(i, n) ) % 1.0
            x = bx + (hash01(i, 1) - 0.5) * 2.6 + ph * 0.6
            y = by - 1.0 - ph * (by - 6.5)
            p = m.p(x, y)
            r = m.l(0.22 + hash01(i, 2) * 0.35)
            cv.poly([(p[0] - r, p[1]), (p[0], p[1] - r * 0.8), (p[0] + r, p[1] - r * 0.1), (p[0] + r * 0.3, p[1] + r * 0.8)],
                    mix(hexc("7d6a5a"), hexc("a38d78"), hash01(i, 3)))
        p = m.p(bx, 7.5)
        cv.soft_ellipse(p[0], p[1], m.l(4), m.l(2.2), (200, 180, 150, int(130 * dump)))
    elif lift > 0.3 and f < 0.55:  # loaded bucket
        p = m.p(bx, by + 0.6)
        cv.ellipse(p[0], p[1], m.l(1.3), m.l(0.6), hexc("8a7462"))
    cv.flush_soft(12)
    # counter
    v = 450 * load
    k = ease_out(prog(t, 0.2, 0.6))
    cv.text(W / 2, 320, f"{counter_text(v)} t", 170 * (0.8 + 0.2 * k), GOLD, stroke=11, stroke_fill=INK)
    bar_w = 640
    cv.d.rounded_rectangle(((W / 2 - bar_w / 2) * SS, 430 * SS, (W / 2 + bar_w / 2) * SS, 462 * SS), radius=16 * SS,
                           fill=(20, 20, 26), outline=(255, 255, 255), width=int(3 * SS))
    if load > 0:
        cv.d.rounded_rectangle(((W / 2 - bar_w / 2 + 5) * SS, 435 * SS, (W / 2 - bar_w / 2 + 5 + (bar_w - 10) * load) * SS,
                                457 * SS), radius=12 * SS, fill=GOLD)
    title(cv, 520, "DE CARGA EN UN SOLO VIAJE", 50, (255, 255, 255), k)
    cv.text(W / 2, 575, "toneladas métricas", 32, (255, 255, 255), stroke=4, stroke_fill=INK, bold=False)
    if load >= 1.0:
        kk = ease_out(prog(t, D - 0.6, D - 0.2))
        chip(cv, W / 2, 680, "¡CARGA COMPLETA!", 46, kk, fill=hexc("2e9e4f"))
    return cv.finish()


def scene4_events(D):
    """Times (relative to the scene) at which rock hits the body."""
    per = (D - CYCLE0 - 0.6) / PASSES
    return [CYCLE0 + (n + 0.56) * per for n in range(PASSES)]


# ---------------------------------------------------------------- SCENE 5
def scene5(t, D):
    split = 3.4
    if t < split:
        img = _s5_climb(t)
    else:
        img = _s5_turn(t - split, D - split)
    if abs(t - split) < 0.25:
        from PIL import Image
        o = _s5_turn(0, D - split) if t < split else _s5_climb(split)
        a = smooth((t - (split - 0.25)) / 0.5)
        img = Image.blend(img, o, 1 - a) if t >= split else Image.blend(img, o, a)
    return img


def _s5_climb(t):
    cv = Canvas(vgradient(SKY_DAY))
    slope = 0.14  # ~8 degrees (typical haul-ramp grade)
    ppm = 34
    v = 1.6
    s = 4 + v * t  # distance along the ramp
    cs, sn = math.cos(slope), math.sin(slope)
    camx, camy = s * cs + 10, s * sn + 4
    # backdrop benches
    pit_side(cv, camx, 1140 + camy * ppm * 0.2, ppm, road=False, t=t)
    ox, oy = W / 2 - camx * ppm, 1150 + camy * ppm

    def P(x, y):
        return (ox + x * ppm, oy - y * ppm)

    # ramp body
    ramp = [P(-40, -40 * sn / cs), P(80, 80 * sn / cs), P(80, -30), P(-40, -30)]
    cv.poly(ramp, hexc("8f6c4d"))
    cv.line([P(-40, -40 * sn / cs), P(80, 80 * sn / cs)], hexc("b28f6c"), 6)
    for k in range(-2, 12):  # safety berm
        x0 = k * 7.0
        a, b = P(x0, x0 * sn / cs), P(x0 + 5, (x0 + 5) * sn / cs)
        cv.poly([a, b, (b[0], b[1] + 40), (a[0], a[1] + 40)], hexc("7a5a40"))
    # truck rotated on the slope
    base = P(s * cs, s * sn)
    mt = V.M(base[0], base[1], ppm, rot=slope)
    V.truck_side(cv, mt, wheel_angle=s / V.TIRE_R, susp=0.4 + 0.03 * math.sin(t * 13), load=1.0)
    dust_trail(cv, mt, (3.4, 7.7), t, 1.0)
    exhaust(cv, mt, t, rate=12, color=(45, 43, 43), susp=0.4)
    cv.flush_soft(14)
    chip(cv, W / 2, 320, "RAMPA MINERA", 46, ease_out(prog(t, 0.3, 0.8)), fill=hexc("d38b00"))
    title(cv, 430, "CARGADO, CUESTA ARRIBA", 54, (255, 255, 255), ease_out(prog(t, 0.6, 1.1)))
    return cv.finish()


def _s5_turn(t, D):
    cv = Canvas(vgradient(((0.0, hexc("a07a58")), (1.0, hexc("8a6648")))))
    ppm = 14
    # haul road: a wide curve (top view)
    R = 30.0
    cx, cy = W / 2, 1000
    road_w = 26
    for rr, col in ((R + road_w / 2 + 3, hexc("7a5a40")), (R + road_w / 2, hexc("b39272")), (R - road_w / 2, hexc("957252")),
                    (R - road_w / 2 - 3, hexc("7a5a40"))):
        cv.ellipse(cx, cy, rr * ppm, rr * ppm, col)
    # tyre tracks
    for off in (-3.5, 3.5):
        cv.ellipse(cx, cy, (R + off) * ppm, (R + off) * ppm, None, hexc("a1805f"), 10)
    m = V.M(cx, cy, ppm)
    th = lerp(math.pi * 0.9, math.pi * 0.2, ease_in_out(prog(t, 0, D)))  # angle on circle (anticlockwise)
    px, py = math.cos(th) * R, math.sin(th) * R
    heading = th - math.pi / 2  # tangent while moving clockwise
    steer = -0.3 * smooth(prog(t, 0.2, 0.9)) * (1 - smooth(prog(t, D - 0.6, D)))
    V.truck_top(cv, V.M(cx + px * ppm, cy - py * ppm, ppm), heading, steer=steer, wheel_phase=t * 2, load=1.0)
    for i in range(10):  # trailing dust
        ph = (t * 1.2 + i / 10) % 1
        a = th + 0.06 + ph * 0.35
        q = m.p(math.cos(a) * R, math.sin(a) * R)
        cv.soft_ellipse(q[0], q[1], 40 + ph * 120, 40 + ph * 100, (210, 186, 150, int(110 * (1 - ph))))
    cv.flush_soft(16)
    chip(cv, W / 2, 330, "GIRO LENTO Y PRECISO", 44, ease_out(prog(t, 0.2, 0.7)), fill=hexc("1e7fb8"))
    title(cv, 440, "TERRENOS MINEROS EXTREMOS", 52, (255, 255, 255), ease_out(prog(t, 1.0, 1.5)))
    return cv.finish()


# ---------------------------------------------------------------- SCENE 6
def scene6(t, D, logo_at):
    split = 3.6
    if t < split:
        img = _s6_side(t)
    else:
        img = _s6_aerial(t - split, D - split, logo_at - split)
    if abs(t - split) < 0.3:
        from PIL import Image
        o = _s6_aerial(0, D - split, logo_at - split) if t < split else _s6_side(split)
        a = smooth((t - (split - 0.3)) / 0.6)
        img = Image.blend(img, o, 1 - a) if t >= split else Image.blend(img, o, a)
    return img


def _s6_side(t):
    cv = Canvas(vgradient(SKY_DUSK))
    gy = 1260
    sun(cv, 300, 900, 90, (255, 236, 190), (255, 160, 90), 0.85)
    cv.flush_soft(10)
    ppm = lerp(30, 24, smooth(t / 3.6))
    v = 2.6
    tx = 2 + v * t
    camx = 10 + 1.4 * t
    pit_side(cv, camx, gy, ppm, dusk=1.0, t=t)
    m = V.M(W / 2 - camx * ppm, gy, ppm)
    mt = V.M(m.ox + tx * ppm, m.oy, ppm)
    V.truck_side(cv, mt, wheel_angle=tx / V.TIRE_R, susp=0.1, load=0.0)
    # warm rim-light wash + long shadow
    a, b = mt.p(0, 0), mt.p(20.6, 8.2)
    cv.soft_rect(a[0], b[1], b[0], a[1], (255, 140, 70, 40))
    cv.soft_poly([mt.p(20.6, 0), mt.p(45, -0.6), mt.p(45, -1.4), mt.p(0, -0.6)], (40, 20, 30, 120))
    dust_trail(cv, mt, (3.4, 7.7), t, 0.8, color=(230, 160, 110))
    exhaust(cv, mt, t, color=(70, 50, 60))
    cv.flush_soft(14)
    title(cv, 360, "¿TE ATREVERÍAS", 96, (255, 255, 255), ease_out(prog(t, 1.2, 1.8)))
    title(cv, 470, "A CONDUCIRLO?", 96, GOLD, ease_out(prog(t, 1.4, 2.0)))
    return cv.finish()


def _pit_top(cv, cx, cy, s, t):
    """Aerial open pit: concentric benches and a spiral haul road (s = px/m)."""
    cols = [hexc("c08a5e"), hexc("a8754f"), hexc("8f6143"), hexc("774f38"), hexc("5f3e2e"), hexc("4b3126")]
    for i, c in enumerate(cols):
        rx, ry = (260 - i * 38) * s, (200 - i * 30) * s
        cv.ellipse(cx + i * 6 * s, cy + i * 4 * s, rx, ry, c)
        cv.ellipse(cx + i * 6 * s, cy + i * 4 * s, rx, ry, None, shade(c, 1.25), max(1, 2.2 * s))
    cv.ellipse(cx + 40 * s, cy + 26 * s, 40 * s, 30 * s, hexc("2f4a52"))  # pit lake
    pts = []
    for k in range(160):
        u = k / 159
        a = -0.4 + u * 9.2
        rr = 1 - u * 0.78
        pts.append((cx + math.cos(a) * 240 * rr * s + u * 30 * s, cy + math.sin(a) * 186 * rr * s + u * 18 * s))
    cv.line(pts, hexc("8a6446"), max(1, 32 * s))
    cv.line(pts, hexc("d6b08a"), max(1, 28 * s))
    for off in (-6, 6):  # tyre tracks
        tr = [(x + off * s * 0.7, y + off * s * 0.7) for x, y in pts]
        cv.line(tr, hexc("c49e78"), max(1, 2.5 * s))
    return pts


def _s6_aerial(t, D, logo_at):
    cv = Canvas(vgradient(((0.0, hexc("6a4a40")), (1.0, hexc("3e2a2a")))))
    pull = ease_in_out(prog(t, 0.0, max(1.0, logo_at + 0.5)))
    s = lerp(10.0, 1.6, pull)  # px per metre
    # the truck drives along the spiral road (parameterised by u)
    u = 0.06 + 0.05 * t / max(D, 1)
    cxw, cyw = 0.0, 0.0
    pts_world = []
    for k in range(160):
        uu = k / 159
        a = -0.4 + uu * 9.2
        rr = 1 - uu * 0.78
        pts_world.append((math.cos(a) * 240 * rr + uu * 30, math.sin(a) * 186 * rr + uu * 18))
    i = int(u * 159)
    fr = u * 159 - i
    tp = (lerp(pts_world[i][0], pts_world[i + 1][0], fr), lerp(pts_world[i][1], pts_world[i + 1][1], fr))
    hd = math.atan2(pts_world[i + 1][1] - pts_world[i][1], pts_world[i + 1][0] - pts_world[i][0])
    # camera: centred on truck, drifting towards pit centre as it pulls back
    fx, fy = lerp(tp[0], 20.0, pull), lerp(tp[1], 10.0, pull)
    cx, cy = W / 2 - fx * s, 980 - fy * s
    _pit_top(cv, cx + cxw, cy + cyw, s, t)
    # long sunset shadows / warm light
    cv.soft_rect(0, 0, W, H, (255, 150, 80, 40))
    cv.flush_soft(0)
    V.truck_top(cv, V.M(cx + tp[0] * s, cy + tp[1] * s, s), -hd, steer=0.0, wheel_phase=t * 2, load=0.0)
    # world y is down here, M is y-up: heading sign flipped above
    for k in range(8):
        ph = (t * 1.0 + k / 8) % 1
        q = (cx + (tp[0] - math.cos(hd) * (12 + ph * 20)) * s, cy + (tp[1] - math.sin(hd) * (12 + ph * 20)) * s)
        cv.soft_ellipse(q[0], q[1], (2 + ph * 6) * s, (2 + ph * 6) * s, (230, 170, 120, int(90 * (1 - ph))))
    cv.flush_soft(10)
    if t >= logo_at:
        draw_logo(cv, t - logo_at)
    else:
        k = 1 - prog(t, 0.0, 0.5)
        title(cv, 360, "¿TE ATREVERÍAS", 96, (255, 255, 255), k)
        title(cv, 470, "A CONDUCIRLO?", 96, GOLD, k)
        kk = ease_out(prog(t, 0.6, 1.2)) * (1 - prog(t, logo_at - 0.5, logo_at))
        title(cv, 420, "UN GIGANTE DE LA", 72, (255, 255, 255), kk)
        title(cv, 510, "INGENIERÍA", 88, GOLD, kk)
    return cv.finish()
