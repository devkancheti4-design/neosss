"""Port of THE ULTIMATE LAW (dotlaw/originals/ultimate.c; the paste as received is ultimate_paste.txt),
checked against its compiled C table on all 256 bytes (dotlaw/ultimate_table.txt).
For one committed concept cell at the end of one episode; acts PASS, REINFORCE, HOLD, SWITCH, SHELVE, WAKE.
x = ELIGIBLE | BETTER<<1 | WORSE<<2 | STREAK<<3 | VERIFIED<<4 | SHIFT<<5 | DORMANT<<6 | PROTECTED<<7
"""
import numpy as np

PASS, REINFORCE, HOLD, SWITCH, SHELVE, WAKE = range(6)


def ultimate_act(x):
    """Exact port of ultimate_act() in dotlaw/originals/ultimate.c (checked on all 256 bytes)."""
    x &= 0xFF
    p, w, d, k, i, s, sw, r = x & 0x80, x & 0x61, x & 0x40, x & 0x11, x & 0x01, x & 0x3C, x & 0x2C, x & 0x02
    m = (p >> 7) | ((w & ((w >> 5) & (w >> 6))) + (w & ((w >> 5) & (w >> 6)))) | (d >> 4) \
        | ((8 & (k - 1)) - (8 & ((k - 1) >> 2))) | (((i + 1) << 4) - ((i + i) << 4)) \
        | ((s | (32 & (s + (s >> 2)))) - (s - (s & ((s + s) & (s << 3))))) \
        | ((64 - (64 & ((sw << 4) - sw))) - (64 & (sw + ((64 - 1) << 3)))) | ((r << 5) + (r << 5)) | 256
    q = (m & -m).bit_length() - 1
    return ((q + (q & (q - 5))) >> 2) ^ (q - ((q - 2) & (4 | (q - 5))))


ULT = np.array([ultimate_act(x) for x in range(256)])


# ---- THE ULTIMATE LAW v2 (dotlaw/originals/ultimate2.c; table dotlaw/ultimate2_table.txt)
# x = ELIGIBLE | CREDIT<<1 | FAILED<<2 | STREAK<<3 | EXHAUSTED<<4 | VERIFIED<<5 | DORMANT<<6 | PROTECTED<<7
RELEASE = 6


def ultimate2_act(x):
    """Exact port of ultimate2_act() in dotlaw/originals/ultimate2.c (checked on all 256 bytes)."""
    x &= 0xFF
    p, w, sh, i, r, sv, pv, rl, sw = x & 0x80, x & 0x4D, x & 0x61, x & 0x07, x & 0x02, x & 0x2C, x & 0x20, x & 0x14, x & 0x04
    m = (p >> 7) | ((w & ((w + (w >> 2)) >> 5)) + (w & ((w + (w >> 2)) >> 5))) | (4 & (sh - ((sh >> 4) >> 1))) \
        | ((8 + (8 & (i + 1))) - (8 & (i << 3))) | ((r << 2) + (r << 2)) \
        | ((sv - (sv & (sv + sv))) - (sv & (sv + (sv + sv)))) | (pv - (-pv)) \
        | ((128 - (128 & (rl - 1))) - (128 & (rl - (rl << 3)))) | ((sw << 5) + (sw << 5)) | 512
    q = (m & -m).bit_length() - 1
    return (((q + 6) >> 3) ^ (1 & (q | (q >> 1)))) | ((1 | ((q + 1) >> 2)) + (1 | ((2 - (q | 2)) >> 2))) \
        | ((3 | (1 + (q | 2))) - (3 | (q + (1 ^ (q >> 2)))))


ULT2 = np.array([ultimate2_act(x) for x in range(256)])
