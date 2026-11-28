"""Guion extraído del video de referencia (ASR con faster-whisper, revisado).

Cada línea: id, hablante (N narrador/lobo, R conejo, W lobo en pantalla),
ventana de tiempo original (inicio, fin), texto hablado y texto en pantalla.
No se inventan diálogos: el texto es el del video original.
"""
LINES = [
 dict(id=1,  who="R", t0=0.00,  t1=3.26,  say="¿La normal? Por cincuenta centavos más, le cuidas el motor.", show="¿La normal? Por 50 centavos más, le cuidas el motor."),
 dict(id=2,  who="W", t0=3.78,  t1=5.40,  say="¿Cuidarlo? ¿Según quién?", show="¿Cuidarlo? ¿Según quién?"),
 dict(id=3,  who="R", t0=5.88,  t1=9.36,  say="Según las petroleras. Por algo la llaman Premium.", show="Según las petroleras. Por algo la llaman Premium."),
 dict(id=4,  who="W", t0=9.84,  t1=12.40, say="Las mismas que te la venden. Observa.", show="Las mismas que te la venden. Observa."),
 dict(id=5,  who="N", t0=13.48, t1=15.50, say="Estados Unidos, años noventa.", show="Estados Unidos, años 90."),
 dict(id=6,  who="N", t0=16.02, t1=22.02, say="Una gran petrolera anuncia su gasolina de más octanos. Con el poder de bajar lo que gastas en mantenimiento.", show="Una gran petrolera anuncia su gasolina de más octanos. Con el poder de bajar lo que gastas en mantenimiento."),
 dict(id=7,  who="N", t0=22.96, t1=23.60, say="Mil novecientos noventa y seis.", show="1996.", weights={"1996.":14}),
 dict(id=8,  who="N", t0=24.86, t1=26.80, say="El regulador del comercio la denuncia.", show="El regulador del comercio la denuncia."),
 dict(id=9,  who="N", t0=26.80, t1=30.30, say="Toda gasolina ya lleva detergentes que limpian el motor.", show="Toda gasolina ya lleva detergentes que limpian el motor."),
 dict(id=10, who="N", t0=30.66, t1=34.78, say="Pero el octanaje no da más fuerza. Solo evita que el motor pique.", show="Pero el octanaje no da más fuerza. Solo evita que el motor pique."),
 dict(id=11, who="N", t0=35.62, t1=36.20, say="Mil novecientos noventa y siete.", show="1997.", weights={"1997.":14}),
 dict(id=12, who="N", t0=37.50, t1=41.78, say="La petrolera tiene que salir en la tele diciendo, mira el manual de tu coche.", show="La petrolera tiene que salir en la tele diciendo, mira el manual de tu coche."),
 dict(id=13, who="N", t0=42.20, t1=45.88, say="Cuando algo se llama Premium, tu cabeza paga por la palabra.", show="Cuando algo se llama Premium, tu cabeza paga por la palabra."),
 dict(id=14, who="N", t0=46.42, t1=47.20, say="En dos mil dieciséis,", show="En 2016,", weights={"2016,":9}),
 dict(id=15, who="W", t0=47.96, t1=52.76, say="el mayor club de automovilistas de Estados Unidos lo probó. En coches que piden la normal,", show="el mayor club de automovilistas de Estados Unidos lo probó. En coches que piden la normal,"),
 dict(id=16, who="W", t0=53.32, t1=55.06, say="la Premium no mejoró nada.", show="la Premium no mejoró nada."),
 dict(id=17, who="W", t0=55.62, t1=60.18, say="Y ese año, sus conductores pagaron dos mil cien millones de dólares de más.", show="Y ese año, sus conductores pagaron 2.100 millones de dólares de más.", weights={"2.100":9}),
 dict(id=18, who="W", t0=60.66, t1=64.14, say="Tu motor no lee la etiqueta, solo entiende de octanos.", show="Tu motor no lee la etiqueta, solo entiende de octanos."),
 dict(id=19, who="R", t0=64.68, t1=67.94, say="Y yo llevo años llenando el tanque de una palabra.", show="Y yo llevo años llenando el tanque de una palabra."),
 dict(id=20, who="W", t0=68.42, t1=69.06, say="Abre el manual.", show="Abre el manual."),
 dict(id=21, who="W", t0=69.68, t1=72.06, say="Si tu coche pide Premium, échale Premium.", show="Si tu coche pide Premium, échale Premium."),
 dict(id=22, who="W", t0=72.58, t1=75.16, say="Si pide la normal, con la normal le sobra.", show="Si pide la normal, con la normal le sobra."),
 dict(id=23, who="W", t0=75.78, t1=78.62, say="Tienes dos opciones, creer lo que te prometen,", show="Tienes dos opciones, creer lo que te prometen,"),
 dict(id=24, who="W", t0=78.98, t1=80.60, say="o aprender y ser el lobo.", show="o aprender y ser el lobo."),
]
TOTAL = 81.4
