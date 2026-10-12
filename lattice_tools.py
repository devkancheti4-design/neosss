"""Exact integer lattices (row lattices in echelon form) for the jar theory (THEORY.md)."""
import numpy as np


class Lattice:
    """The Z-span of integer vectors, kept in echelon form with exact Python ints."""

    def __init__(self, S):
        self.S, self.rows = S, {}                     # pivot column -> row (list of ints), pivot entry > 0

    def reduce(self, v):
        v = list(map(int, v))
        for c in sorted(self.rows):
            if v[c]:
                r = self.rows[c]
                if v[c] % r[c]:
                    return v, False
                q = v[c] // r[c]
                v = [a - q * b for a, b in zip(v, r)]
        return v, not any(v)

    def contains(self, v):
        return self.reduce(v)[1]

    def add(self, v):
        v = list(map(int, v))
        while any(v):
            c = next(i for i, a in enumerate(v) if a)
            if c not in self.rows:
                self.rows[c] = v if v[c] > 0 else [-a for a in v]
                return
            r = self.rows[c]
            g, x, y = egcd(r[c], v[c])
            new = [x * a + y * b for a, b in zip(r, v)]                       # pivot g
            v = [(v[c] // g) * a - (r[c] // g) * b for a, b in zip(r, v)]      # zero at c
            self.rows[c] = new if new[c] > 0 else [-a for a in new]

    def rank(self):
        return len(self.rows)


def egcd(a, b):
    x0, y0, x1, y1 = 1, 0, 0, 1
    while b:
        q, a, b = a // b, b, a % b
        x0, x1 = x1, x0 - q * x1
        y0, y1 = y1, y0 - q * y1
    return a, x0, y0


def fact(parts, whole, S):
    v = [0] * S
    for s in parts:
        v[int(s)] += 1
    v[int(whole)] -= 1
    return v


def lattice_of(P, W, S):
    L = Lattice(S)
    for p, w in zip(P, W):
        L.add(fact(p, w, S))
    return L


def decided(L, Pq, Wq, S):
    return float(np.mean([L.contains(fact(p, w, S)) for p, w in zip(Pq, Wq)]))
