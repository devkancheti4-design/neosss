"""Port of THE LIFETIME LAW (dotlaw/originals/lifetime.c, verbatim from the user; self-check CLEAN), checked against its
compiled C table on all 256 bytes (dotlaw/lifetime_table.txt): `python3 lifetime_law.py`.
For ONE small jar slot at ONE life checkpoint. x = SLOT | ALIVE<<1 | LEARNING<<2 | SETTLED<<3 | USED<<4 | NOVEL<<5
| NEXTBORN<<6 | PROTECTED<<7; acts FOLLOW, KEEP, RETIRE, DISSOLVE, SPAWN."""
FOLLOW, KEEP, RETIRE, DISSOLVE, SPAWN = range(5)


def lifetime_act(x):
    """Exact port of lifetime_act() (every expression verbatim)."""
    x &= 0xFF
    R_GATE = lambda v: ((v + 1) - (v + v))
    R_PROT = lambda v: (v >> 6)
    R_SPAWN = lambda v: ((v | ((v & (v - 1)) >> 4)) - (v + (4 & (v + (v >> 5)))))
    R_EMPTY = lambda v: (8 - (v << 2))
    R_RETIRE = lambda v: (v - (-v))
    R_DISSOLVE = lambda v: (32 & (v - 1))
    ACT_OF = lambda v: ((3 & (v + (v >> 1))) + ((2 + (v ^ 4)) >> 3))
    m = (R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_SPAWN(x & 0x62) | R_EMPTY(x & 0x02) | R_RETIRE(x & 0x08)
         | R_DISSOLVE(x & 0x14) | 64)
    return ACT_OF((m & -m).bit_length() - 1)


TABLE = [lifetime_act(x) for x in range(256)]

if __name__ == "__main__":
    want = [int(v) for v in open("dotlaw/lifetime_table.txt").read().split()]
    bad = sum(a != b for a, b in zip(TABLE, want))
    print("lifetime law port:", "matches the compiled C on all 256 bytes" if len(want) == 256 and bad == 0 else f"{bad} MISMATCHES")
