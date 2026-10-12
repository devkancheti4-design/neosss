"""Port of THE COMBINATION LAW (dotlaw/originals/combination.c, verbatim from the user; self-check CLEAN), checked against
its compiled C table on all 256 bytes (dotlaw/combination_table.txt): `python3 combination_law.py`.
For ONE fact cell and its partner at ONE derivation round. x = FACT | PARTNER<<1 | CANCELS<<2 | SHORTER<<3 | NOVEL<<4
| CONFLICT<<5 | ROOM<<6 | PROTECTED<<7; acts FOLLOW, HOLD, DERIVE, FLAG."""
FOLLOW, HOLD, DERIVE, FLAG = range(4)


def combination_act(x):
    """Exact port of combination_act() (every expression verbatim)."""
    x &= 0xFF
    R_GATE = lambda v: ((v + 1) - (v + v))
    R_KEEP = lambda v: ((v & (v >> 6)) - (v - (v | 2)))
    R_FLAG = lambda v: (v >> 3)
    R_DERIVE = lambda v: ((v & ((v - (v >> 2)) >> 4)) + (v & ((v - (v >> 2)) >> 4)))
    ACT_OF = lambda v: ((v >> 1) ^ (v - (v >> 2)))
    m = R_GATE(x & 0x01) | R_KEEP(x & 0x82) | R_FLAG(x & 0x20) | R_DERIVE(x & 0x5C) | 16
    return ACT_OF((m & -m).bit_length() - 1)


TABLE = [combination_act(x) for x in range(256)]

if __name__ == "__main__":
    want = [int(v) for v in open("dotlaw/combination_table.txt").read().split()]
    bad = sum(a != b for a, b in zip(TABLE, want))
    print("combination law port:", "matches the compiled C on all 256 bytes" if len(want) == 256 and bad == 0 else f"{bad} MISMATCHES")
