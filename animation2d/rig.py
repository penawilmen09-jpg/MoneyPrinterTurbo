"""Motor de rig 2D: cabeza (ojos/cejas/boca con visemas), torso, brazos de 2 segmentos, orejas.

Convenciones: espacio de diseño con origen en el centro de la cabeza, +y abajo.
Ángulos en grados; en los brazos, positivo = hacia afuera/arriba (se invierte según el lado).
"""
import math
from PIL import Image
from gfx import Painter, hexc, smooth, ell, shade_c

OUT = hexc("#1b1210")


class Spr:
    """Sprite con pivote en el centro de un lienzo cuadrado (rotación barata)."""
    def __init__(self, img, pivot):
        w, h = img.size
        px, py = pivot
        R = int(math.ceil(max(math.hypot(px, py), math.hypot(w - px, py), math.hypot(px, h - py), math.hypot(w - px, h - py)))) + 2
        big = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        big.alpha_composite(img, (int(round(R - px)), int(round(R - py))))
        self.img, self.R = big, R

    def rot(self, ang):
        return self.img if abs(ang) < 0.05 else self.img.rotate(ang, resample=Image.BICUBIC)


def blit(canvas, spr, dest, ang=0.0):
    im = spr.rot(ang)
    x, y = int(round(dest[0] - spr.R)), int(round(dest[1] - spr.R))
    cw, ch = canvas.size
    if x >= cw or y >= ch or x + im.width <= 0 or y + im.height <= 0:
        return
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(im.width, cw - x), min(im.height, ch - y)
    canvas.alpha_composite(im, (max(x, 0), max(y, 0)), (sx0, sy0, sx1, sy1))


def over(canvas, img, px, py):
    px, py = int(round(px)), int(round(py))
    cw, ch = canvas.size
    if px >= cw or py >= ch or px + img.width <= 0 or py + img.height <= 0:
        return
    sx0, sy0 = max(0, -px), max(0, -py)
    sx1, sy1 = min(img.width, cw - px), min(img.height, ch - py)
    canvas.alpha_composite(img, (max(px, 0), max(py, 0)), (sx0, sy0, sx1, sy1))


def rot_pt(q, pv, deg):
    """Rotación visual antihoraria de q alrededor de pv."""
    a = math.radians(deg)
    dx, dy = q[0] - pv[0], q[1] - pv[1]
    return (pv[0] + dx * math.cos(a) + dy * math.sin(a), pv[1] - dx * math.sin(a) + dy * math.cos(a))


# --------------------------------------------------------------------- manos
def draw_hand(p, kind, col, line, s=1.0):
    dark = shade_c(col, 0.72)
    if kind == "fist":
        p.shape(smooth([(-26*s, 0), (-30*s, 32*s), (-18*s, 58*s), (14*s, 60*s), (30*s, 36*s), (26*s, 0)], True, 8), fill=col, outline=line, ow=3.5)
        for i in range(3):
            p.stroke([(-14*s + i*14*s, 36*s), (-14*s + i*14*s, 54*s)], line, 2.4)
        p.shape(smooth([(-28*s, 6*s), (-46*s, 26*s), (-34*s, 44*s), (-20*s, 30*s)], True, 6), fill=col, outline=line, ow=3.2)
    elif kind == "point":
        p.shape(smooth([(-26*s, 0), (-30*s, 30*s), (-18*s, 48*s), (22*s, 46*s), (28*s, 28*s), (26*s, 0)], True, 8), fill=col, outline=line, ow=3.5)
        p.capsule((-8*s, 38*s), (-8*s, 104*s), 11*s, 9*s, fill=col, outline=line, ow=3.2)
        for i in range(2):
            p.shape(smooth([(2*s + i*14*s, 40*s), (6*s + i*14*s, 60*s), (16*s + i*14*s, 58*s), (16*s + i*14*s, 38*s)], True, 5), fill=dark, outline=line, ow=2.4)
        p.shape(smooth([(-28*s, 6*s), (-44*s, 20*s), (-32*s, 40*s)], True, 6), fill=col, outline=line, ow=3.0)
    elif kind == "grip":
        p.shape(smooth([(-26*s, 0), (-30*s, 28*s), (-24*s, 50*s), (20*s, 52*s), (28*s, 28*s), (24*s, 0)], True, 8), fill=col, outline=line, ow=3.5)
        for i in range(4):
            p.capsule((-20*s + i*13*s, 40*s), (-20*s + i*13*s, 62*s), 7*s, 6*s, fill=col, outline=line, ow=2.6)
    else:  # open
        p.shape(smooth([(-26*s, 0), (-32*s, 30*s), (-22*s, 50*s), (22*s, 50*s), (32*s, 30*s), (26*s, 0)], True, 8), fill=col, outline=line, ow=3.5)
        for dx, ln, rot in [(-24, 56, -0.35), (-9, 70, -0.12), (8, 72, 0.1), (23, 60, 0.3)]:
            x0, y0 = dx*s, 40*s
            p.capsule((x0, y0), (x0 + math.sin(rot)*ln*s, y0 + math.cos(rot)*ln*s), 9*s, 7*s, fill=col, outline=line, ow=2.8)
        p.shape(smooth([(-28*s, 8*s), (-52*s, 24*s), (-48*s, 44*s), (-26*s, 34*s)], True, 6), fill=col, outline=line, ow=3.0)


# --------------------------------------------------------------------- cara dinámica
def almond(w, h, open_, yi, yo):
    ho = h * open_
    pts = [(-w/2, yi), (-w*0.27, -ho*0.78), (w*0.04, -ho), (w*0.32, -ho*0.8), (w/2, yo),
           (w*0.28, ho*0.35), (0, ho*0.5), (-w*0.27, ho*0.36)]
    return smooth(pts, True, 8)


class Face:
    def __init__(self, spec, sc):
        self.s, self.sc = spec, sc

    def eyes(self, pose):
        s, sc = self.s, self.sc
        w, h = s["eye_size"]
        blink = pose.get("blink", 0.0)
        wide = pose.get("eye_wide", 0.0)
        emo = pose.get("emo", 0.0)
        lx, ly = pose.get("look", (0.0, 0.0))
        open_ = max(0.05, (1 - blink) * (1 + 0.5 * wide) * (1 - 0.22 * max(emo, 0)))
        pad = 10
        bw, bh = int(w + 2*pad), int(h * 2.0 + 2*pad)
        tilt = s.get("eye_tilt", 0) + emo * 7
        out = []
        for side in (-1, 1):
            p = Painter(bw, bh, sc, origin=(-bw/2, -bh/2))
            pts = [(x * side, y) for x, y in almond(w, h, open_, tilt/2, -tilt/2)]
            m = p.shape(pts, fill=s.get("sclera", (250, 248, 240, 255)))
            ir = s["iris_r"] * (1 + 0.1 * wide)
            cx, cy = lx * w * 0.2, ly * h * 0.25
            col = pose.get("iris", s["iris"])
            def iris():
                p.ellipse(cx, cy, ir, ir*1.08, fill=col)
                p.ellipse(cx, cy + ir*0.3, ir*0.85, ir*0.65, fill=shade_c(col, 0.65), alpha=0.55)
                p.ellipse(cx, cy, ir*s.get("pupil", 0.5), ir*s.get("pupil", 0.5)*1.1, fill=(10, 6, 6, 255))
                p.ellipse(cx + ir*0.38, cy - ir*0.42, ir*0.26, ir*0.26, fill=(255, 255, 255, 240))
                p.ellipse(cx - ir*0.3, cy + ir*0.38, ir*0.1, ir*0.1, fill=(255, 255, 255, 150))
            if m is not None:
                p.clipped(m, iris)
                # sombra del párpado superior
                p.shape([(x*side, y) for x, y in almond(w*1.0, h, open_, tilt/2, -tilt/2)][2:12] + [((w/2)*side, -h*open_*0.2-6), (0, -h*open_*0.2-6)], fill=(0, 0, 0, 0))
                p.stroke([pts[i] for i in range(0, 13)], s.get("lid", (22, 14, 12, 255)), s.get("lid_w", 4))
                p.stroke([pts[i] for i in range(12, len(pts))] + [pts[0]], s.get("lid", (22, 14, 12, 255)), max(1.5, s.get("lid_w", 4) * 0.45))
                if s.get("lash"):
                    ox_, oy_ = pts[9]
                    p.stroke([(ox_, oy_), (ox_ + side * 9, oy_ - 8)], s.get("lid", (22, 14, 12, 255)), 3)
            out.append((p.finish(), (-bw/2, -bh/2)))
        return out

    def brows(self, pose):
        s = self.s
        bl, th = s["brow_len"], s["brow_w"]
        emo = pose.get("emo", 0.0)
        rs = pose.get("brow", 0.0) * 14
        pw, ph = int(bl + 40), 100
        out = []
        for side in (-1, 1):
            p = Painter(pw, ph, self.sc, origin=(-pw/2, -ph/2))
            tilt = emo * 15 + s.get("brow_tilt", 0)
            y_in, y_out = tilt * 0.9, -tilt * 0.5
            arch = s.get("brow_arch", 6) + pose.get("brow", 0) * 3
            raw = [(-bl/2, y_in), (0, -arch + (y_in + y_out)/2), (bl/2, y_out)]   # +x = hacia fuera
            sm = smooth(raw, False, 10)
            sm = [(x*side, y) for x, y in sm]
            up = [(x, y - th/2) for x, y in sm]
            dn = [(x, y + th/2) for x, y in reversed(sm)]
            p.shape(up + dn, fill=s["brow_col"])
            out.append((p.finish(), (-pw/2, -ph/2 + rs * -1 * -1 * -1)))
        return out

    def mouth(self, pose):
        s, sc = self.s, self.sc
        kind = s["kind"]
        op = max(0.0, min(1.0, pose.get("mouth_open", 0.0)))
        wide = pose.get("mouth_wide", 0.0)
        smile = pose.get("smile", s.get("smile_default", 0.3))
        mw = s["mouth_w"] * (1 + 0.16 * wide - 0.18 * op)
        lowy = s["mouth_h"] * op
        W, H = int(mw + 90), int(s["mouth_h"] * 1.6 + 100)
        p = Painter(W, H, sc, origin=(-W/2, -34))
        lipc = s.get("lip", (60, 30, 30, 255))
        inside = s.get("inside", (70, 14, 20, 255))
        teeth = s.get("teeth", (250, 246, 236, 255))
        tongue = s.get("tongue", (215, 100, 105, 255))
        hw = mw / 2
        sm = smile * 14
        smirk = s.get("smirk", 0.0) * 8
        lw = s.get("lip_w", 4)
        if op < 0.07:
            pts = [(-hw, -sm*0.25 - smirk), (-hw*0.5, sm*0.55), (0, sm*0.7), (hw*0.5, sm*0.55), (hw, -sm*0.25 + smirk)]
            if kind == "rabbit":
                pts = [(-hw, -sm*0.1), (-hw*0.45, sm*0.55), (0, 0), (hw*0.45, sm*0.55), (hw, -sm*0.1)]
            p.stroke(smooth(pts, False, 8), lipc, lw)
            if kind == "wolf" and smirk:
                p.shape([(hw*0.4, sm*0.5), (hw*0.48, sm*0.5 + 13), (hw*0.56, sm*0.4)], fill=teeth, outline=lipc, ow=1.5)
        else:
            top = [(-hw, -sm*0.1 - smirk), (-hw*0.55, -3 + sm*0.1), (0, -5), (hw*0.55, -3 + sm*0.1), (hw, -sm*0.1 + smirk)]
            bot = [(hw*0.75, lowy*0.7), (0, lowy), (-hw*0.75, lowy*0.7)]
            if wide < -0.3:
                shp = ell(0, lowy*0.45, hw*0.5, max(7, lowy*0.62), n=32)
            else:
                shp = smooth(top + bot, True, 8)
            m = p.shape(shp, fill=inside)
            if m is not None:
                def inner():
                    th = min(lowy*0.42, 24)
                    if kind in ("wolf", "human", "dog"):
                        p.shape([(-hw*1.2, -10), (hw*1.2, -10), (hw*1.2, th), (-hw*1.2, th)], fill=teeth)
                        if kind == "wolf":
                            for sx in (-1, 1):
                                p.shape([(sx*hw*0.55 - 6, th - 2), (sx*hw*0.55, th + 20), (sx*hw*0.55 + 6, th - 2)], fill=teeth)
                    else:
                        p.shape([(-13, -10), (13, -10), (13, 26), (-13, 26)], fill=teeth, outline=(120, 90, 70, 255), ow=1.6)
                        p.stroke([(0, -6), (0, 26)], (140, 110, 90, 255), 1.6)
                    p.ellipse(0, lowy*0.98, hw*0.55, lowy*0.36, fill=tongue)
                p.clipped(m, inner)
            p.stroke(smooth(top, False, 8), lipc, lw)
            p.stroke(smooth(bot, False, 8), lipc, lw*0.9)
        return p.finish(), (-W/2, -34)


# --------------------------------------------------------------------- Rig
class Rig:
    def __init__(self, spec, sc):
        self.sp, self.sc = spec, sc
        self.face = Face(spec, sc)
        self.P = lambda w, h, ox, oy: Painter(w, h, sc, origin=(ox, oy))
        s = spec
        self.torso = s["torso"](self)           # (img, pivot_px_of_hip..., origin design)
        self.head = s["head"](self)             # dict(base=img, box=(x0,y0,x1,y1))
        self.ears = s["ears"](self) if s.get("ears") else None
        self.hair = s["hair_front"](self) if s.get("hair_front") else None
        self.tail = s["tail"](self) if s.get("tail") else None
        self.arms = {side: self._arm(side) for side in (-1, 1)}

    def spr(self, painter, pivot):
        img = painter.finish()
        return Spr(img, ((pivot[0] - painter.ox) * self.sc, (pivot[1] - painter.oy) * self.sc))

    def _arm(self, side):
        s = self.sp
        LU, LF = s["arm_len"]
        ru, rf = s["arm_r"]
        slv, cuff, skin = s["sleeve"], s.get("cuff", s["sleeve"]), s["hand_col"]
        line = s.get("line", OUT)
        ang = 0 if side == 1 else 180
        up = self.P(2*ru + 60, LU + 60, -ru - 30, -ru - 20)
        m = up.capsule((0, 0), (0, LU), ru, ru*0.9, grad=(shade_c(slv, 1.15), shade_c(slv, 0.8), ang), outline=line, ow=3.5)
        up.shade(m, [(side*ru*0.2, -30), (side*ru*2, -30), (side*ru*2, LU + 30), (side*ru*0.2, LU + 30)], shade_c(slv, 0.5), 0.3, 8)
        upper = self.spr(up, (0, 0))
        fores = {}
        hs = s.get("hand_scale", 1.0)
        for hk in ("open", "point", "fist", "grip"):
            fp = self.P(2*rf + 200, LF + 200, -rf - 100, -rf - 20)
            fp.capsule((0, 0), (0, LF*0.92), rf, rf*0.82, grad=(shade_c(slv, 1.12), shade_c(slv, 0.82), ang), outline=line, ow=3.5)
            if s.get("bare_forearm"):
                fp.capsule((0, LF*0.45), (0, LF*0.95), rf*0.9, rf*0.74, grad=(shade_c(skin, 1.08), shade_c(skin, 0.84), ang), outline=line, ow=3.2)
                fp.shape(ell(0, LF*0.45, rf*1.08, rf*0.3, n=24), fill=cuff, outline=line, ow=3)
            else:
                fp.shape(ell(0, LF*0.9, rf*0.95, rf*0.3, n=24), fill=cuff, outline=line, ow=3)
            fp.push(0, LF*0.92 - 8)
            draw_hand(fp, hk, skin, line, hs)
            fp.push(0, 0)
            fores[hk] = self.spr(fp, (0, 0))
        return dict(upper=upper, fore=fores)

    # ---------------------------------------------------------- frame
    def render(self, pose, crop):
        s, sc = self.sp, self.sc
        x0, y0, x1, y1 = crop
        W, H = int((x1 - x0)*sc), int((y1 - y0)*sc)
        cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        D = lambda q: ((q[0] - x0)*sc, (q[1] - y0)*sc)
        t = pose.get("t", 0.0)
        breath = (math.sin(t*2.3)*0.5 + 0.5) * pose.get("breath", 1.0)
        bdx, bdy = pose.get("body_dx", 0.0), pose.get("body_dy", 0.0) + breath*3.0
        sway = pose.get("sway", 0.0) + math.sin(t*0.9)*0.5
        hip = (0.0, s["hip_y"])
        T = lambda q: (lambda r: (r[0] + bdx, r[1] + bdy))(rot_pt(q, hip, sway))

        if self.tail is not None:
            spr_t, pv = self.tail
            blit(cv, spr_t, D(T(pv)), pose.get("tail_rot", math.sin(t*3.0)*8) + sway)
        # brazos traseros
        def arm(side):
            ap = pose.get("arm_l" if side == -1 else "arm_r")
            if ap is None:
                return
            a1, a2, hk = ap
            idle = math.sin(t*1.7 + side)*1.8
            a1e, a2e = (a1 + idle)*side, a2*side
            sh = T((s["shoulder"][0]*side, s["shoulder"][1] + breath*-1.0))
            part = self.arms[side]
            blit(cv, part["upper"], D(sh), a1e + sway)
            LU, LF = s["arm_len"]
            ar = math.radians(a1e + sway)
            el = (sh[0] + LU*math.sin(ar), sh[1] + LU*math.cos(ar))
            blit(cv, part["fore"][hk], D(el), a1e + a2e + sway)
        for side in s.get("arm_behind", ()):
            arm(side)
        timg, tpv = self.torso
        blit(cv, timg, D(T(tpv)), sway)
        for side in s.get("arm_order", (-1, 1)):
            if side not in s.get("arm_behind", ()):
                arm(side)
        # cabeza
        hb, pv = self._compose_head(pose)
        neck = T((s["neck"][0], s["neck"][1]))
        hrot = pose.get("head_rot", 0.0) + math.sin(t*1.3)*0.9 + sway*0.5
        blit(cv, Spr(hb, pv), D((neck[0] + pose.get("head_dx", 0.0), neck[1] + pose.get("head_dy", 0.0) - breath*1.5)), hrot)
        for side in s.get("arm_front", ()):
            arm(side)
        return cv

    def _compose_head(self, pose):
        s, sc = self.sp, self.sc
        bx0, by0, bx1, by1 = self.head["box"]
        hb = Image.new("RGBA", (int((bx1 - bx0)*sc), int((by1 - by0)*sc)), (0, 0, 0, 0))
        C = lambda q: ((q[0] - bx0)*sc, (q[1] - by0)*sc)      # centro de cabeza -> px
        t = pose.get("t", 0.0)
        if self.ears is not None:
            er = pose.get("ear_rot", 0.0)
            for side, (spr_e, pv) in self.ears.items():
                lag = math.sin(t*2.1 + side) * s.get("ear_wob", 2.5)
                blit(hb, spr_e, C(pv), (er + lag)*side)
        over(hb, self.head["base"], 0, 0)
        eyes = self.face.eyes(pose)
        ex, ey = s["eye_pos"]
        for img, off, sx in ((eyes[0], None, -ex), (eyes[1], None, ex)):
            im, (dx, dy) = img
            px, py = C((sx + dx, ey + dy))
            over(hb, im, px, py)
        brs = self.face.brows(pose)
        bxx, byy = s["brow_pos"]
        for (im, (dx, dy)), sx in ((brs[0], -bxx), (brs[1], bxx)):
            px, py = C((sx + dx, byy + dy))
            over(hb, im, px, py)
        mim, (mdx, mdy) = self.face.mouth(pose)
        px, py = C((s["mouth_pos"][0] + mdx, s["mouth_pos"][1] + mdy))
        over(hb, mim, px, py)
        if s.get("face_extra"):
            s["face_extra"](self, hb, C, pose)
        if self.hair is not None:
            hf, hbox = self.hair
            px, py = C((hbox[0], hbox[1]))
            over(hb, hf, px, py)
        pv = C(s["neck"])
        return hb, pv
