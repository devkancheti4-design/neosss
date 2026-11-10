"""S06 jar x transformers: machines training machines (30 s).
Sources: RESEARCH.md section 68 (Qwen2.5-7B-Instruct 4-bit teacher, digit sums, teacher 64-66% right; the jar 75.4 / 78.0 /
76.9% right, 0.4 / 0.2 / 1.0% wrong; repeats the teacher's mistake 0% of the time), section 75 (student network: trained by
the jar on 5,000 questions 72-79%; trained by Qwen directly on all 2,000 answers 25-26%; on the truth 99.6-99.9%),
section 72 (a chain of 4 jars: generations 2-4 equal generation 1 to within 0.4 points; a backprop chain falls 19% -> 13%)."""
from jarlib import *

SECONDS = 30


def build(pct):
    setup(SECONDS, pct)
    floor(strength=0.4)
    studio(key=800, rim=650, rim_color=C["magenta"], target=(0, 0, 1.6))
    T = mats()
    tf = transformer("tf", (-4.8, 0.5, 0.05))
    transformer_pulse(tf, 1, f(9.5), 22)
    pedestal("ped", (0, 0, 0), C["amber"])
    j = jar("flag", C["amber"], (0, 0, 0.36), R=0.85, H=1.9, seed=6)
    glow_strength(j["core"].data.materials[0]).default_value = 0.18
    spin(j["root"], 1, f(SECONDS), turns=0.05)
    net = network("net", (4.8, 0.3, 1.5))
    net["root"].scale = (0.85, 0.85, 0.85)
    es = glow_strength(net["edge_mat"])
    for t in range(10, 19):
        socket_key(es, f(t), 1.6, "SINE", "EASE_IN_OUT")
        socket_key(es, f(t + 0.5), 5.5, "SINE", "EASE_IN_OUT")
    socket_key(es, f(19.2), 2.0)
    rng = random.Random(11)
    kinds = ["green" if rng.random() < 0.65 else "red" for _ in range(90)]
    stream("teach", [(-4.8, 0.5, 2.75), (-3.2, 0.3, 3.6), (-1.4, 0.1, 3.4), (-0.1, 0, 2.8)], 90, f(0.6), f(8.8), 34,
           color_of=lambda i: kinds[i], seed=2)
    rng2 = random.Random(12)
    kinds2 = ["gap" if rng2.random() < 0.26 else "green" for _ in range(90)]
    stream("train", [(0.1, 0, 2.8), (1.6, 0.1, 3.5), (3.3, 0.25, 2.8), (4.2, 0.3, 1.6)], 90, f(9.4), f(18.2), 30,
           color_of=lambda i: kinds2[i], seed=3)
    # the chain of jars, behind
    xs = (-4.5, -1.5, 1.5, 4.5)
    for k, x in enumerate(xs):
        unit = empty(f"chain{k}_root", (x, 6.0, 0))
        pedestal(f"cped{k}", (0, 0, 0), C["amber"], R=0.85, Hp=0.24, parent=unit)
        cj = jar(f"cj{k}", C["amber"], (0, 0, 0.26), R=0.52, H=1.15, seed=20 + k, cells=3, parent=unit)
        glow_strength(cj["core"].data.materials[0]).default_value = 0.25
        appear(unit, f(19.4 + 0.25 * k), 14)
        label = text(f"generation {k + 1}", 0.2, (x, 4.9, 0.12), (90, 0, 0), FONT_BOLD, T["ice"], extrude=0.004)
        appear(label, f(20.0 + 0.3 * k), 8)
    for k in range(3):
        rg = random.Random(30 + k)
        kk = ["gap" if rg.random() < 0.25 else "green" for _ in range(30)]
        stream(f"chain{k}", [(xs[k] + 0.3, 6.0, 1.65), (xs[k] + 1.5, 6.0, 2.5), (xs[k + 1] - 0.3, 6.0, 1.65)], 30,
               f(20.4 + 0.5 * k), f(29.5), 26, color_of=lambda i, kk=kk: kk[i], seed=40 + k)
    cam, tgt = camera((-4.0, -6.8, 2.6), (-4.6, 0.3, 1.4), lens=35)
    move(cam, [(1, (-4.0, -6.8, 2.6)), (f(4.4), (-3.4, -7.4, 2.8)), (f(5.6), (-2.4, -10.6, 3.4)), (f(9.0), (-2.2, -10.4, 3.3)),
               (f(10.2), (2.4, -10.6, 3.4)), (f(18.8), (2.6, -10.2, 3.3)), (f(20.4), (0, -15.8, 7.4)),
               (f(SECONDS), (0, -15.0, 7.0))], "QUART", "EASE_IN_OUT")
    move(tgt, [(1, (-4.6, 0.3, 1.4)), (f(4.4), (-4.4, 0.3, 1.5)), (f(5.6), (-2.2, 0.2, 1.7)), (f(9.0), (-2.2, 0.2, 1.7)),
               (f(10.2), (2.4, 0.2, 1.8)), (f(18.8), (2.4, 0.2, 1.8)), (f(20.4), (0, 3.2, 1.0))], "QUART", "EASE_IN_OUT")
    hud = hud_root(cam)
    # beat A: the transformer teaches; the jar learns from it
    hud_text(hud, "a transformer teaches", 0, 1.22, 0.2, T["magenta"], f(0.6), FONT_TITLE, out=f(4.6))
    hud_text(hud, "Qwen2.5-7B  ·  digit sums  ·  64–66% right", 0, 0.98, 0.12, T["ice"], f(1.2), out=f(4.6))
    hud_text(hud, "RESEARCH §68", 0, 0.84, 0.075, T["foot"], f(1.6), out=f(4.6))
    hud_text(hud, "the jar learns from it", 0, 1.22, 0.2, T["gold"], f(4.9), FONT_TITLE, out=f(9.0))
    hud_counter(hud, 0, 0.92, 0.3, T["gold"], f(5.4), f(7.4), lambda t: f"{round(75 * t)}–{round(78 * t)}% right",
                out=f(9.0))
    hud_text(hud, "≤1% wrong  ·  repeats 0% of the teacher's mistakes", 0, 0.68, 0.11, T["ice"], f(6.6), out=f(9.0))
    hud_text(hud, "RESEARCH §68  ·  3 fresh seeds", 0, 0.54, 0.075, T["foot"], f(7.0), out=f(9.0))
    # beat B: the jar trains a new network
    hud_text(hud, "the jar trains a new network", 0, 1.24, 0.18, T["gold"], f(9.4), FONT_TITLE, out=f(18.9))
    rows = ((0.96, "trained by the jar", 0.79, C["amber"], T["gold"], "72–79%"),
            (0.78, "trained by the transformer directly", 0.26, C["magenta"], T["magenta"], "25–26%"),
            (0.6, "trained on the truth (reference)", 0.999, C["steel"], T["grey"], "99.6–99.9%"))
    for k, (y, lab, v, col, tm, val) in enumerate(rows):
        t0 = 10.4 + 0.9 * k
        hud_text(hud, lab, -2.45, y, 0.085, tm, f(t0), align="LEFT", stagger=0.25, out=f(18.9))
        hud_bar(hud, -0.55, y + 0.028, 1.25 * v, col, f(t0 + 0.3), f(t0 + 1.4), height=0.09, out=f(18.9), name=f"bb{k}")
        hud_text(hud, val, -0.47 + 1.25 * v, y, 0.085, tm, f(t0 + 1.2), align="LEFT", stagger=0.4, out=f(18.9))
    hud_text(hud, "same network, unseen numbers  ·  jar: 5,000 questions  ·  transformer: all 2,000 answers",
             -2.45, 0.45, 0.065, T["foot"], f(13.6), align="LEFT", stagger=0.1, out=f(18.9))
    hud_text(hud, "RESEARCH §75", -2.45, 0.34, 0.065, T["foot"], f(13.9), align="LEFT", stagger=0.2, out=f(18.9))
    # beat C: a chain of jars
    hud_text(hud, "a chain of jars", 0, 1.22, 0.2, T["gold"], f(20.4), FONT_TITLE)
    hud_text(hud, "each learns only from the one before", 0, 0.98, 0.12, T["ice"], f(21.0))
    hud_text(hud, "4 generations: no decay (within 0.4 points)", 0, 0.76, 0.13, T["green"], f(22.6))
    hud_text(hud, "a backprop chain fell from 19% to 13%", 0, 0.57, 0.11, T["grey"], f(23.6))
    hud_text(hud, "RESEARCH §72  ·  3 fresh seeds", 0, 0.43, 0.075, T["foot"], f(24.2))
    hud_text(hud, "machines training machines", 0, -1.12, 0.24, T["gold"], f(26.4), FONT_TITLE, stagger=0.6)
