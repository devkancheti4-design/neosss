"""S07 MemJar, the memory jar (16 s): a vector goes in, 1,000 noisy steps pass, it comes back unchanged.
Sources: RESEARCH.md section 12 (1,000 words held 1,000 noisy steps: max difference 0.0; exact reads 100% among 50,000
words), section 11.2 (learned at delay 100, tested at 1,000: memory jar 100% on every seed; a 2-layer transformer with
~100k weights 17.9% (8 symbols) / 3.7% (32 symbols))."""
from jarlib import *

SECONDS = 16


def build(pct):
    setup(SECONDS, pct)
    floor(strength=0.42, color=C["cyan"])
    studio(key=800, rim=700, rim_color=C["cyan"], target=(0, 0, 1.6))
    T = mats()
    pedestal("ped", (0, 0, 0), C["cyan"])
    j = jar("mem", C["cyan"], (0, 0, 0.36), R=0.9, H=1.95, seed=7)
    glow_strength(j["core"].data.materials[0]).default_value = 0.2
    spin(j["root"], 1, f(SECONDS), turns=0.04)
    cam, tgt = camera((0, -11.0, 3.0), (0, 0, 1.72), lens=35)
    move(cam, [(1, (-0.8, -11.0, 3.0)), (f(SECONDS), (0.8, -10.6, 2.9))], "SINE", "EASE_IN_OUT")
    hud = hud_root(cam)
    rng = random.Random(21)
    heights = [rng.uniform(0.12, 0.62) for _ in range(32)]
    vec = empty("vector", (0, 0, 0))
    m = glow("vec_m", C["cyan"], 5)
    for i, h in enumerate(heights):
        b = box(f"v{i}", (0.07, 0.07, h), (-1.55 + i * 0.1, -0.2, 3.05), m, vec, base=True)
        appear(b, f(0.6 + 0.02 * i), 8)
    key(vec, "location", f(2.0), (0, 0, 0), "QUART", "EASE_IN")
    key(vec, "location", f(2.9), (0, 0, -2.0))
    key(vec, "scale", f(2.0), (1, 1, 1), "QUART", "EASE_IN")
    key(vec, "scale", f(2.9), (0.3, 0.3, 0.3), "CONSTANT")
    key(vec, "location", f(9.8), (0, 0, -2.0), "QUART", "EASE_OUT")
    key(vec, "location", f(10.7), (0, 0, 0))
    key(vec, "scale", f(9.8), (0.3, 0.3, 0.3), "QUART", "EASE_OUT")
    key(vec, "scale", f(10.7), (1, 1, 1))
    storm("noise", (0, 0, 0.35), 150, f(3.0), f(9.6), radius=2.2, height=2.9, color=C["ice"], seed=5)
    hud_text(hud, "MEMORY JAR", 0, 1.24, 0.22, T["cyan"], f(0.4), FONT_TITLE)
    hud_text(hud, "keeps a vector exactly", 0, 1.02, 0.12, T["ice"], f(0.9))
    hud_counter(hud, 0, -1.02, 0.18, T["ice"], f(3.0), f(9.2), lambda t: f"{round(1000 * t):,} noisy steps",
                out=f(10.2), fnt=FONT_BOLD)
    hud_text(hud, "after 1,000 noisy steps: difference 0.0", 0, -0.9, 0.13, T["green"], f(10.8))
    hud_text(hud, "picked out among 50,000 words: 100%", 0, -1.06, 0.11, T["ice"], f(12.0))
    hud_text(hud, "learned at 100 steps, held at 1,000: 100% on every seed", 0, -1.2, 0.095, T["cyan"], f(13.2))
    hud_text(hud, "a small transformer (100k weights), same test: 4–18%", 0, -1.33, 0.095, T["magenta"], f(14.0))
    hud_text(hud, "RESEARCH §11–12", 0, -1.44, 0.065, T["foot"], f(14.6))
