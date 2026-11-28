"""Primitivas de dibujo vectorial 2D (PIL + numpy) con supersampling, degradados y sombreado cel."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

SS = 2  # supersampling interno


def hexc(h, a=255):
    h = h.lstrip('#')
    if len(h) == 3:
        h = ''.join(ch * 2 for ch in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(len(c1)))


def shade_c(c, f):
    """f<1 oscurece, f>1 aclara."""
    if f <= 1:
        return (int(c[0] * f), int(c[1] * f), int(c[2] * f)) + tuple(c[3:])
    t = f - 1
    return (int(c[0] + (255 - c[0]) * t), int(c[1] + (255 - c[1]) * t), int(c[2] + (255 - c[2]) * t)) + tuple(c[3:])


def smooth(pts, closed=True, n=10, tension=0.5):
    """Catmull-Rom -> polilínea suave."""
    pts = [tuple(p) for p in pts]
    if len(pts) < 3:
        return pts
    P = pts[:]
    if closed:
        P = [pts[-1]] + pts + [pts[0], pts[1]]
    else:
        P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def ell(cx, cy, rx, ry, rot=0, n=40):
    out = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return out


def grad_array(w, h, c1, c2, angle=90.0):
    """Degradado lineal c1->c2. angle en grados: 90 = arriba->abajo."""
    a = math.radians(angle)
    dx, dy = math.cos(a), math.sin(a)
    xs = np.linspace(-0.5, 0.5, w, dtype=np.float32)[None, :]
    ys = np.linspace(-0.5, 0.5, h, dtype=np.float32)[:, None]
    t = np.clip((xs * dx + ys * dy) / (abs(dx) + abs(dy) + 1e-6) + 0.5, 0, 1)[..., None]
    c1 = np.array(c1[:4] if len(c1) >= 4 else tuple(c1) + (255,), np.float32)
    c2 = np.array(c2[:4] if len(c2) >= 4 else tuple(c2) + (255,), np.float32)
    return (c1 * (1 - t) + c2 * t).astype(np.uint8)


class Mask:
    """Máscara L con bbox (coordenadas de pixel del lienzo)."""
    def __init__(self, box, img):
        self.box, self.img = box, img


class Painter:
    """Lienzo RGBA. Coordenadas de diseño * P. finish() reduce SS veces."""
    def __init__(self, w, h, scale=1.0, origin=(0, 0)):
        self.P = scale * SS
        self.ox, self.oy = origin
        self.tx = self.ty = 0.0
        self.W, self.H = int(math.ceil(w * scale * SS)), int(math.ceil(h * scale * SS))
        self.im = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.scale = scale

    # ---- transformación -----
    def T(self, pts):
        P = self.P
        return [((x + self.tx - self.ox) * P, (y + self.ty - self.oy) * P) for x, y in pts]

    def push(self, tx, ty):
        self.tx, self.ty = tx, ty

    def _mask(self, pts, pad=3):
        tp = self.T(pts)
        xs = [p[0] for p in tp]; ys = [p[1] for p in tp]
        x0, y0 = max(0, int(min(xs)) - pad), max(0, int(min(ys)) - pad)
        x1, y1 = min(self.W, int(max(xs)) + pad + 1), min(self.H, int(max(ys)) + pad + 1)
        if x1 <= x0 or y1 <= y0:
            return None
        m = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in tp], fill=255)
        return Mask((x0, y0, x1, y1), m)

    def shape(self, pts, fill=None, grad=None, outline=None, ow=0, alpha=1.0, blur=0):
        """Rellena polígono. fill: color | grad: (c1,c2,angle). outline: color, ow en unidades de diseño."""
        m = self._mask(pts, 3 + int(blur * self.P * 3))
        if m is None:
            return None
        x0, y0, x1, y1 = m.box
        if blur:
            m = Mask(m.box, m.img.filter(ImageFilter.GaussianBlur(blur * self.P)))
        mi = m.img
        if alpha < 1:
            mi = mi.point(lambda v: int(v * alpha))
        if grad is not None:
            arr = grad_array(x1 - x0, y1 - y0, *grad)
            layer = Image.fromarray(arr, "RGBA")
            if layer.getchannel("A").getextrema()[0] < 255:
                mi = ImageChops.multiply(mi, layer.getchannel("A"))
            layer.putalpha(mi)
        else:
            c = fill if len(fill) == 4 else tuple(fill) + (255,)
            layer = Image.new("RGBA", mi.size, c[:3] + (0,))
            a = mi if c[3] == 255 else mi.point(lambda v: int(v * c[3] / 255))
            layer.putalpha(a)
        self.im.alpha_composite(layer, (x0, y0))
        if outline is not None and ow > 0:
            self.stroke(pts + [pts[0]], outline, ow, closed=False)
        return m

    def shade(self, clip, pts, color, alpha=0.4, blur=6):
        """Sombra/luz blanda recortada por la máscara `clip` (devuelta por shape)."""
        if clip is None:
            return
        tp = self.T(pts)
        x0, y0, x1, y1 = clip.box
        m = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in tp], fill=int(255 * alpha))
        if blur:
            m = m.filter(ImageFilter.GaussianBlur(blur * self.P))
        m = ImageChops.multiply(m, clip.img)
        c = color if len(color) == 4 else tuple(color) + (255,)
        layer = Image.new("RGBA", m.size, c[:3] + (0,))
        layer.putalpha(m.point(lambda v: int(v * c[3] / 255)) if c[3] != 255 else m)
        self.im.alpha_composite(layer, (x0, y0))

    def stroke(self, pts, color, w, closed=False, round_caps=True, alpha=1.0):
        tp = self.T(pts)
        c = color if len(color) == 4 else tuple(color) + (255,)
        if alpha < 1:
            c = c[:3] + (int(c[3] * alpha),)
        wp = max(1, int(w * self.P))
        d = ImageDraw.Draw(self.im)
        d.line(tp, fill=c, width=wp, joint="curve")
        if round_caps and wp > 3:
            r = wp / 2.0
            for p in (tp[0], tp[-1]):
                d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=c)

    def ellipse(self, cx, cy, rx, ry, **kw):
        return self.shape(ell(cx, cy, rx, ry, n=48), **kw)

    def capsule(self, p0, p1, r0, r1, **kw):
        """Cápsula cónica entre dos puntos."""
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        n = 10
        pts = []
        for i in range(n + 1):
            a = ang - math.pi / 2 + math.pi * i / n
            pts.append((p1[0] + r1 * math.cos(a), p1[1] + r1 * math.sin(a)))
        for i in range(n + 1):
            a = ang + math.pi / 2 + math.pi * i / n
            pts.append((p0[0] + r0 * math.cos(a), p0[1] + r0 * math.sin(a)))
        return self.shape(pts, **kw)

    def clipped(self, mask, fn):
        """Ejecuta fn() dibujando en una capa temporal recortada por `mask`."""
        saved = self.im
        self.im = Image.new("RGBA", saved.size, (0, 0, 0, 0))
        fn()
        layer, self.im = self.im, saved
        x0, y0, x1, y1 = mask.box
        a = layer.crop(mask.box)
        a.putalpha(ImageChops.multiply(a.getchannel("A"), mask.img))
        self.im.alpha_composite(a, (x0, y0))

    def finish(self):
        w, h = self.W // SS, self.H // SS
        return self.im.resize((w, h), Image.LANCZOS)


def vignette(w, h, strength=0.5, power=2.2):
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xs - w / 2) / (w / 2)) ** 2 + ((ys - h / 2) / (h / 2)) ** 2) / 1.41
    v = 1 - strength * np.clip(d, 0, 1) ** power
    return v.astype(np.float32)
