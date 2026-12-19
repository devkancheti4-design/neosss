"""THE CONJECTURE LAW v2 - supply only (rule table + lane cut). No expression here; every expression in lanes.json is the
sphere's text, one fresh strictly alive colony per lane, shields intact.
Word x = CAND | HELD<<1 | DERIVES<<2 | CONTRA<<3 | FITS<<4 | GAIN<<5 | CORROB<<6 | ENDURED<<7.
Acts (v1 numbers): FOLLOW 0, HOLD 1, ADMIT 2, REJECT 3, CONFIRM 4, REFUTE 5, EXPIRE 6.
Choices: no MISFIT2 bit - HELD & ~FITS expires if ~ENDURED (V8) and holds if ENDURED (V9; a second misfit resets ENDURED in
the body). E = 3 judging rounds (75 consolidation rounds). A dream that DERIVES is confirmed on arrival (V3, as v1)."""
FOLLOW, HOLD, ADMIT, REJECT, CONFIRM, REFUTE, EXPIRE = range(7)
B = dict(CAND=0, HELD=1, DERIVES=2, CONTRA=3, FITS=4, GAIN=5, CORROB=6, ENDURED=7)
def bit(x, n): return (x >> B[n]) & 1
def oracle(x):
    x &= 0xFF
    if not bit(x, 'CAND'): return FOLLOW                                    # V1
    if bit(x, 'CONTRA'): return REFUTE if bit(x, 'HELD') else REJECT       # V2
    if bit(x, 'DERIVES'): return CONFIRM                                    # V3
    if not bit(x, 'HELD'): return ADMIT if bit(x, 'FITS') else REJECT      # V4
    if not bit(x, 'FITS'): return HOLD if bit(x, 'ENDURED') else EXPIRE    # V9, V8
    if bit(x, 'GAIN') and bit(x, 'CORROB'): return CONFIRM                  # V5
    if bit(x, 'ENDURED') and (bit(x, 'GAIN') or bit(x, 'CORROB')): return CONFIRM   # V6
    return HOLD                                                             # V7, V10
LANES = [  # name, bits read, fires, act   (lowest set bit decides; bit 10 = HOLD always set)
 ('FOLLOW',  0x01, lambda x: not bit(x, 'CAND'),                                      FOLLOW),
 ('REFUTE',  0x0A, lambda x: bit(x, 'CONTRA') and bit(x, 'HELD'),                     REFUTE),
 ('REJECTC', 0x08, lambda x: bit(x, 'CONTRA'),                                        REJECT),
 ('CONFD',   0x04, lambda x: bit(x, 'DERIVES'),                                       CONFIRM),
 ('ADMIT',   0x12, lambda x: bit(x, 'FITS') and not bit(x, 'HELD'),                   ADMIT),
 ('REJECTN', 0x02, lambda x: not bit(x, 'HELD'),                                      REJECT),
 ('EXPIREY', 0x90, lambda x: not bit(x, 'FITS') and not bit(x, 'ENDURED'),            EXPIRE),
 ('HOLDM',   0x10, lambda x: not bit(x, 'FITS'),                                      HOLD),
 ('CONFGC',  0x60, lambda x: bit(x, 'GAIN') and bit(x, 'CORROB'),                     CONFIRM),
 ('CONFEN',  0xE0, lambda x: bit(x, 'ENDURED') and (bit(x, 'GAIN') or bit(x, 'CORROB')), CONFIRM),
]
ACT_OF = [a for *_, a in LANES] + [HOLD]
def lane_rows(k):
    n, m, f, _ = LANES[k]; return [(v, (1 << k) if f(v) else 0) for v in range(256)]
def table_act(x):
    mask = 1 << len(LANES)
    for k, (n, m, f, a) in enumerate(LANES):
        if f(x): mask |= 1 << k
    return ACT_OF[(mask & -mask).bit_length() - 1]
assert all(table_act(x) == oracle(x) for x in range(256))
