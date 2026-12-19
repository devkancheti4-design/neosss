"""THE CONJECTURE LAW - supply only (the rule table and lane cut). No expression is written here; every lane expression in
lanes.json is the sphere's text, authored by one fresh, strictly alive colony per lane, shields intact.
Word x = CAND | HELD<<1 | DERIVES<<2 | CONTRA<<3 | FITS<<4 | GAIN<<5 | SUPPORT<<6 | STALE<<7.
Acts: FOLLOW 0, HOLD 1, ADMIT 2, REJECT 3, CONFIRM 4, REFUTE 5, EXPIRE 6.
Choices (stated, owner may overrule):
  C3  a ~HELD dream that DERIVES -> CONFIRM on arrival (already provable: storing it adds no unproven knowledge).
  C6/C8 conflict (HELD & GAIN & SUPPORT & ~FITS & ~DERIVES & ~CONTRA): EXPIRE wins (safety first, K3).
  STALE: H = 4 judging rounds (100 consolidation rounds: long enough for two more dream rounds to bring SUPPORT).
  ROOM: not needed (the body caps conjectures at 1x originals and admits best fits first)."""
FOLLOW, HOLD, ADMIT, REJECT, CONFIRM, REFUTE, EXPIRE = range(7)
NAMES = ['FOLLOW', 'HOLD', 'ADMIT', 'REJECT', 'CONFIRM', 'REFUTE', 'EXPIRE']
B = dict(CAND=0, HELD=1, DERIVES=2, CONTRA=3, FITS=4, GAIN=5, SUPPORT=6, STALE=7)
def bit(x, n): return (x >> B[n]) & 1
def oracle(x):
    """independent branchy oracle, straight from C1-C9 with the stated choices"""
    x &= 0xFF
    if not bit(x, 'CAND'): return FOLLOW                                         # C1
    if bit(x, 'CONTRA'): return REFUTE if bit(x, 'HELD') else REJECT            # C2
    if bit(x, 'DERIVES'): return CONFIRM                                         # C3
    if not bit(x, 'HELD'): return ADMIT if bit(x, 'FITS') else REJECT           # C4, C5
    if not bit(x, 'FITS'): return EXPIRE                                         # C8 (wins the C6/C8 overlap)
    if bit(x, 'GAIN') and bit(x, 'SUPPORT'): return CONFIRM                      # C6
    if bit(x, 'STALE'): return EXPIRE                                            # C7
    return HOLD                                                                  # C9
# priority lanes: lane k fires -> bit k of the mask; lowest set bit decides; bit 9 (HOLD) always set
# (lanes after FOLLOW may omit CAND: when ~CAND, lane 0 already wins)
LANES = [  # name, input mask, fires(x), act
 ('FOLLOW',  0x01, lambda x: not bit(x, 'CAND'),                          FOLLOW),
 ('REFUTE',  0x0A, lambda x: bit(x, 'CONTRA') and bit(x, 'HELD'),         REFUTE),
 ('REJECTC', 0x08, lambda x: bit(x, 'CONTRA'),                            REJECT),
 ('CONFD',   0x04, lambda x: bit(x, 'DERIVES'),                           CONFIRM),
 ('ADMIT',   0x12, lambda x: bit(x, 'FITS') and not bit(x, 'HELD'),       ADMIT),
 ('REJECTN', 0x02, lambda x: not bit(x, 'HELD'),                          REJECT),
 ('EXPIREN', 0x12, lambda x: bit(x, 'HELD') and not bit(x, 'FITS'),       EXPIRE),
 ('CONFE',   0x60, lambda x: bit(x, 'GAIN') and bit(x, 'SUPPORT'),        CONFIRM),
 ('EXPIRES', 0x80, lambda x: bit(x, 'STALE'),                             EXPIRE),
]
ACT_OF = [a for *_, a in LANES] + [HOLD]                                         # index = lowest set bit (0..9)
def subsets(m):
    out, s = [], m
    while True:
        out.append(s)
        if s == 0: return out
        s = (s - 1) & m
def lane_rows(k):
    """posed over the whole byte (256 rows) so a colony lives; the lane must learn which bits to ignore"""
    name, m, fires, _ = LANES[k]; return [(v, (1 << k) if fires(v) else 0) for v in range(256)]
def table_act(x):
    mask = 512
    for k, (n, m, f, a) in enumerate(LANES):
        if f(x & m): mask |= 1 << k
    return ACT_OF[(mask & -mask).bit_length() - 1]
assert all(table_act(x) == oracle(x) for x in range(256)), 'lane cut disagrees with the oracle'
