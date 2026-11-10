"""S03 the jar family (14 s): FLAGSHIP (private, the full jar), MEMJAR (product, exact memory), MEMRECALL (open source,
Apache-2.0), each assembling on its pedestal as the camera arrives."""
from jarlib import *

SECONDS = 14


def build(pct):
    setup(SECONDS, pct)
    floor(strength=0.42)
    studio(key=900, rim=700, rim_color=C["cyan"], target=(0, 0, 1.4))
    T = mats()
    specs = [("flag", "FLAGSHIP", "private  ·  the full jar", C["amber"], -4.4, T["gold"], 0.2),
             ("mem", "MEMJAR", "product  ·  exact memory", C["cyan"], 0.0, T["cyan"], 3.3),
             ("rec", "MEMRECALL", "open source  ·  Apache-2.0", C["green"], 4.4, T["green"], 6.7)]
    for k, (nm, label, sub, col, x, tm, t0) in enumerate(specs):
        pedestal(nm + "_ped", (x, 0, 0), col)
        j = jar(nm, col, (x, 0, 0.36), R=0.95, H=2.0, seed=10 + k)
        end = assemble(j, f(t0), dur=24, spread=5, stagger=18)
        for i, c in enumerate(j["cells"]):
            cell_settle(c, end + i * 2, end + 24 + i * 2, -120 + 30 * i, 22.5 * (2 + 3 * i))
        plate(nm + "_plate", (x, -1.72, 0.42), (2.7, 0.08, 0.66), edge_color=col)
        title(label, 0.25, (x, -1.79, 0.5), tm, f(t0 + 1.4), stagger=0.8, dur=9)
        title(sub, 0.115, (x, -1.79, 0.27), T["ice"], f(t0 + 1.9), fnt=FONT_BOLD, stagger=0.22, dur=8, extrude=0.008)
    cam, tgt = camera((-4.4, -6.6, 2.3), (-4.4, 0, 1.3), lens=35)
    move(cam, [(1, (-4.6, -7.6, 2.5)), (f(3.2), (-4.2, -7.2, 2.4)), (f(4.4), (0, -7.4, 2.5)), (f(6.6), (0.2, -7.2, 2.4)),
               (f(7.8), (4.4, -7.4, 2.5)), (f(9.6), (4.6, -7.2, 2.4)), (f(11.6), (0, -14.6, 4.6)),
               (f(SECONDS), (0, -13.9, 4.3))], "QUART", "EASE_IN_OUT")
    move(tgt, [(1, (-4.4, 0, 1.3)), (f(3.2), (-4.4, 0, 1.3)), (f(4.4), (0, 0, 1.3)), (f(6.6), (0, 0, 1.3)),
               (f(7.8), (4.4, 0, 1.3)), (f(9.6), (4.4, 0, 1.3)), (f(11.6), (0, 0, 1.15))], "QUART", "EASE_IN_OUT")
    hud = hud_root(cam)
    hud_text(hud, "three jars  ·  one method", 0, -1.22, 0.13, T["ice"], f(11.4))
