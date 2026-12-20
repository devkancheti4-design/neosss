"""THE SPEED LAW - supply only (rule table + lane cut). Every expression in lanes.json is the sphere's text.
Word x = LIVE | FORCED<<1 | JARSURE<<2 | COPYLONG<<3 | EASY<<4 | HARD<<5 | OVER<<6 | DRIFT<<7.
Acts: FOLLOW 0, FORCE 1, JAR 2, COPY 3, CHEAP 4, BIG 5.
P7 choice: HARD & OVER -> COPY if COPYLONG, else CHEAP (the budget holds; DRIFT still forces BIG within R steps)."""
FOLLOW, FORCE, JAR, COPY, CHEAP, BIG = range(6)
NAMES = ['FOLLOW', 'FORCE', 'JAR', 'COPY', 'CHEAP', 'BIG']
B = dict(LIVE=0, FORCED=1, JARSURE=2, COPYLONG=3, EASY=4, HARD=5, OVER=6, DRIFT=7)
def bit(x, n): return (x >> B[n]) & 1
def oracle(x):
    x &= 0xFF
    if not bit(x, 'LIVE'): return FOLLOW                      # P1
    if bit(x, 'FORCED'): return FORCE                         # P2
    if bit(x, 'JARSURE'): return JAR                          # P3
    if bit(x, 'DRIFT'): return BIG                            # P4
    if bit(x, 'HARD'):                                        # P7
        if not bit(x, 'OVER'): return BIG
        return COPY if bit(x, 'COPYLONG') else CHEAP
    if bit(x, 'COPYLONG'): return COPY                        # P5
    if bit(x, 'EASY'): return CHEAP                           # P6
    return CHEAP if bit(x, 'OVER') else BIG                   # P8
LANES = [  # name, bits read, fires, act (lowest set bit decides; bit 9 = CHEAP always set)
 ('FOLLOW', 0x01, lambda x: not bit(x, 'LIVE'), FOLLOW),
 ('FORCE',  0x02, lambda x: bit(x, 'FORCED'), FORCE),
 ('JAR',    0x04, lambda x: bit(x, 'JARSURE'), JAR),
 ('BIGD',   0x80, lambda x: bit(x, 'DRIFT'), BIG),
 ('BIGH',   0x60, lambda x: bit(x, 'HARD') and not bit(x, 'OVER'), BIG),
 ('COPYL',  0x08, lambda x: bit(x, 'COPYLONG'), COPY),
 ('CHEAPH', 0x20, lambda x: bit(x, 'HARD'), CHEAP),
 ('CHEAPE', 0x10, lambda x: bit(x, 'EASY'), CHEAP),
 ('BIGN',   0x40, lambda x: not bit(x, 'OVER'), BIG),
]
ACT_OF = [a for *_, a in LANES] + [CHEAP]
def lane_rows(k): return [(v, (1 << k) if LANES[k][2](v) else 0) for v in range(256)]
def table_act(x):
    m = 1 << len(LANES)
    for k, (_n, _m, f, _a) in enumerate(LANES):
        if f(x): m |= 1 << k
    return ACT_OF[(m & -m).bit_length() - 1]
assert all(table_act(x) == oracle(x) for x in range(256))
