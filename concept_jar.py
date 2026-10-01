"""Concept cells: the jar's pool dots run THE CONCEPT LAW (dotlaw/originals/concept.c).

Every input presentation, every pool dot measures eight facts and the law picks its act:
  FOLLOW   ordinary jar physics (not a concept cell; static images give these dots no role)
  HOLD     prototype, label and count unchanged
  LEARN    n += 1;  p += (x - p) / n        (p is exactly the mean of the inputs it won)
  REPEL    p -= 0.1 * (x - p) / n
  RECRUIT  p = x;  label = y;  n = 1;  committed
How the body measures each bit, as the law specifies:
  POOL       every dot in the concept pool       COMMITTED  latch, set by RECRUIT
  WIN        highest cosine among committed dots (ties: lowest index); at most one
  RESONATE   cosine >= rho                       TEACH      a label comes with the input
  RIGHT      TEACH and the dot's label equals it NEXTFREE   lowest-index uncommitted dot
  NEED       no committed dot resonates, or TEACH and the winner's label is wrong
The answer for an input is the label of the committed dot with the highest cosine.
"""
import torch

FOLLOW, HOLD, LEARN, REPEL, RECRUIT = range(5)


def concept_act(x):
    """Exact port of concept_act() in dotlaw/originals/concept.c (checked on all 256 bytes)."""
    x &= 0xFF
    pool, com, win, res, teach, right, nf, need = [(x >> i) & 1 for i in range(8)]
    follow = 1 - pool
    repel = pool & com & win & teach & (1 - right)
    learn = pool & com & win & res & ((1 - teach) | right)
    recruit = pool & (1 - com) & nf & need
    m = follow | (repel << 1) | (learn << 2) | (recruit << 3) | 32
    p = (m & -m).bit_length() - 1
    return (p + (2 ^ (p >> 1))) - (p ^ ((16 - p) >> 3))


CON = torch.tensor([concept_act(x) for x in range(256)])


class ConceptPool:
    def __init__(self, cap, dim, rho):
        self.P = torch.zeros(cap, dim)
        self.U = torch.zeros(cap, dim)                 # unit-length prototypes, for the cosine
        self.label = torch.full((cap,), -1)
        self.n = torch.zeros(cap)
        self.com = torch.zeros(cap, dtype=torch.bool)
        self.rho = rho
        self.frozen = torch.zeros(cap, dtype=torch.bool)   # optional: routing-law KEEP on old concepts
        self.acts = torch.zeros(5, dtype=torch.long)
        self.ar = torch.arange(cap)

    def present(self, x, y=None):
        cap = len(self.P)
        s = torch.full((cap,), float("-inf"))
        any_com = bool(self.com.any())
        if any_com:
            s[self.com] = self.U[self.com] @ (x / (x.norm() + 1e-12))
        win = torch.zeros(cap, dtype=torch.bool)
        w = int(s.argmax()) if any_com else -1
        if any_com:
            win[w] = True
        res = s >= self.rho
        teach = y is not None
        right = (self.label == y) & self.com if teach else torch.zeros(cap, dtype=torch.bool)
        free = ~self.com
        nf = torch.zeros(cap, dtype=torch.bool)
        if free.any():
            nf[int(free.nonzero()[0])] = True
        need = (not bool(res[self.com].any())) or (teach and any_com and int(self.label[w]) != y)
        b = lambda t: t.long()
        bits = (1 | (b(self.com) << 1) | (b(win) << 2) | (b(res) << 3) | (int(teach) << 4)
                | (b(right) << 5) | (b(nf) << 6) | (int(need) << 7))
        act = CON[bits]
        act = torch.where(self.frozen, torch.full_like(act, HOLD), act)
        self.acts += torch.bincount(act, minlength=5)
        for i in (act == LEARN).nonzero().flatten().tolist():
            self.n[i] += 1
            self.P[i] += (x - self.P[i]) / self.n[i]
            self.U[i] = self.P[i] / (self.P[i].norm() + 1e-12)
        for i in (act == REPEL).nonzero().flatten().tolist():
            self.P[i] -= 0.1 * (x - self.P[i]) / self.n[i]
            self.U[i] = self.P[i] / (self.P[i].norm() + 1e-12)
        for i in (act == RECRUIT).nonzero().flatten().tolist():
            self.P[i], self.label[i], self.n[i], self.com[i] = x, y if teach else -1, 1, True
            self.U[i] = x / (x.norm() + 1e-12)

    def predict(self, X, allowed=None):
        idx = self.com.nonzero().flatten()
        if allowed is not None:
            idx = idx[torch.isin(self.label[idx], torch.tensor(allowed))]
        Xn = X / (X.norm(dim=1, keepdim=True) + 1e-12)
        out = []
        for i in range(0, len(X), 2000):
            out.append(self.label[idx][(Xn[i:i + 2000] @ self.U[idx].T).argmax(1)])
        return torch.cat(out)
