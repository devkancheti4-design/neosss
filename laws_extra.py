"""Ports of THE RELABEL LAW (dotlaw/originals/relabel.c) and THE BIND LAW (dotlaw/originals/bind.c),
each checked against its compiled C table on all 256 bytes (dotlaw/relabel_table.txt, bind_table.txt)."""
import torch

R_PASS, RELABEL, R_HOLD = range(3)
B_PASS, BIND, DROP, B_HOLD = range(4)


def _rung(mask):
    return ((mask & -mask).bit_length() - 1)


def relabel_act(x):
    x &= 0xFF
    m = ((x & 0x40) >> 6) | (2 - ((x & 0x03) & ((x & 0x03) + (x & 0x03)))) | ((x & 0x80) >> 5) \
        | (8 & (((x & 0x1C) + 4) >> 2)) | ((16 & ((x & 0x2C) >> 1)) - (16 & ((x & 0x2C) - ((x & 0x2C) >> 2)))) | 32
    p = _rung(m)
    return ((p | (p + 3)) >> 2) - (1 ^ ((p - 1) >> 1))


def bind_act(x):
    x &= 0xFF
    m = ((x & 0x40) >> 6) | (2 - ((x & 0x01) + (x & 0x01))) | (((x & 0xA0) >> 3) & ((x & 0xA0) >> 5)) \
        | ((x & 0x18) & ((x & 0x18) >> 1)) | 16
    p = _rung(m)
    return ((p - 2) >> 2) ^ (p - (p ^ (4 - p)))


RLB = torch.tensor([relabel_act(x) for x in range(256)])
BND = torch.tensor([bind_act(x) for x in range(256)])

R2_PASS, R2_RELABEL, R2_HOLD, R2_REVERT = range(4)


def relabel2_act(x):
    """Exact port of relabel2_act() in dotlaw/originals/relabel2.c (checked on all 256 bytes)."""
    x &= 0xFF
    a, b, c = x & 0x20, x & 0x01, x & 0xC0
    m = (a >> 5) | (2 - (b + b)) | ((4 & (c - (c >> 6))) - (4 & (c - (c >> 5)))) | ((x & 0x40) >> 3) \
        | (16 & ((x & 0x06) + ((x & 0x06) + (x & 0x06)))) \
        | ((32 & (32 - ((x & 0x0A) << 2))) - (32 & ((x & 0x0A) - 1))) \
        | ((64 & (64 - ((x & 0x12) << 2))) - (64 & ((x & 0x12) - 1))) | 128
    p = _rung(m)
    return (1 + ((4 - (p >> 1)) >> 2)) ^ ((4 - p) & (2 ^ (p >> 1)))


RLB2 = torch.tensor([relabel2_act(x) for x in range(256)])

B2_PASS, B2_BIND, B2_DROP, B2_HOLD, B2_UNBIND = range(5)


def bind2_act(x):
    """Exact port of bind2_act() in dotlaw/originals/bind2.c (checked on all 256 bytes)."""
    x &= 0xFF
    g, u, h, d, b = x & 0x01, x & 0xC0, x & 0x40, x & 0x80, x & 0x1E
    m = ((g + 1) - (g + g)) | ((2 & (2 - (u >> 6))) - (2 & ((u - 2) >> 7))) | (h >> 4) | (d >> 4) \
        | ((b & 16) - (b & (16 & (b + 2)))) | 32
    p = _rung(m)
    return (5 & (p | (p + 3))) - (p | ((5 - p) >> 2))


BND2 = torch.tensor([bind2_act(x) for x in range(256)])
