"""Reparto: diseños fijos de cada personaje (siempre los mismos colores, ropa y proporciones)."""
import math
import random
from gfx import hexc, smooth, ell, shade_c, mix
from rig import Rig, OUT

H = hexc


def mirror(half):
    """half: puntos del lado derecho, de arriba hacia abajo -> polígono simétrico."""
    return [(-x, y) for x, y in reversed(half)] + list(half)


def sym_poly(half):
    left = [(-x, y) for x, y in reversed(half)]
    return left + list(half)


# ================================================================= LOBO
WOLF = dict(
    fur=H("#7b828c"), dark=H("#454b54"), light=H("#aab0b9"), muz=H("#d9dce1"), nose=H("#101114"),
    line=H("#14161b"), suit=H("#16171c"), suit2=H("#2c2e37"), shirt=H("#eceef2"), tie=H("#a3121e"),
)


def wolf_head(rig):
    c = WOLF
    p = rig.P(640, 680, -320, -410)
    line = c["line"]
    # mechón de pelo del cuello / pecho (detrás)
    # cráneo
    half = [(0, -178), (62, -170), (118, -140), (156, -85), (168, -20), (160, 40), (134, 92), (96, 138), (52, 176), (0, 190)]
    sk = sym_poly(half)
    m = p.shape(smooth(sk, True, 8), grad=(shade_c(c["fur"], 0.85), shade_c(c["fur"], 1.12), 90), outline=line, ow=4)
    # mechones de las mejillas (puntas)
    for sx in (-1, 1):
        cheek = [(sx*150, 10), (sx*205, 30), (sx*172, 52), (sx*212, 88), (sx*164, 98), (sx*190, 140), (sx*120, 120), (sx*130, 40)]
        p.shape(cheek, grad=(c["fur"], c["light"], 90), outline=line, ow=3.5)
    p.shape(smooth(sk, True, 8), grad=(shade_c(c["fur"], 0.85), shade_c(c["fur"], 1.1), 90), outline=line, ow=4)
    # sombras superiores y laterales
    p.shade(m, [(-190, -200), (190, -200), (190, -110), (-190, -110)], c["dark"], 0.55, 22)
    for sx in (-1, 1):
        p.shade(m, [(sx*120, -60), (sx*200, -60), (sx*200, 140), (sx*120, 140)], c["dark"], 0.45, 20)
    # antifaz oscuro alrededor de los ojos
    for sx in (-1, 1):
        p.shape(ell(sx*64, -40, 50, 30, rot=sx*-0.35), fill=shade_c(c["dark"], 0.9, ) if False else c["dark"], alpha=0.55, blur=7)
    # hocico claro
    muz = [(-26, -60), (26, -60), (52, -20), (62, 36), (56, 100), (44, 150), (22, 180), (0, 188), (-22, 180), (-44, 150), (-56, 100), (-62, 36), (-52, -20)]
    mm = p.shape(smooth(muz, True, 8), grad=(shade_c(c["muz"], 0.92), shade_c(c["muz"], 1.05), 90), outline=None)
    p.shade(mm, [(-100, -80), (-48, -80), (-52, 180), (-100, 180)], c["fur"], 0.35, 14)
    p.shade(mm, [(48, -80), (100, -80), (100, 180), (52, 180)], c["fur"], 0.3, 14)
    # nariz
    nose = smooth([(-32, 36), (0, 30), (32, 36), (26, 60), (0, 78), (-26, 60)], True, 8)
    p.shape(nose, grad=(H("#2b2d33"), c["nose"], 90), outline=line, ow=3)
    p.ellipse(-10, 44, 9, 4, fill=(255, 255, 255, 120))
    p.stroke([(0, 76), (0, 108)], line, 3)
    # bigotes (puntos)
    for sx in (-1, 1):
        for i, (x, y) in enumerate([(30, 95), (40, 106), (24, 108), (46, 90)]):
            p.ellipse(sx*x, y, 2.2, 2.2, fill=H("#4a4f58"))
    # mandíbula inferior contorno
    p.stroke(smooth([(-44, 150), (-22, 178), (0, 186), (22, 178), (44, 150)], False, 8), line, 3)
    return dict(base=p.finish(), box=(-320, -410, 320, 270))


def wolf_ears(rig):
    c = WOLF
    out = {}
    for side in (-1, 1):
        p = rig.P(200, 330, -100, -300)
        outer = [(-46, 24), (-58, -90), (-20, -210), (8, -270), (46, -150), (72, -40), (62, 24)]
        m = p.shape(smooth(outer, True, 6), grad=(c["light"], c["fur"], 90), outline=c["line"], ow=4)
        inner = [(-18, 10), (-24, -80), (4, -190), (34, -90), (42, -10)]
        p.shape(smooth(inner, True, 6), grad=(H("#7a5b62"), H("#2f2528"), 90), outline=None)
        p.shade(m, [(30, -280), (100, -280), (100, 30), (30, 30)], c["dark"], 0.5, 8)
        img = p.finish()
        if side == -1:
            img = img.transpose(0)  # FLIP_LEFT_RIGHT
        from rig import Spr
        pv = ((0 - p.ox) * rig.sc, (0 - p.oy) * rig.sc)
        if side == -1:
            pv = (img.width - pv[0], pv[1])
        out[side] = (Spr(img, pv), (side * 100, -130))
    return out


def wolf_torso(rig):
    c = WOLF
    p = rig.P(720, 820, -360, 100)
    line = c["line"]
    # cuello / pelaje
    ruff = [(-95, 120), (-118, 190), (-190, 235), (-90, 250), (0, 262), (90, 250), (190, 235), (118, 190), (95, 120)]
    p.shape(ruff, grad=(c["fur"], c["light"], 90), outline=line, ow=4)
    # saco
    body = [(-120, 218), (-220, 238), (-252, 300), (-236, 470), (-214, 650), (-200, 800), (-170, 900), (170, 900), (200, 800), (214, 650), (236, 470), (252, 300), (220, 238), (120, 218)]
    m = p.shape(smooth(body, True, 6), grad=(c["suit2"], c["suit"], 90), outline=line, ow=4)
    p.shade(m, [(-270, 600), (270, 600), (270, 920), (-270, 920)], (0, 0, 0, 255), 0.45, 30)
    # camisa
    shirt = [(-68, 214), (68, 214), (46, 400), (36, 560), (0, 590), (-36, 560), (-46, 400)]
    ms = p.shape(shirt, grad=(c["shirt"], shade_c(c["shirt"], 0.82), 90), outline=line, ow=3)
    p.shade(ms, [(-70, 214), (-20, 214), (-30, 600), (-70, 600)], H("#9aa0ad"), 0.35, 10)
    # cuello de camisa
    p.shape([(-72, 205), (-12, 232), (-30, 270), (-84, 230)], fill=c["shirt"], outline=line, ow=3)
    p.shape([(72, 205), (12, 232), (30, 270), (84, 230)], fill=c["shirt"], outline=line, ow=3)
    # corbata
    p.shape([(-17, 238), (17, 238), (22, 264), (-22, 264)], fill=c["tie"], outline=line, ow=3)
    tie = [(-22, 264), (22, 264), (34, 520), (0, 560), (-34, 520)]
    mt = p.shape(tie, grad=(shade_c(c["tie"], 1.25), shade_c(c["tie"], 0.7), 90), outline=line, ow=3)
    p.shade(mt, [(0, 264), (40, 264), (40, 570), (0, 570)], H("#4a0810"), 0.45, 6)
    # solapas
    for sx in (-1, 1):
        lap = [(sx*66, 214), (sx*124, 238), (sx*98, 330), (sx*118, 360), (sx*52, 520), (sx*44, 420), (sx*44, 300)]
        ml = p.shape(lap, grad=(c["suit2"], c["suit"], 90), outline=line, ow=3.5)
        p.stroke([(sx*66, 214), (sx*124, 238), (sx*98, 330)], H("#4a4d58"), 2.5)
    # pañuelo del bolsillo
    p.shape([(112, 400), (170, 396), (168, 422), (116, 428)], fill=c["shirt"], outline=line, ow=2.5)
    p.shape([(124, 396), (136, 372), (148, 396)], fill=c["shirt"], outline=line, ow=2)
    # botón
    p.ellipse(60, 560, 7, 7, fill=H("#0b0b0e"))
    p.stroke([(-200, 780), (-160, 880)], H("#07070a"), 4)
    return rig.spr(p, (0, 780)), (0, 780)


# ================================================================= CONEJO
RAB = dict(
    fur=H("#b3703a"), mid=H("#c98648"), light=H("#eac195"), dark=H("#7d4a24"), inner=H("#e79c8e"),
    line=H("#2b1810"), sweater=H("#1d2754"), sweater2=H("#2f3d7a"), pants=H("#b9a07a"),
)


def rabbit_head(rig):
    c = RAB
    p = rig.P(560, 520, -280, -250)
    line = c["line"]
    half = [(0, -150), (76, -144), (130, -104), (156, -36), (152, 36), (126, 98), (76, 144), (0, 160)]
    sk = sym_poly(half)
    m = p.shape(smooth(sk, True, 8), grad=(c["mid"], c["fur"], 90), outline=line, ow=4)
    p.shade(m, [(-200, -200), (200, -200), (200, -100), (-200, -100)], c["dark"], 0.35, 22)
    for sx in (-1, 1):
        p.shade(m, [(sx*120, -80), (sx*200, -80), (sx*200, 160), (sx*120, 160)], c["dark"], 0.3, 18)
        # mechones de mejilla
        p.shape([(sx*140, 40), (sx*186, 56), (sx*160, 72), (sx*190, 96), (sx*140, 100)], fill=c["mid"], outline=line, ow=3)
    p.shape(smooth(sk, True, 8), fill=(0, 0, 0, 0))
    # hocico claro
    mz = [(-26, 8), (26, 8), (58, 40), (64, 84), (40, 122), (0, 134), (-40, 122), (-64, 84), (-58, 40)]
    mm = p.shape(smooth(mz, True, 8), grad=(c["light"], shade_c(c["light"], 0.92), 90))
    # antifaz claro bajo los ojos
    for sx in (-1, 1):
        p.shape(ell(sx*62, -8, 52, 44, rot=sx*0.2), fill=c["light"], alpha=0.28, blur=6)
    # nariz
    p.shape(smooth([(-17, 24), (17, 24), (13, 40), (0, 48), (-13, 40)], True, 6), grad=(H("#f0a0a0"), H("#c76a6e"), 90), outline=line, ow=2.5)
    p.stroke([(0, 46), (0, 66)], line, 2.5)
    # bigotes
    for sx in (-1, 1):
        for dy, ex, ey in ((-3, 118, -16), (8, 124, 8), (18, 114, 28)):
            p.stroke(smooth([(sx*40, 64 + dy), (sx*80, 62 + dy*0.5), (sx*ex, 64 + ey)], False, 6), H("#f3e8d6"), 1.8, alpha=0.9)
        for i in range(3):
            p.ellipse(sx*(22 + i*8), 66 + (i % 2)*6, 1.8, 1.8, fill=H("#6a4a38"))
    return dict(base=p.finish(), box=(-280, -250, 280, 270))


def rabbit_ears(rig):
    from rig import Spr
    c = RAB
    out = {}
    for side in (-1, 1):
        p = rig.P(240, 480, -120, -440)
        outer = [(-40, 20), (-44, -120), (-28, -260), (4, -380), (36, -270), (48, -130), (46, 20)]
        m = p.shape(smooth(outer, True, 6), grad=(c["mid"], c["fur"], 90), outline=c["line"], ow=4)
        inner = [(-20, 4), (-22, -110), (-8, -240), (6, -330), (20, -240), (26, -110), (26, 4)]
        mi = p.shape(smooth(inner, True, 6), grad=(H("#f3b5a8"), c["inner"], 90))
        p.stroke(smooth(inner, True, 6) + [smooth(inner, True, 6)[0]], H("#a8564f"), 2.2, alpha=0.6)
        p.shade(m, [(24, -400), (100, -400), (100, 40), (24, 40)], c["dark"], 0.45, 8)
        img = p.finish()
        pv = ((0 - p.ox) * rig.sc, (0 - p.oy) * rig.sc)
        if side == -1:
            img = img.transpose(0)
            pv = (img.width - pv[0], pv[1])
        out[side] = (Spr(img, pv), (side * 62, -120))
    return out


def rabbit_torso(rig):
    c = RAB
    p = rig.P(600, 760, -300, 90)
    line = c["line"]
    p.shape([(-62, 100), (62, 100), (74, 200), (-74, 200)], grad=(c["mid"], c["fur"], 90), outline=line, ow=4)   # cuello
    body = [(-90, 170), (-160, 190), (-182, 250), (-170, 420), (-160, 560), (-172, 640), (-150, 760), (150, 760), (172, 640), (160, 560), (170, 420), (182, 250), (160, 190), (90, 170)]
    m = p.shape(smooth(body, True, 6), grad=(c["sweater2"], c["sweater"], 90), outline=line, ow=4)
    # pantalón por debajo
    pants = [(-150, 600), (150, 600), (160, 760), (-160, 760)]
    p.shape(pants, grad=(shade_c(c["pants"], 1.05), shade_c(c["pants"], 0.82), 90), outline=line, ow=4)
    # re-dibujar borde inferior del suéter (cintura acanalada)
    p.shape([(-166, 570), (166, 570), (162, 612), (-162, 612)], fill=shade_c(c["sweater"], 0.9), outline=line, ow=3.5)
    for i in range(-7, 8):
        p.stroke([(i*22, 574), (i*22, 608)], H("#141b3a"), 2)
    p.shade(m, [(-190, 460), (190, 460), (190, 580), (-190, 580)], (0, 0, 0, 255), 0.25, 16)
    p.shade(m, [(60, 180), (200, 180), (200, 600), (60, 600)], H("#0c1030"), 0.35, 24)
    # cuello de camisa a cuadros
    for sx in (-1, 1):
        col = [(sx*8, 160), (sx*92, 168), (sx*104, 214), (sx*30, 228), (sx*6, 190)]
        mc = p.shape(col, fill=H("#c7c9d6"), outline=line, ow=3)
        def plaid(sx=sx):
            for k in range(-4, 8):
                p.stroke([(sx*(10 + k*16), 150), (sx*(10 + k*16 + 40), 240)], H("#7479a0"), 3.2, alpha=0.8)
                p.stroke([(sx*(0), 160 + k*14), (sx*(130), 160 + k*14 + 30)], H("#7479a0"), 3.2, alpha=0.7)
        p.clipped(mc, plaid)
    p.shape(smooth([(-72, 170), (0, 214), (72, 170), (50, 150), (-50, 150)], True, 6), fill=(0, 0, 0, 0))
    return rig.spr(p, (0, 600)), (0, 600)


# ================================================================= HUMANOS
def human_head(spec_extra):
    def f(rig):
        s = rig.sp
        sk, sk2 = s["skin"], shade_c(s["skin"], 0.8)
        line = s.get("line", H("#2a1a12"))
        p = rig.P(520, 520, -260, -260)
        fw = s.get("face_w", 1.0)
        half = [(0, -135), (66*fw, -126), (100*fw, -76), (108*fw, -4), (98*fw, 66), (66*fw, 122), (0, 146)]
        hair_back = s.get("hair_back")
        if hair_back:
            hair_back(p, s)
        # orejas
        for sx in (-1, 1):
            p.shape(ell(sx*108*fw, 6, 17, 28), grad=(shade_c(sk, 1.05), sk2, 90), outline=line, ow=3.5)
        m = p.shape(smooth(sym_poly(half), True, 8), grad=(shade_c(sk, 1.08), shade_c(sk, 0.88), 90), outline=line, ow=4)
        for sx in (-1, 1):
            p.shade(m, [(sx*70*fw, -80), (sx*140*fw, -80), (sx*140*fw, 160), (sx*70*fw, 160)], sk2, 0.5, 16)
            p.shade(m, [(sx*40, 98), (sx*70*fw, 98), (sx*70*fw, 150), (sx*40, 150)], sk2, 0.25, 10)
            # mejillas
            p.ellipse(sx*60*fw, 46, 24, 15, fill=H("#d9776a"), alpha=0.28, blur=6)
        # nariz
        nz = s.get("nose_w", 1.0)
        p.shape(smooth([(-9*nz, -10), (9*nz, -10), (24*nz, 40), (16*nz, 56), (0, 58), (-16*nz, 56), (-24*nz, 40)], True, 6), grad=(shade_c(sk, 1.06), shade_c(sk, 0.86), 90), outline=line, ow=2.8)
        p.shade(m, [(0, -10), (40*nz, -10), (40*nz, 64), (0, 64)], sk2, 0.35, 5)
        p.ellipse(-8*nz, 52, 4.5, 3.2, fill=shade_c(sk, 0.45)); p.ellipse(8*nz, 52, 4.5, 3.2, fill=shade_c(sk, 0.45))
        if s.get("stubble"):
            lower = smooth([(-98*fw, 40), (-66*fw, 122), (0, 146), (66*fw, 122), (98*fw, 40), (60*fw, 76), (0, 88), (-60*fw, 76)], True, 6)
            p.shape(lower, fill=H("#30261f"), alpha=0.45, blur=3)
        if s.get("wrinkles"):
            for sx in (-1, 1):
                p.stroke(smooth([(sx*30, 62), (sx*46, 90), (sx*42, 112)], False, 6), sk2, 2.2)
        return dict(base=p.finish(), box=(-260, -260, 260, 260))
    return f


def hair_extra_front(style, col, extra=None):
    def f(rig):
        s = rig.sp
        fw = s.get("face_w", 1.0)
        p = rig.P(520, 380, -260, -250)
        line = H("#1d130e")
        hc = col
        if style == "short":
            pts = [(-112*fw, -30), (-118*fw, -96), (-70*fw, -150), (0, -166), (70*fw, -150), (118*fw, -96), (112*fw, -30), (88*fw, -80), (30, -112), (-40, -104), (-88*fw, -70)]
            p.shape(smooth(pts, True, 6), grad=(shade_c(hc, 1.25), shade_c(hc, 0.8), 90), outline=line, ow=3.5)
        elif style == "wavy":
            pts = [(-118*fw, -20), (-132*fw, -100), (-80*fw, -170), (0, -190), (80*fw, -176), (136*fw, -100), (118*fw, -20), (96*fw, -70), (60, -104), (10, -90), (-50, -112), (-96*fw, -64)]
            p.shape(smooth(pts, True, 6), grad=(shade_c(hc, 1.3), shade_c(hc, 0.8), 90), outline=line, ow=3.5)
        elif style == "messy":
            pts = [(-116*fw, -10), (-130*fw, -110), (-70*fw, -168), (-30, -198), (10, -170), (50, -204), (92*fw, -160), (134*fw, -100), (116*fw, -16), (90*fw, -64), (40, -90), (-10, -80), (-60, -100), (-92*fw, -60)]
            p.shape(pts, grad=(shade_c(hc, 1.25), shade_c(hc, 0.8), 90), outline=line, ow=3.5)
        elif style == "curly":
            for cx, cy, r in [(-100, -80, 46), (-60, -130, 50), (0, -150, 54), (60, -130, 50), (100, -80, 46), (-112, -20, 36), (112, -20, 36), (-30, -108, 34), (30, -108, 34)]:
                p.ellipse(cx*fw, cy, r, r, grad=(shade_c(hc, 1.3), shade_c(hc, 0.75), 90), outline=line, ow=3)
        elif style == "cap":
            crown = [(-124*fw, -60), (-120*fw, -130), (-60*fw, -176), (40, -186), (110*fw, -150), (124*fw, -70)]
            p.shape(smooth(crown, True, 6), grad=(shade_c(hc, 1.2), shade_c(hc, 0.8), 90), outline=line, ow=3.5)
            p.shape(smooth([(-128*fw, -62), (-70, -48), (70, -48), (128*fw, -62), (146*fw, -40), (60, -26), (-60, -26), (-146*fw, -40)], True, 6), grad=(shade_c(hc, 1.1), shade_c(hc, 0.65), 90), outline=line, ow=3.5)
            if extra:
                extra(p, s)
        elif style == "bald_ring":
            pts = [(-108*fw, -20), (-122*fw, -50), (-100, -72), (-100, -30)]
            p.shape(pts, fill=hc, outline=line, ow=2.5)
            p.shape([(108*fw, -20), (122*fw, -50), (100, -72), (100, -30)], fill=hc, outline=line, ow=2.5)
        return p.finish(), (-260, -250)
    return f


def mustache(col, w=70, y=60, thick=1.0):
    def f(rig, hb, C, pose):
        from rig import over
        from gfx import Painter
        p = Painter(260, 100, rig.sc, origin=(-130, -20))
        pts = [(0, 14), (30, 4), (70*w/70, 22), (96*w/70, 52), (70*w/70, 40), (30, 30), (0, 30), (-30, 30), (-70*w/70, 40), (-96*w/70, 52), (-70*w/70, 22), (-30, 4)]
        p.shape(smooth(pts, True, 6), grad=(shade_c(col, 1.25), shade_c(col, 0.7), 90), outline=H("#150d09"), ow=2.8)
        px, py = C((-130, y - 22 + (-0)))
        # sigue ligeramente la boca (sube con apertura)
        over(hb, p.finish(), px, py - pose.get("mouth_open", 0) * 0)
    return f


def glasses(rig, hb, C, pose):
    from rig import over
    from gfx import Painter
    s = rig.sp
    ex, ey = s["eye_pos"]
    p = Painter(300, 90, rig.sc, origin=(-150, -45))
    for sx in (-1, 1):
        p.ellipse(sx*ex, 0, 40, 33, fill=(200, 230, 255, 38), outline=s.get("glass_col", H("#2a2320")), ow=4.5)
    p.stroke([(-ex + 40, -2), (ex - 40, -2)], s.get("glass_col", H("#2a2320")), 4.5)
    px, py = C((-150, ey - 45))
    over(hb, p.finish(), px, py)


def human_torso(kind, c1, c2, extra=None):
    def f(rig):
        s = rig.sp
        sk = s["skin"]
        line = H("#1f140f")
        p = rig.P(640, 760, -320, 90)
        p.shape([(-52, 100), (52, 100), (64, 200), (-64, 200)], grad=(shade_c(sk, 1.0), shade_c(sk, 0.8), 90), outline=line, ow=3.5)
        body = [(-84, 176), (-160, 194), (-188, 260), (-176, 430), (-168, 560), (-160, 760), (160, 760), (168, 560), (176, 430), (188, 260), (160, 194), (84, 176)]
        m = p.shape(smooth(body, True, 6), grad=(shade_c(c1, 1.15), shade_c(c1, 0.82), 90), outline=line, ow=4)
        p.shade(m, [(60, 170), (200, 170), (200, 770), (60, 770)], (0, 0, 0, 255), 0.3, 26)
        p.shade(m, [(-200, 540), (200, 540), (200, 780), (-200, 780)], (0, 0, 0, 255), 0.3, 26)
        # cuello en V / redondo
        p.shape(smooth([(-70, 170), (0, 232), (70, 170), (46, 150), (-46, 150)], True, 6), grad=(shade_c(sk, 1.0), shade_c(sk, 0.82), 90), outline=line, ow=3)
        if kind == "overalls":
            p.shape([(-64, 176), (-100, 176), (-120, 440), (-150, 460), (-150, 760), (150, 760), (150, 460), (120, 440), (100, 176), (64, 176), (66, 290), (-66, 290)][:0] or [(-52, 296), (52, 296), (52, 396), (-52, 396)], fill=c2, outline=line, ow=3)
            # peto
            bib = [(-86, 300), (86, 300), (92, 440), (160, 470), (160, 760), (-160, 760), (-160, 470), (-92, 440)]
            mb = p.shape(smooth(bib, True, 4), grad=(shade_c(c2, 1.12), shade_c(c2, 0.8), 90), outline=line, ow=3.5)
            for sx in (-1, 1):
                p.shape([(sx*70, 188), (sx*104, 192), (sx*98, 306), (sx*62, 304)], fill=shade_c(c2, 0.95), outline=line, ow=3)
            p.ellipse(0, 372, 30, 30, fill=H("#c8381f"), outline=line, ow=2.5)
            p.shape([(-4, 354), (0, 344), (4, 354), (14, 360), (6, 372), (8, 388), (0, 380), (-8, 388), (-6, 372), (-14, 360)], fill=H("#f2f2ee"))
            for sx in (-1, 1):
                p.ellipse(sx*76, 300, 8, 8, fill=H("#d6b04a"), outline=line, ow=1.5)
        elif kind == "blazer":
            p.shape([(-56, 190), (56, 190), (40, 420), (0, 440), (-40, 420)], fill=c2, outline=line, ow=3)
            for sx in (-1, 1):
                lap = [(sx*56, 186), (sx*120, 214), (sx*92, 320), (sx*40, 470), (sx*30, 330)]
                p.shape(lap, grad=(shade_c(c1, 1.2), shade_c(c1, 0.8), 90), outline=line, ow=3.5)
            p.shape([(-30, 176), (30, 176), (22, 214), (0, 236), (-22, 214)], fill=sk)
            for i in range(2):
                p.ellipse(0, 470 + i*70, 9, 9, fill=H("#2a1a12"))
        elif kind == "jacket":
            p.shape([(-60, 190), (60, 190), (44, 760), (-44, 760)], fill=c2, outline=line, ow=3)
            p.stroke([(0, 220), (0, 760)], line, 4)
            for sx in (-1, 1):
                p.shape([(sx*60, 186), (sx*132, 224), (sx*96, 290), (sx*52, 240)], fill=shade_c(c1, 0.8), outline=line, ow=3.5)
        elif kind == "coverall":
            p.shape([(-64, 190), (64, 190), (50, 330), (-50, 330)], fill=c2, outline=line, ow=3)
            p.stroke([(0, 230), (0, 760)], line, 3.5)
            p.shape([(80, 420), (150, 420), (150, 470), (80, 470)], fill=c2, outline=line, ow=3)
            for sx in (-1, 1):
                p.shape([(sx*50, 188), (sx*110, 214), (sx*84, 262), (sx*44, 226)], fill=shade_c(c1, 1.15), outline=line, ow=3)
        elif kind == "floral":
            def fl():
                rr = random.Random(7)
                for i in range(40):
                    x, y = rr.uniform(-170, 170), rr.uniform(190, 700)
                    p.ellipse(x, y, 11, 11, fill=c2, alpha=0.8)
                    p.ellipse(x, y, 4, 4, fill=H("#f7d94c"))
            p.clipped(m, fl)
        elif kind == "stripes":
            def st():
                for i in range(7):
                    y = 240 + i*70
                    p.shape([(-200, y), (200, y), (200, y + 26), (-200, y + 26)], fill=c2)
            p.clipped(m, st)
        elif kind == "tee":
            pass
        elif kind == "stripe_polo":
            def st():
                for i in range(6):
                    y = 220 + i*86
                    p.shape([(-200, y), (200, y), (200, y + 34), (-200, y + 34)], fill=c2)
            p.clipped(m, st)
            p.shape([(-44, 176), (0, 224), (44, 176), (30, 160), (-30, 160)], fill=sk, outline=line, ow=3)
        return rig.spr(p, (0, 640)), (0, 640)
    return f


def human(name, skin, hair, hair_style, hair_col, outfit, c1, c2, *, eye_col="#4a2c1a", face_w=1.0, stubble=False,
          must=None, glass=False, brow_col="#2a1a12", cap_extra=None, wrinkles=False, nose_w=1.0, sleeve=None,
          hand=None, bare_forearm=False, shoulders=150, arm_len=(190, 175), lash=False, smile_default=0.15, hair_back=None,
          cuff=None, brow_w=11):
    s = dict(
        kind="human", skin=skin, face_w=face_w, stubble=stubble, wrinkles=wrinkles, nose_w=nose_w,
        eye_pos=(46, -10), eye_size=(48, 30), eye_tilt=0, iris_r=12.5, iris=H(eye_col), pupil=0.45,
        brow_pos=(46, -50), brow_len=56, brow_w=brow_w, brow_col=H(brow_col), brow_arch=5,
        mouth_pos=(0, 90), mouth_w=64, mouth_h=34, lip=shade_c(skin, 0.55), lip_w=4, smile_default=smile_default,
        neck=(0, 138), shoulder=(shoulders, 214), hip_y=730,
        torso=human_torso(outfit, c1, c2), head=human_head(None),
        hair_front=hair_extra_front(hair_style, hair_col, cap_extra), hair_back=hair_back,
        arm_len=arm_len, arm_r=(38, 32), sleeve=sleeve or c1, cuff=cuff or (sleeve or c1), hand_col=hand or skin,
        bare_forearm=bare_forearm, hand_scale=0.95, ear_wob=0, lash=lash,
        arm_front=(-1, 1), arm_order=(-1, 1), line=H("#1f140f"),
    )
    extras = []
    if must:
        extras.append(mustache(must))
    if glass:
        extras.append(glasses)
    if extras:
        def fe(rig, hb, C, pose, extras=extras):
            for e in extras:
                e(rig, hb, C, pose)
        s["face_extra"] = fe
    s["glass_col"] = H("#2a2320")
    return s


SPECS = {}

SPECS["lobo"] = dict(
    kind="wolf", eye_pos=(64, -42), eye_size=(60, 28), eye_tilt=10, iris_r=14, iris=H("#cf7a1e"), pupil=0.38,
    sclera=H("#d9cfc8"), lid=H("#0d0e12"), lid_w=5,
    brow_pos=(64, -84), brow_len=74, brow_w=16, brow_col=H("#262a31"), brow_tilt=5, brow_arch=4,
    mouth_pos=(0, 120), mouth_w=104, mouth_h=48, lip=H("#16171b"), lip_w=4.5, smirk=0.8, smile_default=0.5,
    inside=H("#5e1018"), tongue=H("#cf5d66"),
    neck=(0, 150), shoulder=(210, 262), hip_y=780,
    torso=wolf_torso, head=wolf_head, ears=wolf_ears,
    arm_len=(235, 225), arm_r=(48, 42), sleeve=WOLF["suit"], cuff=WOLF["shirt"], hand_col=H("#7b828c"), bare_forearm=False, hand_scale=1.05,
    arm_front=(-1, 1), arm_order=(-1, 1), line=WOLF["line"], ear_wob=2.0,
)
SPECS["conejo"] = dict(
    kind="rabbit", eye_pos=(62, -26), eye_size=(64, 58), eye_tilt=-2, iris_r=22, iris=H("#7a8a38"), pupil=0.5,
    sclera=H("#fbf6ec"), lid=H("#2b1810"), lid_w=4.5, lash=False,
    brow_pos=(62, -82), brow_len=62, brow_w=9, brow_col=H("#5b3418"), brow_arch=7,
    mouth_pos=(0, 80), mouth_w=56, mouth_h=40, lip=H("#4d2a1c"), lip_w=3.5, smile_default=0.4,
    inside=H("#6a1a22"), tongue=H("#e08a90"),
    neck=(0, 130), shoulder=(160, 200), hip_y=640,
    torso=rabbit_torso, head=rabbit_head, ears=rabbit_ears,
    arm_len=(170, 160), arm_r=(36, 30), sleeve=RAB["sweater"], cuff=H("#141b3a"), hand_col=RAB["fur"], hand_scale=0.9,
    arm_front=(-1, 1), arm_order=(-1, 1), line=RAB["line"], ear_wob=3.0,
)

# ---- humanos secundarios
SPECS["mecanico_tv"] = human("mecanico_tv", H("#d9a37e"), None, "short", H("#201512"), "overalls", H("#848a92"), H("#3d5f98"),
                             must=H("#1d130f"), face_w=1.05, nose_w=1.1, sleeve=H("#848a92"), brow_col="#1d130f", bare_forearm=True, cuff=H("#848a92"))
SPECS["regulador"] = human("regulador", H("#e0b090"), None, "curly", H("#5a3220"), "blazer", H("#5a3322"), H("#efe4d0"),
                           glass=True, eye_col="#3b2a1b", sleeve=H("#5a3322"), brow_col="#4a2a18", brow_w=10, face_w=0.95, wrinkles=True, lash=True,
                           shoulders=145)
SPECS["mecanico_viejo"] = human("mecanico_viejo", H("#d7a07a"), None, "cap", H("#7c3a2c"), "coverall", H("#7b7e84"), H("#5b5f66"),
                                must=H("#3a2a22"), glass=True, face_w=1.0, wrinkles=True, sleeve=H("#7b7e84"), brow_col="#4a3a32", nose_w=1.15, stubble=False)
SPECS["mecanico_joven"] = human("mecanico_joven", H("#e2b08c"), None, "messy", H("#2a1a14"), "tee", H("#b2323a"), H("#8f2630"),
                                face_w=0.95, sleeve=H("#b2323a"), brow_col="#2a1a14", smile_default=0.7, shoulders=140)
SPECS["mecanico_oido"] = human("mecanico_oido", H("#cf9a74"), None, "messy", H("#241a16"), "jacket", H("#5b4a3a"), H("#6d5a48"),
                               stubble=True, face_w=1.02, wrinkles=True, sleeve=H("#5b4a3a"), brow_col="#1a1210", nose_w=1.1, bare_forearm=False)
SPECS["papa"] = human("papa", H("#e6b996"), None, "short", H("#4a2d1c"), "stripes", H("#e7c9a0"), H("#c98f5a"),
                      glass=True, sleeve=H("#e7c9a0"), face_w=1.05, shoulders=165, brow_col="#3a2415")
SPECS["mama"] = human("mama", H("#e8bd9d"), None, "wavy", H("#6a3a24"), "floral", H("#e5d2c4"), H("#c4574b"),
                      sleeve=H("#e5d2c4"), face_w=0.92, lash=True, shoulders=140, brow_col="#4a2a18")
SPECS["nino"] = human("nino", H("#e8bd9d"), None, "cap", H("#3f5f93"), "tee", H("#d8d2c0"), H("#9a9486"), face_w=0.95, sleeve=H("#d8d2c0"), shoulders=120, arm_len=(150, 140))
SPECS["nina"] = human("nina", H("#e8bd9d"), None, "wavy", H("#7a4a2c"), "overalls", H("#e8e0d0"), H("#6f7fa8"), face_w=0.95, sleeve=H("#e8e0d0"), shoulders=115, arm_len=(140, 130), lash=True)
SPECS["conductor"] = human("conductor", H("#e3b08e"), None, "short", H("#4b2f21"), "jacket", H("#2c3446"), H("#1f2433"),
                           face_w=0.98, sleeve=H("#2c3446"), brow_col="#3a2415", smile_default=-0.2)
SPECS["surtidor"] = human("surtidor", H("#d2a07c"), None, "cap", H("#6e6a52"), "jacket", H("#7a6a55"), H("#5d5042"),
                          stubble=True, face_w=1.0, wrinkles=True, sleeve=H("#7a6a55"), brow_col="#1a1210", nose_w=1.15, smile_default=0.8)


def dog_head(rig):
    p = rig.P(520, 520, -260, -260)
    fur, dk, lt, line = H("#d49a3c"), H("#a76b22"), H("#f0c470"), H("#3a2210")
    sk = [(0, -130), (80, -118), (128, -60), (140, 20), (118, 92), (60, 140), (0, 150)]
    m = p.shape(smooth(sym_poly(sk), True, 8), grad=(lt, fur, 90), outline=line, ow=4)
    for sx in (-1, 1):
        p.shape(smooth([(sx*100, -90), (sx*170, -60), (sx*196, 50), (sx*160, 130), (sx*120, 80), (sx*112, -20)], True, 6), grad=(fur, dk, 90), outline=line, ow=4)
    p.shape(smooth(sym_poly(sk), True, 8), grad=(lt, fur, 90), outline=line, ow=4)
    mz = [(-64, 20), (64, 20), (80, 84), (40, 130), (0, 140), (-40, 130), (-80, 84)]
    p.shape(smooth(mz, True, 8), grad=(H("#f6dca0"), H("#e5b866"), 90), outline=line, ow=3)
    p.shape(smooth([(-26, 28), (26, 28), (20, 54), (0, 62), (-20, 54)], True, 6), fill=H("#1c1410"), outline=line, ow=2.5)
    return dict(base=p.finish(), box=(-260, -260, 260, 260))


def dog_torso(rig):
    p = rig.P(520, 560, -260, 100)
    fur, dk, lt, line = H("#d49a3c"), H("#a76b22"), H("#f0c470"), H("#3a2210")
    body = [(-110, 130), (-190, 220), (-210, 380), (-190, 520), (-100, 600), (100, 600), (190, 520), (210, 380), (190, 220), (110, 130)]
    p.shape(smooth(body, True, 6), grad=(lt, dk, 90), outline=line, ow=4)
    for sx in (-1, 1):
        p.shape(smooth([(sx*70, 330), (sx*130, 340), (sx*140, 560), (sx*60, 590)], True, 6), grad=(fur, dk, 90), outline=line, ow=3.5)
    return rig.spr(p, (0, 560)), (0, 560)


SPECS["perro"] = dict(
    kind="dog", eye_pos=(52, -22), eye_size=(40, 32), eye_tilt=-3, iris_r=13, iris=H("#3b2210"), pupil=0.55, sclera=H("#f6efe2"),
    brow_pos=(52, -52), brow_len=40, brow_w=7, brow_col=H("#8a5a1a"), brow_arch=4,
    mouth_pos=(0, 100), mouth_w=48, mouth_h=30, lip=H("#3a2210"), lip_w=3.5, smile_default=0.5, inside=H("#7a2a30"), tongue=H("#e8808a"),
    neck=(0, 120), shoulder=(120, 250), hip_y=590, torso=dog_torso, head=dog_head,
    arm_len=(10, 10), arm_r=(6, 6), sleeve=H("#d49a3c"), hand_col=H("#d49a3c"), arm_front=(), arm_order=(), line=H("#3a2210"), ear_wob=0,
)

# ------------- caché de rigs por (nombre, escala)
_CACHE = {}


def get_rig(name, sc):
    key = (name, round(sc, 2))
    if key not in _CACHE:
        _CACHE[key] = Rig(SPECS[name], round(sc, 2))
    return _CACHE[key]
