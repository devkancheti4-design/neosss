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
