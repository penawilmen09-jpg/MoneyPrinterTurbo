"""Guion visual: escenas en el orden del video original, con cámara, personajes y gestos."""
from script import LINES

W, H = 1080, 1920
REST_FIST = (8, -6, "fist")
REST_OPEN = (7, -10, "open")
HIP = (38, -105, "fist")
CROSS = (14, -122, "fist")
EXPLAIN = (28, 112, "open")
POINT = (28, 62, "point")
FRONT = (22, 85, "open")
EAR = (62, 118, "open")

# cada personaje: name, hx, hy (centro de cabeza en escenario), sc (escala), crop (diseño), speaks ('R','W'),
# rest=(arm_l, arm_r), tr = pistas {param: [(t,valor),...]}
STATION_CROP_RAB = (-300, -520, 300, 760)
STATION_CROP_WOLF = (-330, -480, 330, 800)

SCENES = [
 # ------------------------------------------------------------------ 1. gasolinera (diálogo)
 dict(id="s1a", t0=0.0, t1=3.5, bg="station", front_from=4, inset=False, fx=["dust", "bokeh"],
      cam=[(0, 540, 900, 1.0), (3.5, 560, 860, 1.12)],
      chars=[dict(name="conejo", hx=290, hy=840, sc=1.25, crop=STATION_CROP_RAB, speaks="R", rest=(REST_FIST, POINT),
                  tr=dict(emo=[(0, 0.5), (3.4, 0.2)], look=[(0, (0.6, -0.1))], brow=[(0, 0.3)])),
             dict(name="lobo", hx=770, hy=800, sc=1.25, crop=STATION_CROP_WOLF, speaks=None, rest=(REST_FIST, (22, -70, "grip")),
                  tr=dict(look=[(0, (-0.5, 0.1))], smile=[(0, 0.7)], head_rot=[(0, -3), (3.5, 3)]))]),
 dict(id="s1b", t0=3.5, t1=5.8, bg="station", front_from=4, fx=["dust", "bokeh"],
      cam=[(3.5, 540, 900, 1.05), (5.8, 540, 880, 1.15)],
      chars=[dict(name="lobo", hx=540, hy=900, sc=2.3, crop=(-330, -520, 330, 520), speaks="W", rest=(REST_FIST, (22, -70, "grip")),
                  tr=dict(emo=[(3.5, 0.2), (5.0, 0.7)], head_rot=[(3.5, 6), (5.8, -4)], look=[(3.5, (0.3, 0.0))], smile=[(3.5, 0.9)]))]),
 dict(id="s1c", t0=5.8, t1=9.7, bg="station", front_from=4, fx=["dust", "bokeh"],
      cam=[(5.8, 540, 900, 1.05), (9.7, 540, 880, 1.15)],
      chars=[dict(name="conejo", hx=540, hy=1010, sc=1.95, crop=(-300, -560, 300, 560), speaks="R", rest=((8, -6, "fist"), (30, 100, "point")),
                  tr=dict(emo=[(5.8, 0.4), (9.0, 0.6)], head_rot=[(5.8, -4), (9.7, 5)], brow=[(5.8, 0.5)], smile=[(5.8, 0.5)]))]),
 dict(id="s1d", t0=9.7, t1=13.0, bg="station", front_from=4, fx=["dust", "bokeh"],
      cam=[(9.7, 540, 900, 1.12), (13.0, 540, 880, 1.02)],
      chars=[dict(name="lobo", hx=540, hy=900, sc=2.3, crop=(-330, -520, 330, 520), speaks="W", rest=(REST_FIST, (22, -70, "grip")),
                  tr=dict(emo=[(9.7, 0.3)], head_rot=[(9.7, -5), (13.0, 5)], look=[(9.7, (0.0, 0.0)), (12.0, (0.5, 0.2))], smile=[(9.7, 1.0)]))]),
 # ------------------------------------------------------------------ 2. Estados Unidos, años 90 (valla)
 dict(id="s2", t0=13.0, t1=19.6, bg="highway", front_from=4, inset=True, fx=["cars", "dust"],
      cam=[(13.0, 540, 1300, 1.15), (16.0, 560, 1150, 1.08), (19.6, 540, 900, 1.02)], chars=[]),
 # ------------------------------------------------------------------ 3. spot de TV: "bajar mantenimiento"
 dict(id="s3", t0=19.6, t1=22.7, bg="tvspot", front_from=1, inset=True, fx=["tvflicker", "tvlabel"],
      cam=[(19.6, 540, 900, 1.0), (22.7, 540, 940, 1.12)],
      chars=[dict(name="mecanico_tv", hx=540, hy=860, sc=1.7, crop=(-300, -300, 300, 760), speaks=None, rest=(CROSS, CROSS),
                  tr=dict(smile=[(19.6, 1.0)], arm_r=[(19.6, CROSS), (21.0, CROSS), (21.7, (34, 70, "point"))], head_rot=[(19.6, 0), (21.7, -4)],
                          look=[(19.6, (0, 0))], brow=[(19.6, 0.4)]))]),
 # ------------------------------------------------------------------ 4. regulador (1996)
 dict(id="s4", t0=22.7, t1=27.0, bg="office", front_from=1, inset=True, fx=["dust", "tvflicker_soft"],
      cam=[(22.7, 540, 900, 1.15), (27.0, 540, 940, 1.02)],
      chars=[dict(name="regulador", hx=480, hy=880, sc=1.7, crop=(-300, -300, 300, 760), speaks=None, rest=(REST_FIST, REST_FIST),
                  tr=dict(emo=[(22.7, 0.9)], brow=[(22.7, -0.2)], smile=[(22.7, -0.8)], head_rot=[(22.7, -2), (24.8, 3), (26.8, -3)],
                          arm_r=[(22.7, (20, 40, "grip")), (24.7, (20, 40, "grip")), (25.3, (80, 70, "fist")), (25.9, (6, -10, "fist"))],
                          arm_l=[(22.7, (14, -70, "open")), (26.9, (14, -70, "open"))],
                          look=[(22.7, (0.3, 0.4)), (24.8, (0, 0))], blinkmul=[(22.7, 0.5)]),
                  shake=[25.9])]),
 # ------------------------------------------------------------------ 5. motor en corte: detergentes
 dict(id="s5", t0=27.0, t1=31.2, bg="engine", front_from=1, inset=True, fx=["piston", "dust"],
      cam=[(27.0, 540, 980, 1.0), (31.2, 540, 1000, 1.12)],
      chars=[dict(name="mecanico_viejo", hx=230, hy=760, sc=1.25, crop=(-300, -300, 300, 760), speaks=None, rest=(HIP, (30, 95, "point")),
                  tr=dict(smile=[(27.0, 0.8)], look=[(27.0, (0.9, 0.3))], head_rot=[(27.0, 4), (30, -3)], arm_r=[(27.0, (30, 95, "point")), (29.0, (20, 110, "open")), (30.5, (30, 95, "point"))])),
             dict(name="mecanico_joven", hx=850, hy=760, sc=1.25, crop=(-300, -300, 300, 760), speaks=None, rest=(REST_OPEN, REST_FIST),
                  tr=dict(smile=[(27.0, 1.0)], eye_wide=[(27.0, 0.6)], look=[(27.0, (-0.9, 0.3))], brow=[(27.0, 0.8)], arm_l=[(27.0, (35, 115, "open")), (29.5, (50, 100, "open")), (31, (35, 115, "open"))]))]),
 # ------------------------------------------------------------------ 6. mecánico escucha el motor (octanaje / pique)
 dict(id="s6", t0=31.2, t1=35.7, bg="garage", front_from=2, inset=True, fx=["steam", "dust"],
      cam=[(31.2, 520, 900, 1.0), (35.7, 540, 940, 1.14)],
      chars=[dict(name="mecanico_oido", hx=520, hy=820, sc=1.6, crop=(-320, -300, 320, 700), speaks=None, rest=(HIP, EAR),
                  tr=dict(emo=[(31.2, 0.6), (34.0, 0.9)], brow=[(31.2, -0.3)], head_rot=[(31.2, -8), (34, -10)], head_dx=[(31.2, 20)], look=[(31.2, (0.4, 0.5))],
                          arm_r=[(31.2, EAR), (33.6, EAR), (34.2, (20, 80, "fist"))], eye_wide=[(31.2, 0), (34.0, 0.7)]),
                  shake=[34.1, 34.5])]),
 # ------------------------------------------------------------------ 7. la petrolera en la tele (1997) – familia
 dict(id="s7", t0=35.7, t1=40.3, bg="living", front_from=1, inset=True, fx=["tvglow", "dust"],
      cam=[(35.7, 540, 1000, 1.0), (40.3, 540, 760, 1.2)],
      chars=[dict(name="papa", hx=290, hy=800, sc=1.0, crop=(-260, -260, 260, 700), speaks=None, rest=(REST_FIST, REST_FIST),
                  tr=dict(look=[(35.7, (0.6, -0.8))], emo=[(35.7, 0.3)], brow=[(35.7, 0.5)])),
             dict(name="mama", hx=800, hy=810, sc=1.0, crop=(-260, -260, 260, 700), speaks=None, rest=(REST_FIST, (10, 70, "fist")),
                  tr=dict(look=[(35.7, (-0.6, -0.8))], emo=[(35.7, -0.8)], eye_wide=[(35.7, 0.5)], arm_r=[(35.7, (10, 140, "fist"))])),
             dict(name="nino", hx=480, hy=960, sc=0.9, crop=(-240, -240, 240, 560), speaks=None, rest=(REST_FIST, REST_FIST),
                  tr=dict(look=[(35.7, (0.3, -0.9))], eye_wide=[(35.7, 0.7)])),
             dict(name="nina", hx=650, hy=990, sc=0.85, crop=(-240, -240, 240, 540), speaks=None, rest=(REST_FIST, REST_FIST),
                  tr=dict(look=[(35.7, (-0.3, -0.9))], eye_wide=[(35.7, 0.8)])),
             dict(name="perro", hx=930, hy=1010, sc=0.8, crop=(-280, -280, 280, 560), speaks=None, rest=(None, None),
                  tr=dict(look=[(35.7, (-0.5, -0.8))], head_rot=[(35.7, 8), (38, -8)]))]),
 # ------------------------------------------------------------------ 8. el conductor abre el manual
 dict(id="s8", t0=40.3, t1=42.2, bg="car", front_from=1, inset=True, fx=["dust"],
      cam=[(40.3, 540, 960, 1.0), (42.2, 540, 940, 1.1)],
      chars=[dict(name="conductor", hx=430, hy=900, sc=1.7, crop=(-300, -300, 300, 700), speaks=None, rest=((40, 120, "grip"), (40, 120, "grip")),
                  tr=dict(eye_wide=[(40.3, 0.9)], emo=[(40.3, -0.7)], brow=[(40.3, 0.9)], look=[(40.3, (0.0, 0.7))], head_rot=[(40.3, 2), (42.2, -3)]),
                  prop="manual")]),
 # ------------------------------------------------------------------ 9. surtidor "Premium"
 dict(id="s9", t0=42.2, t1=46.2, bg="oldstation", front_from=3, inset=True, fx=["dust"],
      cam=[(42.2, 600, 960, 1.0), (46.2, 620, 920, 1.14)],
      chars=[dict(name="surtidor", hx=650, hy=840, sc=1.6, crop=(-300, -300, 300, 780), speaks=None, rest=(REST_FIST, (28, 40, "grip")),
                  tr=dict(smile=[(42.2, 1.0)], emo=[(42.2, 0.4)], brow=[(42.2, 0.5)], head_rot=[(42.2, 4), (46.2, -4)], look=[(42.2, (0.2, 0))],
                          arm_r=[(42.2, (28, 40, "grip")), (44.5, (36, 70, "grip"))]))]),
 # ------------------------------------------------------------------ 10-15. regreso a la gasolinera: lobo y conejo
 dict(id="s10", t0=46.2, t1=55.6, bg="station", front_from=4, fx=["dust", "bokeh"],
      cam=[(46.2, 600, 880, 1.0), (55.6, 700, 840, 1.22)],
      chars=[dict(name="conejo", hx=300, hy=900, sc=1.0, crop=STATION_CROP_RAB, speaks=None, rest=(REST_FIST, REST_FIST),
                  tr=dict(emo=[(46.2, -0.6)], look=[(46.2, (0.7, 0.0))], eye_wide=[(46.2, 0.4), (54, 0.2)], brow=[(46.2, 0.6)], smile=[(46.2, -0.4)])),
             dict(name="lobo", hx=730, hy=790, sc=1.35, crop=STATION_CROP_WOLF, speaks="W", rest=((10, -8, "fist"), (24, -72, "grip")),
                  tr=dict(smile=[(46.2, 0.9)], look=[(46.2, (-0.4, 0.1))], head_rot=[(46.2, 3), (55.6, -3)]))]),
 dict(id="s11", t0=55.6, t1=60.6, bg="station", front_from=4, fx=["dust", "bokeh"],
      cam=[(55.6, 540, 900, 1.05), (60.6, 540, 900, 1.2)],
      chars=[dict(name="lobo", hx=540, hy=900, sc=2.3, crop=(-330, -520, 330, 520), speaks="W", rest=(REST_FIST, (22, -70, "grip")),
                  tr=dict(smile=[(55.6, 0.9)], head_rot=[(55.6, -3), (60.6, 4)], emo=[(55.6, 0.2), (58.5, 0.6)], look=[(55.6, (0.2, 0.0))]))]),
 dict(id="s12", t0=60.6, t1=64.6, bg="station", front_from=4, fx=["dust", "bokeh"],
      cam=[(60.6, 540, 940, 1.0), (64.6, 540, 900, 1.12)],
      chars=[dict(name="lobo", hx=520, hy=820, sc=1.75, crop=(-330, -480, 330, 800), speaks="W", rest=(HIP, (28, 80, "open")),
                  tr=dict(smile=[(60.6, 0.8)], head_rot=[(60.6, 5), (64.6, -2)], look=[(60.6, (0.4, 0.1))], brow=[(60.6, 0.2)]))]),
 dict(id="s13", t0=64.6, t1=68.3, bg="station", front_from=4, fx=["dust", "bokeh"],
      cam=[(64.6, 540, 930, 1.0), (68.3, 540, 900, 1.12)],
      chars=[dict(name="conejo", hx=540, hy=1010, sc=1.95, crop=(-300, -560, 300, 560), speaks="R", rest=(REST_FIST, REST_FIST),
                  tr=dict(emo=[(64.6, -1.0)], smile=[(64.6, -1.0)], head_rot=[(64.6, 6), (68.3, 9)], look=[(64.6, (0.5, 0.6)), (67.0, (0.2, 0.7))], brow=[(64.6, 0.5)], blinkmul=[(64.6, 1.5)]))]),
 dict(id="s14", t0=68.3, t1=76.3, bg="station", front_from=4, fx=["dust", "bokeh"],
      cam=[(68.3, 540, 900, 1.0), (72.3, 500, 880, 1.15), (76.3, 560, 900, 1.05)],
      chars=[dict(name="lobo", hx=540, hy=800, sc=1.8, crop=(-330, -480, 330, 800), speaks="W", rest=(HIP, (28, 80, "open")),
                  tr=dict(smile=[(68.3, 0.8)], head_rot=[(68.3, -4), (72, 4), (76.3, 0)], look=[(68.3, (0.0, 0.2))], brow=[(68.3, 0.3)]))]),
 dict(id="s15", t0=76.3, t1=81.4, bg="void", front_from=1, fx=["embers"],
      cam=[(76.3, 540, 960, 1.0), (81.4, 540, 940, 1.14)],
      chars=[dict(name="lobo", hx=540, hy=900, sc=2.5, crop=(-330, -520, 330, 520), speaks="W", rest=(REST_FIST, REST_FIST),
                  tr=dict(emo=[(76.3, 0.3), (78.9, 1.0)], smile=[(76.3, 1.0)], head_rot=[(76.3, 3), (81.4, -3)], iris=[(76.3, 1)], brow=[(76.3, 0.2)]), redeyes=True)]),
]
