"""Fondos ilustrados por capas (parallax). Coordenadas de escenario 1080x1920; cada capa cubre -15%..115%."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from gfx import Painter, hexc, smooth, ell, shade_c, mix, grad_array

W, H = 1080, 1920
LS = 1.0                       # escala de píxeles de capa (1 px = 1 unidad de escenario) -> pantalla a zoom<=1.2 sigue nítida
MX, MY = 0.15 * W, 0.15 * H
LW, LH = int(W * 1.3), int(H * 1.3)
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
H_ = hexc


def layer():
    return Painter(LW, LH, LS, origin=(-MX, -MY))


def full(p, c1, c2, ang=90):
    p.shape([(-MX, -MY), (W + MX, -MY), (W + MX, H + MY), (-MX, H + MY)], grad=(c1, c2, ang))


def rect(p, x0, y0, x1, y1, **kw):
    return p.shape([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], **kw)


def glow(p, x, y, r, col, a=0.5):
    p.ellipse(x, y, r, r, fill=col, alpha=a, blur=r * 0.45)


def text(p, s, x, y, size, col, bold=True, rot=0):
    f = ImageFont.truetype(FONT, int(size * p.P))
    im = Image.new("RGBA", (int(size * p.P * len(s) * 0.8 + 40), int(size * p.P * 1.5)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 0), s, font=f, fill=col)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    px, py = (x - p.ox) * p.P - im.width / 2, (y - p.oy) * p.P - im.height / 2
    p.im.alpha_composite(im, (int(px), int(py)))


def noise_overlay(img, amt=6, seed=1):
    a = np.asarray(img).astype(np.int16)
    rng = np.random.default_rng(seed)
    n = rng.normal(0, amt, a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def fin(p):
    return p.finish()


# ------------------------------------------------------------------ A: gasolinera al atardecer
def bg_station():
    L = []
    p = layer()
    full(p, H_("#2e1f4a"), H_("#f08a3c"), 90)
    rect(p, -MX, 900, W + MX, H + MY, grad=(H_("#f59a4a"), H_("#6a2f3a"), 90))
    glow(p, 560, 980, 520, H_("#ffd28a"), 0.55)
    rr = random.Random(3)
    for i in range(9):   # nubes alargadas
        y = 300 + i * 80; x = rr.uniform(-100, 900)
        p.shape(smooth([(x, y), (x + 300, y - 16), (x + 640, y + 4), (x + 320, y + 26)], True, 6), fill=H_("#c0577a"), alpha=0.35, blur=10)
    L.append((fin(p), 0.25, 0.3))
    # edificios/ciudad lejana + autos
    p = layer()
    rect(p, -MX, 1180, W + MX, 1500, fill=(30, 20, 40, 255))
    for i in range(14):
        x = -150 + i * 100; h = rr.randint(60, 220)
        rect(p, x, 1180 - h, x + 80, 1200, fill=(34, 22, 44, 255))
    p.shape([(-MX, 1250), (W + MX, 1250), (W + MX, 1700), (-MX, 1700)], grad=(H_("#46303f"), H_("#1d1420"), 90))
    for x in (-60, 300, 640, 960):  # autos estacionados lejanos
        p.shape(smooth([(x, 1340), (x + 40, 1290), (x + 160, 1275), (x + 260, 1300), (x + 300, 1340)], True, 6), fill=(20, 16, 26, 255))
        glow(p, x + 18, 1332, 18, H_("#ff3a2a"), 0.9)
    L.append((fin(p), 0.55, 0.6))
    # cubierta, bombas
    p = layer()
    rect(p, -MX, -MY, W + MX, 250, grad=(H_("#2b1a14"), H_("#6b4a35"), 90))
    for i in range(0, 12):
        rect(p, -MX + i * 120, 200, -MX + i * 120 + 8, 250, fill=(20, 12, 10, 255))
    rect(p, -MX, 240, W + MX, 300, fill=H_("#d8d3cc"))
    rect(p, -MX, 285, W + MX, 305, fill=H_("#b02a2a"))
    for x in (120, 540, 960):
        rect(p, x - 8, 240, x + 8, 300, fill=(20, 14, 12, 255))
        glow(p, x, 310, 90, H_("#fff2c4"), 0.8)
        p.ellipse(x, 300, 40, 12, fill=H_("#fff8e0"))
    for x in (-60, 760):   # columnas + bombas
        rect(p, x, 300, x + 110, 1500, grad=(H_("#6c3a3a"), H_("#2a1618"), 0))
    for x in (130, 880):
        rect(p, x - 80, 560, x + 80, 1360, grad=(H_("#c43a2e"), H_("#6a1a1c"), 0), outline=(20, 10, 10, 255), ow=4)
        rect(p, x - 60, 610, x + 60, 760, fill=H_("#1d2a38"), outline=(10, 10, 12, 255), ow=3)
        glow(p, x, 685, 70, H_("#4aa8e8"), 0.35)
        rect(p, x - 80, 560, x + 80, 590, fill=H_("#e8e4dc"))
        p.stroke([(x + 80, 800), (x + 130, 900), (x + 120, 1100)], (12, 12, 14, 255), 14)
    L.append((fin(p), 0.8, 0.8))
    # suelo
    p = layer()
    rect(p, -MX, 1380, W + MX, H + MY, grad=(H_("#3a2630"), H_("#120c12"), 90))
    for i in range(6):
        rect(p, -MX, 1400 + i * 90, W + MX, 1404 + i * 90, fill=(255, 190, 120, 24))
    glow(p, 540, 1500, 420, H_("#ff9a4a"), 0.25)
    L.append((fin(p), 1.0, 1.0))
    # primer plano: coche oscuro, desenfocado
    p = layer()
    p.shape(smooth([(-200, 1700), (-120, 1500), (300, 1420), (700, 1440), (1000, 1520), (1300, 1700), (1300, 2200), (-200, 2200)], True, 8), grad=(H_("#2a2030"), H_("#08060a"), 90))
    glow(p, 120, 1520, 60, H_("#ffb070"), 0.6)
    glow(p, 900, 1540, 80, H_("#ff6a40"), 0.5)
    L.append((fin(p).filter(ImageFilter.GaussianBlur(5)), 1.25, 1.3))
    return L


# ------------------------------------------------------------------ B: autopista con valla publicitaria
def bg_highway():
    L = []
    rr = random.Random(5)
    p = layer()
    full(p, H_("#e9b48a"), H_("#f6dcb4"), 90)
    glow(p, 800, 640, 360, H_("#fff0c8"), 0.7)
    for i in range(7):
        x, y = rr.uniform(-100, 900), rr.uniform(120, 560)
        p.shape(smooth([(x, y), (x + 220, y - 30), (x + 440, y), (x + 220, y + 40)], True, 6), fill=(255, 255, 255, 255), alpha=0.5, blur=14)
    p.shape(smooth([(-MX, 1000), (200, 880), (520, 960), (860, 840), (W + MX, 940), (W + MX, 1300), (-MX, 1300)], True, 6), grad=(H_("#b58a68"), H_("#8c6446"), 90))
    L.append((fin(p), 0.2, 0.3))
    p = layer()
    p.shape(smooth([(-MX, 1180), (150, 1080), (480, 1140), (800, 1050), (W + MX, 1130), (W + MX, 1500), (-MX, 1500)], True, 6), grad=(H_("#a97c58"), H_("#6f4a32"), 90))
    for i in range(10):   # ciudad / estación lejana
        x = 60 + i * 95
        rect(p, x, 1110 - (i % 3) * 14, x + 60, 1160, fill=(120, 88, 72, 255))
    rect(p, 480, 1120, 760, 1150, fill=H_("#c43a3a"))
    rect(p, 470, 1150, 770, 1230, fill=H_("#e8dcc8"))
    for i in range(6):
        p.stroke([(120 + i * 170, 1160), (120 + i * 170, 1300)], (60, 44, 36, 255), 6)
    L.append((fin(p), 0.45, 0.5))
    p = layer()   # valla
    rect(p, 500, 960, 570, 1500, grad=(H_("#8a8a92"), H_("#4a4a52"), 0), outline=(30, 30, 34, 255), ow=4)
    rect(p, 130, 440, 960, 880, fill=(30, 24, 28, 255))
    rect(p, 150, 460, 940, 860, grad=(H_("#d6382a"), H_("#8c1a1a"), 90), outline=H_("#f3e1b0"), ow=6)
    glow(p, 330, 640, 150, H_("#ffd45a"), 0.6)
    # surtidor dorado
    rect(p, 250, 520, 400, 790, grad=(H_("#ffe38a"), H_("#d69a1c"), 90), outline=(70, 40, 10, 255), ow=4)
    rect(p, 275, 550, 375, 620, fill=H_("#7a3a10"))
    p.stroke([(400, 640), (430, 700), (420, 760)], (60, 30, 10, 255), 10)
    text(p, "GOLDEN FUEL", 665, 560, 76, H_("#fff2c0"))
    text(p, "GET MORE OUT OF", 665, 650, 38, H_("#ffe0a0"))
    text(p, "YOUR DRIVE!", 665, 700, 38, H_("#ffe0a0"))
    # auto rojo en la valla
    p.shape(smooth([(560, 800), (590, 750), (700, 735), (790, 760), (850, 800)], True, 6), fill=H_("#d83a30"), outline=(40, 8, 8, 255), ow=3)
    p.ellipse(615, 805, 24, 24, fill=(20, 20, 24, 255)); p.ellipse(800, 805, 24, 24, fill=(20, 20, 24, 255))
    for x in (160, 930):
        p.stroke([(x, 860), (x, 900)], (20, 20, 20, 255), 8)
    L.append((fin(p), 0.7, 0.75))
    p = layer()   # carretera
    p.shape([(-MX, 1420), (W + MX, 1420), (W + MX, H + MY), (-MX, H + MY)], grad=(H_("#5b4a45"), H_("#2a2024"), 90))
    for k in range(3):
        y = 1560 + k * 120
        rect(p, -MX, y, W + MX, y + 8, fill=(255, 225, 150, 70))
    rect(p, -MX, 1420, W + MX, 1440, fill=H_("#c9a370"))
    L.append((fin(p), 1.0, 1.0))
    return L


def bg_blank_warm(c1, c2):
    p = layer(); full(p, c1, c2, 90); return p


# ------------------------------------------------------------------ C: spot de TV (taller con mecánico)
def bg_tvspot():
    L = []
    p = layer()
    full(p, H_("#e4cfa8"), H_("#a98b62"), 90)
    # estantes
    rect(p, -MX, 860, W + MX, 880, fill=H_("#6a4a30"))
    for x in range(-100, 1180, 130):
        rect(p, x, 740, x + 90, 860, fill=[H_("#b53a2c"), H_("#3a5a8a"), H_("#d8b04a")][(x // 130) % 3], outline=(40, 24, 16, 255), ow=3)
    rect(p, 40, 340, 1040, 400, fill=H_("#2d6b4a"))
    text(p, "OCTANE SERVICE", 540, 370, 44, H_("#f4ecd0"))
    rect(p, -MX, 1180, W + MX, 1500, grad=(H_("#7a5a40"), H_("#3a281c"), 90))
    for x in range(-80, 1160, 360):   # carro azul al fondo
        p.shape(smooth([(x, 1120), (x + 60, 1020), (x + 220, 990), (x + 330, 1040), (x + 340, 1120)], True, 6), fill=H_("#4a6a9a"), outline=(20, 20, 40, 255), ow=3)
    L.append((fin(p), 0.5, 0.5))
    p = layer()
    rect(p, -MX, 1380, W + MX, H + MY, grad=(H_("#6a4a34"), H_("#2a1a14"), 90))
    L.append((fin(p), 1.0, 1.0))
    return L


# ------------------------------------------------------------------ D: oficina del regulador
def bg_office():
    L = []
    p = layer()
    full(p, H_("#e0b45e"), H_("#b88a3c"), 90)
    # ventana con ciudad
    rect(p, 640, 280, 1020, 840, fill=H_("#efe2b8"), outline=H_("#6a4a22"), ow=10)
    for i in range(5):
        rect(p, 660 + i * 60, 480 + (i % 2) * 60, 710 + i * 60, 840, fill=H_("#9a8a6a"))
    p.stroke([(830, 280), (830, 840)], H_("#6a4a22"), 8); p.stroke([(640, 560), (1020, 560)], H_("#6a4a22"), 8)
    glow(p, 830, 560, 300, H_("#fff4cc"), 0.45)
    # cuadro y archivadores
    rect(p, 90, 360, 330, 520, fill=H_("#5a3a22")); rect(p, 105, 375, 315, 505, fill=H_("#d9c89a"))
    rect(p, -MX, 860, 560, 1320, grad=(H_("#8a7a62"), H_("#4a3e30"), 0), outline=(30, 24, 16, 255), ow=4)
    for i in range(4):
        rect(p, 10, 900 + i * 100, 540, 980 + i * 100, fill=H_("#9a8a70"), outline=(30, 24, 16, 255), ow=3)
        rect(p, 240, 930 + i * 100, 310, 946 + i * 100, fill=H_("#2a2218"))
    # lámparas de techo
    rect(p, -MX, -MY, W + MX, 120, fill=H_("#d6cdb0"))
    for x in (160, 540, 920):
        rect(p, x - 150, 110, x + 150, 140, fill=H_("#fff8d8"))
        glow(p, x, 200, 220, H_("#fff4c0"), 0.4)
    L.append((fin(p), 0.6, 0.6))
    p = layer()   # escritorio
    rect(p, -MX, 1180, W + MX, 1330, grad=(H_("#8a5a34"), H_("#5a3820"), 90), outline=(30, 16, 8, 255), ow=4)
    rect(p, -MX, 1330, W + MX, H + MY, fill=H_("#3a2418"))
    for x in (60, 500):
        rect(p, x, 1050, x + 170, 1180, grad=(H_("#c9b48a"), H_("#8a7450"), 90), outline=(40, 28, 14, 255), ow=3)   # pilas de papeles
        rect(p, x + 10, 1020, x + 160, 1054, fill=H_("#e9dcb8"), outline=(40, 28, 14, 255), ow=3)
    # monitor viejo
    rect(p, 760, 960, 1010, 1160, fill=H_("#cfc6a8"), outline=(40, 34, 24, 255), ow=4)
    rect(p, 785, 985, 985, 1130, fill=H_("#2a5a4a"))
    text(p, "OUT", 870, 1280, 30, H_("#cc3322"))
    rect(p, 800, 1160, 970, 1180, fill=H_("#b8ae92"))
    # teléfono
    rect(p, 640, 1130, 740, 1180, fill=H_("#222"), outline=(0, 0, 0, 255), ow=2)
    p.stroke([(640, 1130), (690, 1100), (740, 1130)], (30, 30, 30, 255), 14)
    L.append((fin(p), 1.0, 1.0))
    return L


# ------------------------------------------------------------------ E: taller, motor en corte
def bg_engine():
    L = []
    p = layer()
    full(p, H_("#ead8a8"), H_("#c9b07a"), 90)
    rr = random.Random(2)
    for x in range(-60, 1200, 120):
        for y in range(120, 700, 120):
            rect(p, x, y, x + 60, y + 6, fill=(120, 90, 50, 70))
    rect(p, 60, 130, 1020, 230, fill=(250, 244, 220, 255), outline=(80, 56, 30, 255), ow=4)
    text(p, "THE MODERN CAR ENGINE:", 540, 168, 46, H_("#3a2814"))
    text(p, "CUTAWAY & FUNCTION", 540, 214, 38, H_("#3a2814"))
    rect(p, -MX, 900, W + MX, 1500, grad=(H_("#9a7a50"), H_("#4a3624"), 90))
    for i in range(7):   # herramientas colgadas
        x = 80 + i * 150
        p.stroke([(x, 760), (x, 880)], H_("#555a60"), 10)
        p.ellipse(x, 760, 22, 22, fill=H_("#7a8088"))
    glow(p, 540, 780, 420, H_("#fff0b0"), 0.55)
    L.append((fin(p), 0.5, 0.5))
    p = layer()   # banco de trabajo
    rect(p, -MX, 1380, W + MX, H + MY, grad=(H_("#6a4a30"), H_("#2a1a12"), 90))
    L.append((fin(p), 1.0, 1.0))
    return L


def draw_engine_cutaway(sc=1.0):
    """Motor en corte (se anima en render: pistones)."""
    p = Painter(760, 700, sc, origin=(-380, -350))
    # bloque
    rect(p, -300, -60, 300, 260, grad=(H_("#8f949c"), H_("#4f545c"), 90), outline=(20, 22, 26, 255), ow=5)
    for i in range(4):
        rect(p, -270 + i * 140, -40, -170 + i * 140, 230, fill=H_("#2c3036"))
    rect(p, -310, -140, 310, -50, grad=(H_("#aab0b8"), H_("#5a6068"), 90), outline=(20, 22, 26, 255), ow=5)
    for i in range(4):
        rect(p, -250 + i * 140, -200, -190 + i * 140, -140, fill=H_("#c8ccd2"), outline=(20, 22, 26, 255), ow=3)
    p.ellipse(-340, 120, 80, 80, grad=(H_("#9aa0a8"), H_("#4a5058"), 90), outline=(20, 22, 26, 255), ow=5)   # turbo
    p.ellipse(-340, 120, 40, 40, fill=H_("#d8dce0"))
    rect(p, -330, 250, 330, 330, grad=(H_("#6a6e76"), H_("#2a2e34"), 90), outline=(20, 22, 26, 255), ow=5)   # cárter
    return p.finish()


# ------------------------------------------------------------------ F: garaje, capó abierto
def bg_garage():
    L = []
    p = layer()
    full(p, H_("#4a3228"), H_("#2a1c16"), 90)
    for x in range(-100, 1200, 160):
        rect(p, x, 200, x + 100, 700, fill=(70, 48, 36, 255), outline=(30, 20, 14, 255), ow=4)
    for i in range(8):
        x = 60 + i * 130
        p.stroke([(x, 520), (x, 640)], H_("#6a7078"), 8)
    rect(p, 120, 330, 460, 540, fill=H_("#2a2018"), outline=(90, 70, 50, 255), ow=5)
    glow(p, 800, 280, 280, H_("#ffcf80"), 0.35)
    rect(p, 700, 160, 960, 200, fill=H_("#e8d8a8"))
    L.append((fin(p), 0.5, 0.5))
    p = layer()   # coche con capó abierto
    p.shape(smooth([(-MX, 1700), (-MX, 1280), (300, 1180), (900, 1200), (W + MX, 1320), (W + MX, 1700)], True, 8), grad=(H_("#5a4a3a"), H_("#241a14"), 90), outline=(10, 8, 6, 255), ow=4)
    p.shape([(60, 1180), (330, 640), (900, 620), (1000, 1100)], grad=(H_("#6a5848"), H_("#2e241c"), 90), outline=(10, 8, 6, 255), ow=5)   # capó
    rect(p, 330, 1330, 760, 1560, grad=(H_("#8a8a8a"), H_("#3a3a3a"), 90), outline=(10, 8, 6, 255), ow=4)   # motor
    for i in range(4):
        rect(p, 360 + i * 95, 1280, 420 + i * 95, 1340, fill=H_("#4a4a50"), outline=(10, 8, 6, 255), ow=3)
    L.append((fin(p), 0.85, 0.9))
    p = layer()
    rect(p, -MX, 1700, W + MX, H + MY, grad=(H_("#2a1e18"), H_("#0e0a08"), 90))
    L.append((fin(p), 1.0, 1.0))
    return L


# ------------------------------------------------------------------ G: sala con TV
def bg_living():
    L = []
    p = layer()
    full(p, H_("#7a4a2c"), H_("#4a2a1a"), 90)
    for x in range(-100, 1200, 90):
        rect(p, x, -MY, x + 44, 1250, fill=(96, 58, 34, 120))
    # TV de tubo con noticias
    rect(p, 300, 380, 780, 700, fill=H_("#4a2e1c"), outline=(20, 10, 6, 255), ow=6)
    rect(p, 330, 410, 750, 670, fill=H_("#3d4f6a"))
    rect(p, 330, 590, 750, 670, fill=H_("#c8322a")); text(p, "NEWS LIVE", 450, 628, 34, H_("#ffffff"))
    text(p, "CRISIS IN THE CAUCASUS", 540, 646, 18, H_("#ffffff"))
    glow(p, 540, 540, 380, H_("#9ac4ff"), 0.22)
    rect(p, 340, 700, 740, 740, fill=H_("#2e1c10"))
    # cuadros y lámpara
    for x, y in ((80, 340), (880, 340), (100, 560)):
        rect(p, x, y, x + 120, y + 150, fill=H_("#5a3a22")); rect(p, x + 10, y + 10, x + 110, y + 140, fill=H_("#c9a46a"))
    rect(p, 940, 760, 960, 1200, fill=H_("#2a1a10")); p.shape([(900, 760), (1000, 760), (980, 680), (920, 680)], fill=H_("#f3d89a"))
    glow(p, 950, 740, 220, H_("#ffcf80"), 0.5)
    # planta
    for dx in (-60, 0, 60):
        p.shape(smooth([(1020 + dx, 1180), (990 + dx, 1000), (1040 + dx, 930), (1060 + dx, 1050)], True, 6), fill=H_("#3a6a2a"), outline=(10, 30, 8, 255), ow=3)
    L.append((fin(p), 0.5, 0.5))
    p = layer()
    p.shape([(-MX, 1290), (W + MX, 1290), (W + MX, H + MY), (-MX, H + MY)], grad=(H_("#5a3420"), H_("#24140c"), 90))
    # sofá
    p.shape(smooth([(-120, 1080), (1200, 1080), (1240, 1600), (-160, 1600)], True, 6), grad=(H_("#9a5a30"), H_("#5a3018"), 90), outline=(24, 12, 6, 255), ow=5)
    for x in (-40, 380, 800):
        p.shape(smooth([(x, 1180), (x + 380, 1180), (x + 400, 1420), (x - 20, 1420)], True, 6), grad=(H_("#b06a38"), H_("#6a3a1c"), 90), outline=(24, 12, 6, 255), ow=4)
    L.append((fin(p), 0.9, 0.95))
    return L


# ------------------------------------------------------------------ H: interior de un coche
def bg_car():
    L = []
    p = layer()
    full(p, H_("#12141a"), H_("#2a2e36"), 90)
    # parabrisas con calle borrosa
    p.shape(smooth([(60, 200), (1020, 200), (1060, 760), (20, 760)], True, 6), grad=(H_("#8a9a88"), H_("#4a5a52"), 90))
    for i in range(6):
        glow(p, 120 + i * 170, 560, 50, [H_("#e8e0c0"), H_("#c05040"), H_("#406080")][i % 3], 0.5)
    L.append((fin(p).filter(ImageFilter.GaussianBlur(10)), 0.4, 0.5))
    p = layer()
    p.shape([(-MX, 160), (W + MX, 160), (W + MX, 190), (-MX, 190)], fill=(8, 8, 10, 255))
    rect(p, -MX, -MY, 100, 800, fill=(10, 10, 12, 255)); rect(p, 980, -MY, W + MX, 800, fill=(10, 10, 12, 255))
    p.ellipse(540, 120, 150, 40, fill=(14, 14, 16, 255), outline=(40, 40, 46, 255), ow=4)   # retrovisor
    p.shape(smooth([(-MX, 1260), (400, 1180), (W + MX, 1240), (W + MX, H + MY), (-MX, H + MY)], True, 6), grad=(H_("#1c1c20"), H_("#08080a"), 90))
    p.ellipse(840, 1560, 330, 330, fill=(14, 14, 16, 255), outline=(50, 50, 56, 255), ow=10)   # volante
    p.ellipse(840, 1560, 80, 80, fill=(24, 24, 28, 255))
    rect(p, 120, 1380, 420, 1470, fill=(20, 20, 24, 255), outline=(50, 50, 56, 255), ow=3)   # guantera
    L.append((fin(p), 1.0, 1.0))
    return L


# ------------------------------------------------------------------ I: gasolinera antigua (sepia)
def bg_oldstation():
    L = []
    p = layer()
    full(p, H_("#e8dcc0"), H_("#c9b48a"), 90)
    for i in range(10):
        x = -50 + i * 120
        rect(p, x, 700, x + 90, 1200, fill=(160, 140, 110, 160))
    rect(p, 400, 430, 1000, 560, fill=H_("#c43a2a"), outline=(60, 20, 14, 255), ow=4)
    p.ellipse(220, 360, 120, 120, fill=H_("#d63a2a"), outline=(60, 20, 14, 255), ow=6)
    text(p, "GAS", 220, 360, 64, H_("#f6e8c8"))
    text(p, "FUEL STATION", 700, 495, 40, H_("#f6e8c8"))
    for dx in (0, 150, 300):
        rect(p, 520 + dx, 760, 570 + dx, 1240, fill=(150, 130, 100, 255))
    glow(p, 540, 700, 400, H_("#fff2cc"), 0.4)
    L.append((fin(p), 0.5, 0.5))
    p = layer()
    p.shape([(-MX, 1360), (W + MX, 1360), (W + MX, H + MY), (-MX, H + MY)], grad=(H_("#a8946c"), H_("#5a4830"), 90))
    L.append((fin(p), 1.0, 1.0))
    return L


def bg_pump_front():
    """Surtidor 'PREMIUM / REGULAR' en primer plano medio para la escena del surtidor."""
    p = layer()
    rect(p, 40, 520, 460, 1480, grad=(H_("#e0702a"), H_("#a03e14"), 0), outline=(50, 20, 8, 255), ow=6)
    rect(p, 70, 560, 430, 700, fill=H_("#c8c0a8"), outline=(50, 20, 8, 255), ow=4)
    text(p, "FUEL STATION", 250, 600, 30, H_("#3a2a14"))
    rect(p, 90, 730, 410, 850, fill=H_("#b8c0a8"), outline=(50, 20, 8, 255), ow=4)
    rect(p, 100, 880, 400, 1020, fill=H_("#f0d8a0"), outline=(50, 20, 8, 255), ow=4)
    text(p, "PREMIUM", 250, 950, 50, H_("#a02a1a"))
    rect(p, 100, 1060, 400, 1200, fill=H_("#e8e0c8"), outline=(50, 20, 8, 255), ow=4)
    text(p, "REGULAR", 250, 1130, 50, H_("#3a3a3a"))
    return fin(p)


# ------------------------------------------------------------------ J: fondo negro con luz roja
def bg_void():
    p = layer()
    full(p, H_("#050204"), H_("#12040a"), 90)
    glow(p, 540, 760, 620, H_("#a0101c"), 0.55)
    return [(fin(p), 0.3, 0.3)]


BUILDERS = dict(station=bg_station, highway=bg_highway, tvspot=bg_tvspot, office=bg_office, engine=bg_engine,
                garage=bg_garage, living=bg_living, car=bg_car, oldstation=bg_oldstation, void=bg_void)
