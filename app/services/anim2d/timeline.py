"""Líneas de tiempo de animación: keyframes, expresiones y las 3 escenas."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import numpy as np
from scipy.ndimage import gaussian_filter1d

from . import art
from .character import Arm, Pose
from .tts_piper import SR, VISEMES, envelope

FPS = 30
W, H = 1080, 1920
CX, CY, CS = 540.0, 690.0, 1.12  # ancla del personaje en pantalla


# ----------------------------------------------------------------- keyframes
def _smooth(u):
    return u * u * (3 - 2 * u)


def _out(u):
    return 1 - (1 - u) ** 3


def _in(u):
    return u ** 3


def _back(u):
    c1 = 2.4
    c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2


def _lin(u):
    return u


def _spring(u):
    return 1 - math.exp(-6.5 * u) * math.cos(12 * u)


def _step(u):
    return 0.0


EASE = dict(smooth=_smooth, out=_out, inn=_in, back=_back, lin=_lin, spring=_spring, step=_step)


def mix(a, b, u):
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * u for x, y in zip(a, b))
    return a + (b - a) * u


class Tk:
    """Pista de keyframes (t, valor[, easing]); el easing se aplica al tramo que *llega* a la clave."""

    def __init__(self, *keys, d=0.0):
        self.k = [(k[0], k[1], k[2] if len(k) > 2 else "smooth") for k in keys]
        self.d = d

    def __call__(self, t):
        k = self.k
        if not k:
            return self.d
        if t <= k[0][0]:
            return k[0][1]
        for i in range(1, len(k)):
            t0, v0, _ = k[i - 1]
            t1, v1, e = k[i]
            if t < t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                return mix(v0, v1, EASE[e](u))
        return k[-1][1]


def pulse(t, a, b, up=0.12, down=0.2, peak=1.0, ease_up="back"):
    """0 -> peak entre a y b, con subida/bajada suaves."""
    return Tk((a, 0.0), (a + up, peak, ease_up), (b, peak), (b + down, 0.0, "smooth"))(t)


def rot(v, deg):
    a = math.radians(deg)
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


# ------------------------------------------------------------------- lipsync
class Lip:
    def __init__(self, sd, nfr=int(10 * FPS)):
        n = nfr
        keys = ["open", "width", "round", "teeth", "tongue"]
        arr = {k: np.full(n, np.nan) for k in keys}
        tc = (np.arange(n) + 0.5) / FPS
        lead = 0.04
        speak = np.zeros(n)
        env = np.zeros(n)
        stress = np.zeros(n)
        for P in sd.phrases:
            t_lo, t_hi = P.start + P.speech_t0, P.start + P.speech_t1
            rms, hop = envelope(P.audio)
            good = rms[rms > rms.max() * 0.06]
            ref = np.percentile(good, 90) if len(good) else 1.0
            te = np.arange(len(rms)) * hop + 0.0125 + P.start
            e = np.interp(tc + lead, te, rms / ref, left=0, right=0)
            inside = (tc + lead >= t_lo) & (tc + lead <= t_hi)
            env[inside] = np.maximum(env[inside], e[inside])
            speak[inside] = 1.0
            for (a, b, v, st) in P.phonemes:
                m = (tc + lead >= a) & (tc + lead < b)
                if not m.any() or v == "REST":
                    continue
                tg = VISEMES[v]
                for i, k in enumerate(keys):
                    arr[k][m] = tg[i]
                if st:
                    stress[m] = 1.0
            # frames sin asignar dentro del habla -> interpolar
            for k in keys:
                seg = np.where(inside)[0]
                if len(seg) == 0:
                    continue
                x = arr[k][seg[0]: seg[-1] + 1]
                ok = ~np.isnan(x)
                if ok.any() and (~ok).any():
                    x[~ok] = np.interp(np.where(~ok)[0], np.where(ok)[0], x[ok])
                    arr[k][seg[0]: seg[-1] + 1] = x
        defaults = dict(open=0.0, width=1.0, round=0.0, teeth=0.0, tongue=0.0)
        for k in keys:
            a = np.nan_to_num(arr[k], nan=defaults[k])
            arr[k] = gaussian_filter1d(a, 0.9)
        self.speak = gaussian_filter1d(speak, 1.6)
        self.env = gaussian_filter1d(env, 1.2)
        self.stress = gaussian_filter1d(stress, 1.5)
        mod = np.clip(0.38 + 0.78 * self.env, 0.0, 1.3)
        self.open = arr["open"] * mod * (1 + 0.12 * self.stress)
        self.width = arr["width"]
        self.round = arr["round"]
        self.teeth = arr["teeth"]
        self.tongue = arr["tongue"]

    def apply(self, p: Pose, fi: int, weight=1.0):
        fi = max(0, min(len(self.open) - 1, fi))
        w = self.speak[fi] * weight
        p.m_open = p.m_open * (1 - w) + self.open[fi] * w
        p.m_width = p.m_width * (1 - w) + self.width[fi] * w
        p.m_round = p.m_round * (1 - w) + self.round[fi] * w
        p.m_teeth = p.m_teeth * (1 - w) + self.teeth[fi] * w
        p.m_tongue = p.m_tongue * (1 - w) + self.tongue[fi] * w
        # al hablar la sonrisa de base se atenúa un poco
        p.m_smile = p.m_smile * (1 - 0.35 * w)


# ----------------------------------------------------------------- expresiones
EXPR = dict(
    smug=dict(m_smile=0.5, m_smirk=0.55, eye_l=-0.1, eye_r=-0.1, squint_l=0.2, squint_r=0.2, brow_y_r=6, brow_y_l=-2),
    deadpan=dict(eye_l=-0.42, eye_r=-0.42, squint_l=0.35, squint_r=0.35, m_smile=-0.3, brow_y_l=-6, brow_y_r=-6),
    brow_r=dict(brow_y_r=34, brow_arch_r=0.9, brow_tilt_r=-8, eye_r=0.14, brow_tilt_l=-8, brow_y_l=-8, squint_l=0.25),
    angry=dict(brow_tilt_l=-20, brow_tilt_r=-20, brow_y_l=-8, brow_y_r=-8, squint_l=0.65, squint_r=0.65, eye_l=-0.12, eye_r=-0.12,
               m_smile=-0.7, vein=1.0, shade=0.75),
    shock=dict(eye_l=0.22, eye_r=0.22, brow_y_l=26, brow_y_r=26, brow_arch_l=0.5, brow_arch_r=0.5),
    sad=dict(brow_tilt_l=18, brow_tilt_r=18, brow_y_l=10, brow_y_r=10, m_smile=-0.8, tears=0.9, blush=0.6),
    joy=dict(m_smile=0.85, blush=0.6, brow_y_l=10, brow_y_r=10),
    plead=dict(brow_tilt_l=16, brow_tilt_r=16, brow_y_l=16, brow_y_r=16, eye_l=0.22, eye_r=0.22, sparkle=1.0, blush=0.55, m_smile=-0.15),
    worry=dict(sweat=1.0, brow_tilt_l=8, brow_tilt_r=8, brow_y_l=8, brow_y_r=8),
    proud=dict(m_smile=0.6, m_smirk=0.3, brow_y_l=6, brow_y_r=6, eye_l=-0.05, eye_r=-0.05, sparkle=0.7, blush=0.2),
)


def apply_expr(p: Pose, weights: dict):
    for name, w in weights.items():
        if abs(w) < 1e-4:
            continue
        for k, v in EXPR[name].items():
            setattr(p, k, getattr(p, k) + w * v)


# ------------------------------------------------------------------- utilidades
@dataclass
class Spec:
    pose: Pose
    cam: tuple = (1.0, 540.0, 960.0, 0.0, 0.0, 0.0)  # zoom, fx, fy, rot, shake x, shake y
    bg: str = "cafe"  # cafe | drama | love
    bg_t: float = 0.0
    world_pre: str = ""
    world_mid: str = ""  # entre cuerpo y brazos (mesa)
    world_post: str = ""
    screen_post: str = ""
    texts: list = field(default_factory=list)
    flash: float = 0.0
    extras: list = field(default_factory=list)  # personajes adicionales (mini yo)
    char_pre_arms: str = ""
    char_scale: float = CS
    char_xy: tuple = (CX, CY)


def w2c(x, y):
    """pantalla -> espacio del personaje."""
    return ((x - CX) / CS, (y - CY) / CS)


def blink_factor(t, times, dur=0.15):
    for b in times:
        d = t - b
        if 0 <= d < dur:
            u = d / dur
            return 1 - math.sin(math.pi * u) ** 0.8
    return 1.0


def make_blinks(seed, total=10.0, avoid=()):
    r = random.Random(seed)
    t = r.uniform(0.9, 1.6)
    out = []
    while t < total - 0.3:
        if not any(a <= t <= b for a, b in avoid):
            out.append(t)
        t += r.uniform(2.1, 3.6)
    return out


def finite_lag(fn, t, dt=0.06):
    return fn(t) - fn(t - dt)


class SceneBase:
    sid = 0

    def __init__(self, sd):
        self.sd = sd
        self.lip = Lip(sd)
        self.N = {k: v for k, v in sd.names.items()}

    def n0(self, k):
        return self.sd.names[k][0]

    def n1(self, k):
        return self.sd.names[k][1]

    def idle(self, p: Pose, t, amt=1.0):
        p.breath = math.sin(t * 1.7)
        p.head_rot += amt * (1.2 * math.sin(t * 0.9) + 0.6 * math.sin(t * 2.1 + 1))
        p.head_dx += amt * 3.0 * math.sin(t * 0.7)
        p.head_dy += amt * 2.5 * math.sin(t * 1.3)
        p.body_dy += amt * 2.0 * math.sin(t * 1.7)

    def talk_motion(self, p: Pose, fi, amt=1.0):
        L = self.lip
        fi = max(0, min(len(L.env) - 1, fi))
        e = L.env[fi] * L.speak[fi]
        p.head_dy += amt * (-7 * e + 3 * L.stress[fi])
        p.head_rot += amt * 2.2 * math.sin(fi * 0.21) * L.speak[fi]
        p.head_dx += amt * 6 * math.sin(fi * 0.13 + 1) * L.speak[fi]
        p.brow_y_l += amt * 6 * L.stress[fi]
        p.brow_y_r += amt * 6 * L.stress[fi]

    def finish_eyes(self, p: Pose, t, blinks):
        b = blink_factor(t, blinks)
        if p.eye_mode_l == "open":
            p.eye_l = max(0.0, p.eye_l * b)
        if p.eye_mode_r == "open":
            p.eye_r = max(0.0, p.eye_r * b)

    def frame(self, t, fi):
        raise NotImplementedError

    def sfx(self):
        return []


def hand_for_cup(cup_c, tilt, hs=1.22):
    """Origen de la mano para que la taza (agarrada de asa) quede centrada en cup_c."""
    off = rot((92 * hs, -34 * hs), tilt)
    return (cup_c[0] - off[0], cup_c[1] - off[1])


def cup_static_svg(cc, uid="a_"):
    """Taza apoyada (espacio del personaje) escalada igual que la sostenida."""
    from .character import cup_svg

    return f'<g transform="translate({cc[0]:.1f},{cc[1]:.1f}) scale(1.22)">{cup_svg(uid)}</g>'


def saucer_svg_char(cc):
    from .character import saucer_svg

    return f'<g transform="translate({cc[0]:.1f},{cc[1] - 4:.1f}) scale(1.22)">{saucer_svg()}</g>'


# ====================================================================== ESCENA 1
class Scene1(SceneBase):
    sid = 1
    CUP_T = (-138.0, 552.0)  # taza sobre la mesa
    CUP_SIP = (-18.0, 232.0)

    def __init__(self, sd):
        super().__init__(sd)
        n = self.n0
        e = self.n1
        self.t_hola0, self.t_hola1 = n("hola"), e("hola")
        self.t_hab0, self.t_hab1 = n("hablar"), e("hablar")
        self.t_com0, self.t_com1 = n("como"), e("como")
        self.t_gus0, self.t_gus1 = n("gusta"), e("gusta")
        self.t_sad = self.t_gus1 - 1.05
        self.blinks = make_blinks(3, avoid=[(0, 1.2), (self.t_com0 - 0.1, self.t_com1)])
        # pistas
        self.cupdown = Tk((0.0, 0.0), (0.45, 0.0), (1.15, 1.0))
        self.release = 1.22
        self.eyes_open = Tk((0.0, 0.0), (0.82, 0.0), (1.0, 1.0))
        self.look = Tk((0.0, (0.0, 0.0)), (1.0, (-0.1, 0.8)), (1.3, (-0.2, 0.8)), (1.55, (0.0, 0.0)))
        self.w_smug = Tk((0, 0.5), (1.4, 0.5), (1.7, 1.0), (self.t_hab0, 0.35), (self.t_com0 - 0.1, 0.0), (self.t_gus1 + 0.05, 0.0), (10.0, 0.0))
        self.w_brow = Tk((0, 0), (1.45, 0), (1.66, 1.0, "back"), (self.t_hola1, 0.55), (self.t_hab0, 0.0))
        self.w_angry = Tk((0, 0), (self.t_com0 - 0.05, 0), (self.t_com0 + 0.22, 1.0, "out"), (self.t_com1 + 0.05, 1.0), (self.t_gus0 + 0.6, 0.45), (self.t_sad, 0.0))
        self.w_sad = Tk((0, 0), (self.t_sad, 0), (self.t_sad + 0.25, 1.0, "out"), (10.0, 1.0))
        self.w_dead = Tk((0, 0), (self.t_gus1 + 0.12, 0.0), (self.t_gus1 + 0.35, 1.0), (10, 1.0))
        self.w_sweat = Tk((0, 0), (self.t_hab0 + 0.1, 0), (self.t_hab0 + 0.5, 1.0), (self.t_com0 - 0.15, 1.0), (self.t_com0 + 0.05, 0.0))
        self.chibi = Tk((0, 0), (self.t_sad + 0.05, 0), (self.t_sad + 0.25, 1.0, "back"), (self.t_gus1 - 0.1, 1.0), (self.t_gus1 + 0.12, 0.0, "back"))
        zoom_hold = self.t_com1 - 0.1
        self.zoom = Tk((0, 1.0), (1.35, 1.0), (1.7, 1.07), (self.t_com0 - 0.04, 1.07), (self.t_com0 + 0.16, 1.78, "back"),
                       (zoom_hold, 1.92), (zoom_hold + 0.25, 1.22, "out"), (self.t_sad, 1.22), (self.t_sad + 0.3, 1.5, "out"),
                       (self.t_gus1 + 0.1, 1.3, "smooth"), (10.0, 1.16))

    def sfx(self):
        return [
            ("sip", 0.12, 0.7), ("clink", self.release + 0.03, 0.9), ("ding", 1.62, 0.5),
            ("sting", self.t_com0 - 0.05, 0.95), ("whoosh", self.t_com0 - 0.12, 0.7),
            ("pop", self.t_hola0 + 0.05, 0.4), ("boing", self.t_sad + 0.1, 0.8), ("wah", self.t_sad + 0.2, 0.55),
            ("whoosh", self.t_hab1 + 0.1, 0.0),
        ]

    def frame(self, t, fi):
        p = Pose()
        sp = Spec(pose=p)
        sp.bg = "cafe"
        N = self
        cd = N.cupdown(t)
        held = t < N.release
        sip = 1 - cd
        # ----- cara
        eo = N.eyes_open(t)
        lk = N.look(t)
        p.look_x, p.look_y = lk
        if eo < 0.5:
            p.eye_mode_l = p.eye_mode_r = "cry"
        p.eye_l = p.eye_r = 1.0
        wsad = N.w_sad(t)
        ch = N.chibi(t)
        if wsad > 0.5:
            p.eye_mode_l = p.eye_mode_r = "cry" if ch > 0.3 else "open"
        weights = dict(smug=N.w_smug(t), brow_r=N.w_brow(t), angry=N.w_angry(t), sad=wsad, deadpan=N.w_dead(t) * (1 - wsad * 0.3), worry=N.w_sweat(t))
        # durante el sorbo: cara relajada
        if t < 1.0:
            weights["smug"] = 0.0
            p.m_smile = 0.25
        apply_expr(p, weights)
        # tras la última frase: ceja arriba otra vez
        if t > N.t_gus1 + 0.2:
            u = min(1.0, (t - N.t_gus1 - 0.2) / 0.18)
            p.brow_y_r += 30 * u
            p.brow_arch_r += 0.8 * u
        p.chibi = ch
        p.m_open = 0.0
        # boca
        if wsad > 0.6:
            p.m_smile = -0.5
        N.lip.apply(p, fi, 1.0 if t >= 1.0 else 0.0)
        if N.t_com0 < t < N.t_com1:
            p.m_open *= 1.1
            p.m_width *= 0.92
        if ch > 0.3 and wsad > 0.5:
            p.m_open = max(p.m_open, 0.45 * ch)
            p.m_round = max(p.m_round, 0.6 * ch)
        # ----- movimiento de cabeza
        N.idle(p, t)
        N.talk_motion(p, fi, 1.0 if t > 1.0 else 0.0)
        shake = 0.0
        if N.t_com0 < t < N.t_com1:
            shake = math.sin(t * 38) * 3.5
            p.head_rot += shake * 0.6
            p.body_dx += shake
            p.head_dy += 4
        if t < 0.75:  # sorbo: cabeza ligeramente inclinada hacia la taza
            p.head_rot += 4 * math.sin(math.pi * min(1, t / 0.5))
            p.head_dy += 6
        p.hair_lag = -2.2 * (N.head_rot_at(t) - N.head_rot_at(t - 0.07))
        N.finish_eyes(p, t, N.blinks)
        # ----- brazos
        hs = 1.22
        cup_c = mix(N.CUP_SIP, N.CUP_T, _smooth(cd))
        tilt = 24 * sip
        # arco al bajar la taza
        cup_c = (cup_c[0], cup_c[1] - 30 * math.sin(math.pi * cd) * (1 if 0 < cd < 1 else 0))
        al = Arm()
        if held:
            al.target = hand_for_cup(cup_c, tilt)
            al.hand = "cup"
            al.abs_rot = True
            al.rot = tilt
            al.cup = {"side": 1, "tilt": 0.0}
        else:
            u = _smooth(min(1.0, (t - N.release) / 0.55))
            start = hand_for_cup(N.CUP_T, 0)
            al.target = mix(start, (-165.0, 425.0), u)
            al.hand = "open"
            al.abs_rot = True
            al.rot = mix(0.0, 70.0, u)
        al.bend = 1
        p.arm_l = al
        # brazo derecho (reloj)
        ar = Arm(watch=True)
        rest = (150.0, 470.0)
        wave = pulse(t, N.t_hola0 - 0.1, N.t_hola1 - 0.2, 0.3, 0.35, 1.0, "smooth")
        fist = pulse(t, N.t_com0 + 0.05, N.t_com1 - 0.15, 0.2, 0.3, 1.0, "back")
        pos = rest
        hand = "fist"
        ar.abs_rot = True
        ar.rot = -78
        if wave > 0.01:
            wpos = (305.0, 200.0 + 8 * math.sin(t * 9))
            pos = mix(pos, wpos, wave)
            ar.rot = mix(-78, 8 + 16 * math.sin(t * 13), wave)
            hand = "open" if wave > 0.4 else "fist"
        if fist > 0.01:
            fpos = (262.0 + 5 * math.sin(t * 40), 380.0 + 5 * math.cos(t * 35))
            pos = mix(pos, fpos, fist)
            ar.rot = mix(ar.rot, 6 + 5 * math.sin(t * 40), fist)
            hand = "fist"
        ar.target = pos
        ar.hand = hand
        ar.bend = 1
        p.arm_r = ar
        # ----- mundo
        sp.world_mid = art.table_front_svg() + art.table_props_svg()
        sp.world_post = ""
        # taza estática + platillo (espacio personaje -> se coloca con la transformación del personaje)
        sauc = saucer_svg_char(N.CUP_T)
        cup_static = "" if held else cup_static_svg(N.CUP_T)
        sp.char_pre_arms = sauc + cup_static
        # vapor
        if t < 1.4:
            sx = CX + cup_c[0] * CS + 40
            sy = CY + (cup_c[1] - 70) * CS
            sp.world_post += art.steam_svg(sx, sy, t, alpha=0.55 * (1 - min(1, max(0, (t - 0.9) / 0.4))) if held else 0.45)
        else:
            sx = CX + N.CUP_T[0] * CS + 10
            sy = CY + (N.CUP_T[1] - 78) * CS
            sp.world_post += art.steam_svg(sx, sy, t, alpha=0.45, scale=1.0)
        # ----- cámara
        z = N.zoom(t)
        shx = shy = 0.0
        if N.t_com0 - 0.02 < t < N.t_com0 + 0.6:
            d = math.exp(-(t - N.t_com0) * 7)
            shx = 16 * d * math.sin(t * 70)
            shy = 12 * d * math.cos(t * 83)
        fy = 760.0 if z > 1.15 else mix((540.0, 960.0), (540.0, 760.0), min(1, (z - 1.0) / 0.15))[1]
        sp.cam = (z, 540.0, fy, 0.0, shx, shy)
        # ----- efectos de pantalla
        scr = ""
        a_in = pulse(t, N.t_com0 - 0.02, N.t_com1 - 0.25, 0.12, 0.25, 1.0, "smooth")
        if a_in > 0.01:
            # intensidad alta al inicio del golpe y luego pulsos en las sílabas fuertes
            burst = math.exp(-(t - N.t_com0) * 1.6)
            pulse_s = 0.18 + 0.22 * N.lip.stress[max(0, min(len(N.lip.stress) - 1, fi))]
            amt = a_in * min(1.0, 0.25 + 0.75 * burst + pulse_s)
            scr += art.vignette(0.5 * a_in, "#B0102A")
            scr += art.speed_lines(t, 540, 760, inner=310 + 40 * math.sin(t * 20), alpha=0.85 * amt, n=70)
        # destellos al subir la ceja
        if 1.55 < t < 2.05:
            u = (t - 1.55) / 0.5
            ex = CX + 70 * CS
            ey = CY - 100 * CS
            scr += art.sparkle_burst(ex + 10, ey, u, 1.0)
        # texto cómico
        tx = []
        if N.t_com0 - 0.02 < t < N.t_com0 + 1.2:
            u = (t - N.t_com0 + 0.02)
            tx.append(dict(text="¡DUN!", x=540 + 6 * math.sin(t * 50), y=470, size=190, scale=Tk((0, 0.2), (0.12, 1.25, "back"), (0.35, 1.0), (1.22, 1.0), (1.4, 0.0))(u),
                           rot=-7, fill="#FFE04A", stroke="#C8102E", sw=16))
        if 1.62 < t < 2.2:
            u = t - 1.62
            tx.append(dict(text="¬_¬", x=775, y=520, size=70, scale=Tk((0, 0.0), (0.15, 1.2, "back"), (0.55, 1.0))(u), rot=10, fill="#FFFFFF", stroke="#2A1B3D", sw=8))
        sp.screen_post = scr
        sp.texts = tx
        return sp

    def head_rot_at(self, t):
        return 1.2 * math.sin(t * 0.9) + 0.6 * math.sin(t * 2.1 + 1) + (2.2 * math.sin(t * 7.1) if self.t_com0 < t < self.t_com1 else 0)


# ====================================================================== ESCENA 2
def mini_pose(t, ph=0.0, mood="cry"):
    """Versión chibi caricaturesca de él llorando a mares."""
    q = Pose()
    q.chibi = 1.0
    q.eye_mode_l = q.eye_mode_r = "x" if mood == "cry" else "arc"
    q.m_open = 0.95 + 0.1 * math.sin(t * 15 + ph)
    q.m_width = 1.25
    q.m_smile = -0.9 if mood == "cry" else 0.9
    q.m_tongue = 0.8
    q.brow_tilt_l = q.brow_tilt_r = 20 if mood == "cry" else 0
    q.brow_y_l = q.brow_y_r = 14
    q.tears = 1.0 if mood == "cry" else 0.0
    q.blush = 0.8
    q.head_rot = 5 * math.sin(t * 9 + ph)
    q.head_dy = 6 * math.sin(t * 18 + ph)
    q.sweat = 0.0
    q.arm_l = Arm(visible=False)
    q.arm_r = Arm(visible=False)
    q.hair_lag = 5 * math.sin(t * 9 + ph + 1)
    return q


class Scene2(SceneBase):
    sid = 2

    def __init__(self, sd):
        super().__init__(sd)
        n, e = self.n0, self.n1
        self.o0, self.o1 = n("otras"), e("otras")
        self.p0, self.p1 = n("papa"), e("papa")
        self.a0, self.a1 = n("aqui"), e("aqui")
        self.jump_t = 0.46
        self.blinks = make_blinks(5, avoid=[(0, 0.9), (self.a0 - 0.1, self.a0 + 0.3)])
        self.mini_t0 = self.p0 + 0.95  # "papá del protagonista"
        self.mini_t1 = self.a0 - 0.05
        self.rise = Tk((0, 0.0), (0.12, 0.35, "out"), (self.jump_t - 0.02, 0.35), (self.jump_t + 0.18, -1.12, "out"), (self.jump_t + 0.42, -1.0, "smooth"), (10, -1.0))
        self.zoom = Tk((0, 1.0), (self.jump_t - 0.02, 1.0), (self.jump_t + 0.25, 0.86, "out"),
                       (self.a0 - 0.05, 0.9), (self.a0 + 0.18, 1.32, "back"), (self.a1 - 0.2, 1.28), (self.a1 + 0.35, 1.05, "smooth"), (10, 1.05))
        self.cup_hop = Tk((0, 0), (self.jump_t, 0), (self.jump_t + 0.2, -90, "out"), (self.jump_t + 0.45, 0, "inn"), (self.jump_t + 0.55, -10, "out"), (self.jump_t + 0.65, 0, "inn"))

    def sfx(self):
        j = self.jump_t
        return [("whoosh", j - 0.05, 0.7), ("thud", j + 0.08, 1.0), ("clink", j + 0.45, 0.8), ("clink", j + 0.64, 0.45),
                ("pop", self.mini_t0, 0.8), ("wah", self.mini_t0 + 0.1, 0.6), ("cry", self.mini_t0 + 0.2, 0.7),
                ("pop", self.mini_t1, 0.7), ("sting", self.a0 - 0.05, 0.55), ("whoosh", self.a0 - 0.1, 0.6),
                ("ding", self.a1 - 0.2, 0.55), ("sparkle", self.a1 - 0.25, 0.6)]

    def frame(self, t, fi):
        N = self
        p = Pose()
        sp = Spec(pose=p)
        j = N.jump_t
        standing = t >= j
        r = N.rise(t)
        p.body_dy = 75 * r if r > 0 else 120 * r
        p.pants = True
        # ----- expresión
        w_angry = Tk((0, 0.6), (j - 0.05, 1.0), (j + 0.4, 0.6), (N.o0 - 0.1, 0.0), (N.o0 + 0.3, 0.0))(t)
        w_brow = Tk((0, 1.0), (0.3, 1.0), (j + 0.3, 0.0))(t)
        w_smug = Tk((0, 0), (j + 0.3, 0.0), (N.o0 + 0.2, 0.45), (N.p0 - 0.2, 0.2), (N.p0, 0.0), (N.a0 - 0.1, 0.0), (N.a0 + 0.2, 0.2), (N.a1, 0.6))(t)
        w_shock = pulse(t, j + 0.02, j + 0.22, 0.05, 0.25, 0.7)
        w_proud = Tk((0, 0), (N.a0 - 0.05, 0), (N.a0 + 0.3, 1.0, "out"), (10, 1.0))(t)
        w_worry = pulse(t, N.mini_t0 + 0.1, N.mini_t1 - 0.2, 0.3, 0.2, 1.0, "smooth")
        w_dead = pulse(t, N.p0 + 0.05, N.p0 + 0.9, 0.3, 0.3, 0.6, "smooth")
        apply_expr(p, dict(angry=w_angry * (1 - w_proud), brow_r=w_brow, smug=w_smug, shock=w_shock, proud=w_proud, worry=w_worry, deadpan=w_dead))
        p.m_smile += 0.0
        # miradas
        look = Tk((0, (0.0, 0.0)), (N.p0 - 0.05, (0.0, 0.0)), (N.p0 + 0.25, (-0.2, -0.9), "smooth"), (N.mini_t0 - 0.1, (-0.2, -0.9)),
                  (N.mini_t0 + 0.15, (0.95, -0.2), "out"), (N.mini_t1 - 0.05, (0.9, -0.2)), (N.mini_t1 + 0.2, (0.0, 0.0), "out"))(t)
        p.look_x, p.look_y = look
        # boca
        p.m_open = 0.0
        if t < j + 0.25:
            p.m_open = 0.0
        N.lip.apply(p, fi, 1.0)
        # grito al saltar
        if j + 0.02 < t < j + 0.32:
            p.m_open = max(p.m_open, 0.85)
            p.m_width = 0.85
            p.m_round = 0.5
        # movimiento
        N.idle(p, t, 1.0 if t > j + 0.5 else 0.3)
        N.talk_motion(p, fi, 1.0)
        if t > N.a0:
            p.head_rot += 3 * math.sin(t * 6.0) * 0.3
        p.chibi = pulse(t, j + 0.05, j + 0.18, 0.06, 0.1, 0.0)  # (sin chibi al saltar)
        # chibi cómico cuando dice "papá del protagonista" (cara de drama)
        p.chibi = max(p.chibi, pulse(t, N.mini_t0 + 0.05, N.mini_t0 + 0.55, 0.12, 0.2, 0.55, "back"))
        p.hair_lag = -2.2 * (N.rise(t) - N.rise(t - 0.05)) * 12 - 1.5 * math.sin(t * 5)
        N.finish_eyes(p, t, N.blinks)
        # ----- brazos
        # reposo: manos en el pecho, codos sobre la mesa
        base_l = (-165.0, 425.0)
        base_r = (165.0, 425.0)
        al, ar = Arm(), Arm(watch=True)
        al.hand, ar.hand = "fist", "fist"
        al.abs_rot, ar.abs_rot = True, True
        al.rot, ar.rot = 10, -10
        slam = pulse(t, j - 0.02, j + 0.35, 0.1, 0.1, 1.0, "smooth")
        if t < j + 0.45:
            # puños que golpean la mesa
            hl = mix(base_l, (-330.0, 560.0 + p.body_dy * 0.0), _smooth(min(1, max(0, (t - (j - 0.05)) / 0.2))))
            hr = mix(base_r, (330.0, 560.0), _smooth(min(1, max(0, (t - (j - 0.05)) / 0.2))))
            al.target, ar.target = hl, hr
            al.rot, ar.rot = 10, -10
        else:
            # gesticulación
            g1 = Tk((j + 0.45, 0.0), (j + 0.8, 1.0))(t)
            ex_t = t
            hl = mix((-330.0, 560.0), (-345.0 + 12 * math.sin(ex_t * 3.0), 360.0 + 16 * math.sin(ex_t * 4.1)), _smooth(g1))
            hr = mix((330.0, 560.0), (345.0 + 12 * math.sin(ex_t * 3.4 + 1), 360.0 + 16 * math.sin(ex_t * 3.7)), _smooth(g1))
            al.target, ar.target = hl, hr
            al.hand = ar.hand = "open"
            al.rot, ar.rot = -16 + 10 * math.sin(t * 3), 16 + 10 * math.sin(t * 3.3)
            # "una sola parte" -> índice arriba
            one = pulse(t, N.o0 + 1.15, N.o1 + 0.1, 0.25, 0.3, 1.0, "smooth")
            if one > 0.01:
                ar.target = mix(ar.target, (335.0, 215.0), one)
                ar.hand = "point" if one > 0.5 else "open"
                ar.rot = mix(ar.rot, 8, one)
            # "desaparecen" -> mano barre y se abre
            vanish = pulse(t, N.p0 + 0.2, N.p0 + 0.85, 0.2, 0.3, 1.0, "smooth")
            if vanish > 0.01:
                al.target = mix(al.target, (-330.0 + 90 * math.sin(t * 8), 150.0), vanish)
                al.hand = "open"
                al.rot = mix(al.rot, -30 + 25 * math.sin(t * 11), vanish)
            # drama: manos en la cara durante "papá del protagonista"
            drama = pulse(t, N.mini_t0, N.mini_t1 - 0.3, 0.25, 0.25, 1.0, "smooth")
            if drama > 0.01:
                al.target = mix(al.target, (-300.0, 520.0), drama * 0.4)
                ar.target = mix(ar.target, (300.0, 520.0), drama * 0.4)
            # señala a cámara
            pt = Tk((N.a0 - 0.12, 0.0), (N.a0 + 0.2, 1.0, "back"), (10, 1.0))(t)
            if pt > 0.01:
                tgt = (-95.0 + 5 * math.sin(t * 9), 330.0 + 10 * math.sin(t * 6))
                al.target = mix(al.target, tgt, pt)
                al.hand = "point" if pt > 0.3 else al.hand
                al.hscale = mix(1.0, 1.55, pt)
                al.rot = mix(al.rot, -6 + 6 * math.sin(t * 9), pt)
                ar.target = mix(ar.target, (330.0, 520.0), pt)
                ar.hand = "fist"
                ar.rot = mix(ar.rot, -70, pt)
        al.bend = 1
        ar.bend = 1
        p.arm_l, p.arm_r = al, ar
        # ----- mundo: mesa persiste; taza salta
        hop = N.cup_hop(t)
        sp.world_mid = art.table_front_svg(shake=(6 * math.sin(t * 60) * math.exp(-(t - j) * 8)) if t >= j else 0.0) + art.table_props_svg()
        cc = (Scene1.CUP_T[0], Scene1.CUP_T[1] + hop / CS)
        sp.char_pre_arms = saucer_svg_char(Scene1.CUP_T) + cup_static_svg(cc)
        # ----- fondo
        sp.bg = "cafe" if t < j + 0.03 else "drama"
        sp.bg_t = t
        # cámara
        z = N.zoom(t)
        shx = shy = 0.0
        for t0, amp in ((j, 22), (N.a0 - 0.05, 18)):
            if t0 - 0.02 < t < t0 + 0.55:
                d = math.exp(-(t - t0) * 7)
                shx += amp * d * math.sin(t * 66)
                shy += amp * d * math.cos(t * 77)
        fy = mix(960.0, 800.0, min(1.0, max(0.0, (1.0 - z) / -0.3))) if z > 1.0 else 960.0
        sp.cam = (z, 540.0, 960.0 if z < 1 else 880.0, 0.0, shx, shy)
        # ----- FX de pantalla
        scr = ""
        a_imp = pulse(t, j - 0.02, j + 0.5, 0.05, 0.3, 1.0, "smooth")
        if a_imp > 0.01:
            scr += art.speed_lines(t, 540, 800, inner=260, alpha=0.9 * a_imp, n=80)
        a_pt = pulse(t, N.a0 - 0.05, N.a0 + 0.9, 0.1, 0.4, 1.0, "smooth")
        if a_pt > 0.01:
            scr += art.speed_lines(t, 540, 850, inner=380, color="#FFE9F6", alpha=0.7 * a_pt, n=60)
        if t > N.a0 + 0.2:
            # destellos alrededor
            for k in range(7):
                ang = k * 0.9 + t * 0.8
                rr = 400 + 30 * math.sin(t * 3 + k)
                tw = 0.5 + 0.5 * math.sin(t * 6 + k * 2)
                scr += art.star4(540 + rr * math.cos(ang), 780 + rr * math.sin(ang) * 1.2, 16 + 20 * tw, 0, "#FFF6C8", 0.5 + 0.5 * tw)
        # mini yo llorando
        ex = []
        if N.mini_t0 - 0.05 < t < N.mini_t1 + 0.4:
            popin = Tk((N.mini_t0, 0.0), (N.mini_t0 + 0.3, 1.0, "back"), (N.mini_t1 - 0.02, 1.0), (N.mini_t1 + 0.25, 0.0, "inn"))(t)
            if popin > 0.01:
                q = mini_pose(t - N.mini_t0)
                fx = art.tear_drops(0, 40, (t - N.mini_t0), n=6, spread=1.6)
                ex.append(dict(pose=q, xy=(830, 560), scale=0.36, radius=205, pop=popin, rot=6 * math.sin(t * 5), ox=0, oy=-48, fx=fx))
        sp.extras = ex
        sp.screen_post = scr
        # textos
        tx = []
        if j - 0.02 < t < j + 0.9:
            u = t - j + 0.02
            tx.append(dict(text="¡PAM!", x=540 + 8 * math.sin(t * 45), y=420, size=210, scale=Tk((0, 0.2), (0.1, 1.3, "back"), (0.3, 1.0), (0.85, 1.0), (0.92, 0.0))(u),
                           rot=-6, fill="#FFE04A", stroke="#C8102E", sw=16))
        if N.mini_t0 + 0.2 < t < N.mini_t0 + 1.3:
            u = t - N.mini_t0 - 0.2
            tx.append(dict(text="¡BUAAA!", x=800, y=290, size=92, scale=Tk((0, 0.0), (0.15, 1.2, "back"), (0.4, 1.0), (1.0, 1.0), (1.1, 0.0))(u),
                           rot=8, fill="#BFEAFF", stroke="#1B5E9C", sw=10))
        if N.a1 - 0.7 < t < N.a1 + 1.0:
            u = t - (N.a1 - 0.7)
            tx.append(dict(text="¡COMPLETO!", x=540, y=330, size=104, scale=Tk((0, 0.0), (0.18, 1.25, "back"), (0.45, 1.0), (1.5, 1.0), (1.7, 0.0))(u) * (1 + 0.04 * math.sin(t * 14)),
                           rot=-4, fill="#FFE04A", stroke="#6A1B9A", sw=14))
        sp.texts = tx
        sp.flash = 0.9 * pulse(t, j + 0.02, j + 0.07, 0.01, 0.1, 1.0, "lin")
        return sp


# ====================================================================== ESCENA 3
class Scene3(SceneBase):
    sid = 3

    def __init__(self, sd):
        super().__init__(sd)
        n, e = self.n0, self.n1
        self.s0, self.s1 = n("asique"), e("asique")
        self.m0, self.m1 = n("millo"), e("millo")
        self.f0, self.f1 = n("apoyo"), e("apoyo")
        self.r0, self.r1 = n("risa"), e("risa")
        self.wink_t = 1.05
        self.blinks = make_blinks(8, avoid=[(0.9, 1.45), (self.r0 - 0.1, 10)])
        self.t_like = self.s0 + 0.62   # "me gusta"
        self.t_share = self.s0 + 1.5    # "compartan"
        self.t_heart = self.r0 + 0.55
        self.zoom = Tk((0, 1.05), (self.wink_t - 0.1, 1.05), (self.wink_t + 0.2, 1.2, "out"), (self.s0 + 0.2, 1.08, "smooth"),
                       (self.f0 - 0.1, 1.08), (self.f0 + 0.3, 1.16, "out"), (self.f1 + 0.1, 1.16), (self.f1 + 0.4, 1.12, "out"), (10, 1.12))

    def sfx(self):
        return [("ding", self.wink_t, 0.55), ("sparkle", self.wink_t, 0.6), ("pop", self.t_like, 0.9), ("pop", self.t_share, 0.9),
                ("sparkle", self.m0 + 0.6, 0.45), ("boing", self.f0 + 0.05, 0.6), ("rimshot", self.f1 + 0.12, 0.8),
                ("mwah", self.t_heart, 0.9), ("sparkle", self.t_heart + 0.1, 0.7), ("pop", self.r1 - 0.3, 0.5), ("squeak", self.r0 + 0.1, 0.0)]

    def frame(self, t, fi):
        N = self
        p = Pose()
        sp = Spec(pose=p)
        sp.bg = "love"
        sp.bg_t = t
        p.pants = True
        # ----- expresiones
        w_tie = Tk((0, 1.0), (N.wink_t, 1.0), (N.wink_t + 0.3, 0.0))(t)
        wink = pulse(t, N.wink_t - 0.04, N.wink_t + 0.42, 0.05, 0.06, 1.0, "smooth")
        w_smug = Tk((0, 0.8), (N.s0 - 0.1, 0.7), (N.m0, 0.3), (N.m0 + 0.05, 0.0), (10, 0.0))(t)
        w_proud = Tk((0, 0), (N.m0 - 0.05, 0), (N.m0 + 0.25, 1.0, "out"), (N.f0 - 0.1, 0.9), (N.f0 + 0.15, 0.0))(t)
        w_plead = Tk((0, 0), (N.f0 - 0.1, 0), (N.f0 + 0.22, 1.0, "out"), (N.f1 + 0.05, 1.0), (N.f1 + 0.2, 0.0))(t)
        w_worry = pulse(t, N.f0 + 0.2, N.f1, 0.25, 0.2, 0.9, "smooth")
        w_joy = Tk((0, 0), (N.r0 - 0.08, 0), (N.r0 + 0.1, 1.0, "out"), (10, 1.0))(t)
        apply_expr(p, dict(smug=w_smug * (1 - w_joy), proud=w_proud, plead=w_plead, worry=w_worry, joy=w_joy))
        p.m_smile = max(p.m_smile, 0.25) if t < N.s0 else p.m_smile
        # ojos
        laugh = t >= N.r0 - 0.05
        if laugh:
            p.eye_mode_l = p.eye_mode_r = "arc"
        elif wink > 0.5:
            p.eye_mode_r = "arc"
            p.eye_l = 1.15
        if w_tie > 0.5 and t < N.wink_t - 0.05:
            p.look_x, p.look_y = 0.1, -0.1
        p.look_x += 0.0
        # boca
        p.m_open = 0.0
        N.lip.apply(p, fi, 1.0)
        if laugh:
            # carcajada: apertura al ritmo de la envolvente de la risa
            e = float(N.lip.env[max(0, min(len(N.lip.env) - 1, fi))])
            amp = 0.5 + 0.55 * min(1.0, e)
            p.m_open = amp
            p.m_width = 1.2
            p.m_round = 0.0
            p.m_teeth = 1.0
            p.m_tongue = 0.7
            p.m_smile = 0.9
        # ----- movimiento
        N.idle(p, t)
        N.talk_motion(p, fi, 1.0 if not laugh else 0.0)
        if t < N.wink_t + 0.4:
            p.head_rot += 5 * math.sin(math.pi * min(1.0, t / 0.9)) - 3
        if N.m0 + 0.2 < t < N.f0 - 0.1:
            p.head_rot += -4
            p.head_dy += -6
        if laugh:
            bob = math.sin((t - N.r0) * 2 * math.pi * 3.4)
            p.head_rot += -10 * min(1, (t - N.r0) * 3) + 3 * bob
            p.head_dy += -10 + 8 * bob
            p.body_dy += 6 * bob
            p.blush = 0.8
        p.chibi = max(pulse(t, N.f0 + 0.12, N.f1 - 0.1, 0.18, 0.2, 0.9, "back"), pulse(t, N.r0 + 0.35, N.r0 + 0.95, 0.15, 0.2, 1.0, "back"))
        p.hair_lag = -2.2 * (N.head_rot_at(t) - N.head_rot_at(t - 0.07))
        N.finish_eyes(p, t, N.blinks)
        # ----- brazos
        al, ar = Arm(), Arm(watch=True)
        al.abs_rot = ar.abs_rot = True
        # reposo: manos entrelazadas abajo / explicando
        sway = math.sin(t * 3.1)
        al.target = (-190.0 + 10 * sway, 440.0 + 10 * math.cos(t * 2.6))
        ar.target = (190.0 - 10 * sway, 440.0 + 10 * math.cos(t * 2.3))
        al.hand = ar.hand = "open"
        al.rot, ar.rot = -14 + 6 * sway, 14 - 6 * sway
        # ajustar la corbata (mano izquierda pellizca el nudo, derecha el puño)
        tie = Tk((0, 1.0), (N.wink_t - 0.05, 1.0), (N.wink_t + 0.35, 0.0))(t)
        tie_in = Tk((0, 0.0), (0.2, 1.0, "out"))(t)
        if tie > 0.01:
            tug = math.sin(t * 9) * 0.5 + 0.5
            tp = (-30.0, 468.0 + 12 * tug)
            al.target = mix(al.target, tp, tie * tie_in)
            al.hand = "tie" if tie > 0.3 else al.hand
            al.rot = mix(al.rot, 14, tie * tie_in)
            ar.target = mix(ar.target, (205.0, 470.0), tie * tie_in)
            ar.hand = "fist"
            ar.rot = mix(ar.rot, -75, tie * tie_in)
            p.tie_tug = tug * tie
        # explica "me gusta y compartan": palmas abiertas con rebote
        exp = pulse(t, N.s0, N.s1, 0.3, 0.3, 1.0, "smooth")
        if exp > 0.01:
            beat = abs(math.sin(t * 5.2))
            al.target = mix(al.target, (-335.0, 400.0 - 40 * beat), exp)
            ar.target = mix(ar.target, (335.0, 400.0 - 40 * math.sin(t * 5.2 + 1.5) ** 2), exp)
            al.rot = mix(al.rot, -22, exp)
            ar.rot = mix(ar.rot, 22, exp)
        # "yo seré millonario": mano en el pecho
        chest = pulse(t, N.m0 + 0.05, N.m1 + 0.2, 0.3, 0.3, 1.0, "smooth")
        if chest > 0.01:
            ar.target = mix(ar.target, (95.0, 470.0 + 8 * math.sin(t * 6)), chest)
            ar.hand = "open"
            ar.rot = mix(ar.rot, -30, chest)
        # súplica: manos juntas
        pray = Tk((0, 0), (N.f0 - 0.05, 0), (N.f0 + 0.3, 1.0, "back"), (N.f1 + 0.05, 1.0), (N.f1 + 0.3, 0.0))(t)
        if pray > 0.01:
            wob = 6 * math.sin(t * 14)
            al.target = mix(al.target, (-50.0 + wob, 400.0), pray)
            ar.target = mix(ar.target, (50.0 - wob, 400.0), pray)
            al.hand = ar.hand = "open"
            al.rot = mix(al.rot, 6, pray)
            ar.rot = mix(ar.rot, -6, pray)
        # corazón con los dedos
        hh = Tk((0, 0), (N.r0 + 0.3, 0), (N.r0 + 0.65, 1.0, "back"), (10, 1.0))(t)
        if hh > 0.01:
            ar.target = mix(ar.target, (215.0, 330.0 + 6 * math.sin(t * 8)), hh)
            ar.hand = "heart"
            ar.hscale = mix(1.0, 1.7, hh)
            ar.rot = mix(ar.rot, 10 + 5 * math.sin(t * 7), hh)
            al.target = mix(al.target, (-190.0, 470.0), hh)
        al.bend = ar.bend = 1
        p.arm_l, p.arm_r = al, ar
        # ----- cámara
        z = N.zoom(t)
        sp.cam = (z, 540.0, 880.0, 0.0, 0.0, 0.0)
        sp.char_xy = (CX, CY + 60)
        # ----- FX
        scr = ""
        # corazones flotando alrededor (siempre, suaves)
        r = random.Random(21)
        for i in range(10):
            ph = (t * (0.18 + 0.05 * (i % 3)) + i * 0.1) % 1.0
            x = 90 + (i * 107) % 900 + 22 * math.sin(t * 2 + i)
            y = 1500 - ph * 1450
            scr += art.heart(x, y, 0.5 + 0.25 * ((i * 7) % 3), 12 * math.sin(t * 2 + i), "#FFFFFF" if i % 2 else "#FF9EBD", 0.55 * math.sin(math.pi * ph))
        # destello del guiño
        if N.wink_t - 0.05 < t < N.wink_t + 0.6:
            u = (t - N.wink_t + 0.05) / 0.65
            zz = N.zoom(t)
            wx_, wy_ = CX + 68 * 1.17 * CS + 10, CY + 60 + 5 * CS
            ex = 540 + zz * (wx_ - 540) + 40
            ey = 960 + zz * (wy_ - 880) - 30
            scr += art.sparkle_burst(ex, ey, u, 1.3)
            scr += art.star4(ex, ey, 70 * (1 - abs(2 * u - 1)) + 10, 0, "#FFFFFF", 0.95)
        # íconos
        like_t = t - N.t_like
        if like_t > -0.01 and t < N.m0 - 0.1:
            s = Tk((0, 0.0), (0.22, 1.18, "back"), (0.4, 1.0), (1.35, 1.0), (1.55, 0.0, "inn"))(like_t)
            if s > 0.01:
                scr += art.like_icon(905, 640 + 12 * math.sin(t * 5), 1.0 * s, 10 * math.sin(t * 6) - 8)
                for k in range(5):
                    ph = (like_t * 1.5 + k / 5) % 1.0
                    scr += art.heart(905 + 90 * math.sin(k * 2.4), 560 - 230 * ph, 0.45, 0, "#FF4F7B", 1 - ph)
        share_t = t - N.t_share
        if share_t > -0.01 and t < N.m0 + 0.2:
            s = Tk((0, 0.0), (0.22, 1.18, "back"), (0.4, 1.0), (1.4, 1.0), (1.6, 0.0, "inn"))(share_t)
            if s > 0.01:
                scr += art.share_icon(175, 760 + 12 * math.sin(t * 5 + 1), 1.0 * s, -10 * math.sin(t * 6))
        # monedas al decir "millonario"
        if N.m0 - 0.05 < t < N.f0 + 0.1:
            for k in range(14):
                ph = ((t - N.m0) * 0.55 + k * 0.071) % 1.0
                x = 70 + (k * 83) % 940
                y = -60 + ph * 1700
                scr += art.coin(x, y, 0.55 + 0.2 * (k % 3), (t * 120 + k * 40) % 360 * 0.2 - 18, 0.95)
            for k in range(8):
                tw = 0.5 + 0.5 * math.sin(t * 8 + k * 1.7)
                scr += art.star4(120 + k * 120, 330 + 40 * math.sin(k + t * 2), 14 + 18 * tw, 0, "#FFF1A8", 0.4 + 0.5 * tw)
        # corazón que sale disparado
        ht = t - N.t_heart
        if ht > 0:
            u = min(1.0, ht / 0.9)
            sc = 0.4 + 6.0 * (u ** 2.2)
            xx = mix(215 * CS + CX, 540, u ** 1.5)
            yy = mix(CY + 60 + 330 * CS, 760, u ** 1.5)
            a = 1.0 if u < 0.4 else max(0.0, 1 - (u - 0.4) / 0.3)
            scr += art.heart(xx, yy, sc, -8 + 16 * u, "#FF4F7B", a)
            for k in range(8):
                ang = k * math.pi / 4 + 0.3
                dd = 80 + 380 * u
                scr += art.heart(xx + dd * math.cos(ang), yy + dd * math.sin(ang), 0.5 * (1 - u * 0.5), 20 * k, "#FFB3CC", 1 - u * 0.7)
            # lluvia final de corazones
            for k in range(9):
                ph = (ht * 0.7 + k / 9) % 1.0
                scr += art.heart(120 + k * 105, 1380 - ph * 1250, 0.7, 10 * math.sin(k + t * 3), "#FF4F7B", 0.9 * math.sin(math.pi * ph))
        # brillo "ting" en los dientes al sonreír (guiño)
        sp.screen_post = scr
        # textos
        tx = []
        if N.f1 + 0.05 < t < N.f1 + 0.95:
            u = t - N.f1 - 0.05
            tx.append(dict(text="¡JA JA JA!", x=540, y=330, size=112, scale=Tk((0, 0.0), (0.18, 1.2, "back"), (0.4, 1.0), (0.8, 1.0), (0.9, 0.0))(u),
                           rot=-5, fill="#FFFFFF", stroke="#C2185B", sw=14)) if False else None
        if N.r0 + 0.1 < t:
            u = t - N.r0 - 0.1
            bounce = 1 + 0.05 * math.sin(u * 20)
            tx.append(dict(text="JA JA JA", x=540, y=330, size=118, scale=Tk((0, 0.0), (0.2, 1.2, "back"), (0.4, 1.0))(u) * bounce, rot=-4 + 3 * math.sin(u * 9),
                           fill="#FFFFFF", stroke="#C2185B", sw=14))
        sp.texts = [x for x in tx if x]
        return sp

    def head_rot_at(self, t):
        v = 1.2 * math.sin(t * 0.9) + 0.6 * math.sin(t * 2.1 + 1)
        if t < self.wink_t + 0.4:
            v += 5 * math.sin(math.pi * min(1.0, t / 0.9)) - 3
        if t >= self.r0 - 0.05:
            v += -10 * min(1, (t - self.r0) * 3) + 3 * math.sin((t - self.r0) * 2 * math.pi * 3.4)
        return v
