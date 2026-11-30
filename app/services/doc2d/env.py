"""Environment pieces: perspective mountain fly-over, Great Wall on ridges,
clouds, birds, fire and smoke."""

from __future__ import annotations

import math

from .draw import Canvas, W, H, clamp, hash01, mix, shade, hexc, smooth, lerp


# ------------------------------------------------------------ ridge profile
def ridge(X, seed, amp):
    p1, p2, p3, p4 = (hash01(seed, k) * 6.283 for k in range(4))
    a = (1 - abs(math.sin(0.5 * X + p1))) ** 1.5
    b = 0.5 + 0.5 * math.sin(1.27 * X + p2)
    c = math.sin(3.1 * X + p3)
    d = math.sin(7.3 * X + p4)
    return amp * (0.5 * a + 0.3 * b + 0.1 * c + 0.04 * d + 0.08)


def ridge_peaks(seed, amp, x0, x1, step=0.04):
    out = []
    prev2, prev = ridge(x0 - 2 * step, seed, amp), ridge(x0 - step, seed, amp)
    X = x0
    while X < x1:
        cur = ridge(X, seed, amp)
        if prev > prev2 and prev >= cur:
            out.append(X - step)
        prev2, prev = prev, cur
        X += step
    return out


class Flyover:
    """Layers of ridges projected in perspective; camera can fly forward."""

    def __init__(self, n=11, zmin=0.8, zmax=16.0, seed=11, wall_every=2):
        self.zmin, self.zmax = zmin, zmax
        self.span = zmax - zmin
        self.layers = []
        for i in range(n):
            z0 = zmin + self.span * (i + 0.5) / n
            amp = 1.3 + hash01(seed, i, 3) * 1.1
            self.layers.append(
                dict(z0=z0, seed=seed * 100 + i, amp=amp, wall=(i % wall_every == 0),
                     peaks=None)
            )

    def draw(self, cv: Canvas, t, camX, camY, f, horizon, travel, pal, wall_front=1e9,
             wall_vis=1.0, soft_after=None, trees=True):
        """pal: dict(near, haze, wall, wall_shadow, rim)."""
        zs = []
        for L in self.layers:
            z = self.zmin + ((L["z0"] - self.zmin - travel) % self.span)
            zs.append((z, L))
        zs.sort(key=lambda a: -a[0])
        mid_flushed = False
        for z, L in zs:
            if soft_after is not None and not mid_flushed and z < soft_after[0]:
                soft_after[1](cv)
                mid_flushed = True
            depth = (z - self.zmin) / self.span
            k = depth ** 0.55
            col = mix(pal["near"], pal["haze"], k)
            # fade-in at far end (layers recycle there)
            if depth > 0.9:
                col = mix(col, pal["haze"], (depth - 0.9) / 0.1)
            scale = f / z
            pts = []
            seed, amp = L["seed"], L["amp"]
            step = 8 if z < 4 else 12
            xs = list(range(-30, W + 31, step))
            prof = []
            for sx in xs:
                X = camX + (sx - W / 2) / scale
                Y = ridge(X, seed, amp)
                sy = horizon + (camY - Y) * scale
                prof.append((sx, sy, X, Y))
                pts.append((sx, sy))
            if min(p[1] for p in pts) > H + 20:
                continue
            cv.poly(pts + [(W + 40, H + 40), (-40, H + 40)], col)
            # sunlit rim
            if depth < 0.75:
                rim = mix(pal["rim"], col, 0.35 + depth * 0.7)
                cv.line(pts, rim, max(1.2, 3.2 * (1 - depth)))
            # slope shading streaks
            if depth < 0.55:
                dark = shade(col, 0.82)
                for j in range(0, len(prof) - 1, 3):
                    sx, sy, X, Y = prof[j]
                    if hash01(seed, int(X * 7)) > 0.6:
                        ln = 40 + 140 * hash01(seed, int(X * 13)) * (1 - depth)
                        cv.line([(sx, sy + 6), (sx - 10 * (1 - depth), sy + ln)], dark, 2.5 * (1 - depth) + 1)
            if trees and depth < 0.45:
                tc = shade(col, 0.7)
                for j in range(1, len(prof) - 1, 2):
                    sx, sy, X, Y = prof[j]
                    hv = hash01(seed, int(X * 23 + 999))
                    if hv > 0.72:
                        th = (10 + 16 * hv) * (1 - depth) * (2.2 if z < 2.5 else 1.0)
                        yy = sy + 10 + hash01(seed, int(X * 31)) * 70 * (1 - depth)
                        cv.poly([(sx - th * 0.45, yy), (sx + th * 0.45, yy), (sx, yy - th * 1.4)], tc)
            if L["wall"] and wall_vis > 0:
                self._wall(cv, prof, z, scale, horizon, camY, depth, pal, wall_front, L, col)
        if soft_after is not None and not mid_flushed:
            soft_after[1](cv)

    def _wall(self, cv, prof, z, scale, horizon, camY, depth, pal, wall_front, L, bgcol):
        hw = 0.075
        wcol = mix(pal["wall"], bgcol, depth ** 0.8 * 0.85)
        wsh = mix(pal["wall_shadow"], bgcol, depth ** 0.8 * 0.85)
        seg_top, seg_bot = [], []
        segments = []
        for sx, sy, X, Y in prof:
            if X <= wall_front:
                seg_top.append((sx, sy - hw * scale))
                seg_bot.append((sx, sy + 0.02 * scale))
            elif seg_top:
                segments.append((seg_top, seg_bot))
                seg_top, seg_bot = [], []
        if seg_top:
            segments.append((seg_top, seg_bot))
        for top, bot in segments:
            if len(top) < 2:
                continue
            cv.poly(top + bot[::-1], wsh)
            # lit upper band (walkway parapet)
            mid = [(x, y + hw * scale * 0.45) for x, y in top]
            cv.poly(top + mid[::-1], wcol)
            cv.line(top, shade(wcol, 1.15), max(1, 2.4 * (1 - depth)))
            # crenellations
            mw = 0.05 * scale
            if mw > 2.2:
                x0 = top[0][0]
                for i in range(len(top) - 1):
                    (ax, ay), (bx, by) = top[i], top[i + 1]
                    n = int(abs(bx - ax) / (mw * 1.9)) + 1
                    for kk in range(n):
                        u = kk / n
                        cx = lerp(ax, bx, u)
                        cy = lerp(ay, by, u)
                        if int((cx - x0) / (mw * 1.9)) % 2 == 0:
                            cv.rect(cx - mw * 0.5, cy - mw * 0.75, cx + mw * 0.5, cy + 1, wcol)
        # towers on peaks
        if L["peaks"] is None:
            L["peaks"] = set()
        tw, th = 0.13, 0.17
        if tw * scale < 3:
            return
        for j in range(1, len(prof) - 1):
            sx, sy, X, Y = prof[j]
            if X > wall_front:
                break
            if prof[j - 1][1] > sy <= prof[j + 1][1] and hash01(L["seed"], int(X * 3)) > 0.35:
                w2 = tw * scale / 2
                top = sy - (hw + th) * scale
                cv.rect(sx - w2, top, sx + w2, sy + 0.02 * scale, wsh)
                cv.rect(sx - w2, top, sx - w2 * 0.1, sy, wcol)
                mw = w2 / 2.5
                for m in range(3):
                    mx = sx - w2 + m * 2 * mw + mw * 0.5
                    cv.rect(mx - mw * 0.5, top - mw * 0.9, mx + mw * 0.5, top + 1, wcol)
                # window
                if w2 > 6:
                    cv.rect(sx - w2 * 0.15, top + (th * 0.35) * scale, sx + w2 * 0.15,
                            top + (th * 0.6) * scale, shade(wsh, 0.55))


# ------------------------------------------------------------------ sky
def sun(cv: Canvas, x, y, r, core, glow, glow_alpha=0.55):
    cv.glow(x, y, r * 6, glow, glow_alpha * 0.35)
    cv.glow(x, y, r * 3, glow, glow_alpha * 0.6)
    cv.flush_soft(14)
    cv.circle(x, y, r, core)


def clouds(cv: Canvas, t, seed, n, y0, y1, color=(255, 255, 255), alpha=0.55, speed=12.0, size=1.0, xoff=0.0):
    for i in range(n):
        base = hash01(seed, i) * (W + 600) - 300
        x = (base + t * speed * (0.6 + hash01(seed, i, 2)) + xoff) % (W + 700) - 350
        y = lerp(y0, y1, hash01(seed, i, 3))
        s = size * (0.6 + hash01(seed, i, 4))
        for k in range(5):
            ox = (k - 2) * 55 * s
            oy = -abs(k - 2) * -9 * s - (25 * s if k == 2 else 0)
            r = (70 - abs(k - 2) * 15) * s
            cv.soft_ellipse(x + ox, y + oy, r * 1.25, r * 0.62, (*color, int(alpha * 255)))


def birds(cv: Canvas, t, seed, n, x0, y0, spread=160, size=10.0, color=(40, 40, 50), vx=40.0):
    for i in range(n):
        x = x0 + (hash01(seed, i) - 0.5) * spread + t * vx
        y = y0 + (hash01(seed, i, 1) - 0.5) * spread * 0.4 + math.sin(t * 1.3 + i) * 6
        fl = math.sin(t * 9 + i * 1.7)
        s = size * (0.7 + 0.5 * hash01(seed, i, 2))
        cv.line([(x - s, y - fl * s * 0.6), (x, y + s * 0.15), (x + s, y - fl * s * 0.6)], color, max(1.5, s * 0.22))


# ---------------------------------------------------------- fire & smoke
def fire(cv: Canvas, x, y, size, t, intensity=1.0):
    if intensity <= 0.01:
        return
    s = size * intensity
    cv.glow(x, y - s * 0.6, s * 2.6, (255, 150, 50), 0.38 * intensity)
    cols = [hexc("b8321b"), hexc("f07a1d"), hexc("ffc443"), hexc("fff1b0")]
    for layer, c in enumerate(cols):
        k = 1 - layer * 0.22
        pts = []
        n = 9
        for i in range(n + 1):
            a = i / n
            fx = x + (a - 0.5) * s * 1.2 * k
            flick = math.sin(t * 17 + i * 2.1 + layer) * 0.18 + math.sin(t * 29 + i) * 0.1
            hgt = s * k * (1.6 + flick) * math.sin(a * math.pi) ** 0.8
            pts.append((fx, y - hgt))
        pts += [(x + s * 0.6 * k, y), (x - s * 0.6 * k, y)]
        cv.poly(pts, c)


def smoke(cv: Canvas, x, y, t, start, rate=9.0, rise=70.0, drift=22.0, size=18.0, color=(70, 66, 64),
          alpha=0.75, life=6.0, scale=1.0):
    """Particles emitted from (x, y) since ``start`` (deterministic)."""
    if t < start:
        return
    n_total = int((t - start) * rate)
    first = max(0, int((t - start - life) * rate))
    for i in range(first, n_total + 1):
        e = start + i / rate
        a = t - e
        if a < 0 or a > life:
            continue
        u = a / life
        wob = math.sin(e * 3.1 + a * 1.3) * 10 * scale * (1 + 2 * u)
        px = x + (drift * a + wob + (hash01(i, 9) - 0.5) * 8) * scale
        py = y - rise * a * scale * (1 - 0.25 * u)
        r = (size * (0.6 + 2.6 * u) + hash01(i, 3) * 6) * scale
        al = alpha * smooth(min(1.0, a / 0.35)) * (1 - u) ** 1.3
        c = mix(color, (150, 145, 140), u)
        cv.soft_ellipse(px, py, r, r * 0.9, (*c, int(al * 255)))


def dust(cv: Canvas, x, y, t, t0, n=10, spread=60.0, color=(180, 150, 110), scale=1.0, dur=0.9):
    a = t - t0
    if a < 0 or a > dur:
        return
    u = a / dur
    for i in range(n):
        ang = math.pi * (0.1 + 0.8 * hash01(t0, i))
        d = spread * scale * ease(u) * (0.5 + hash01(t0, i, 2))
        px = x - math.cos(ang) * d
        py = y - math.sin(ang) * d * 0.6
        r = (8 + 14 * u) * scale
        cv.soft_ellipse(px, py, r, r, (*color, int(180 * (1 - u))))


def ease(u):
    return 1 - (1 - u) ** 2
