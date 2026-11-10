"""S08 MemRecall, the open-source recall jar (16 s): facts go in, questions come back exactly, unknown keys abstain.
Sources: RESEARCH.md section 77 and memrecall/README.md (100,000 facts stored once each: all recalled exactly; 10,000
never-given keys: 0 answers; chains 1-3 hops 100%; ~100 us per put, ~10 us per get; Apache-2.0;
github.com/devkancheti4-design/memrecall)."""
from jarlib import *

SECONDS = 16


def fly(cd, t0, p0, p1, t1, into=None, t2=None):
    key(cd, "scale", 1, (0.0001,) * 3, "CONSTANT")
    key(cd, "scale", f(t0), (1, 1, 1), "CONSTANT")
    key(cd, "location", f(t0), p0, "QUART", "EASE_OUT")
    key(cd, "location", f(t1), p1)
    if into:
        key(cd, "location", f(t2 - 0.35), p1, "QUAD", "EASE_IN")
        key(cd, "location", f(t2), into)
        key(cd, "scale", f(t2 - 0.35), (1, 1, 1), "QUAD", "EASE_IN")
        key(cd, "scale", f(t2), (0.0001,) * 3, "CONSTANT")


def build(pct):
    setup(SECONDS, pct)
    floor(strength=0.42, color=C["green"])
    studio(key=800, rim=700, rim_color=C["green"], target=(0, 0, 1.6))
    T = mats()
    pedestal("ped", (0, 0, 0), C["green"])
    j = jar("rec", C["green"], (0, 0, 0.36), R=0.9, H=1.95, seed=8)
    glow_strength(j["core"].data.materials[0]).default_value = 0.2
    spin(j["root"], 1, f(SECONDS), turns=0.04)
    cam, tgt = camera((0, -11.2, 3.0), (0, 0, 1.72), lens=35)
    move(cam, [(1, (-0.6, -11.2, 3.0)), (f(SECONDS), (0.6, -10.8, 2.9))], "SINE", "EASE_IN_OUT")
    hud = hud_root(cam)
    inside = (0, 0, 1.6)
    facts = (("capital of France", "Paris", 0.8, 2.0), ("a", "b", 2.3, 3.2), ("b", "c", 3.4, 4.3), ("c", "d", 4.5, 5.4))
    for k, (kk, vv, t0, t2) in enumerate(facts):
        wk = 2.4 if len(kk) > 3 else 0.6
        ck = card(f"fk{k}", kk, (-4.4, -0.6, 2.7), C["green"], width=wk, height=0.4, size=0.15)
        cv = card(f"fv{k}", vv, (-4.4, -0.6, 2.7), C["green"], width=1.0 if len(vv) > 1 else 0.6, height=0.4, size=0.15)
        fly(ck, t0, (-7.5, -0.6, 2.7), (-3.4, -0.6, 2.7), t0 + 0.5, inside, t2)
        fly(cv, t0 + 0.15, (-7.5, -0.6, 2.7), (-3.4 + wk / 2 + 0.75, -0.6, 2.7), t0 + 0.65, inside, t2 + 0.1)
    # questions
    q1 = card("q1", "capital of France ?", (-4.4, -0.6, 2.7), C["ice"], width=2.6, height=0.4, size=0.15)
    fly(q1, 5.8, (-7.5, -0.6, 2.7), (-2.6, -0.6, 2.7), 6.3, inside, 6.8)
    a1 = card("a1", "Paris", (2.6, -0.6, 2.7), C["green"], width=1.1, height=0.42, size=0.17)
    fly(a1, 6.9, (0, 0, 1.8), (2.4, -0.6, 2.7), 7.4)
    key(a1, "scale", f(8.2), (1, 1, 1), "EXPO", "EASE_IN")
    key(a1, "scale", f(8.5), (0.0001,) * 3, "CONSTANT")
    q2 = card("q2", "capital of Spain ?", (-4.4, -0.6, 2.7), C["ice"], width=2.6, height=0.4, size=0.15)
    fly(q2, 8.0, (-7.5, -0.6, 2.7), (-2.6, -0.6, 2.7), 8.5, inside, 9.0)
    a2 = card("a2", "— abstains", (2.6, -0.6, 2.7), C["steel"], width=1.7, height=0.42, size=0.15)
    fly(a2, 9.1, (0, 0, 1.8), (2.5, -0.6, 2.7), 9.6)
    key(a2, "scale", f(10.3), (1, 1, 1), "EXPO", "EASE_IN")
    key(a2, "scale", f(10.6), (0.0001,) * 3, "CONSTANT")
    hud_text(hud, "THE RECALL JAR", 0, 1.24, 0.22, T["green"], f(0.4), FONT_TITLE)
    hud_text(hud, "stores facts, recalls them exactly", 0, 1.02, 0.12, T["ice"], f(0.9))
    hud_counter(hud, 0, -0.9, 0.15, T["green"], f(10.6), f(12.2), lambda t: f"{round(100000 * t):,} facts: all recalled exactly",
                fnt=FONT_TITLE)
    hud_text(hud, "keys never given: 0 answers  ·  chains of 1–3 hops: 100%", 0, -1.07, 0.095, T["ice"], f(11.6))
    hud_text(hud, "~100 µs to store a fact  ·  ~10 µs to recall one", 0, -1.21, 0.095, T["ice"], f(12.4))
    hud_text(hud, "open source  ·  Apache-2.0  ·  github.com/devkancheti4-design/memrecall", 0, -1.36, 0.075,
             T["cyan"], f(13.2), stagger=0.15)
    hud_text(hud, "RESEARCH §77", 0, 0.88, 0.07, T["foot"], f(10.8))
