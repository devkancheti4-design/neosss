"""S05 the flagship never forgets (16 s): 12 mixed skills arrive one after another; 11 real skills are learned and kept,
the noise is never answered. Sources: RESEARCH.md section 66 (all laws: 11 / 11 / 11 of 11, 0% wrong, never answering the
noise, finished skills bit for bit), section 67 (backprop on the identical stream, sequential: 0 / 0 / 0)."""
from jarlib import *

SECONDS = 16
SKILLS = ["mod 97", "parity 10", "mod 89", "parity 12", "digit sum 4", "mod 83", "NOISE", "parity 14", "mod 79",
          "digit sum 5", "parity 11", "mod 73"]


def build(pct):
    setup(SECONDS, pct)
    floor(strength=0.4)
    studio(key=800, rim=700, rim_color=C["amber"], target=(0, 0, 1.6))
    T = mats()
    pedestal("ped", (0, 0, 0), C["amber"])
    j = jar("flag", C["amber"], (0, 0, 0.36), R=0.9, H=1.95, seed=4)
    glow_strength(j["core"].data.materials[0]).default_value = 0.18
    spin(j["root"], 1, f(SECONDS), turns=0.04)
    cam, tgt = camera((-1.2, -11.2, 3.6), (0, 0, 2.2), lens=35)
    move(cam, [(1, (-1.2, -11.2, 3.6)), (f(SECONDS), (1.2, -10.6, 3.3))], "SINE", "EASE_IN_OUT")
    hud = hud_root(cam)
    slot = 0
    for k, name in enumerate(SKILLS):
        t0 = 0.8 + 0.72 * k
        noise = name == "NOISE"
        col = C["red"] if noise else C["amber"]
        cd = card(f"sk{k}", name, (7.0, -0.7, 1.3), col, width=1.55, height=0.36, size=0.13)
        key(cd, "scale", 1, (0.0001,) * 3, "CONSTANT")
        key(cd, "scale", f(t0), (1, 1, 1), "CONSTANT")
        key(cd, "location", f(t0), (7.0, -0.7, 1.3), "QUART", "EASE_OUT")
        key(cd, "location", f(t0 + 0.5), (1.55, -0.7, 1.3), "QUAD", "EASE_IN")
        if noise:
            key(cd, "location", f(t0 + 0.7), (1.15, -0.7, 1.3), "QUAD", "EASE_OUT")
            key(cd, "location", f(t0 + 1.3), (2.6, -1.4, 0.2), "QUAD", "EASE_IN")
            key(cd, "rotation_euler", f(t0 + 0.7), (0, 0, 0), "QUAD", "EASE_IN")
            key(cd, "rotation_euler", f(t0 + 1.3), (0.6, 0.9, 0.4), "CONSTANT")
            key(cd, "scale", f(t0 + 1.3), (1, 1, 1), "EXPO", "EASE_IN")
            key(cd, "scale", f(t0 + 1.6), (0.0001,) * 3, "CONSTANT")
            continue
        key(cd, "location", f(t0 + 0.75), (0.0, 0.0, 1.6), "CONSTANT")
        key(cd, "scale", f(t0 + 0.5), (1, 1, 1), "QUAD", "EASE_IN")
        key(cd, "scale", f(t0 + 0.75), (0.0001,) * 3, "CONSTANT")
        a = math.radians(165 - slot * 15)
        pos = (2.75 * math.cos(a), 0.3, 2.0 + 2.15 * math.sin(a))
        tok = box(f"kept{k}", (0.34, 0.12, 0.34), pos, metal(f"kept{k}_m", C["gold"], 0.25, emit=C["amber"], strength=2.5),
                  None, bev=0.03)
        appear(tok, f(t0 + 0.8), 10)
        lab = text(name, 0.1, (pos[0], pos[1] - 0.1, pos[2] - 0.33), (90, 0, 0), FONT_BOLD, T["ice"], extrude=0.003)
        appear(lab, f(t0 + 0.9), 8)
        slot += 1
    hud_text(hud, "12 skills, one after another", 0, 1.25, 0.15, T["ice"], f(0.4), out=f(9.8))
    hud_text(hud, "noise: nothing locks, it never answers", 0, -1.25, 0.1, T["red"], f(5.9), out=f(8.6))
    # the comparison on the identical stream
    rows = ((-0.5, "the jar", 11, C["amber"], T["gold"], "11 of 11 kept"),
            (-0.88, "backprop, same stream", 0, C["steel"], T["grey"], "0 of 11 kept"))
    for y, lab, n, col, tm, val in rows:
        hud_text(hud, lab, -2.45, y, 0.1, tm, f(10.2), align="LEFT", stagger=0.3)
        hud_bar(hud, -2.45, y - 0.15, max(0.02, 1.25 * n / 11), col, f(10.5), f(11.6), height=0.09, name="hb" + lab[:4])
        hud_text(hud, val, -2.45 + (1.35 if n else 0.1), y - 0.18, 0.09, tm, f(11.4), align="LEFT", stagger=0.3)
    hud_text(hud, "0% wrong  ·  3 fresh seeds", -2.45, -1.2, 0.075, T["foot"], f(12.0), align="LEFT", stagger=0.15)
    hud_text(hud, "RESEARCH §66–67", -2.45, -1.32, 0.075, T["foot"], f(12.2), align="LEFT", stagger=0.15)
