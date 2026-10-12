"""Port of THE DERIVATION LAW (dotlaw/originals/derivation.c, verbatim from the user; self-check CLEAN), checked against its
compiled C table on all 256 bytes (dotlaw/derivation_table.txt): `python3 derivation_law.py`.
For ONE fact cell f (and its partner g) at ONE derivation round. v1: x = FACT | STEPCELL<<1 | SHORTER<<2 | WITHIN<<3 | NOVEL<<4
| CONFLICT<<5 | ROOM<<6 | PROTECTED<<7; acts FOLLOW, HOLD, DERIVE, STEP, FLAG, SWAP, DROP."""
FOLLOW, HOLD, DERIVE, STEP, FLAG, SWAP, DROP = range(7)


def derivation_act(obs):
    """Exact port of derivation_act() (every expression verbatim)."""
    x = obs & 0xFF
    R_GATE = lambda v: ((v + 1) - (v + v))
    R_PROT = lambda v: (v >> 6)
    R_FLAG = lambda v: (v >> 3)
    R_DERIVE = lambda v: ((v & ((v >> 2) & (v >> 4))) + (v & ((v >> 2) & (v >> 4))))
    R_SWAP = lambda v: ((v - (v & (v + v))) - (v & (v + (v + v))))
    R_STEP = lambda v: (32 & (v + (v >> 3)))
    R_DROP = lambda v: ((64 & (v << 5)) - (v & (v - 1)))
    ACT_OF = lambda v: ((4 - ((v ^ 6) & (4 - v))) ^ ((v + (v + (v + 1))) >> 3))
    mask = (R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_FLAG(x & 0x20) | R_DERIVE(x & 0x54)
            | R_SWAP(x & 0x16) | R_STEP(x & 0x58) | R_DROP(x & 0x42) | 128)
    emit = mask & -mask
    return ACT_OF(emit.bit_length() - 1)


TABLE = [derivation_act(x) for x in range(256)]


def derivation2_act(obs):
    """Exact port of derivation2_act() (THE DERIVATION LAW v2, dotlaw/originals/derivation2.c; every expression verbatim).
    x = FACT | REMOVABLE<<1 | REDUCED<<2 | STALE<<3 | NOVEL<<4 | CONFLICT<<5 | ROOM<<6 | PROTECTED<<7."""
    x = obs & 0xFF
    R_GATE = lambda v: ((v + 1) - (v + v))
    R_PROT = lambda v: (v >> 6)
    R_FLAG = lambda v: (v >> 3)
    R_DERIVE = lambda v: ((v & ((v >> 2) & (v >> 4))) + (v & ((v >> 2) & (v >> 4))))
    R_SWAP = lambda v: ((v - (v & (v + v))) - (v & (v + (v + v))))
    R_STEP = lambda v: ((v & (v >> 2)) + (v & (v >> 2)))
    R_DROP = lambda v: ((64 & ((v << 3) - v)) - (v & (64 & ((v << 3) - v))))
    ACT_OF = lambda v: ((4 - ((v ^ 6) & (4 - v))) ^ ((v + (v + (v + 1))) >> 3))
    mask = (R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_FLAG(x & 0x20) | R_DERIVE(x & 0x54)
            | R_SWAP(x & 0x16) | R_STEP(x & 0x50) | R_DROP(x & 0x4A) | 128)
    emit = mask & -mask
    return ACT_OF(emit.bit_length() - 1)


TABLE2 = [derivation2_act(x) for x in range(256)]

if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    for name, T, f in (("v1", TABLE, "derivation_table.txt"), ("v2", TABLE2, "derivation2_table.txt")):
        c = list(map(int, open(os.path.join(here, "dotlaw", f)).read().split()))
        bad = sum(a != b for a, b in zip(T, c))
        print(f"{name} port vs compiled C on all 256 bytes: {256 - bad}/256 equal" + (" -- EQUAL" if bad == 0 and len(c) == 256 else " -- MISMATCH"))
