"""Port of THE STRUCTURE LAW (dotlaw/originals/structure.c, verbatim from the user; self-check CLEAN), checked against
its compiled C table on all 256 bytes (dotlaw/structure_table.txt): `python3 structure_law.py`.
For ONE symbol cell at ONE consolidation round; acts FOLLOW, HOLD, MOVE, RESEED, LOCK.
x = SYMBOL | INVOLVED<<1 | FITS<<2 | AGREE<<3 | IMPROVING<<4 | STUCK<<5 | LOCKED<<6 | PROTECTED<<7"""
FOLLOW, HOLD, MOVE, RESEED, LOCK = range(5)


def structure_act(x):
    """Exact port of structure_act() (every expression verbatim)."""
    x &= 0xFF
    R_GATE = lambda v: ((v + 1) - (v + v))
    R_KEEP = lambda v: ((2 - v) + (v & ((2 - v) >> 7)))
    R_REFINE = lambda v: (v & (v >> 2))
    R_LOCK = lambda v: (v & (v + v))
    R_FITS = lambda v: ((v + v) + (v + v))
    R_AGREE = lambda v: ((v + v) + (v + v))
    R_STUCK = lambda v: (v - (-v))
    ACT_OF = lambda v: ((1 & ((v + 1) >> 2)) + (v & (2 - ((v - 6) >> 3))))
    m = (R_GATE(x & 0x01) | R_KEEP(x & 0xC2) | R_REFINE(x & 0x14) | R_LOCK(x & 0x0C)
         | R_FITS(x & 0x04) | R_AGREE(x & 0x08) | R_STUCK(x & 0x20) | 128)
    return ACT_OF((m & -m).bit_length() - 1)


TABLE = [structure_act(x) for x in range(256)]

if __name__ == "__main__":
    want = [int(v) for v in open("dotlaw/structure_table.txt").read().split()]
    bad = sum(a != b for a, b in zip(TABLE, want))
    print("structure law port:", "matches the compiled C on all 256 bytes" if len(want) == 256 and bad == 0 else f"{bad} MISMATCHES")
