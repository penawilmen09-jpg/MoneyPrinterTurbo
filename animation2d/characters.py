"""Rig de personajes 2D: partes dibujadas en vectorial, animadas por parámetros de pose.

Espacio de diseño: origen = centro de la cabeza, +y hacia abajo. Cada personaje se pre-dibuja a la
escala en pantalla (sc) y se compone por frame: torso, brazos (2 segmentos + mano), cabeza (orejas, ojos
con parpadeo, cejas, boca con visemas) con rotaciones sobre sus pivotes.
"""
import math
import numpy as np
from PIL import Image, ImageChops, ImageFilter
from gfx import Painter, hexc, smooth, ell, shade_c, mix, Mask

OUT = hexc("#1b1210")          # color de línea base


def lerp(a, b, t):
    return a + (b - a) * t


class Spr:
    """Sprite con pivote centrado (lienzo cuadrado 2R) para rotar rápido."""
    def __init__(self, img, pivot):
        w, h = img.size
        px, py = pivot
        R = int(math.ceil(max(math.hypot(px, py), math.hypot(w - px, py), math.hypot(px, h - py), math.hypot(w - px, h - py)))) + 2
        big = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        big.alpha_composite(img, (int(R - px), int(R - py)))
        self.img, self.R = big, R

    def rot(self, ang):
        if abs(ang) < 0.05:
            return self.img
        return self.img.rotate(ang, resample=Image.BICUBIC)


def blit(canvas, spr, dest, ang=0.0):
    im = spr.rot(ang)
    x, y = int(round(dest[0] - spr.R)), int(round(dest[1] - spr.R))
    # recorte de seguridad
    cw, ch = canvas.size
    if x >= cw or y >= ch or x + im.width <= 0 or y + im.height <= 0:
        return
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(im.width, cw - x), min(im.height, ch - y)
    canvas.alpha_composite(im, (max(x, 0), max(y, 0)), (sx0, sy0, sx1, sy1))


# ---------------------------------------------------------------- ojos / cejas / bocas
def almond(cx, cy, w, h, open_, tilt=0.0, flip=1, top_bias=0.0):
    """Polígono de ojo. open_ 0..1.2; tilt: elevación de la comisura externa (flip: lado)."""
    hw = w / 2
    ho = h * open_
    cin = (cx - flip * hw, cy + tilt * 0.0 + (tilt * 0.5))
    cout = (cx + flip * hw, cy - tilt * 0.5)
    top = [cin, (cx - flip * hw * 0.5, cy - ho * (0.75 + top_bias) - 0.0), (cx + flip * hw * 0.05, cy - ho * (1.0 + top_bias)), (cx + flip * hw * 0.55, cy - ho * (0.75 + top_bias)), cout]
    bot = [(cx + flip * hw * 0.5, cy + ho * 0.55 * 1.0), (cx, cy + ho * 0.65), (cx - flip * hw * 0.5, cy + ho * 0.5)]
    # ajustar y de comisuras al tilt
    pts = top + bot
    return smooth(pts, closed=True, n=8)


class Face:
    """Dibujo dinámico de cara (ojos, cejas, boca) por especie."""
    def __init__(self, spec, sc):
        self.s, self.sc = spec, sc

    # ---- ojos
    def eyes(self, pose):
        s, sc = self.s, self.sc
        ex, ey = s["eye_pos"]
        w, h = s["eye_size"]
        blink = pose.get("blink", 0.0)
        wide = pose.get("eye_wide", 0.0)
        emo = pose.get("emo", 0.0)      # +1 enojo, -1 tristeza/preocupación
        lookx, looky = pose.get("look", (0.0, 0.0))
        open_ = max(0.04, (1 - blink) * (1 + 0.45 * wide) * (1 - 0.18 * abs(emo)) * pose.get("eye_open", 1.0))
        pad = 8
        bw, bh = int(w + 2 * pad), int(h * 1.9 + 2 * pad)
        out = []
        for flip in (-1, 1):
            p = Painter(bw, bh, sc, origin=(-bw / 2, -bh / 2))
            tilt = s.get("eye_tilt", 0) * flip * -1 + emo * 7
            pts = almond(0, 0, w, h, open_, tilt=0, flip=1)
            # inclinar: rotar polígono
            ang = math.radians((s.get("eye_tilt", 0) + emo * 10) * (1 if flip == 1 else 1))
            rot = [(x * math.cos(ang * -flip) - y * math.sin(ang * -flip), x * math.sin(ang * -flip) + y * math.cos(ang * -flip)) for x, y in pts]
            m = p.shape(rot, fill=s.get("sclera", (250, 248, 240, 255)))
            ir = s["iris_r"] * (1 + 0.08 * wide)
            cx, cy = lookx * w * 0.18 * -flip * -1, looky * h * 0.25

            def iris():
                p.ellipse(cx, cy, ir, ir * 1.05, fill=s["iris"])
                p.ellipse(cx, cy + ir * 0.25, ir * 0.82, ir * 0.7, fill=shade_c(s["iris"], 0.7), alpha=0.5)
                p.ellipse(cx, cy, ir * s.get("pupil", 0.5), ir * s.get("pupil", 0.5) * 1.1, fill=(12, 8, 8, 255))
                p.ellipse(cx + ir * 0.35, cy - ir * 0.4, ir * 0.24, ir * 0.24, fill=(255, 255, 255, 235))
                p.ellipse(cx - ir * 0.3, cy + ir * 0.35, ir * 0.1, ir * 0.1, fill=(255, 255, 255, 140))
            if m is not None:
                p.clipped(m, iris)
                # sombra del párpado superior
                p.stroke(rot[:5] if len(rot) > 5 else rot, s.get("lid", (20, 12, 10, 255)), s.get("lid_w", 4), round_caps=True)
                if s.get("glow"):
                    pass
            img = p.finish()
            out.append((img, (-bw / 2, -bh / 2)))
        return out

    # ---- cejas
    def brows(self, pose):
        s = self.s
        bx, by = s["brow_pos"]
        bl = s["brow_len"]
        thick = s["brow_w"]
        raise_ = pose.get("brow", 0.0) * 14
        emo = pose.get("emo", 0.0)
        res = []
        for flip in (-1, 1):
            pw, ph = int(bl + 40), 90
            p = Painter(pw, ph, self.sc, origin=(-pw / 2, -ph / 2))
            tilt = emo * 16 + s.get("brow_tilt", 0)           # enojo: extremo interno baja
            inner = (-flip * bl / 2 * -1 * -1, 0)
            # extremo interno (hacia el centro) y externo
            xi = -flip * bl / 2 * -1   # interno en lado del centro
            x_in, x_out = (bl / 2 * (-flip) * -1, -bl / 2 * (-flip) * -1)
            # flip=-1 => ceja izquierda; interno está a la derecha (+x)
            x_in = bl / 2 * (1 if flip == -1 else -1)
            x_out = -x_in
            y_in = tilt * 0.9
            y_out = -tilt * 0.5
            arch = s.get("brow_arch", 6) + pose.get("brow", 0) * 3
            pts = [(x_in, y_in), ((x_in + x_out) / 2, -arch + (y_in + y_out) / 2), (x_out, y_out)]
            sm = smooth(pts, closed=False, n=10)
            # grosor variable: polígono
            up = [(x, y - thick / 2) for x, y in sm]
            dn = [(x, y + thick / 2) for x, y in reversed(sm)]
            p.shape(up + dn, fill=s["brow_col"])
            res.append((p.finish(), (-pw / 2, -ph / 2 + raise_)))
        return res

    # ---- boca
    def mouth(self, pose):
        s, sc = self.s, self.sc
        kind = s["kind"]
        op = max(0.0, min(1.0, pose.get("mouth_open", 0.0)))
        wide = pose.get("mouth_wide", 0.0)
        smile = pose.get("smile", s.get("smile_default", 0.3))
        mw = s["mouth_w"] * (1 + 0.18 * wide - 0.25 * (op * (1 - max(wide, 0)) * 0.6))
        mh = s["mouth_h"] * op
        W, H = int(mw + 80), int(mh * 1.5 + 90)
        p = Painter(W, H, sc, origin=(-W / 2, -30))
        lipc = s.get("lip", (60, 30, 30, 255))
        inside = s.get("inside", (70, 14, 20, 255))
        teeth = s.get("teeth", (250, 246, 236, 255))
        tongue = s.get("tongue", (215, 100, 105, 255))
        hw = mw / 2
        sm = smile * 14
        smirk = s.get("smirk", 0.0) * 8
        if op < 0.06:
            pts = [(-hw, -sm * 0.2 + smirk * -1), (-hw * 0.5, sm * 0.55), (0, sm * 0.7), (hw * 0.5, sm * 0.55), (hw, -sm * 0.2 + smirk)]
            if kind == "rabbit":
                pts = [(-hw, -sm * 0.2), (-hw * 0.5, sm * 0.5), (0, 0), (hw * 0.5, sm * 0.5), (hw, -sm * 0.2)]
            p.stroke(smooth(pts, closed=False, n=8), lipc, s.get("lip_w", 4))
            if kind == "wolf" and s.get("smirk", 0):
                # colmillo asomando en la sonrisa
                p.shape([(hw * 0.35, sm * 0.5), (hw * 0.43, sm * 0.5 + 12), (hw * 0.5, sm * 0.45)], fill=teeth)
        else:
            lowy = mh
            curve = sm * 0.4
            top = [(-hw, -curve * 0.2 - smirk), (-hw * 0.55, -3 + curve * 0.25), (0, -5), (hw * 0.55, -3 + curve * 0.25), (hw, -curve * 0.2 + smirk)]
            bot = [(hw * 0.7, lowy * 0.75 + curve * 0.2), (0, lowy * (1.0 + 0.0)), (-hw * 0.7, lowy * 0.75 + curve * 0.2)]
            if wide < -0.3:  # forma "O"
                shp = ell(0, lowy * 0.45, hw * 0.55, max(6, lowy * 0.65), n=32)
            else:
                shp = smooth(top + bot, closed=True, n=8)
            m = p.shape(shp, fill=inside)
            if m is not None:
                def inner():
                    if kind in ("wolf", "human", "dog"):
                        th = min(lowy * 0.45, 22)
                        p.shape([(-hw * 1.1, -8), (hw * 1.1, -8), (hw * 1.1, th), (-hw * 1.1, th)], fill=teeth)
                        if kind == "wolf":
                            for sx in (-1, 1):
                                p.shape([(sx * hw * 0.55, th - 1), (sx * hw * 0.55 + 7, th + 20), (sx * hw * 0.55 + 14, th - 1)], fill=teeth)
                    elif kind == "rabbit":
                        p.shape([(-12, -8), (12, -8), (12, 24), (-12, 24)], fill=teeth, outline=(120, 90, 70, 255), ow=1.5)
                        p.stroke([(0, -6), (0, 24)], (140, 110, 90, 255), 1.5)
                    p.ellipse(0, lowy * 0.95, hw * 0.5, lowy * 0.34, fill=tongue)
                p.clipped(m, inner)
            p.stroke(smooth(top, closed=False, n=8), lipc, s.get("lip_w", 4))
            p.stroke(smooth(bot, closed=False, n=8), lipc, s.get("lip_w", 4) * 0.9)
        return p.finish(), (-W / 2, -30)


# ---------------------------------------------------------------- especificaciones
SPECS = {}


def spec(name, **kw):
    SPECS[name] = kw
    kw["name"] = name
    return kw


# ---- helpers de manos
def draw_hand(p, kind, col, line, scale=1.0):
    """Mano apuntando hacia +y (abajo) con origen en la muñeca."""
    s = scale
    dark = shade_c(col, 0.72)
    if kind == "fist":
        m = p.shape(smooth([(-26 * s, 0), (-30 * s, 32 * s), (-18 * s, 58 * s), (14 * s, 60 * s), (30 * s, 36 * s), (26 * s, 0)], True, 8), fill=col, outline=line, ow=3.5)
        for i in range(3):
            p.stroke([(-14 * s + i * 14 * s, 36 * s), (-14 * s + i * 14 * s, 54 * s)], line, 2.4)
        p.shape(smooth([(-28 * s, 6 * s), (-46 * s, 26 * s), (-34 * s, 44 * s), (-20 * s, 30 * s)], True, 6), fill=col, outline=line, ow=3.2)
    elif kind == "point":
        p.shape(smooth([(-26 * s, 0), (-30 * s, 30 * s), (-18 * s, 48 * s), (22 * s, 46 * s), (28 * s, 28 * s), (26 * s, 0)], True, 8), fill=col, outline=line, ow=3.5)
        p.capsule((-8 * s, 38 * s), (-8 * s, 100 * s), 11 * s, 9 * s, fill=col, outline=line, ow=3.2)
        for i in range(2):
            p.shape(smooth([(2 * s + i * 14 * s, 40 * s), (6 * s + i * 14 * s, 60 * s), (16 * s + i * 14 * s, 58 * s), (16 * s + i * 14 * s, 38 * s)], True, 5), fill=dark, outline=line, ow=2.4)
        p.shape(smooth([(-28 * s, 6 * s), (-44 * s, 20 * s), (-32 * s, 40 * s)], True, 6), fill=col, outline=line, ow=3.0)
    elif kind == "grip":  # sostener objeto
        p.shape(smooth([(-26 * s, 0), (-30 * s, 28 * s), (-24 * s, 50 * s), (20 * s, 52 * s), (28 * s, 28 * s), (24 * s, 0)], True, 8), fill=col, outline=line, ow=3.5)
        for i in range(4):
            p.capsule((-20 * s + i * 13 * s, 40 * s), (-20 * s + i * 13 * s, 62 * s), 7 * s, 6 * s, fill=col, outline=line, ow=2.6)
    else:  # open / abierta (palma)
        p.shape(smooth([(-26 * s, 0), (-32 * s, 30 * s), (-22 * s, 50 * s), (22 * s, 50 * s), (32 * s, 30 * s), (26 * s, 0)], True, 8), fill=col, outline=line, ow=3.5)
        for i, (dx, ln, rot) in enumerate([(-24, 56, -0.35), (-9, 70, -0.12), (8, 72, 0.1), (23, 60, 0.3)]):
            x0, y0 = dx * s, 40 * s
            p.capsule((x0, y0), (x0 + math.sin(rot) * ln * s, y0 + math.cos(rot) * ln * s), 9 * s, 7 * s, fill=col, outline=line, ow=2.8)
        p.shape(smooth([(-28 * s, 8 * s), (-52 * s, 24 * s), (-48 * s, 44 * s), (-26 * s, 34 * s)], True, 6), fill=col, outline=line, ow=3.0)


# ---------------------------------------------------------------- Personaje
class Rig:
    def __init__(self, name, sc):
        self.sp = SPECS[name]
        self.sc = sc
        self.face = Face(self.sp, sc)
        self.parts = {}
        self._build()

    # --- construcción de partes
    def _P(self, w, h, ox, oy):
        return Painter(w, h, self.sc, origin=(ox, oy))

    def spr(self, painter, pivot):
        img = painter.finish()
        return Spr(img, ((pivot[0] - painter.ox) * self.sc, (pivot[1] - painter.oy) * self.sc))

    def _build(self):
        s = self.sp
        self.parts["torso"] = self._torso()
        self.parts["head"] = self._head()
        self.parts["ear"] = self._ears()
        self.parts["hair_front"] = self._hair_front()
        self.parts["tail"] = self._tail()
        self.parts["arm"] = {}
        for side in (-1, 1):
            self.parts["arm"][side] = self._arm(side)

    def _torso(self):
        return self.sp["torso"](self)

    def _head(self):
        return self.sp["head"](self)

    def _ears(self):
        f = self.sp.get("ears")
        return f(self) if f else None

    def _hair_front(self):
        f = self.sp.get("hair_front")
        return f(self) if f else None

    def _tail(self):
        f = self.sp.get("tail")
        return f(self) if f else None

    def _arm(self, side):
        s = self.sp
        LU, LF = s["arm_len"]
        ru, rf = s["arm_r"]
        slv, cuff, skin = s["sleeve"], s.get("cuff", s["sleeve"]), s["hand_col"]
        line = s.get("line", OUT)
        up = self._P(2 * ru + 60, LU + 40, -ru - 30, -ru - 10)
        m = up.capsule((0, 0), (0, LU), ru, ru * 0.88, grad=(shade_c(slv, 1.12), shade_c(slv, 0.85), 0 if side == 1 else 180), outline=line, ow=3.5)
        up.shade(m, [(side * ru * 0.1, -20), (side * ru * 1.5, -20), (side * ru * 1.5, LU + 30), (side * ru * 0.1, LU + 30)], shade_c(slv, 0.55), 0.35, 8)
        upper = self.spr(up, (0, 0))
        fores = {}
        for hk in ("open", "point", "fist", "grip"):
            fp = self._P(2 * rf + 160, LF + 150, -rf - 80, -rf - 10)
            m = fp.capsule((0, 0), (0, LF * (0.9 if s.get("cuff_len") is None else 1)), rf, rf * 0.8, grad=(shade_c(slv, 1.1), shade_c(slv, 0.85), 0 if side == 1 else 180), outline=line, ow=3.5)
            if s.get("bare_forearm"):
                fp.capsule((0, LF * 0.42), (0, LF * 0.95), rf * 0.95, rf * 0.75, grad=(shade_c(skin, 1.08), shade_c(skin, 0.86), 0), outline=line, ow=3.2)
                fp.shape(ell(0, LF * 0.42, rf * 1.12, rf * 0.34, n=24), fill=cuff, outline=line, ow=3)
            else:
                fp.shape(ell(0, LF * 0.92, rf * 0.9, rf * 0.32, n=24), fill=cuff, outline=line, ow=3)
            hp = fp
            # mano en la muñeca
            hs = s.get("hand_scale", 1.0)
            sub = Painter(240 * hs, 200 * hs, self.sc, origin=(-120 * hs, -20))
            draw_hand(sub, hk, skin, line, hs)
            himg = sub.finish()
            fp.im.alpha_composite(self._fit(himg, fp, 0, LF * 0.92 - 12))
            fores[hk] = self.spr(fp, (0, 0))
        return dict(upper=upper, fore=fores)

    def _fit(self, himg, fp, x, y):
        """Devuelve una imagen del tamaño de fp con himg colocada en (x,y) de diseño."""
        canvas = Image.new("RGBA", fp.im.size, (0, 0, 0, 0))
        # himg está a escala sc (sin SS); fp.im está a SS*sc
        up = himg.resize((himg.width * 2, himg.height * 2), Image.LANCZOS)
        hx = int((x - self._himg_ox(himg)) * self.sc * 2)  # origen de himg en x
        return self._place(canvas, up, fp, x, y)

    def _himg_ox(self, himg):
        return 0

    def _place(self, canvas, up, fp, x, y):
        hs = self.sp.get("hand_scale", 1.0)
        ox = -120 * hs
        oy = -20
        px = int((x + ox - fp.ox) * fp.P)
        py = int((y + oy - fp.oy) * fp.P)
        canvas.alpha_composite(up, (px, py)) if px >= 0 and py >= 0 else canvas.paste(up, (px, py), up)
        return canvas

    # --- render por frame
    def render(self, pose, crop):
        """pose -> imagen RGBA a escala sc cubriendo `crop`=(x0,y0,x1,y1) en unidades de diseño."""
        s = self.sp
        sc = self.sc
        x0, y0, x1, y1 = crop
        W, H = int((x1 - x0) * sc), int((y1 - y0) * sc)
        cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))

        def D(x, y):
            return ((x - x0) * sc, (y - y0) * sc)

        breath = math.sin(pose.get("t", 0) * 2.2) * 0.5 + 0.5
        bdx, bdy = pose.get("body_dx", 0.0), pose.get("body_dy", 0.0) + breath * 3 * pose.get("breath", 1.0)
        sway = pose.get("sway", 0.0)

        # cola
        if self.parts["tail"] is not None:
            tp, tpv = self.parts["tail"]
            blit(cv, tp, D(bdx + tpv[0], bdy + tpv[1]), pose.get("tail_rot", 0.0))
        # brazos "detrás" (lado -1) si se piden
        sh = s["shoulder"]
        # torso
        tor = self.parts["torso"]
        tor_img, tor_pv = tor
        pos = D(bdx + tor_pv[0], bdy + tor_pv[1])
        blit(cv, tor_img, pos, sway)

        def draw_arm(side):
            ap = pose.get("arm_l" if side == -1 else "arm_r")
            if ap is None:
                return
            a1, a2, hk = ap
            idle = math.sin(pose.get("t", 0) * 1.7 + side) * 1.6
            sx, sy = sh[0] * side, sh[1]
            sx2 = sx * math.cos(math.radians(sway)) - sy * math.sin(math.radians(sway))
            sy2 = sx * math.sin(math.radians(sway)) + sy * math.cos(math.radians(sway))
            sp = (bdx + sx2, bdy + sy2)
            part = self.parts["arm"][side]
            blit(cv, part["upper"], D(*sp), a1 + idle)
            LU, LF = s["arm_len"]
            ar = math.radians(a1 + idle)
            # pivote de rotación: PIL rota antihorario; ángulo + => antihorario (hacia +x en pantalla desde abajo)
            ex = sp[0] + LU * math.sin(ar) * -1
            ey = sp[1] + LU * math.cos(ar)
            blit(cv, part["fore"][hk], D(ex, ey), a1 + a2 + idle)

        for side in s.get("arm_order", (-1, 1)):
            draw_arm(side)

        # cabeza
        hd = self.compose_head(pose)
        hx, hy = s["neck"]
        hrot = pose.get("head_rot", 0.0) + math.sin(pose.get("t", 0) * 1.3) * 0.8
        hdx, hdy = pose.get("head_dx", 0.0), pose.get("head_dy", 0.0)
        head_img, pv = hd
        # el pivote de rotación (cuello) está en pv
        dest = D(bdx + hx + hdx, bdy + hy + hdy + (breath * -1.5))
        sprh = Spr(head_img, pv) if not hasattr(hd, "R") else hd
        blit(cv, sprh, dest, hrot)
        # brazos en primer plano (índices posteriores al torso/cabeza)
        for side in s.get("arm_front", ()):
            draw_arm(side)
        return cv

    def compose_head(self, pose):
        s, sc = self.sp, self.sc
        base_spr, base_pv = self.parts["head"]         # sprite de cabeza + pivote de cuello (px)
        hb = base_spr.copy()
        ox, oy = base_pv                                # px del pivote de cuello dentro del sprite
        def put(img_off, pos):
            img, (dx, dy) = img_off
            hb.alpha_composite(img, (int(ox + (pos[0] + dx - s["neck"][0] * 0) * sc), int(oy + (pos[1] + dy) * sc))) if False else None
        # la cabeza está dibujada con su origen de diseño (0,0)=centro cabeza; neck = pivote en diseño
        cx0, cy0 = ox - s["neck"][0] * sc, oy - s["neck"][1] * sc      # px del centro de cabeza
        def comp(img, off_xy, local):
            img_im, (dx, dy) = img
            px = int(round(cx0 + (off_xy[0] + dx + local[0]) * sc))
            py = int(round(cy0 + (off_xy[1] + dy + local[1]) * sc))
            if px < 0 or py < 0:
                hb.paste(img_im, (px, py), img_im)
            else:
                hb.alpha_composite(img_im, (px, py))
        # orejas (detrás ya integradas en sprite 'ear' compuestas antes de la cabeza)
        eyes = self.face.eyes(pose)
        ex, ey = s["eye_pos"]
        look = pose.get("look", (0, 0))
        comp(eyes[0], (-ex, ey), (0, 0))
        comp(eyes[1], (ex, ey), (0, 0))
        brs = self.face.brows(pose)
        bx, by = s["brow_pos"]
        comp(brs[0], (-bx, by), (0, 0))
        comp(brs[1], (bx, by), (0, 0))
        mimg, (mdx, mdy) = self.face.mouth(pose)
        mx, my = s["mouth_pos"]
        comp((mimg, (mdx, mdy)), (mx, my), (0, 0))
        # ojos de brillo / extras
        if s.get("face_extra"):
            s["face_extra"](self, hb, cx0, cy0, pose)
        # orejas delante?
        if self.parts["hair_front"] is not None:
            hf, hfo = self.parts["hair_front"]
            hb.alpha_composite(hf, (int(cx0 + hfo[0] * sc), int(cy0 + hfo[1] * sc)))
        return hb, (ox, oy)
