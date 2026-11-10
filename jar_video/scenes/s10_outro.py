"""S10 outro (8 s): the three jars; THE JAR."""
from jarlib import *

SECONDS = 8


def build(pct):
    setup(SECONDS, pct)
    floor(strength=0.45)
    studio(key=900, rim=700, rim_color=C["amber"], target=(0, 0, 1.4))
    T = mats()
    for k, (nm, col, x) in enumerate((("flag", C["amber"], -3.6), ("mem", C["cyan"], 0.0), ("rec", C["green"], 3.6))):
        pedestal(nm + "_ped", (x, 0, 0), col, R=1.3)
        j = jar(nm, col, (x, 0, 0.36), R=0.85, H=1.85, seed=30 + k)
        glow_strength(j["core"].data.materials[0]).default_value = 0.2
        spin(j["root"], 1, f(SECONDS), turns=0.04 * (1 if k % 2 == 0 else -1))
    cam, tgt = camera((0, -9.5, 2.2), (0, 0, 1.6), lens=35)
    move(cam, [(1, (0, -9.5, 2.2)), (f(SECONDS), (0, -14.0, 6.0))], "SINE", "EASE_IN_OUT")
    move(tgt, [(1, (0, 0, 1.6)), (f(SECONDS), (0, 0, 2.6))], "SINE", "EASE_IN_OUT")
    title("THE JAR", 1.0, (0, -0.4, 4.7), T["gold"], f(1.0), stagger=2.0, dur=14, extrude=0.06)
    title("the exact core of machines training machines", 0.26, (0, -0.4, 3.95), T["ice"], f(2.4), fnt=FONT_BOLD,
          stagger=0.35, dur=10, extrude=0.01)
    title("flagship  ·  memjar  ·  memrecall", 0.2, (0, -0.4, 3.55), T["grey"], f(3.6), fnt=FONT_BOLD, stagger=0.4,
          dur=10, extrude=0.008)
