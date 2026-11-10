"""S01 cold open (10 s): the flagship jar assembles from flying plates; THE JAR flips in."""
from jarlib import *

SECONDS = 10


def build(pct):
    setup(SECONDS, pct)
    floor()
    studio(key=900, rim=900, rim_color=C["amber"])
    light("AREA", (-3, -4, 1.0), 300, C["cyan"], 2, (0, 0, 1.2), "low_cyan", specular=0.3)
    pedestal("ped", (0, 0, 0), C["amber"])
    j = jar("flag", C["amber"], (0, 0, 0.36), R=1.0, H=2.1, seed=1)
    end = assemble(j, f(0.5), dur=34, stagger=30)
    spin(j["root"], 1, f(SECONDS), turns=0.03)
    for k, c in enumerate(j["cells"]):
        cell_settle(c, end + 2 + k * 3, end + 30 + k * 3, -140 + 40 * k, 22.5 * (3 + k))
    gold = metal("gold", C["gold"], 0.18, emit=C["amber"], strength=0.9)
    ice = metal("ice", C["ice"], 0.3, 0.2, emit=C["ice"], strength=0.6)
    title("THE JAR", 0.95, (0, -0.3, 4.55), gold, f(3.6), stagger=2.0, dur=14, extrude=0.06)
    title("a learning method built on exact laws", 0.25, (0, -0.3, 3.82), ice, f(5.0), fnt=FONT_BOLD, stagger=0.5,
          dur=10, extrude=0.01)
    title("no gradients  ·  answers only when sure", 0.21, (0, -0.3, 3.46), ice, f(6.2), fnt=FONT_BOLD, stagger=0.45,
          dur=10, extrude=0.01)
    cam, tgt = camera((0, -15, 7.5), (0, 0, 1.4), lens=38)
    move(cam, [(1, (0, -15, 7.5)), (f(4.2), (0.3, -9.2, 3.0)), (f(SECONDS), (1.6, -8.8, 2.9))])
    move(tgt, [(1, (0, 0, 1.2)), (f(4.2), (0, 0, 2.55)), (f(SECONDS), (0.15, 0, 2.6))])
