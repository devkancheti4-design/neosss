"""The chapter transition (66 frames, transparent background): plates fly in and lock (1-18), the chapter title flips in
on the closed wall and a light sweeps across it (19-48), the plates swing open and fly off (49-66).
Title from env WALL_TITLE, chapter number from WALL_NUM."""
import os

from jarlib import *

FRAMES = 76
SECONDS = FRAMES / 30
COLS, ROWS, D = 7, 4, 4.0
OPEN = 59


def build(pct):
    title_txt = os.environ.get("WALL_TITLE", "CHAPTER")
    num = os.environ.get("WALL_NUM", "01")
    setup(SECONDS, pct, transparent=True, world=0.35, bloom=0.55)
    cam, tgt = camera((0, 0, 0), (0, 1, 0), lens=35)
    light("AREA", (2.2, -1.0, 2.4), 110, (1, 0.95, 0.88), 2.5, (0, D, 0), "key")
    light("AREA", (-2.6, 1.0, -2.0), 22, C["amber"], 2, (0, D, 0), "low")
    light("AREA", (2.8, 1.5, 1.6), 60, C["cyan"], 2, (0, D, 0), "rim", specular=0.8)
    sweep = light("AREA", (-4.5, 1.2, 0.4), 260, (1, 0.9, 0.75), 0.6, None, "sweep")
    sweep.rotation_euler = rad((90, 0, 0))
    move(sweep, [(1, (-4.5, 1.8, 0.4)), (28, (-4.5, 1.8, 0.4)), (56, (4.5, 1.8, 0.4))], "SINE", "EASE_IN_OUT")
    rng = random.Random(7)
    W, Hh = 4.4, 2.48
    pw, ph = W / COLS, Hh / ROWS
    m_plate = metal("plate", (0.13, 0.14, 0.16), 0.36)
    m_inset = metal("inset", (0.05, 0.055, 0.065), 0.24)
    m_bolt = metal("bolt", (0.62, 0.6, 0.52), 0.28)
    m_line = glow("inlay", C["amber"], 1.6)
    m_cyan = glow("inlay_c", C["cyan"], 1.2)
    root = empty("wall", (0, D, 0))
    plates = []
    for i in range(COLS):
        for j in range(ROWS):
            x = (i - (COLS - 1) / 2) * pw
            z = (j - (ROWS - 1) / 2) * ph
            p = empty(f"pl{i}_{j}", (x, 0, z), root)
            box(f"pl{i}_{j}_b", (pw - 0.016, 0.1, ph - 0.016), (0, 0, 0), m_plate, p, bev=0.018)
            box(f"pl{i}_{j}_i", (pw * 0.74, 0.02, ph * 0.66), (0, -0.056, 0), m_inset, p, bev=0.008)
            mline = m_cyan if (i * 3 + j) % 5 == 0 else m_line
            box(f"pl{i}_{j}_l1", (pw * 0.74, 0.008, 0.008), (0, -0.068, ph * 0.33), mline, p)
            box(f"pl{i}_{j}_l2", (pw * 0.74, 0.008, 0.008), (0, -0.068, -ph * 0.33), mline, p)
            if (i + 2 * j) % 4 == 0:
                box(f"pl{i}_{j}_g", (pw * 0.3, 0.01, 0.03), (-pw * 0.18, -0.07, -ph * 0.2), m_line, p)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    cylinder(f"pl{i}_{j}_bolt{sx}{sz}", 0.02, 0.03,
                             (sx * (pw / 2 - 0.055), -0.055, sz * (ph / 2 - 0.055)), m_bolt, p, verts=6, rot=(90, 0, 0))
            dist = math.hypot(x / W, z / Hh)
            plates.append((p, Vector((x, 0, z)), dist))
    maxd = max(d for _, _, d in plates)
    back = box("seams", (W, 0.02, Hh), (0, D + 0.08, 0), glow("seam_glow", C["amber"], 2.0))
    key(back, "scale", 1, (0.0001,) * 3, "CONSTANT")
    key(back, "scale", 15, (1, 1, 1), "CONSTANT")
    key(back, "scale", OPEN, (1, 1, 1), "CONSTANT")
    key(back, "scale", OPEN + 1, (0.0001,) * 3, "CONSTANT")
    sg = glow_strength(back.data.materials[0])
    socket_key(sg, 15, 1.0, "LINEAR")
    socket_key(sg, 18, 16.0, "EXPO", "EASE_OUT")
    socket_key(sg, 28, 2.0, "LINEAR")
    socket_key(sg, OPEN - 2, 2.0, "LINEAR")
    socket_key(sg, OPEN, 9.0)
    for p, home, dist in plates:
        out = Vector((home.x, 0, home.z))
        out = (out.normalized() if out.length > 1e-3 else Vector((0, 0, 1))) * rng.uniform(2.2, 3.4)
        start = home + out + Vector((0, rng.uniform(-2.6, -1.2), 0))
        r0 = (rng.uniform(-2.2, 2.2), rng.uniform(-2.2, 2.2), rng.uniform(-2.2, 2.2))
        s_in = 1 + int(round((1 - dist / maxd) * 6))
        key(p, "location", 1, tuple(start), "CONSTANT")
        key(p, "rotation_euler", 1, r0, "CONSTANT")
        key(p, "location", s_in, tuple(start), "BACK", "EASE_OUT")
        key(p, "rotation_euler", s_in, r0, "QUART", "EASE_OUT")
        key(p, "location", s_in + 11, tuple(home), "CONSTANT")
        key(p, "rotation_euler", s_in + 11, (0, 0, 0), "CONSTANT")
        key(p, "location", 17, tuple(home), "QUAD", "EASE_OUT")
        key(p, "location", 18, tuple(home + Vector((0, 0.035, 0))), "QUAD", "EASE_IN")
        key(p, "location", 21, tuple(home))
        s_out = OPEN + int(round(dist / maxd * 6))
        side = 1 if home.x >= 0 else -1
        away = Vector((home.x, 0, home.z))
        away = (away.normalized() if away.length > 1e-3 else Vector((1, 0, 0))) * rng.uniform(2.6, 3.8)
        key(p, "location", s_out - 2, tuple(home), "QUAD", "EASE_OUT")                  # unlock: a small pull
        key(p, "location", s_out, tuple(home + Vector((0, -0.06, 0))), "EXPO", "EASE_IN")
        key(p, "rotation_euler", s_out, (0, 0, 0), "QUAD", "EASE_IN")
        key(p, "location", s_out + 11, tuple(home + away + Vector((0, -1.6, 0))))
        key(p, "rotation_euler", s_out + 11, (rng.uniform(-0.6, 0.6), 0, side * math.radians(rng.uniform(95, 130))))
    # the title band: two dark half-plates slide together behind the title, and apart before the wall opens
    m_band = metal("band", (0.035, 0.038, 0.045), 0.3)
    for side in (-1, 1):
        half = empty(f"band{side}", (side * 4.2, D - 0.09, -0.03))
        box(f"band{side}_b", (2.3, 0.04, 0.46), (0, 0, 0), m_band, half, bev=0.01)
        box(f"band{side}_t", (2.3, 0.01, 0.01), (0, -0.025, 0.225), glow(f"band{side}_gt", C["amber"], 5), half)
        box(f"band{side}_u", (2.3, 0.01, 0.01), (0, -0.025, -0.225), glow(f"band{side}_gu", C["amber"], 5), half)
        hx = side * 1.15
        key(half, "location", 1, (side * 4.2, D - 0.09, -0.03), "CONSTANT")
        key(half, "location", 17, (side * 4.2, D - 0.09, -0.03), "EXPO", "EASE_OUT")
        key(half, "location", 24, (hx, D - 0.09, -0.03), "CONSTANT")
        key(half, "location", OPEN - 5, (hx, D - 0.09, -0.03), "EXPO", "EASE_IN")
        key(half, "location", OPEN + 1, (side * 4.2, D - 0.09, -0.03), "CONSTANT")
    gold = metal("wall_gold", C["gold"], 0.2, emit=C["amber"], strength=2.4)
    ice = metal("wall_ice", C["ice"], 0.3, 0.2, emit=C["ice"], strength=1.1)
    size = min(0.3, 3.5 / (0.7 * len(title_txt)))
    _, pcs, _ = title(title_txt, size, (0, D - 0.13, -0.03), gold, 21, rot=(90, 0, 0), stagger=0.22, dur=7,
                      extrude=0.025)
    flip_out(pcs, OPEN - 7, stagger=0.1, dur=4)
    _, npcs, _ = title(num, 0.12, (0, D - 0.13, 0.32), ice, 19, rot=(90, 0, 0), fnt=FONT_MONO, stagger=1, dur=6,
                       extrude=0.01)
    flip_out(npcs, OPEN - 4, stagger=0.3, dur=4)
    rule = box("rule", (1.7, 0.01, 0.012), (0, D - 0.13, -0.26), glow("rule_g", C["amber"], 6))
    key(rule, "scale", 1, (0.0001, 1, 1), "CONSTANT")
    key(rule, "scale", 21, (0.0001, 1, 1), "EXPO", "EASE_OUT")
    key(rule, "scale", 29, (1, 1, 1), "CONSTANT")
    key(rule, "scale", OPEN - 4, (1, 1, 1), "EXPO", "EASE_IN")
    key(rule, "scale", OPEN - 1, (0.0001, 1, 1), "CONSTANT")
