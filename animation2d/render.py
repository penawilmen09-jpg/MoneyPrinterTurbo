"""Renderizador de cuadros 1080x1920 @30fps: capas con parallax, personajes animados, efectos, subtítulos, etalonaje."""
import json, math, os, random, subprocess, sys, bisect
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import backgrounds as BG
from gfx import Painter, hexc, shade_c, smooth
from cast import get_rig
from story import SCENES
from script import LINES, TOTAL

W, H, FPS = 1080, 1920, 30
B = HERE / "build"
SUBFONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- audio -> boca
class Voice:
    def __init__(self):
        import wave
        w = wave.open(str(B / "voice.wav"))
        n = w.getnframes(); sr = w.getframerate()
        a = np.frombuffer(w.readframes(n), "<i2").astype(np.float32) / 32768
        if w.getnchannels() == 2:
            a = a[::2]
        hop = sr // FPS
        nf = len(a) // hop
        fr = a[:nf * hop].reshape(nf, hop)
        rms = np.sqrt((fr ** 2).mean(1))
        zc = (np.abs(np.diff(np.sign(fr), axis=1)) > 0).mean(1)
        k = np.array([0.25, 0.5, 0.25])
        self.rms = np.convolve(rms, k, "same")
        self.zcr = np.convolve(zc, k, "same")
        self.ref = np.percentile(self.rms[self.rms > 0.01], 90) if (self.rms > 0.01).any() else 0.1
        self.lines = json.load(open(B / "voice_lines.json"))
        self.by_id = {L["id"]: L for L in LINES}

    def speaker(self, t):
        for L in self.lines:
            if L["start"] - 0.05 <= t <= L["end"] + 0.1:
                return L["who"], L["id"], L["start"]
        return None, None, None

    def mouth(self, t):
        i = int(t * FPS)
        i = max(0, min(len(self.rms) - 1, i))
        e = float(self.rms[i] / self.ref)
        op = max(0.0, min(1.0, (e - 0.08) * 1.35)) ** 0.85
        z = float(self.zcr[i])
        wide = max(-1.0, min(1.0, (z - 0.09) / 0.07))
        if op < 0.35:
            wide = max(wide, 0.0) * 0.5
        return op, wide


VOICE = None


def voice():
    global VOICE
    if VOICE is None:
        VOICE = Voice()
    return VOICE


# ---------------------------------------------------------------- pistas
def interp(track, t):
    if t <= track[0][0]:
        return track[0][1]
    if t >= track[-1][0]:
        return track[-1][1]
    for (t0, v0), (t1, v1) in zip(track, track[1:]):
        if t0 <= t <= t1:
            u = smoothstep((t - t0) / max(1e-6, t1 - t0))
            return mixv(v0, v1, u)
    return track[-1][1]


def mixv(a, b, u):
    if isinstance(a, tuple) and len(a) == 3 and isinstance(a[2], str):
        return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] if u < 0.5 else b[2])
    if isinstance(a, tuple):
        return tuple(x + (y - x) * u for x, y in zip(a, b))
    return a + (b - a) * u


_BLINK = {}


def blink_at(name, t, mult=1.0):
    if name not in _BLINK:
        r = random.Random(hash(name) % 9999 + 11)
        ts, x = [], 0.8
        while x < 100:
            x += r.uniform(2.0, 4.2)
            ts.append(x)
        _BLINK[name] = ts
    ts = _BLINK[name]
    i = bisect.bisect_right(ts, t) - 1
    best = 0.0
    for j in (i, i + 1):
        if 0 <= j < len(ts):
            d = abs(t - ts[j] - 0.07)
            best = max(best, max(0.0, 1 - d / 0.09))
    return min(1.0, best * mult)


GEST = [
    (None, (28, 112, "open")),
    (None, (28, 62, "point")),
    ((28, 100, "open"), (28, 100, "open")),
    ((28, 112, "open"), None),
]


def build_pose(ch, t, S):
    tr = ch.get("tr", {})
    V = voice()
    pose = {"t": t}
    for k, tk in tr.items():
        if k in ("arm_l", "arm_r", "blinkmul", "iris"):
            continue
        pose[k] = interp(tk, t)
    rl, rr = ch["rest"]
    arm_l = interp(tr["arm_l"], t) if "arm_l" in tr else rl
    arm_r = interp(tr["arm_r"], t) if "arm_r" in tr else rr
    mult = interp(tr["blinkmul"], t) if "blinkmul" in tr else 1.0
    pose["blink"] = blink_at(ch["name"], t, 1.0) if mult else 0
    if "iris" in tr and interp(tr["iris"], t) > 0.5:
        ramp = smoothstep((t - tr["iris"][0][0]) / 1.8)
        pose["iris"] = (int(207 + (230 - 207) * ramp), int(122 * (1 - ramp) + 14 * ramp), int(30 * (1 - ramp) + 22 * ramp), 255)
        pose["eye_wide"] = pose.get("eye_wide", 0) + 0.2 * ramp
    who, lid, lstart = V.speaker(t)
    talking = ch.get("speaks") and who == ch["speaks"]
    if talking:
        op, wide = V.mouth(t)
        pose["mouth_open"] = op
        pose["mouth_wide"] = wide
        pose["brow"] = pose.get("brow", 0) + op * 0.5
        pose["head_dy"] = pose.get("head_dy", 0) + op * 3
        # gesto por frases de ~1.25s
        ph = (t - lstart) / 1.25
        idx = int(ph)
        g = max(0.0, math.sin(math.pi * (ph - idx))) ** 0.7
        gl, gr = GEST[(lid * 3 + idx) % 4]
        if arm_r is not None and gr is not None:
            arm_r = mixv(arm_r, gr, g)
        if arm_l is not None and gl is not None:
            arm_l = mixv(arm_l, gl, g)
        pose["head_rot"] = pose.get("head_rot", 0) + math.sin(t * 5.1) * 1.2 * op
    pose["arm_l"], pose["arm_r"] = arm_l, arm_r
    if ch["name"] == "perro":
        pose["mouth_open"] = 0.5 + 0.4 * math.sin(t * 6) if S["id"] == "s7" else 0
        pose["tail_rot"] = math.sin(t * 8) * 12
    return pose


# ---------------------------------------------------------------- recursos por escena
_ASSETS = {}


def layers(key):
    if key in _ASSETS:
        return _ASSETS[key]
    d = B / "bg"; d.mkdir(exist_ok=True)
    meta = d / f"{key}.json"
    if meta.exists():
        info = json.load(open(meta))
        L = [(Image.open(d / f"{key}_{i}.png").convert("RGBA"), pf, zf) for i, (pf, zf) in enumerate(info)]
    else:
        build = BG.BUILDERS[key]
        L = build()
        if key == "oldstation":
            pump = BG.bg_pump_front()
            L = [L[0], L[1], (pump, 0.95, 0.95)] if False else L
        for i, (im, pf, zf) in enumerate(L):
            im.save(d / f"{key}_{i}.png")
        json.dump([(pf, zf) for _, pf, zf in L], open(meta, "w"))
    _ASSETS[key] = L
    return L


class Cam:
    def __init__(self, cx, cy, z):
        self.cx, self.cy, self.z = cx, cy, z

    def pt(self, x, y):
        return (x - self.cx) * self.z + W / 2, (y - self.cy) * self.z + H / 2


def cam_at(S, t):
    ks = S["cam"]
    cx = interp([(k[0], k[1]) for k in ks], t)
    cy = interp([(k[0], k[2]) for k in ks], t)
    z = interp([(k[0], k[3]) for k in ks], t)
    # sacudida (golpes)
    for ch in S["chars"]:
        for ts in ch.get("shake", []):
            d = t - ts
            if 0 <= d < 0.35:
                a = (1 - d / 0.35) * 16
                cx += math.sin(d * 90) * a; cy += math.cos(d * 70) * a
    # mano alzada
    cx += math.sin(t * 0.7) * 3; cy += math.cos(t * 0.9) * 3
    return Cam(cx, cy, z)


def draw_layer(canvas, img, pf, zf, cam):
    z = 1 + (cam.z - 1) * zf
    ex = W / 2 + (cam.cx - W / 2) * pf
    ey = H / 2 + (cam.cy - H / 2) * pf
    a = 1.0 / z
    c = -W / 2 / z + ex + BG.MX
    f = -H / 2 / z + ey + BG.MY
    out = img.transform((W, H), Image.AFFINE, (a, 0, c, 0, a, f), Image.BILINEAR)
    canvas.alpha_composite(out)


def draw_char(canvas, ch, S, t, cam):
    rig = get_rig(ch["name"], ch["sc"])
    pose = build_pose(ch, t, S)
    if ch.get("redeyes"):
        pass
    img = rig.render(pose, ch["crop"])
    x0, y0 = ch["crop"][0], ch["crop"][1]
    sx = ch["hx"] + x0 * ch["sc"]
    sy = ch["hy"] + y0 * ch["sc"]
    px, py = cam.pt(sx, sy)
    if abs(cam.z - 1) > 0.005:
        img = img.resize((max(1, int(img.width * cam.z)), max(1, int(img.height * cam.z))), Image.BILINEAR)
    from rig import over
    over(canvas, img, px, py)


# ---------------------------------------------------------------- efectos
_RNG = random.Random(4)
DUST = [(_RNG.uniform(0, W), _RNG.uniform(0, H), _RNG.uniform(1.5, 4.5), _RNG.uniform(6, 22), _RNG.uniform(0, 6.28)) for _ in range(60)]
BOKEH = [(_RNG.uniform(0, W), _RNG.uniform(1100, 1900), _RNG.uniform(30, 90), _RNG.uniform(4, 12), _RNG.choice([(255, 190, 110), (255, 120, 80), (255, 230, 170)])) for _ in range(16)]


def fx_dust(ov, t, cam, S, strength=1.0):
    d = ImageDraw.Draw(ov)
    for x, y, r, sp, ph in DUST:
        xx = (x + math.sin(t * 0.6 + ph) * 30 + t * sp * 0.5) % W
        yy = (y - t * sp) % H
        a = int(70 * (0.5 + 0.5 * math.sin(t * 1.3 + ph)) * strength)
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 236, 200, a))


def fx_bokeh(ov, t, cam, S):
    d = ImageDraw.Draw(ov)
    for x, y, r, sp, col in BOKEH:
        xx = (x + math.sin(t * 0.3 + y) * 40 - (cam.cx - 540) * 0.4)
        a = int(34 + 16 * math.sin(t * 0.9 + x))
        d.ellipse([xx - r, y - r, xx + r, y + r], fill=col + (a,))


_CAR = {}


def car_sprite(color, variant, flip=False):
    key = (color, variant, flip)
    if key in _CAR:
        return _CAR[key]
    p = Painter(520, 280, 1.0, origin=(-260, -200))
    c = hexc(color); line = (20, 14, 14, 255)
    body = smooth([(-240, 40), (-230, -10), (-150, -30), (-90, -100), (80, -104), (150, -40), (230, -20), (250, 40), (230, 70), (-230, 70)], True, 6)
    p.shape(body, grad=(shade_c(c, 1.2), shade_c(c, 0.75), 90), outline=line, ow=4)
    p.shape(smooth([(-120, -30), (-78, -88), (70, -92), (120, -34)], True, 6), fill=(150, 200, 225, 255), outline=line, ow=3)
    # pasajeros saludando
    skins = [(232, 180, 140, 255), (200, 150, 110, 255), (240, 200, 160, 255)]
    for i, hx in enumerate((-50, 10, 60)):
        p.ellipse(hx, -58, 15, 17, fill=skins[i], outline=line, ow=2)
        p.shape([(hx - 15, -70), (hx + 15, -70), (hx + 14, -82), (hx - 14, -82)], fill=[(60, 30, 20, 255), (30, 20, 20, 255), (170, 110, 40, 255)][i])
    up = variant % 2 == 0
    p.stroke([(-20, -40), (-34, -74 if up else -52), (-24, -92 if up else -62)], skins[0], 7)
    p.stroke([(36, -40), (50, -70 if not up else -52), (42, -90 if not up else -60)], skins[1], 7)
    for wx in (-150, 150):
        p.ellipse(wx, 70, 36, 36, fill=(24, 24, 26, 255), outline=line, ow=3)
        p.ellipse(wx, 70, 16, 16, fill=(160, 160, 166, 255))
    p.ellipse(238, 24, 11, 8, fill=(255, 240, 160, 255))
    p.ellipse(-236, 24, 9, 8, fill=(220, 40, 30, 255))
    im = p.finish()
    if flip:
        im = im.transpose(0)
    _CAR[key] = im
    return im


def fx_cars(canvas, t, cam, S):
    from rig import over
    lanes = [(1470, 0.55, "#d33a2f", 260, 0), (1520, 0.7, "#5b86b8", 200, 1), (1580, 0.9, "#c8c8cc", 140, 2), (1650, 1.1, "#e0b43a", 100, 3)]
    for y, s, col, speed, k in lanes:
        total = W + 700
        x = ((t * speed * 0.6 + k * 330) % total) - 350
        if k % 2:
            x = W - x
        im = car_sprite(col, int(t * 4 + k), flip=bool(k % 2))
        im = im.resize((int(im.width * s), int(im.height * s)), Image.BILINEAR)
        px, py = cam.pt(x, y)
        if abs(cam.z - 1) > 0.005:
            im = im.resize((int(im.width * cam.z), int(im.height * cam.z)), Image.BILINEAR)
        over(canvas, im, px - im.width / 2, py - im.height / 2)


_ENG = None


def fx_piston(canvas, t, cam, S):
    global _ENG
    from rig import over
    if _ENG is None:
        _ENG = BG.draw_engine_cutaway(1.0)
    img = _ENG.copy()
    p = Painter(620, 300, 1.0, origin=(-310, -50))
    c = hexc("#d8dce2")
    for i in range(4):
        ph = t * 9 + i * math.pi / 2
        y = 10 + 70 * (0.5 + 0.5 * math.sin(ph))
        x = -220 + i * 140
        p.stroke([(x, y + 60), (x + 8 * math.cos(ph), 300)], hexc("#6a6e76"), 12)
        p.shape([(x - 44, y), (x + 44, y), (x + 44, y + 62), (x - 44, y + 62)], grad=(c, hexc("#8a9098"), 90), outline=(20, 22, 26, 255), ow=4)
        if math.sin(ph) > 0.92:
            p.ellipse(x, y - 24, 22, 22, fill=(255, 210, 90, 200), blur=6)
    d = p.finish()
    img.alpha_composite(d, (int(380 - 310), int(350 - 50)))
    z = cam.z
    z *= 0.78
    img = img.resize((int(img.width * z), int(img.height * z)), Image.BILINEAR)
    px, py = cam.pt(540, 1180)
    over(canvas, img, px - img.width / 2, py - img.height / 2)
    # haz de luz
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).polygon([(540 - 80, 0), (540 + 80, 0), (540 + 440, 1300), (540 - 440, 1300)], fill=(255, 240, 180, 26))
    canvas.alpha_composite(ov.filter(ImageFilter.GaussianBlur(30)))


def fx_steam(ov, t, cam, S):
    d = ImageDraw.Draw(ov)
    for i in range(14):
        ph = (t * 0.45 + i / 14) % 1
        x, y = 520 + math.sin(i * 2.1 + t) * 70 + (i - 7) * 14, 1300 - ph * 700
        r = 26 + ph * 90
        px, py = cam.pt(x, y)
        d.ellipse([px - r, py - r, px + r, py + r], fill=(230, 230, 230, int(60 * (1 - ph))))


def fx_manual(canvas, ch, t, cam):
    from rig import over
    p = Painter(300, 340, 1.0, origin=(-150, -170))
    p.shape([(-110, -150), (110, -150), (116, 150), (-116, 150)], grad=(hexc("#f1ece0"), hexc("#cfc7b0"), 90), outline=(30, 24, 20, 255), ow=5)
    p.shape([(-100, -140), (100, -140), (104, 140), (-104, 140)], fill=hexc("#e8e2d0"))
    p.shape([(-100, -140), (100, -140), (100, -40), (-100, -40)], fill=hexc("#2f4a78"))
    im = p.finish()
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(SUBFONT, 34)
    d.text((im.width / 2, 100), "OWNER'S", font=f, fill=(255, 255, 255, 255), anchor="mm")
    d.text((im.width / 2, 142), "MANUAL", font=f, fill=(255, 255, 255, 255), anchor="mm")
    for k in range(5):
        d.line([(60, 250 + k * 22), (240, 250 + k * 22)], fill=(80, 76, 68, 255), width=4)
    rot = math.sin(t * 2.0) * 3 - 4
    im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    bob = math.sin(t * 2.4) * 6
    sx, sy = ch["hx"], ch["hy"] + 295 * ch["sc"] + bob
    z = cam.z
    if abs(z - 1) > 0.005:
        im = im.resize((int(im.width * z), int(im.height * z)), Image.BILINEAR)
    px, py = cam.pt(sx, sy)
    over(canvas, im, px - im.width / 2, py - im.height / 2)


def fx_embers(ov, t, cam, S):
    d = ImageDraw.Draw(ov)
    for x, y, r, sp, ph in DUST:
        yy = (H - (t * sp * 3 + y) % H)
        xx = (x + math.sin(t + ph) * 40) % W
        a = int(160 * max(0, 1 - yy / H))
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 70, 50, a))


def fx_tvlabel(ov, t, cam, S):
    f = ImageFont.truetype(SUBFONT, 44)
    d = ImageDraw.Draw(ov)
    d.text((W - 70, H - 150), "TV SPOT", font=f, fill=(255, 255, 255, 230), anchor="rm", stroke_width=4, stroke_fill=(0, 0, 0, 200))


def fx_tvflicker(canvas, t, strong=True):
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(0, H, 6):
        d.line([(0, y), (W, y)], fill=(0, 0, 0, 20 if strong else 10), width=2)
    canvas.alpha_composite(ov)


def fx_tvglow(canvas, t):
    a = int(14 + 12 * abs(math.sin(t * 9.0) * math.sin(t * 3.1)))
    canvas.alpha_composite(Image.new("RGBA", canvas.size, (110, 160, 255, a)))


_VIG = None


def grade(img):
    """Etalonaje cálido cinematográfico: viñeta + tono + degradado inferior + grano."""
    global _VIG
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    if _VIG is None:
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xs - W / 2) / (W / 2)) ** 2 + ((ys - H / 2) / (H / 2)) ** 2) / 1.41
        v = 1 - 0.42 * np.clip(d, 0, 1) ** 2.2
        shade = np.ones((H, W), np.float32)
        yy = np.clip((ys - 1250) / 670, 0, 1)
        shade -= 0.34 * yy ** 1.4
        _VIG = (v * shade)[..., None]
    a *= _VIG
    a[..., 0] *= 1.04; a[..., 2] *= 0.95
    a = (a - 128) * 1.06 + 128
    rng = np.random.default_rng(int(abs(np.sum(a[::97, ::89])) * 1000) % (2 ** 31))
    g = rng.integers(-5, 6, (H // 4, W // 4, 1)).astype(np.float32)
    g = np.repeat(np.repeat(g, 4, 0), 4, 1)
    a += g
    return np.clip(a, 0, 255).astype(np.uint8)


_INSET = None


def inset_mask():
    global _INSET
    if _INSET is None:
        m = Image.new("L", (W * 2, H * 2), 0)
        ImageDraw.Draw(m).rounded_rectangle([44, 44, W * 2 - 44, H * 2 - 44], radius=96, fill=255)
        _INSET = m.resize((W, H), Image.LANCZOS)
    return _INSET


# ---------------------------------------------------------------- escena
def render_scene(S, t):
    cam = cam_at(S, t)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    L = layers(S["bg"])
    ff = S["front_from"]
    for i, (im, pf, zf) in enumerate(L):
        if i < ff:
            draw_layer(canvas, im, pf, zf, cam)
    if S["bg"] == "oldstation":
        from backgrounds import bg_pump_front
        global _PUMP
        try:
            _PUMP
        except NameError:
            _PUMP = bg_pump_front()
        draw_layer(canvas, _PUMP, 0.95, 0.95, cam)
    if "cars" in S["fx"]:
        fx_cars(canvas, t, cam, S)
    for ch in S["chars"]:
        draw_char(canvas, ch, S, t, cam)
    if "piston" in S["fx"]:
        fx_piston(canvas, t, cam, S)
    for i, (im, pf, zf) in enumerate(L):
        if i >= ff:
            draw_layer(canvas, im, pf, zf, cam)
    for ch in S["chars"]:
        if ch.get("prop") == "manual":
            fx_manual(canvas, ch, t, cam)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for f in S["fx"]:
        if f == "dust": fx_dust(ov, t, cam, S)
        elif f == "bokeh": fx_bokeh(ov, t, cam, S)
        elif f == "steam": fx_steam(ov, t, cam, S)
        elif f == "embers": fx_embers(ov, t, cam, S)
        elif f == "tvlabel": fx_tvlabel(ov, t, cam, S)
    canvas.alpha_composite(ov)
    if "tvflicker" in S["fx"]: fx_tvflicker(canvas, t)
    if "tvflicker_soft" in S["fx"]: fx_tvflicker(canvas, t, False)
    if "tvglow" in S["fx"]: fx_tvglow(canvas, t)
    # tinte por escena (sepia en flashbacks)
    if S.get("inset"):
        canvas.alpha_composite(Image.new("RGBA", (W, H), (120, 80, 30, 26)))
    return canvas


def scene_at(t):
    for i, S in enumerate(SCENES):
        if S["t0"] <= t < S["t1"]:
            return i
    return len(SCENES) - 1


def inset_apply(rgb, S):
    if not S.get("inset"):
        return rgb
    bg = Image.new("RGB", (W, H), (6, 4, 4))
    bg.paste(rgb, (0, 0), inset_mask())
    return bg


# ---------------------------------------------------------------- subtítulos
_SUB = None


def build_subs():
    V = voice()
    chunks = []
    for L in V.lines:
        src = V.by_id[L["id"]]
        words = src["show"].split()
        wts = []
        for w in words:
            base = src.get("weights", {}).get(w, len(w.strip(".,¿?¡!:;")) + 2)
            wts.append(base + (3 if w[-1] in ",.?!:" else 0))
        tot = sum(wts)
        t0, t1 = L["start"] + 0.02, L["end"] - 0.02
        acc = 0
        wt = []
        for w, x in zip(words, wts):
            a = t0 + (t1 - t0) * acc / tot
            acc += x
            wt.append((w, a, t0 + (t1 - t0) * acc / tot))
        # agrupar en frases de 1-3 palabras, máx 18 caracteres
        i = 0
        while i < len(wt):
            g = [wt[i]]
            while i + len(g) < len(wt) and len(g) < 3 and len(" ".join(w[0] for w in g + [wt[i + len(g)]])) <= 17 and g[-1][0][-1] not in ",.?!:":
                g.append(wt[i + len(g)])
            chunks.append(g)
            i += len(g)
    return chunks


def draw_subtitle(rgb, t):
    global _SUB
    if _SUB is None:
        _SUB = build_subs()
    cur = None
    for k, g in enumerate(_SUB):
        nxt = _SUB[k + 1][0][1] if k + 1 < len(_SUB) else 1e9
        if g[0][1] - 0.02 <= t < min(g[-1][2] + 0.25, nxt):
            cur = g; break
    if cur is None:
        return rgb
    im = rgb if isinstance(rgb, Image.Image) else Image.fromarray(rgb)
    d = ImageDraw.Draw(im)
    size = 112
    f = ImageFont.truetype(SUBFONT, size)
    words = [w[0].upper() for w in cur]
    full = " ".join(words)
    while d.textlength(full, font=f) > W - 110 and size > 60:
        size -= 6; f = ImageFont.truetype(SUBFONT, size)
    x = (W - d.textlength(full, font=f)) / 2
    y = 1455
    appear = min(1.0, (t - cur[0][1] + 0.02) / 0.07)
    yoff = (1 - appear) * 14
    for (w, a, b), wu in zip(cur, words):
        active = a - 0.02 <= t < b
        col = (255, 214, 64, 255) if active else (255, 255, 255, 255)
        d.text((x, y + yoff), wu, font=f, fill=col, stroke_width=11, stroke_fill=(10, 8, 8, 255))
        x += d.textlength(wu + " ", font=f)
    return im


# ---------------------------------------------------------------- fotograma final
def frame(t):
    i = scene_at(t)
    S = SCENES[i]
    img = render_scene(S, t)
    rgb = inset_apply(img.convert("RGB"), S)
    # transición cruzada
    TR = 0.18
    if i + 1 < len(SCENES) and SCENES[i + 1]["t0"] - t < TR:
        S2 = SCENES[i + 1]
        u = smoothstep(1 - (S2["t0"] - t) / TR) * 0.5
        rgb2 = inset_apply(render_scene(S2, t).convert("RGB"), S2)
        rgb = Image.blend(rgb, rgb2, u)
    elif i > 0 and t - S["t0"] < TR:
        S0 = SCENES[i - 1]
        u = 0.5 + smoothstep((t - S["t0"]) / TR) * 0.5
        rgb0 = inset_apply(render_scene(S0, t).convert("RGB"), S0)
        rgb = Image.blend(rgb0, rgb, u)
    arr = grade(rgb)
    out = draw_subtitle(Image.fromarray(arr), t)
    # fundido final
    if t > TOTAL - 0.7:
        k = max(0.0, (TOTAL - t) / 0.7)
        out = Image.fromarray((np.asarray(out).astype(np.float32) * k).astype(np.uint8))
    if t < 0.3:
        k = t / 0.3
        out = Image.fromarray((np.asarray(out).astype(np.float32) * (0.4 + 0.6 * k)).astype(np.uint8))
    return out


def render_range(args):
    a, b, outpath = args
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", str(outpath)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(a, b):
        pr.stdin.write(frame(n / FPS).tobytes())
    pr.stdin.close(); pr.wait()
    return outpath


if __name__ == "__main__":
    # modo prueba: python render.py t1 t2 ... -> PNG en build/test
    d = B / "test"; d.mkdir(exist_ok=True)
    for ts in sys.argv[1:]:
        frame(float(ts)).save(d / f"f_{float(ts):06.2f}.png")
