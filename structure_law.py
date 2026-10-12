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


# ---- THE STRUCTURE LAW v2 (dotlaw/originals/structure2.c, verbatim from the user; self-check CLEAN), checked against its
# compiled C table on all 256 bytes (dotlaw/structure2_table.txt). x = SYMBOL | INVOLVED<<1 | FITS<<2 | AGREE<<3 | BLAMED<<4
# | STALLED<<5 | LOCKED<<6 | PROTECTED<<7; acts FOLLOW, HOLD, MOVE, RESEED, LOCK, REOPEN.
REOPEN = 5


def structure2_act(x):
    """Exact port of structure2_act() (every expression verbatim)."""
    x &= 0xFF
    R_GATE = lambda v: ((v + 1) - (v + v))
    R_PROT = lambda v: (v >> 6)
    R_REOPEN = lambda v: ((4 & (4 - (v >> 4))) - (4 & ((v - 4) >> 5)))
    R_KEEP = lambda v: ((8 & ((v - 1) >> 3)) + ((v - 1) & (v >> 3)))
    R_LOCK = lambda v: ((16 & (v >> 1)) - (16 & (v - (v >> 2))))
    R_AGREE = lambda v: ((v + v) + (v + v))
    R_FITS = lambda v: ((v << 3) + (v << 3))
    R_STALL = lambda v: ((v + v) + (v + v))
    ACT_OF = lambda v: ((v ^ ((3 + (5 ^ (v & 7))) >> 3)) - (1 ^ (v - (1 ^ ((v + 6) >> 2)))))
    m = (R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_REOPEN(x & 0x50) | R_KEEP(x & 0x42) | R_LOCK(x & 0x2C)
         | R_AGREE(x & 0x08) | R_FITS(x & 0x04) | R_STALL(x & 0x20) | 256)
    return ACT_OF((m & -m).bit_length() - 1)


TABLE2 = [structure2_act(x) for x in range(256)]

if __name__ == "__main__":
    want2 = [int(v) for v in open("dotlaw/structure2_table.txt").read().split()]
    bad2 = sum(a != b for a, b in zip(TABLE2, want2))
    print("structure law v2 port:", "matches the compiled C on all 256 bytes" if len(want2) == 256 and bad2 == 0 else f"{bad2} MISMATCHES")


# ---- THE STRUCTURE LAW v3 (dotlaw/originals/structure3.c, verbatim from the user; self-check CLEAN), checked against its
# compiled C table on all 256 bytes (dotlaw/structure3_table.txt). x = ACTIVE | OUTLIER<<1 | FITS<<2 | AGREE<<3 | BLAMED<<4
# | STALLED<<5 | LOCKED<<6 | PROTECTED<<7; acts FOLLOW, HOLD, MOVE, RESEED, LOCK, REOPEN.
def structure3_act(x):
    """Exact port of structure3_act() (every expression verbatim)."""
    x &= 0xFF
    R_GATE = lambda v: ((v + 1) - (v + v))
    R_PROT = lambda v: (v >> 6)
    R_REOPEN = lambda v: ((4 & (4 - (v >> 4))) - (4 & ((v - 4) >> 5)))
    R_KEEP = lambda v: (v >> 3)
    R_LOCK = lambda v: ((16 & (v >> 1)) - (16 & (v - (v >> 2))))
    R_AGREE = lambda v: ((v + v) + (v + v))
    R_FITS = lambda v: ((v << 3) + (v << 3))
    R_RESEED = lambda v: ((128 & (v - (v << 5))) - (128 & (v - (v << 3))))
    ACT_OF = lambda v: ((v ^ ((3 + (5 ^ (v & 7))) >> 3)) - (1 ^ (v - (1 ^ ((v + 6) >> 2)))))
    m = (R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_REOPEN(x & 0x50) | R_KEEP(x & 0x40) | R_LOCK(x & 0x2C)
         | R_AGREE(x & 0x08) | R_FITS(x & 0x04) | R_RESEED(x & 0x22) | 256)
    return ACT_OF((m & -m).bit_length() - 1)


TABLE3 = [structure3_act(x) for x in range(256)]

if __name__ == "__main__":
    want3 = [int(v) for v in open("dotlaw/structure3_table.txt").read().split()]
    bad3 = sum(a != b for a, b in zip(TABLE3, want3))
    print("structure law v3 port:", "matches the compiled C on all 256 bytes" if len(want3) == 256 and bad3 == 0 else f"{bad3} MISMATCHES")
