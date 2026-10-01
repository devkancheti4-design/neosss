"""Rule cells: each runs THE RULE LAW (dotlaw/originals/rule.c) at every presentation.

A rule cell holds an offset r (the shift a rule makes in concept space), a support count n and a
committed latch. LEARN phase: an example pair (x, y), offset d = y - x. QUERY phase: a context pair
with offset d0 and a cue x; the answer is the concept nearest to x + r of the cell that APPLYs, or
nothing (abstain). Bits, as the law specifies:
  POOL       every rule cell                      COMMITTED  latch, set by RECRUIT
  QUERY      this is a query                      WIN        highest cos(r, d) (learn) / cos(r, d0)
                                                             (query) among committed cells; one
  RESONATE   that cosine >= rho_r                 CONFIRMED  n >= 3
  LANDS      query only: x + r is within concept resonance (cos >= rho_c) of a committed concept
  NEWRULE    learn only: lowest-index uncommitted cell, and no committed cell resonates with d
"""
import torch

FOLLOW, HOLD, LEARN, RECRUIT, APPLY = range(5)


def rule_act(x):
    """Exact port of rule_act() in dotlaw/originals/rule.c (checked on all 256 bytes)."""
    x &= 0xFF
    po, co, qu, wi, re, cf, la, nr = [(x >> i) & 1 for i in range(8)]
    follow = 1 - po
    apply_ = po & co & qu & wi & re & cf & la
    learn = po & co & (1 - qu) & wi & re
    recruit = po & (1 - co) & (1 - qu) & nr
    m = follow | (apply_ << 1) | (learn << 2) | (recruit << 3) | 16
    p = (m & -m).bit_length() - 1
    return (5 & (8 - p)) - (p + ((2 - p) >> 2))


RULE = torch.tensor([rule_act(x) for x in range(256)])


class RulePool:
    def __init__(self, cap, dim, rho_r, rho_c, concepts):
        self.R = torch.zeros(cap, dim)
        self.n = torch.zeros(cap)
        self.com = torch.zeros(cap, dtype=torch.bool)
        self.rho_r, self.rho_c = rho_r, rho_c
        self.C = concepts / concepts.norm(dim=1, keepdim=True)     # committed concept prototypes (unit)
        self.acts = torch.zeros(5, dtype=torch.long)

    def _byte(self, d, query, x=None, exclude=None):
        cap = len(self.R)
        cos = torch.full((cap,), float("-inf"))
        if bool(self.com.any()):
            Rn = self.R[self.com] / (self.R[self.com].norm(dim=1, keepdim=True) + 1e-12)
            cos[self.com] = Rn @ (d / (d.norm() + 1e-12))
        win = torch.zeros(cap, dtype=torch.bool)
        if bool(self.com.any()):
            win[int(cos.argmax())] = True
        res = cos >= self.rho_r
        conf = self.n >= 3
        lands = torch.zeros(cap, dtype=torch.bool)
        newrule = torch.zeros(cap, dtype=torch.bool)
        if query:
            if bool(self.com.any()):
                idx = self.com.nonzero().flatten()
                P = x[None] + self.R[idx]
                sims = (P / (P.norm(dim=1, keepdim=True) + 1e-12)) @ self.C.T
                if exclude is not None:
                    sims[:, exclude] = float("-inf")   # cue and context words are not answers
                lands[idx] = sims.max(1).values >= self.rho_c
        else:
            free = (~self.com).nonzero().flatten()
            if len(free) and not bool(res[self.com].any()):
                newrule[int(free[0])] = True
        b = lambda t: t.long()
        return (1 | (b(self.com) << 1) | (int(query) << 2) | (b(win) << 3) | (b(res) << 4)
                | (b(conf) << 5) | (b(lands) << 6) | (b(newrule) << 7))

    def learn(self, x, y):
        """Returns the rule cell that took this example (LEARN or RECRUIT), or -1."""
        d = y - x
        act = RULE[self._byte(d, False)]
        self.acts += torch.bincount(act, minlength=5)
        took = -1
        for i in (act == LEARN).nonzero().flatten().tolist():
            self.n[i] += 1
            self.R[i] += (d - self.R[i]) / self.n[i]
            took = i
        for i in (act == RECRUIT).nonzero().flatten().tolist():
            self.R[i], self.n[i], self.com[i] = d, 1, True
            took = i
        return took

    def query(self, x0, y0, x, exclude=None):
        """Returns the index of the answering concept, or -1 (abstain). Never changes the pool."""
        act = RULE[self._byte(y0 - x0, True, x, exclude)]
        self.acts += torch.bincount(act, minlength=5)
        who = (act == APPLY).nonzero().flatten()
        if len(who) == 0:
            return -1
        p = x + self.R[int(who[0])]
        sims = (p / p.norm()) @ self.C.T
        if exclude is not None:
            sims[exclude] = float("-inf")
        return int(sims.argmax())
