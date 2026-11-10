"""S04 the flagship learns hidden structure from little data (22 s).
Sources: RESEARCH.md section 76 (mod 307 from 1.3% of the table 99.4 / 98.6 / 95.5%; addition from 6% 96.5 / 95.7 / 96.0%;
0% wrong; fresh seeds 170-172), section 69 (30-bit parity from 1,500 strings 100 / 100 / 100%, 0% wrong, seeds 120-122),
section 54 (mod 97 from 20% of the table: jar 98-100%, 0% wrong; backprop MLP 0%)."""
from jarlib import *

SECONDS = 22
X0, Y0 = -2.45, 1.25          # HUD claim block, top left


def claim(hud, T, t_in, t_out, head, number_fmt, number_t, label, foot, num_mat):
    hud_text(hud, head, X0, Y0, 0.13, T["ice"], f(t_in), align="LEFT", stagger=0.35, out=f(t_out))
    hud_counter(hud, X0, Y0 - 0.34, 0.3, num_mat, f(number_t), f(number_t + 2.2), number_fmt, out=f(t_out),
                align="LEFT")
    hud_text(hud, label, X0, Y0 - 0.62, 0.11, T["ice"], f(number_t + 1.6), align="LEFT", stagger=0.3, out=f(t_out))
    hud_text(hud, foot, X0, Y0 - 0.8, 0.075, T["foot"], f(number_t + 1.9), align="LEFT", stagger=0.2, out=f(t_out))


def build(pct):
    setup(SECONDS, pct)
    floor(strength=0.4)
    studio(key=800, rim=700, rim_color=C["amber"], target=(0, 0, 1.6))
    T = mats()
    pedestal("ped", (-3.4, 0, 0), C["amber"])
    j = jar("flag", C["amber"], (-3.4, 0, 0.36), R=0.9, H=1.95, seed=3)
    glow_strength(j["core"].data.materials[0]).default_value = 0.18
    spin(j["root"], 1, f(SECONDS), turns=0.05)
    cam, tgt = camera((0.4, -9.8, 2.8), (0.5, 0, 2.0), lens=35)
    move(cam, [(1, (0.4, -9.8, 2.8)), (f(SECONDS), (0.9, -8.9, 2.55))], "SINE", "EASE_IN_OUT")
    hud = hud_root(cam)

    # beats 1-2: the table
    tab, learned, known = tiles("table", 36, (1.9, 0.6, 1.85), size=0.064, gap=0.01, seed=5)
    socket_key(known, 1, 0.013, "CONSTANT")
    socket_key(learned, 1, 0.0, "CONSTANT")
    socket_key(learned, f(3.2), 0.0, "QUART", "EASE_IN_OUT")
    socket_key(learned, f(5.6), 0.972, "CONSTANT")
    socket_key(learned, f(7.3), 0.0, "CONSTANT")
    socket_key(known, f(7.5), 0.06, "CONSTANT")
    socket_key(learned, f(8.6), 0.0, "QUART", "EASE_IN_OUT")
    socket_key(learned, f(10.6), 0.961, "CONSTANT")
    frame_t = text("mod 307  ·  addition table", 0.13, (1.9, 0.55, 3.35), (90, 0, 0), FONT_BOLD, T["grey"], extrude=0.004)
    appear(frame_t, f(0.5), 8)
    vanish(frame_t, f(12.5), 6)
    for nm, t0, t1 in (("ans1", 3.0, 5.6), ("ans2", 8.4, 10.6)):
        stream(nm, [(-3.4, 0, 2.7), (-1.6, 0.2, 3.5), (0.4, 0.5, 2.6), (1.6, 0.6, 1.9)], 34, f(t0), f(t1), travel=22,
               color_of=lambda i: "green", seed=1)
    vanish(tab, f(12.5), 8)
    claim(hud, T, 0.6, 7.0, "taught 1.3% of the mod-307 table",
          lambda t: f"{round(95 * t)}–{round(99 * t)}% right", 3.2, "0% wrong  ·  3 fresh seeds", "RESEARCH §76", T["green"])
    claim(hud, T, 7.4, 12.4, "taught 6% of the addition table",
          lambda t: f"{round(96 * t)}% right", 8.6, "0% wrong  ·  3 fresh seeds", "RESEARCH §76", T["green"])

    # beat 3: 30-bit parity
    rng = random.Random(9)
    for i in range(30):
        x = 0.25 + (i % 10) * 0.36
        z = 2.6 - (i // 10) * 0.42
        m = glow(f"bit{i}_m", C["amber"], 0.3)
        bt = box(f"bit{i}", (0.26, 0.26, 0.26), (x, 0.4, z), m, None, bev=0.02)
        appear(bt, f(12.9 + 0.03 * i), 8)
        on = rng.random() < 0.5
        for t in (13.0, 13.8, 14.6, 15.4, 16.2, 17.0):
            on = on if rng.random() < 0.45 else not on
            socket_key(glow_strength(m), f(t + 0.02 * i), 7.0 if on else 0.25, "CONSTANT")
        vanish(bt, f(17.7), 6)
    lamp = sphere("parity", 0.3, (4.3, 0.4, 2.18), glow("parity_m", C["green"], 9))
    appear(lamp, f(14.0), 10)
    vanish(lamp, f(17.7), 6)
    claim(hud, T, 12.8, 17.6, "30-bit parity, from 1,500 strings",
          lambda t: f"{round(100 * t)}% right", 13.8, "0% wrong  ·  3 of 3 fresh seeds", "RESEARCH §69", T["green"])

    # beat 4: same data, jar vs backprop
    jb = bar("bar_jar", (0.7, 0.4, 0.0), 0.9, 2.6, C["amber"], f(18.3), f(19.4))
    bb = bar("bar_bp", (2.5, 0.4, 0.0), 0.9, 0.02, C["steel"], f(18.5), f(19.4))
    for nm, x, val, lab, tm, h in (("v1", 0.7, "98–100%", "jar", T["gold"], 2.6), ("v2", 2.5, "0%", "backprop", T["grey"], 0.02)):
        title(val, 0.3, (x, 0.0, h + 0.35), tm, f(19.2), stagger=0.8, dur=8)
        title(lab, 0.24, (x, -0.7, 0.2), T["ice"], f(18.6), fnt=FONT_BOLD, stagger=0.6, dur=8)
    hud_text(hud, "mod 97, taught 20% of the table", X0, Y0, 0.13, T["ice"], f(18.0), align="LEFT", stagger=0.35)
    hud_text(hud, "same data, unseen pairs", X0, Y0 - 0.2, 0.1, T["ice"], f(18.4), align="LEFT", stagger=0.3)
    hud_text(hud, "RESEARCH §54", X0, Y0 - 0.36, 0.075, T["foot"], f(18.8), align="LEFT", stagger=0.2)
