"""S09 what's next (9 s): the open problems on record.
Sources: RESEARCH.md section 76 (Z2: mod 997 from 0.5% of the table failed; the room cap filled first), section 75 (P3: the
jar-trained network is 21-28 points below a truth-trained one; it never sees what the jar never locked)."""
from jarlib import *

SECONDS = 9


def build(pct):
    setup(SECONDS, pct)
    floor(strength=0.38)
    studio(key=700, rim=650, rim_color=C["amber"], target=(0, 0, 1.6))
    T = mats()
    pedestal("ped", (0, 0, 0), C["amber"])
    j = jar("flag", C["amber"], (0, 0, 0.36), R=0.9, H=1.95, seed=9)
    glow_strength(j["core"].data.materials[0]).default_value = 0.2
    spin(j["root"], 1, f(SECONDS), turns=0.06)
    for i, c in enumerate(j["cells"]):
        cell_settle(c, f(0.3 + 0.2 * i), f(2.5 + 0.2 * i), 30 * i, 22.5 * (1 + 3 * i))
    cam, tgt = camera((0, -9.8, 2.8), (0, 0, 1.62), lens=35)
    move(cam, [(1, (0, -9.8, 2.8)), (f(SECONDS), (0.4, -9.0, 2.6))], "SINE", "EASE_IN_OUT")
    hud = hud_root(cam)
    hud_text(hud, "mod 997 from 0.5% of the table: not yet", 0, 1.22, 0.15, T["gold"], f(0.5))
    hud_text(hud, "the room for derived facts fills up first  ·  RESEARCH §76", 0, 1.02, 0.095, T["ice"], f(1.1))
    hud_text(hud, "a jar-trained network: 21–28 points below a truth-trained one", 0, -1.02, 0.13, T["gold"], f(2.8))
    hud_text(hud, "it never sees what the jar abstained on  ·  RESEARCH §75", 0, -1.2, 0.095, T["ice"], f(3.4))
