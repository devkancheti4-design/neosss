"""S02 how a jar works (24 s): a cell (16 phases), a fact (parts add up to the whole, cells lock), a law (8 facts in,
1 act out, checked on every input), and the rule that it answers only when locked, otherwise abstains.
Sources: RESEARCH.md section 54 (cells hold 16 phases; a fact says its parts compose to its whole; answer only when every
part is LOCKED), section 54/56/63 (laws: one byte in, one act out, self-check over every input)."""
from jarlib import *

SECONDS = 24


def build(pct):
    setup(SECONDS, pct)
    floor(strength=0.4)
    studio(key=700, rim=700, rim_color=C["amber"], fill=180, target=(0, 0, 1.6))
    T = mats()
    cam, tgt = camera((0, -6.2, 1.95), (0, 0, 1.75), lens=35)
    hud = hud_root(cam)

    # ---- beat A: one cell
    a = cell("cellA", C["amber"], (0, 0, 1.45), 0.85)
    appear(a["root"], f(0.2), 12)
    cell_settle(a, f(0.6), f(3.0), 210, 67.5)
    cell_lock(a, f(3.4), C["gold"], 9)
    hud_text(hud, "A CELL", 0, 1.2, 0.3, T["gold"], f(0.7), FONT_TITLE, out=f(6.4))
    hud_text(hud, "holds 16 phases", 0, 0.93, 0.15, T["ice"], f(1.3), out=f(6.4))
    hud_text(hud, "its pointer settles, then the cell locks", 0, -1.25, 0.11, T["ice"], f(3.6), out=f(6.4))
    move(cam, [(1, (0, -6.2, 1.95)), (f(6.6), (0, -5.7, 1.9))], "SINE", "EASE_IN_OUT")

    # ---- beat B: a fact a + b = c
    key(a["root"], "location", f(6.8), (0, 0, 1.45), "QUART", "EASE_IN_OUT")
    key(a["root"], "location", f(8.4), (-3.1, 0, 1.7))
    key(a["root"], "scale", f(6.8), (1, 1, 1), "QUART", "EASE_IN_OUT")
    key(a["root"], "scale", f(8.4), (0.73, 0.73, 0.73))
    b = cell("cellB", C["amber"], (0, 0, 1.7), 0.62)
    c = cell("cellC", C["amber"], (3.1, 0, 1.7), 0.62)
    appear(b["root"], f(8.0), 12)
    appear(c["root"], f(8.3), 12)
    move(cam, [(f(6.6), (0, -5.7, 1.9)), (f(8.6), (0, -9.6, 2.3)), (f(14.6), (0.3, -9.0, 2.2))], "QUART", "EASE_IN_OUT")
    move(tgt, [(f(6.6), (0, 0, 1.75)), (f(8.6), (0, 0, 1.8))], "QUART", "EASE_IN_OUT")
    cell_settle(a, f(8.6), f(10.6), 67.5, 22.5 * 3)
    cell_settle(b, f(8.8), f(10.8), 300, 22.5 * 5)
    cell_settle(c, f(9.0), f(11.6), 20, 22.5 * 8)          # 3 + 5 = 8 phases: the parts add up to the whole
    for k, (lab, x) in enumerate((("a", -3.1), ("b", 0.0), ("c", 3.1))):
        t = text(lab, 0.42, (x, -0.2, 0.55), (90, 0, 0), FONT_TITLE, T["ice"], extrude=0.03)
        appear(t, f(8.6 + 0.2 * k), 8)
        vanish(t, f(14.6), 6)
    plus = text("+", 0.7, (-1.55, -0.2, 1.62), (90, 0, 0), FONT_TITLE, T["gold"], extrude=0.04)
    eq = text("=", 0.7, (1.55, -0.2, 1.62), (90, 0, 0), FONT_TITLE, T["gold"], extrude=0.04)
    appear(plus, f(9.4), 8)
    appear(eq, f(9.7), 8)
    vanish(plus, f(14.6), 6)
    vanish(eq, f(14.6), 6)
    for nm, p0, h, t0, t1 in (("factAC", (-3.1, 0.15, 2.5), 0.75, 10.0, 11.4), ("factBC", (0, 0.15, 2.5), 0.4, 10.3, 11.6)):
        ob = arc(nm, p0, (3.1, 0.15, 2.5), h, C["gold"], f(t0), f(t1), 0.02)
        key(ob.data, "bevel_factor_end", f(14.5), 1.0, "EXPO", "EASE_IN")
        key(ob.data, "bevel_factor_end", f(15.2), 0.0, "CONSTANT")
        key(ob, "scale", f(15.2), (1, 1, 1), "CONSTANT")
        key(ob, "scale", f(15.3), (0.0001,) * 3, "CONSTANT")
    for k, x in enumerate((a, b, c)):
        cell_lock(x, f(12.0 + 0.15 * k), C["green"], 11)
    hud_text(hud, "A FACT", 0, 1.12, 0.3, T["gold"], f(8.8), FONT_TITLE, out=f(14.4))
    hud_text(hud, "the parts add up to the whole", 0, 0.82, 0.15, T["ice"], f(9.4), out=f(14.4))
    hud_text(hud, "when every fact fits, the cells lock", 0, -1.18, 0.11, T["green"], f(12.2), out=f(14.4))

    # ---- beat C: a law chip
    for x, (px, sc0) in ((a, (-3.1, 0.73)), (b, (0.0, 1.0)), (c, (3.1, 1.0))):
        r = x["root"]
        key(r, "location", f(14.6), (px, 0, 1.7), "QUART", "EASE_IN_OUT")
        key(r, "location", f(16.0), (px * 0.7, 3.5, 3.4))
        vanish(r, f(15.6), 8, sc0)
    ch = chip("law", (0, -1.2, -1.0), C["amber"], scale=1.0)
    ch["root"].rotation_euler = rad((28, 0, 0))
    key(ch["root"], "location", f(14.8), (0, -1.2, -1.0), "BACK", "EASE_OUT")
    key(ch["root"], "location", f(16.0), (0, -1.2, 0.95))
    move(cam, [(f(14.6), (0.3, -9.0, 2.2)), (f(16.4), (0, -5.4, 3.6)), (SECONDS * FPS, (0.5, -5.0, 3.3))],
         "QUART", "EASE_IN_OUT")
    move(tgt, [(f(14.6), (0, 0, 1.8)), (f(16.4), (0.35, -1.1, 1.05))], "QUART", "EASE_IN_OUT")
    rng = random.Random(4)
    fr = f(16.2)
    while fr < f(18.6):
        leds_show(ch, fr, rng.randrange(256), 9, 0.2, 2)
        fr += 5
    leds_show(ch, f(18.6), 0b10110111, 11, 0.15, 3)
    beam("out", (1.1, -1.25, 1.2), (1.35, -1.25, 1.62), C["gold"], r=0.02, f0=f(18.8), f1=f(19.3))
    title("LOCK", 0.24, (1.42, -1.25, 1.72), T["gold"], f(19.2), stagger=1.5, dur=9, align="LEFT")
    hud_text(hud, "A LAW", 0, 1.12, 0.3, T["gold"], f(16.0), FONT_TITLE, out=f(20.0))
    hud_text(hud, "8 measured facts in  ->  1 act out", 0, 0.82, 0.15, T["ice"], f(16.6), out=f(20.0))
    hud_text(hud, "checked on every possible input", 0, -1.18, 0.12, T["ice"], f(18.4), out=f(20.0))
    hud_text(hud, "it answers only when its cells lock", 0, 1.1, 0.18, T["gold"], f(20.3))
    hud_text(hud, "otherwise it abstains", 0, 0.84, 0.15, T["ice"], f(21.2))
