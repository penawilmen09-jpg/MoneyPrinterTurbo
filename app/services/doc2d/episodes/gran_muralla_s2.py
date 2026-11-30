"""Scene 2: animated ancient-style map, wall sections appearing by era."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image

from ..draw import (SS, Canvas, Cam, W, H, hexc, mix, smooth, prog, ease_out, ease_in_out, lerp, clamp,
                    partial_polyline, shade, hash01)

K = 40.0  # map units per degree


def ll(lon, lat):
    return ((lon - 72) * K, (55 - lat) * K)


CHINA = [(73.5, 39.5), (75, 37), (78, 35.5), (79, 32.5), (81, 30), (86, 28), (89, 28), (92, 27.8), (97, 28.3),
         (98, 25), (101, 22), (105, 22.8), (108, 21.6), (110, 20.6), (111, 21.5), (114, 22.3), (117, 23.5),
         (119.5, 25.5), (121.5, 28), (122, 30.5), (121, 32), (120.5, 34), (119.3, 35), (120.5, 36.2),
         (122.5, 37.2), (121, 37.8), (118.8, 37.4), (118, 38.8), (119.5, 39.8), (121.5, 40.9), (121.2, 39),
         (124, 40), (128, 42), (130.5, 42.5), (131, 44.5), (133, 45), (135, 48.3), (131, 47.7), (127.5, 49.8),
         (125.5, 52.5), (123, 53.5), (120, 52.5), (117.8, 49.5), (116, 47.6), (116, 46.5), (112, 45),
         (111, 43.5), (105, 41.8), (97, 42.7), (95.5, 44.3), (91, 45.2), (90.5, 47.5), (87.8, 49.1),
         (85.5, 47), (82.5, 47), (82, 45.3), (80, 44.8), (80.3, 42.8), (76.5, 40.5)]
HAINAN = [(108.6, 19.2), (109.6, 18.2), (111, 19.6), (110.4, 20.1), (109.2, 20)]
TAIWAN = [(120.2, 23), (121, 22), (121.9, 24.6), (121.5, 25.3), (120.7, 24.5)]
YELLOW_RIVER = [(96, 35), (100, 36.2), (103.5, 36.1), (106, 37.5), (106.5, 39.5), (108, 40.6), (111, 40.3),
                (111, 38), (110.4, 35.6), (112, 34.8), (114.5, 34.8), (116.5, 36), (118.8, 37.7)]
YANGTZE = [(91, 33.5), (96, 32.5), (99, 29), (101, 27), (104, 28.8), (106.5, 29.5), (110, 30.8), (112, 30.3),
           (114.3, 30.6), (117, 30.5), (119, 32), (121.5, 31.4)]

WARRING = [  # (label, points, label anchor)
    ("Qi", [(116.4, 36.3), (117.6, 36.4), (118.8, 35.9), (119.7, 35.8)], (118.2, 36.9)),
    ("Chu", [(111.6, 33.6), (112.6, 34.0), (113.6, 33.8), (113.8, 32.9)], (112.4, 32.6)),
    ("Wei", [(109.9, 35.2), (110.2, 36.2), (110.6, 37.3)], (109.0, 36.4)),
    ("Zhao", [(108.8, 40.9), (110.5, 41.2), (112.0, 41.0), (113.3, 41.3)], (111.3, 42.0)),
    ("Yan", [(115.0, 41.3), (117.0, 41.8), (119.2, 42.0), (121.5, 41.7), (123.0, 41.2)], (118.8, 42.8)),
    ("Qin", [(103.9, 35.9), (105.2, 36.9), (106.6, 37.7), (108.0, 38.7), (109.4, 39.8)], (103.4, 34.9)),
]
QIN = [(103.8, 35.8), (104.8, 37.8), (106.4, 39.4), (108.6, 40.9), (110.6, 41.3), (113.0, 41.5), (115.5, 41.6),
       (118.0, 42.1), (121.0, 41.9), (124.0, 41.3)]
HAN = [(103.8, 35.8), (102.2, 37.4), (100.4, 38.6), (98.4, 39.9), (96.2, 40.3), (94.0, 40.3), (92.4, 40.1)]
MING = [(98.2, 39.8), (99.6, 39.2), (100.6, 38.6), (101.8, 38.0), (102.8, 37.4), (104.1, 37.4), (105.4, 38.0),
        (106.5, 38.4), (107.5, 37.8), (108.6, 38.3), (110.2, 39.3), (111.3, 40.0), (112.6, 40.2), (113.6, 40.4),
        (114.6, 40.7), (115.9, 40.4), (116.6, 40.5), (117.4, 40.6), (118.5, 40.2), (119.8, 40.0)]

INK = hexc("4a3220")
LAND = hexc("e3cc98")
PAPER = hexc("efe0bd")
RIVER = hexc("4d7b8c")
C_WARRING = hexc("9a3b2a")
C_QIN = hexc("c0502e")
C_HAN = hexc("7c5a22")
C_MING = hexc("2e211a")


@lru_cache(maxsize=1)
def parchment():
    rng = np.random.default_rng(3)
    w, h = W * SS, H * SS
    small = rng.normal(0, 1, (h // 16, w // 16)).astype(np.float32)
    img = Image.fromarray(((small - small.min()) / (np.ptp(small) + 1e-6) * 255).astype(np.uint8), "L")
    noise = np.asarray(img.resize((w, h), Image.BICUBIC), np.float32) / 255.0
    fine = rng.normal(0, 1, (h // 2, w // 2)).astype(np.float32)
    fine = np.repeat(np.repeat(fine, 2, 0), 2, 1) * 0.025
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 * 1.2 + ((yy - h / 2) / (h / 2)) ** 2 * 0.8)
    burn = np.clip((r - 0.65) / 0.6, 0, 1) ** 1.5
    base = np.array(PAPER, np.float32)
    edge = np.array(hexc("9c7444"), np.float32)
    k = (burn * 0.9 + (noise - 0.5) * 0.18 + fine)[..., None]
    arr = base * (1 - k) + edge * k
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")


def _pts(cam, seq):
    return [cam.p(*ll(lo, la)) for lo, la in seq]


def _dense(seq, n=6):
    out = []
    for i in range(len(seq) - 1):
        a, b = seq[i], seq[i + 1]
        for k in range(n):
            out.append((lerp(a[0], b[0], k / n), lerp(a[1], b[1], k / n)))
    out.append(seq[-1])
    return out


def wall_stroke(cv, pts, frac, color, width, ticks=True):
    seg = partial_polyline(pts, frac)
    if len(seg) < 2:
        return
    cv.line(seg, shade(color, 0.55), width + 5)
    cv.line(seg, color, width)
    if ticks:
        acc = 0
        for i in range(len(seg) - 1):
            (ax, ay), (bx, by) = seg[i], seg[i + 1]
            L = math.hypot(bx - ax, by - ay)
            if L < 1e-3:
                continue
            nx, ny = -(by - ay) / L, (bx - ax) / L
            d = (-acc) % 13
            while d < L:
                x, y = ax + (bx - ax) * d / L, ay + (by - ay) * d / L
                cv.line([(x, y), (x + nx * (width * 0.9 + 4), y + ny * (width * 0.9 + 4))], shade(color, 0.55), 3)
                d += 13
            acc += L
    # glowing drawing head
    if frac < 1:
        hx, hy = seg[-1]
        cv.glow(hx, hy, 26, (255, 220, 140), 0.85)


def _fort(cv, x, y, s, color):
    cv.rect(x - 11 * s, y - 14 * s, x + 11 * s, y + 6 * s, color)
    for k in (-1, 0, 1):
        cv.rect(x + k * 8 * s - 3 * s, y - 20 * s, x + k * 8 * s + 3 * s, y - 13 * s, color)


def _banner(cv, t, text, sub, t0, color):
    a = ease_out(prog(t, t0, t0 + 0.45))
    if a <= 0:
        return
    y = 285
    wv = 470 + 40 * a
    cv.poly([(W / 2 - wv, y - 70), (W / 2 + wv, y - 70), (W / 2 + wv - 30, y), (W / 2 + wv, y + 70),
             (W / 2 - wv, y + 70), (W / 2 - wv + 30, y)], mix(PAPER, color, a))
    cv.line([(W / 2 - wv + 40, y - 52), (W / 2 + wv - 40, y - 52)], mix(PAPER, (255, 240, 210), a), 3)
    cv.line([(W / 2 - wv + 40, y + 52), (W / 2 + wv - 40, y + 52)], mix(PAPER, (255, 240, 210), a), 3)
    cv.text(W / 2, y - 14, text, 50, mix(PAPER, (255, 248, 230), a), max_w=2 * wv - 120)
    cv.text(W / 2, y + 28, sub, 31, mix(PAPER, (255, 226, 170), a), bold=False, max_w=2 * wv - 120)


ERAS = [
    (0.10, "REINOS COMBATIENTES", "siglos VII – III a. C.", C_WARRING),
    (0.45, "DINASTÍA QIN", "221 a. C. · se conectan los tramos", C_QIN),
    (0.62, "DINASTÍA HAN", "206 a. C. – 220 d. C. · hacia el oeste", C_HAN),
    (0.76, "DINASTÍA MING", "1368 – 1644 · ladrillo y piedra", C_MING),
]


def scene2(t, D):
    u = t / D
    cv = Canvas(parchment())
    # camera: whole China -> push in on the wall belt, then pan along the Ming wall
    k1 = ease_in_out(prog(u, 0.0, 0.42))
    k2 = ease_in_out(prog(u, 0.74, 1.0))
    lon = lerp(lerp(105.0, 112.0, k1), 108.2, k2)
    lat = lerp(lerp(35.5, 38.0, k1), 38.8, k2)
    zoom = lerp(lerp(0.56, 0.8, k1), 0.8, k2)
    cx, cy = ll(lon, lat)
    cam = Cam(cx, cy, zoom, W / 2, 860, rot=math.sin(t * 0.25) * 0.01)
    # land
    fill_k = smooth(prog(u, 0.0, 0.08))
    land = _pts(cam, CHINA)
    cv.poly(land, mix(PAPER, LAND, fill_k))
    for isl in (HAINAN, TAIWAN):
        cv.poly(_pts(cam, isl), mix(PAPER, LAND, fill_k))
    outline = _pts(cam, CHINA + CHINA[:1])
    seg = partial_polyline(outline, ease_out(prog(u, 0.0, 0.1)))
    cv.line(seg, INK, 3.5)
    # cartographic symbols: mountains + desert dots
    for i in range(46):
        lo = 76 + hash01(1, i) * 30
        la = 29 + hash01(2, i) * 7
        x, y = cam.p(*ll(lo, la))
        s = 9 + 6 * hash01(3, i)
        cv.line([(x - s, y), (x, y - s * 1.1), (x + s, y)], mix(PAPER, hexc("8a6a42"), fill_k), 2.2)
    for i in range(70):
        lo = 96 + hash01(4, i) * 16
        la = 41.6 + hash01(5, i) * 3.2
        x, y = cam.p(*ll(lo, la))
        cv.circle(x, y, 2.2, mix(PAPER, hexc("b08a55"), fill_k))
    # rivers (animated flow dashes)
    for rv in (YELLOW_RIVER, YANGTZE):
        rp = _pts(cam, _dense(rv, 4))
        rp = partial_polyline(rp, ease_out(prog(u, 0.03, 0.14)))
        cv.line(rp, RIVER, 4.0)
    a = fill_k
    if a > 0.5:
        x, y = cam.p(*ll(101.5, 33.8))
        cv.text(x, y, "Río Amarillo", 22, INK, bold=False)
        x, y = cam.p(*ll(104, 41.9 + 1.4))
        cv.text(x, y, "DESIERTO DE GOBI", 22, hexc("7a5a33"), bold=False)
        x, y = cam.p(*ll(124.5, 35.5))
        cv.text(x, y, "Mar Amarillo", 24, hexc("5f7f8c"), bold=False)
        x, y = cam.p(*ll(108.7, 34.3))
        cv.circle(x, y, 6, INK)
        cv.text(x + 12, y + 2, "Xianyang", 22, INK, anchor="lm", bold=False)
    # walls by era
    for i, (name, seq, lab) in enumerate(WARRING):
        t0 = 0.12 + i * 0.05
        f = ease_out(prog(u, t0, t0 + 0.09))
        if f <= 0:
            continue
        fade = 1 - 0.45 * smooth(prog(u, 0.48, 0.6))
        col = mix(PAPER, C_WARRING, fade)
        wall_stroke(cv, _pts(cam, _dense(seq)), f, col, 6, ticks=True)
        if f > 0.6:
            pk = ease_out(prog(u, t0 + 0.05, t0 + 0.11))
            x, y = cam.p(*ll(*lab))
            _fort(cv, x - 34, y - 4, 1.0 * pk, col)
            cv.text(x + 4, y, name, 30 * (0.6 + 0.4 * pk), col, anchor="lm")
    f = ease_in_out(prog(u, 0.45, 0.6))
    if f > 0:
        wall_stroke(cv, _pts(cam, _dense(QIN)), f, mix(PAPER, C_QIN, 1 - 0.4 * smooth(prog(u, 0.66, 0.78))), 8)
    f = ease_in_out(prog(u, 0.62, 0.74))
    if f > 0:
        wall_stroke(cv, _pts(cam, _dense(HAN)), f, C_HAN, 8)
        if f > 0.9:
            x, y = cam.p(*ll(94.0, 40.3))
            cv.circle(x, y, 7, C_HAN)
            cv.text(x, y + 28, "Yumen", 22, C_HAN, bold=False)
    f = ease_in_out(prog(u, 0.76, 0.97))
    if f > 0:
        mp = _pts(cam, _dense(MING[::-1]))
        wall_stroke(cv, mp, f, C_MING, 11)
        for nm, (lo, la), th, dy in (("Shanhaiguan", (119.8, 40.0), 0.79, 58), ("Badaling", (116.0, 40.36), 0.84, -56),
                                      ("Jiayuguan", (98.2, 39.8), 0.97, -56)):
            k = ease_out(prog(u, th, th + 0.05))
            if k > 0:
                x, y = cam.p(*ll(lo, la))
                _fort(cv, x, y - 18, 1.2 * k, C_MING)
                cv.text(x, y + dy, nm, 26 * k + 1, C_MING, stroke=3, stroke_fill=LAND)
    # compass rose
    rx, ry = 920, 1180
    ang = t * 0.15
    for i in range(8):
        a = ang + i * math.pi / 4
        L = 62 if i % 2 == 0 else 34
        p1 = (rx + math.cos(a) * L, ry + math.sin(a) * L)
        p2 = (rx + math.cos(a + 0.3) * 12, ry + math.sin(a + 0.3) * 12)
        p3 = (rx + math.cos(a - 0.3) * 12, ry + math.sin(a - 0.3) * 12)
        cv.poly([p1, p2, (rx, ry), p3], INK if i % 2 == 0 else hexc("9c7444"))
    cv.circle(rx, ry, 70, None, INK, 2)
    cv.text(rx + math.cos(ang - math.pi / 2) * 92, ry + math.sin(ang - math.pi / 2) * 92, "N", 30, INK)
    # title / era banner
    if u < 0.1:
        cv.text(W / 2, 285, "CHINA ANTIGUA", 74 * (0.9 + 0.1 * ease_out(prog(u, 0, 0.05))), INK)
    cur = None
    for e in ERAS:
        if u >= e[0]:
            cur = e
    if cur:
        _banner(cv, t, cur[1], cur[2], cur[0] * D, cur[3])
    # timeline strip
    ty = 1310
    x0, x1 = 120, 960
    cv.line([(x0, ty), (x1, ty)], INK, 4)
    marks = [(0.0, "700 a. C."), (0.36, "221 a. C."), (0.52, "Han"), (1.0, "1644")]
    for p, lab in marks:
        x = lerp(x0, x1, p)
        cv.line([(x, ty - 12), (x, ty + 12)], INK, 4)
        cv.text(x, ty + 40, lab, 26, INK, bold=False)
    tp = clamp(prog(u, 0.12, 0.96))
    tp_map = lerp(0, 1, tp)
    px = lerp(x0, x1, tp_map)
    cv.circle(px, ty, 15, C_QIN, (255, 240, 210), 3)
    cv.glow(px, ty, 30, (255, 200, 120), 0.6)
    return cv.finish()
