"""Track B: five kinds of task, each a full table (a, b) -> c with separate symbols for a, b and c (nothing shared by name).
  add      a + b mod 97                     the jar's form fits
  times    a * b mod 97, a and b not 0      fits, but only through a hidden reordering (discrete logarithm)
  squares  a^2 + b^2 mod 97                 fits, with a and -a meaning the same
  mixed    a^2 + ab + b^2 mod 97            does NOT fit: the parts do not simply add up, whatever the angles
  s5       composing two shuffles of 5 things (120 x 120, order matters)   does NOT fit: addition has no order"""
from itertools import permutations

import numpy as np

P0 = 97


def table(task):
    if task == "s5":
        el = list(permutations(range(5))); ix = {e: i for i, e in enumerate(el)}
        c = np.array([[ix[tuple(x[y[k]] for k in range(5))] for y in el] for x in el])
        return c
    a, b = np.meshgrid(np.arange(P0), np.arange(P0), indexing="ij")
    if task == "add":
        return (a + b) % P0
    if task == "times":
        return ((a * b) % P0)[1:, 1:] - 1
    if task == "squares":
        return (a * a + b * b) % P0
    if task == "mixed":
        return (a * a + a * b + b * b) % P0
    raise KeyError(task)


def split(task, share, seed):
    """(facts a, b, c), (questions a, b, c), sizes (nA, nB, nC). Questions: 2,000 fixed pairs no training set contains."""
    T = table(task); nA, nB = T.shape; nC = int(T.max()) + 1
    q = np.random.default_rng(8_000_000 + sum(map(ord, task))).permutation(nA * nB)[:2000]
    held = np.zeros(nA * nB, bool); held[q] = True
    pool = np.random.default_rng(1_000_003 * seed + 17).permutation(nA * nB); pool = pool[~held[pool]]
    n = int(round(share * nA * nB)); assert n <= len(pool)
    f = lambda x: (x // nB, x % nB, T[x // nB, x % nB])
    return f(pool[:n]), f(q), (nA, nB, nC)
