"""Video único KING DRAMA: gancho + saludo + complicidad + agradecimiento + despedida."""

from __future__ import annotations

import math
import random

from . import art
from .character import Arm, Pose
from .timeline import (CS, CX, CY, EXPR, FPS, Lip, SceneBase, Spec, Tk, _smooth, apply_expr, make_blinks, mix, pulse)

# expresiones nuevas (cálidas / profesionales)
EXPR.update(
    warm=dict(m_smile=0.5, blush=0.25, brow_y_l=3, brow_y_r=3, squint_l=0.08, squint_r=0.08),
    knowing=dict(m_smile=0.4, m_smirk=0.6, brow_y_r=18, brow_arch_r=0.5, squint_l=0.25, squint_r=0.1, brow_tilt_l=-6),
    intrigue=dict(brow_y_l=16, brow_y_r=22, brow_arch_l=0.3, brow_arch_r=0.5, eye_l=0.1, eye_r=0.1, m_smile=-0.05),
    heart=dict(m_smile=0.75, blush=0.55, sparkle=0.6, brow_y_l=8, brow_y_r=8, brow_tilt_l=8, brow_tilt_r=8, squint_l=0.15, squint_r=0.15),
    hook=dict(eye_l=0.16, eye_r=0.16, brow_y_l=26, brow_y_r=26, brow_arch_l=0.6, brow_arch_r=0.6, m_smile=0.05),
)


class Film2(SceneBase):
    def __init__(self, film):
        self.sd = film
        self.N = film.names
        self.length = film.length
        self.lip = Lip(film, int(film.length * FPS) + 2)
        n = lambda k: film.names[k][0]
        e = lambda k: film.names[k][1]
        self.n, self.e = n, e
        self.blinks = make_blinks(11, total=film.length, avoid=[(0, 1.0), (e("hook") - 0.3, e("hook") + 0.1)])
        L = film.length
        # cámara
        self.zoom = Tk(
            (0, 1.5), (n("hook") + 0.5, 1.5), (n("hola") - 0.05, 1.04, "out"),
            (e("gracias"), 1.10), (n("sabemos") - 0.3, 1.04, "smooth"), (e("intriga"), 1.14),
            (n("aqui"), 1.10), (n("final") - 0.05, 1.10), (n("final") + 0.2, 1.28, "back"), (e("final") + 0.3, 1.08, "out"),
            (n("dramas"), 1.06), (e("dramas"), 1.12), (n("coment"), 1.06), (e("coment"), 1.14), (n("sigue"), 1.06), (e("sigue"), 1.12),
            (n("porEso"), 1.08), (e("familia"), 1.22), (e("familia") + 0.6, 1.0, "smooth"), (L, 1.0))
        self.fade = Tk((0, 1.0), (0.01, 0.0), (L - 0.5, 0.0), (L, 1.0))
        self.fx_t = {"pop1": n("megusta") + 0.35, "pop2": n("videos") + 0.1, "wave": e("familia") + 0.3}

    def sfx(self):
        n, e = self.n, self.e
        return [("whoosh", 0.0, 0.8), ("ding", n("hook") + 0.1, 0.5), ("whoosh", n("hola") - 0.15, 0.4),
                ("sparkle", n("gracias") + 0.9, 0.35), ("pop", n("sabemos") + 1.9, 0.0), ("whoosh", n("final") - 0.1, 0.4),
                ("ding", n("final") + 0.35, 0.45), ("whoosh", n("dramas") - 0.1, 0.35), ("sparkle", n("dramas") + 1.2, 0.4), ("pop", n("coment") + 0.6, 0.8), ("ding", n("sigue") + 0.9, 0.6), ("ding", n("sigue") + 1.2, 0.4), ("sparkle", n("porEso") + 0.3, 0.45), ("pop", self.fx_t["pop1"], 0.8),
                ("pop", self.fx_t["pop2"], 0.8), ("sparkle", e("familia") + 0.2, 0.5), ("mwah", self.fx_t["wave"] + 0.3, 0.7)]

    def frame(self, t, fi):
        N, n, e = self, self.n, self.e
        p = Pose()
        sp = Spec(pose=p)
        sp.bg = "restaurant"
        sp.bg_t = t
        sp.char_xy = (CX, CY + 20)
        # ---- expresión
        hook = Tk((0, 1.0), (e("hook") - 0.1, 1.0), (n("hola") + 0.15, 0.0))(t)
        warm = Tk((0, 0.0), (n("hola") - 0.1, 0.0), (n("hola") + 0.2, 1.0, "out"), (e("gracias"), 1.0), (n("sabemos") - 0.2, 0.2))(t)
        know = Tk((0, 0), (n("sabemos") - 0.2, 0), (n("sabemos") + 0.3, 1.0, "out"), (e("sabemos"), 0.5), (n("intriga"), 0.0))(t)
        intr = pulse(t, n("intriga") - 0.1, e("intriga") + 0.1, 0.25, 0.3, 1.0, "smooth")
        prou = Tk((0, 0), (n("aqui") - 0.1, 0), (n("aqui") + 0.3, 1.0, "out"), (e("final") + 0.8, 1.0), (n("dramas") + 0.3, 0.6), (e("sigue"), 0.6), (n("porEso") - 0.2, 0.0))(t)
        hrt = Tk((0, 0), (n("porEso") - 0.2, 0), (n("porEso") + 0.35, 1.0, "out"), (10 ** 3, 1.0))(t)
        warm_end = Tk((0, 0), (e("familia") - 0.8, 0), (e("familia"), 0.7))(t)
        apply_expr(p, dict(hook=hook, warm=warm * (1 - hrt), knowing=know, intrigue=intr, proud=prou * 0.6, heart=hrt, ))
        p.m_smile = max(p.m_smile, 0.12)
        # miradas con micro-sacadas
        look = [0.0, 0.0]
        look[0] += 0.07 * math.sin(t * 1.9) + 0.05 * math.sin(t * 4.3 + 1)
        look[1] += 0.05 * math.sin(t * 1.4 + 2)
        sideways = pulse(t, n("intriga") + 0.1, e("intriga"), 0.3, 0.3, 1.0, "smooth")
        look[0] += -0.55 * sideways
        look[1] += -0.35 * sideways
        p.look_x, p.look_y = look
        # boca
        p.m_open = 0.0
        N.lip.apply(p, fi, 1.0)
        # ---- movimiento natural
        N.idle(p, t, 1.0)
        N.talk_motion(p, fi, 1.0)
        p.head_rot += 2.5 * math.sin(t * 0.55) * (1 - hook)
        if t < e("hook"):
            p.head_dy += 14 * hook  # se inclina hacia la cámara
            p.head_rot += -3
        p.hair_lag = -2.2 * (N.head_rot_at(t) - N.head_rot_at(t - 0.07))
        N.finish_eyes(p, t, N.blinks)
        # ---- brazos
        al, ar = Arm(), Arm(watch=True)
        al.abs_rot = ar.abs_rot = True
        sway = math.sin(t * 1.7)
        al.target = (-185.0 + 6 * sway, 448.0 + 5 * math.cos(t * 1.3))
        ar.target = (185.0 - 6 * sway, 448.0 + 5 * math.cos(t * 1.1))
        al.hand = ar.hand = "open"
        al.rot, ar.rot = -14 + 4 * sway, 14 - 4 * sway
        # gancho: palma tipo "alto"
        stop = Tk((0, 1.0), (e("hook") - 0.05, 1.0), (n("hola") - 0.1, 0.0))(t)
        if stop > 0.01:
            ar.target = mix(ar.target, (255.0, 345.0), stop)
            ar.hscale = mix(1.0, 1.5, stop)
            ar.rot = mix(ar.rot, 4, stop)
        # saludo
        wave = pulse(t, n("hola") - 0.05, e("hola") - 0.05, 0.3, 0.35, 1.0, "smooth")
        if wave > 0.01:
            ar.target = mix(ar.target, (310.0, 205.0 + 6 * math.sin(t * 8)), wave)
            ar.rot = mix(ar.rot, 8 + 16 * math.sin(t * 11), wave)
        # agradecimiento: palmas abiertas al pecho
        gr = pulse(t, n("hoy") + 0.1, e("gracias"), 0.4, 0.4, 1.0, "smooth")
        if gr > 0.01:
            b = 8 * math.sin(t * 3.4)
            al.target = mix(al.target, (-120.0, 440.0 + b), gr)
            ar.target = mix(ar.target, (120.0, 440.0 - b), gr)
            al.rot = mix(al.rot, -28, gr)
            ar.rot = mix(ar.rot, 28, gr)
        # complicidad: índice arriba en "primera parte"
        one = pulse(t, n("sabemos") + 1.4, e("sabemos") + 0.1, 0.3, 0.3, 1.0, "smooth")
        if one > 0.01:
            ar.target = mix(ar.target, (335.0, 220.0), one)
            ar.hand = "point" if one > 0.5 else "open"
            ar.rot = mix(ar.rot, 8, one)
            al.target = mix(al.target, (-250.0, 420.0), one)
        # "intriga": manos hacia arriba, encogimiento
        shr = pulse(t, n("intriga") - 0.1, e("intriga") + 0.1, 0.3, 0.3, 1.0, "smooth")
        if shr > 0.01:
            al.target = mix(al.target, (-340.0, 400.0 - 12 * math.sin(t * 5)), shr)
            ar.target = mix(ar.target, (340.0, 400.0 - 12 * math.sin(t * 5 + 1)), shr)
            al.rot = mix(al.rot, -24, shr)
            ar.rot = mix(ar.rot, 24, shr)
        # "todos los capítulos": brazos abiertos
        op = pulse(t, n("aqui") + 0.1, e("aqui") + 0.1, 0.35, 0.3, 1.0, "smooth")
        if op > 0.01:
            bn = 10 * abs(math.sin(t * 3.2))
            al.target = mix(al.target, (-345.0, 380.0 - bn), op)
            ar.target = mix(ar.target, (345.0, 380.0 - bn), op)
            al.rot = mix(al.rot, -30, op)
            ar.rot = mix(ar.rot, 30, op)
        # "dramas nuevos": presenta con ambas manos, ritmo alterno
        dr = pulse(t, n("dramas") + 0.05, e("dramas") + 0.05, 0.35, 0.35, 1.0, "smooth")
        if dr > 0.01:
            w_ = 16 * math.sin(t * 4.2)
            al.target = mix(al.target, (-300.0, 405.0 + w_), dr)
            ar.target = mix(ar.target, (300.0, 405.0 - w_), dr)
            al.rot = mix(al.rot, -26, dr)
            ar.rot = mix(ar.rot, 26, dr)
        # "comentarios": señala el globo de comentarios (derecha)
        cm = pulse(t, n("coment") + 0.3, e("coment") - 0.2, 0.3, 0.35, 1.0, "back")
        if cm > 0.01:
            ar.target = mix(ar.target, (338.0, 330.0 + 6 * math.sin(t * 6)), cm)
            ar.hand = "point" if cm > 0.4 else ar.hand
            ar.rot = mix(ar.rot, 10, cm)
            ar.hscale = mix(1.0, 1.35, cm)
        # "seguir la página / notificaciones": señala la campana (izquierda)
        sg = pulse(t, n("sigue") + 0.2, e("sigue") - 0.2, 0.3, 0.35, 1.0, "back")
        if sg > 0.01:
            al.target = mix(al.target, (-338.0, 330.0 + 6 * math.sin(t * 6)), sg)
            al.hand = "point" if sg > 0.4 else al.hand
            al.rot = mix(al.rot, -10, sg)
            al.hscale = mix(1.0, 1.35, sg)
        # "hasta el final": señala a la cámara
        pt = pulse(t, n("final") - 0.1, e("final") + 0.7, 0.25, 0.4, 1.0, "back")
        if pt > 0.01:
            al.target = mix(al.target, (-100.0, 335.0 + 8 * math.sin(t * 8)), pt)
            al.hand = "point" if pt > 0.3 else al.hand
            al.hscale = mix(1.0, 1.55, pt)
            al.rot = mix(al.rot, -6 + 5 * math.sin(t * 8), pt)
        # mano en el corazón
        hh = Tk((0, 0), (n("porEso") - 0.25, 0), (n("porEso") + 0.15, 1.0, "out"), (e("familia") - 0.1, 1.0), (e("familia") + 0.25, 0.0, "smooth"))(t)
        if hh > 0.01:
            ar.target = mix(ar.target, (112.0, 455.0 + 5 * math.sin(t * 1.8)), hh)
            ar.hand = "open"
            ar.rot = mix(ar.rot, -38, hh)
            al.target = mix(al.target, (-185.0, 455.0), hh)
            al.hand = "open"
        # despedida
        bye = Tk((0, 0), (e("familia") + 0.1, 0), (e("familia") + 0.5, 1.0, "out"))(t)
        if bye > 0.01:
            ar.target = mix(ar.target, (312.0, 205.0 + 7 * math.sin(t * 7.5)), bye)
            ar.hand = "open"
            ar.rot = mix(ar.rot, 6 + 17 * math.sin(t * 10), bye)
            ar.hscale = 1.0
            al.target = mix(al.target, (-185.0, 448.0), bye)
        al.bend = ar.bend = 1
        p.arm_l, p.arm_r = al, ar
        # ---- mundo
        sp.world_mid = art.table_cloth_svg()
        z = N.zoom(t)
        fy = 800.0 if z > 1.3 else 880.0
        dx, dy = 4 * math.sin(t * 0.5), 3 * math.sin(t * 0.37)
        sp.cam = (z, 540.0 + dx, fy + dy, 0.4 * math.sin(t * 0.3), 0.0, 0.0)
        # ---- efectos de pantalla
        scr = ""
        # polvo dorado flotante (ambiente)
        rr = random.Random(33)
        for i in range(26):
            ph = (t * (0.03 + 0.02 * (i % 5)) + rr.random()) % 1.0
            x = rr.uniform(0, 1080) + 24 * math.sin(t * 0.8 + i)
            y = 1500 - ph * 1500
            sz = 2.0 + rr.random() * 4
            tw = 0.5 + 0.5 * math.sin(t * 2 + i)
            scr += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{sz:.1f}" fill="#FFE7A8" opacity="{0.22 + 0.3 * tw:.2f}"/>'
        # gancho: líneas de enfoque + signo de exclamación
        a_h = Tk((0, 0.0), (0.05, 1.0), (n("hook") + 0.7, 0.8), (n("hola") - 0.1, 0.0))(t)
        if a_h > 0.01:
            scr += art.vignette(0.45 * a_h, "#3A0A1E")
            scr += art.speed_lines(t, 540, 800, inner=420, color="#FFF2D8", alpha=0.55 * a_h, n=56, width_deg=1.2)
            u = min(1.0, t / 0.2)
            s_ = Tk((0, 0.0), (0.2, 1.2, "back"), (0.35, 1.0), (n("hola") - 0.1, 1.0), (n("hola") + 0.1, 0.0))(t)
            scr += (f'<g transform="translate(870,430) rotate(10) scale({s_:.2f})"><circle r="70" fill="#FFD54A" stroke="#fff" stroke-width="8"/>'
                    '<rect x="-9" y="-40" width="18" height="52" rx="8" fill="#C8102E"/><circle cy="32" r="10" fill="#C8102E"/></g>')
        # corazones suaves en el agradecimiento
        gh = pulse(t, n("gracias") + 0.5, e("gracias"), 0.3, 0.4, 1.0, "smooth")
        if gh > 0.01:
            for k in range(6):
                ph = ((t - n("gracias")) * 0.6 + k / 6) % 1.0
                scr += art.heart(150 + k * 160 + 20 * math.sin(t * 2 + k), 1300 - ph * 700, 0.55, 8 * math.sin(t * 2 + k), "#FF8FB0", gh * math.sin(math.pi * ph) * 0.9)
        # destellos al señalar
        if n("final") < t < e("final") + 0.9:
            u = (t - n("final")) / (e("final") + 0.9 - n("final"))
            for k in range(6):
                ang = k * 1.05 + t
                scr += art.star4(540 + 380 * math.cos(ang), 820 + 430 * math.sin(ang), 18 + 14 * math.sin(t * 6 + k), 0, "#FFF6C8", 0.8 * (1 - u * 0.5))
        # íconos me gusta / compartir
        t1 = t - N.fx_t["pop1"]
        if t1 > -0.01:
            s_ = Tk((0, 0.0), (0.22, 1.18, "back"), (0.4, 1.0), (2.6, 1.0), (2.85, 0.0, "inn"))(t1)
            if s_ > 0.01:
                scr += art.like_icon(900, 650 + 10 * math.sin(t * 4), s_, 8 * math.sin(t * 5) - 6)
                for k in range(4):
                    ph = (t1 * 1.3 + k / 4) % 1.0
                    scr += art.heart(900 + 80 * math.sin(k * 2.4), 570 - 220 * ph, 0.4, 0, "#FF4F7B", 1 - ph)
        t2 = t - N.fx_t["pop2"]
        if t2 > -0.01:
            s_ = Tk((0, 0.0), (0.22, 1.18, "back"), (0.4, 1.0), (2.6, 1.0), (2.85, 0.0, "inn"))(t2)
            if s_ > 0.01:
                scr += art.share_icon(180, 760 + 10 * math.sin(t * 4 + 1), s_, -8 * math.sin(t * 5))
        # globo de comentarios
        tc = t - (n("coment") + 0.5)
        if -0.01 < tc < 3.6:
            s_ = Tk((0, 0.0), (0.22, 1.18, "back"), (0.4, 1.0), (2.9, 1.0), (3.15, 0.0, "inn"))(tc)
            if s_ > 0.01:
                scr += (f'<g transform="translate(900,{640 + 10 * math.sin(t * 4):.1f}) rotate({5 * math.sin(t * 3):.1f}) scale({s_:.2f})">'
                        '<path d="M-78,-52 h156 a28,28 0 0 1 28,28 v62 a28,28 0 0 1 -28,28 h-70 l-34,40 v-40 h-52 a28,28 0 0 1 -28,-28 v-62 a28,28 0 0 1 28,-28z" fill="#fff" stroke="#2D6CDF" stroke-width="9"/>'
                        '<circle cx="-42" cy="6" r="10" fill="#2D6CDF"/><circle cx="0" cy="6" r="10" fill="#2D6CDF"/><circle cx="42" cy="6" r="10" fill="#2D6CDF"/></g>')
        # campana de notificaciones
        tb = t - (n("sigue") + 0.45)
        if -0.01 < tb < 4.2:
            s_ = Tk((0, 0.0), (0.22, 1.18, "back"), (0.4, 1.0), (3.5, 1.0), (3.75, 0.0, "inn"))(tb)
            if s_ > 0.01:
                ring = 18 * math.sin(tb * 14) * max(0.0, math.exp(-((tb - 1.1) % 1.6) * 1.2)) if tb > 0.8 else 0.0
                scr += (f'<g transform="translate(180,{690 + 8 * math.sin(t * 4):.1f}) rotate({ring:.1f}) scale({s_:.2f})">'
                        '<path d="M0,-70 c-46,0 -66,36 -66,78 v34 l-20,24 h172 l-20,-24 v-34 c0,-42 -20,-78 -66,-78z" fill="#FFC83D" stroke="#fff" stroke-width="8"/>'
                        '<circle cy="76" r="17" fill="#FFC83D" stroke="#fff" stroke-width="6"/>'
                        '<circle cx="58" cy="-54" r="22" fill="#E5214B" stroke="#fff" stroke-width="5"/></g>')
        # sparkle en corazón
        if n("porEso") + 0.1 < t < e("familia"):
            for k in range(5):
                tw = 0.5 + 0.5 * math.sin(t * 4 + k * 1.9)
                scr += art.star4(300 + k * 120, 760 + 30 * math.sin(k * 2 + t), 10 + 14 * tw, 0, "#FFE7F0", 0.3 + 0.5 * tw)
        # despedida: corazones ascendentes
        if t > e("familia") + 0.2:
            u = t - e("familia") - 0.2
            for k in range(14):
                ph = (u * 0.45 + k / 14) % 1.0
                scr += art.heart(80 + (k * 79) % 920 + 18 * math.sin(t * 2 + k), 1400 - ph * 1250, 0.45 + 0.35 * ((k * 5) % 3) / 2,
                                 10 * math.sin(t * 2 + k), "#FF6F9C" if k % 2 else "#FFFFFF", 0.85 * math.sin(math.pi * ph) * min(1, u * 1.5))
        sp.screen_post = scr
        tx = []
        if t > e("familia") + 0.35:
            u = t - e("familia") - 0.35
            tx.append(dict(text="¡GRACIAS, FAMILIA!", x=540, y=300, size=84, scale=Tk((0, 0.0), (0.3, 1.12, "back"), (0.5, 1.0))(u) * (1 + 0.012 * math.sin(u * 5)),
                           rot=-2, fill="#FFFFFF", stroke="#B3225A", sw=12))
        sp.texts = tx
        sp.fade = N.fade(t) if t > self.length - 0.55 else 0.0
        return sp

    def head_rot_at(self, t):
        return (1.2 * math.sin(t * 0.9) + 0.6 * math.sin(t * 2.1 + 1) + 2.5 * math.sin(t * 0.55))
