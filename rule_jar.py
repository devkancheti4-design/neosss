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

HOLD_M, ABSORB, DISSOLVE = 1, 2, 3


def merge_act(x):
    """Exact port of merge_act() in dotlaw/originals/merge.c (checked on all 256 bytes)."""
    x &= 0xFF
    po, co, pa, cl, mu, ag, sm, pr = [(x >> i) & 1 for i in range(8)]
    merge = po & co & pa & cl & mu & ag & (1 - pr)
    m = (1 - po) | ((merge & (1 - sm)) << 1) | ((merge & sm) << 2) | 8
    p = (m & -m).bit_length() - 1
    return (p ^ (p + p)) - (p + (p >> 1))


MERGE = torch.tensor([merge_act(x) for x in range(256)])


def merge2_act(x):
    """Exact port of merge_act() in dotlaw/originals/merge2.c (merge law v2; checked on all 256 bytes)."""
    x &= 0xFF
    po, co, mu, fi, cs, bc, sm, pr = [(x >> i) & 1 for i in range(8)]
    pick = cs if bc else fi
    merge = po & co & mu & (1 - pr) & pick
    m = (1 - po) | ((merge & (1 - sm)) << 1) | ((merge & sm) << 2) | 8
    p = (m & -m).bit_length() - 1
    return (p ^ (p + p)) - (p + (p >> 1))


MERGE2 = torch.tensor([merge2_act(x) for x in range(256)])

KEEP, TAKE, RELEASE, DISSOLVE_R = 1, 2, 3, 4


def replay_act(x):
    """Exact port of replay_act() in dotlaw/originals/replay.c (checked on all 256 bytes)."""
    x &= 0xFF
    po, co, ow, be, rs, mv, la, pr = [(x >> i) & 1 for i in range(8)]
    base = po & co & mv & (1 - pr)
    give = base & ow
    take = base & (1 - ow) & be & rs
    m = (1 - po) | (take << 1) | ((give & (1 - la)) << 2) | ((give & la) << 3) | 16
    p = (m & -m).bit_length() - 1
    return (p & 3) + ((p + 3) >> 2)


REPLAY = torch.tensor([replay_act(x) for x in range(256)])


class RulePool:
    def __init__(self, cap, dim, rho_r, rho_c, concepts):
        self.R = torch.zeros(cap, dim)
        self.n = torch.zeros(cap)
        self.com = torch.zeros(cap, dtype=torch.bool)
        self.rho_r, self.rho_c = rho_r, rho_c
        self.C = concepts / concepts.norm(dim=1, keepdim=True)     # committed concept prototypes (unit)
        self.acts = torch.zeros(5, dtype=torch.long)
        self.sq = torch.zeros(cap)                     # sum of |d|^2 of the examples each cell took
        self.protect = torch.zeros(cap, dtype=torch.bool)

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
            self.sq[i] += float(d @ d)
            took = i
        for i in (act == RECRUIT).nonzero().flatten().tolist():
            self.R[i], self.n[i], self.com[i], self.sq[i] = d, 1, True, float(d @ d)
            took = i
        return took

    def consolidate(self, rho_m, agree="cos", c=1.5, max_rounds=10_000):
        """THE MERGE LAW, round after round until a round changes nothing.
        agree="cos":  AGREE as the prompt specified (the merged shift is within cosine rho_r of both).
        agree="stat": AGREE when the two shifts differ no more than two samples of ONE rule would:
                      |r_i - r_j|^2 <= c * s2 * (1/n_i + 1/n_j), s2 = pooled within-cell variance of
                      example offsets (cells with n >= 2); before any such cell exists, the cos test.
        Returns the list of (absorber, dissolved) merges in order."""
        merges = []
        cap = len(self.R)
        unit = lambda X: X / (X.norm(dim=-1, keepdim=True) + 1e-12)
        for _ in range(max_rounds):
            com = self.com.nonzero().flatten()
            if len(com) < 2:
                break
            S = unit(self.R[com]) @ unit(self.R[com]).T
            S.fill_diagonal_(float("-inf"))
            best, pj = S.max(1)
            j = com[pj]
            pos = torch.full((cap,), -1)
            pos[com] = torch.arange(len(com))
            mutual = com[pj[pos[j]]] == com
            ni, nj = self.n[com], self.n[j]
            rstar = (ni[:, None] * self.R[com] + nj[:, None] * self.R[j]) / (ni + nj)[:, None]
            agree_cos = ((unit(rstar) * unit(self.R[com])).sum(1) >= self.rho_r) & \
                        ((unit(rstar) * unit(self.R[j])).sum(1) >= self.rho_r)
            two = self.com & (self.n >= 2)
            if agree == "stat" and bool(two.any()):
                s2 = float((self.sq[two] - self.n[two] * (self.R[two] ** 2).sum(1)).sum() / (self.n[two] - 1).sum())
                agree_ = ((self.R[com] - self.R[j]) ** 2).sum(1) <= c * s2 * (1 / ni + 1 / nj)
            else:
                agree_ = agree_cos
            smaller = (ni < nj) | ((ni == nj) & (com > j))
            prot = self.protect[com] | self.protect[j]
            b = lambda t: t.long()
            bits = torch.ones(cap, dtype=torch.long)                   # POOL; uncommitted cells: only POOL
            bits[com] = (1 | (1 << 1) | (1 << 2) | (b(best >= rho_m) << 3) | (b(mutual) << 4)
                         | (b(agree_) << 5) | (b(smaller) << 6) | (b(prot) << 7))
            act = MERGE[bits]
            a = act[com]
            absorb, dissolve = com[a == ABSORB], com[a == DISSOLVE]
            # the body's promise: every merge has exactly one absorber and one dissolver
            pa = j[a == ABSORB]
            assert set(pa.tolist()) == set(dissolve.tolist()) and len(pa) == len(dissolve)
            if len(absorb) == 0:
                break
            R0, n0, sq0 = self.R.clone(), self.n.clone(), self.sq.clone()
            for i, jj in zip(absorb.tolist(), pa.tolist()):
                self.R[i] = (n0[i] * R0[i] + n0[jj] * R0[jj]) / (n0[i] + n0[jj])
                self.n[i], self.sq[i] = n0[i] + n0[jj], sq0[i] + sq0[jj]
                merges.append((i, jj))
            for jj in dissolve.tolist():
                self.com[jj], self.R[jj], self.n[jj], self.sq[jj] = False, 0.0, 0.0, 0.0
        return merges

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

    def consolidate_v2(self, max_rounds=10_000, singleton="cos"):
        """THE MERGE LAW v2, round after round until a round changes nothing. Each cell's own spread
        decides: FITS (a fragment within the larger cell's scatter) and CONSISTENT (two confirmed
        rules whose difference their spreads explain). For a pair whose larger cell has one example,
        FITS is cos >= rho_r as the prompt specified (singleton="cos"), or the follow-up measurement
        (singleton="robust"): cos far above the background of all rule-pair cosines,
        >= median + 4 x 1.4826 x MAD. Returns the list of (absorber, dissolved)."""
        merges = []
        cap = len(self.R)
        unit = lambda X: X / (X.norm(dim=-1, keepdim=True) + 1e-12)
        for _ in range(max_rounds):
            com = self.com.nonzero().flatten()
            if len(com) < 2:
                break
            S = unit(self.R[com]) @ unit(self.R[com]).T
            S.fill_diagonal_(float("-inf"))
            cosij, pj = S.max(1)
            j = com[pj]
            pos = torch.full((cap,), -1)
            pos[com] = torch.arange(len(com))
            mutual = com[pj[pos[j]]] == com
            ni, nj = self.n[com], self.n[j]
            var = lambda c: (self.sq[c] - self.n[c] * (self.R[c] ** 2).sum(1)) / (self.n[c] - 1).clamp(min=1)
            vi, vj = var(com), var(j)
            smaller = (ni < nj) | ((ni == nj) & (com > j))
            nL, nS = torch.where(smaller, nj, ni), torch.where(smaller, ni, nj)
            vL = torch.where(smaller, vj, vi)
            d2 = ((self.R[com] - self.R[j]) ** 2).sum(1)
            if singleton == "robust":
                bg = S[torch.isfinite(S)]
                med = bg.median()
                thr = med + 4 * 1.4826 * (bg - med).abs().median()
            else:
                thr = self.rho_r
            fits = torch.where(nL >= 2, d2 <= 1.5 * vL * (1 / nS + 1 / nL), cosij >= thr)
            consistent = (ni >= 2) & (nj >= 2) & (d2 <= 1.5 * (vi / ni + vj / nj))
            bothconf = (ni >= 3) & (nj >= 3)
            prot = self.protect[com] | self.protect[j]
            b = lambda t: t.long()
            bits = torch.ones(cap, dtype=torch.long)
            bits[com] = (1 | (1 << 1) | (b(mutual) << 2) | (b(fits) << 3) | (b(consistent) << 4)
                         | (b(bothconf) << 5) | (b(smaller) << 6) | (b(prot) << 7))
            act = MERGE2[bits]
            a = act[com]
            absorb, dissolve = com[a == ABSORB], com[a == DISSOLVE]
            pa = j[a == ABSORB]
            assert set(pa.tolist()) == set(dissolve.tolist()) and len(pa) == len(dissolve)
            if len(absorb) == 0:
                break
            R0, n0, sq0 = self.R.clone(), self.n.clone(), self.sq.clone()
            for i, jj in zip(absorb.tolist(), pa.tolist()):
                self.R[i] = (n0[i] * R0[i] + n0[jj] * R0[jj]) / (n0[i] + n0[jj])
                self.n[i], self.sq[i] = n0[i] + n0[jj], sq0[i] + sq0[jj]
                merges.append((i, jj))
            for jj in dissolve.tolist():
                self.com[jj], self.R[jj], self.n[jj], self.sq[jj] = False, 0.0, 0.0, 0.0
        return merges

    def query_multi(self, x0, y0, x, exclude, thresholds):
        """One query scored at several landing thresholds. LANDS is measured for the WIN cell only
        (no other cell can APPLY without WIN, so their acts are HOLD whatever LANDS is). Returns the
        answer (concept index) or -1 for each threshold; never changes the pool."""
        cap = len(self.R)
        com = self.com.nonzero().flatten()
        if len(com) == 0:
            return [-1] * len(thresholds)
        d = y0 - x0
        Rn = self.R[com] / (self.R[com].norm(dim=1, keepdim=True) + 1e-12)
        cos = torch.full((cap,), float("-inf"))
        cos[com] = Rn @ (d / (d.norm() + 1e-12))
        w = int(cos.argmax())
        p = x + self.R[w]
        sims = (p / (p.norm() + 1e-12)) @ self.C.T
        sims[exclude] = float("-inf")
        best, ans = float(sims.max()), int(sims.argmax())
        out = []
        for t in thresholds:
            bits = (1 | (1 << 1) | (1 << 2) | (1 << 3) | (int(float(cos[w]) >= self.rho_r) << 4)
                    | (int(float(self.n[w]) >= 3) << 5) | (int(best >= t) << 6))
            out.append(ans if int(RULE[bits]) == APPLY else -1)
        return out

    def replay(self, D, owner, max_sweeps=20):
        """THE REPLAY LAW. D: (E, m) stored example offsets; owner: list of owning cells (modified in
        place). Each sweep replays every example once, comparing it with every rule's leave-one-out
        mean. Returns (sweeps run, converged, moves per sweep). Checks conservation after every sweep."""
        cap = len(self.R)
        unit = lambda v: v / (v.norm(dim=-1, keepdim=True) + 1e-12)
        moves_log = []
        for sweep in range(max_sweeps):
            moved = 0
            for e in range(len(D)):
                d, o = D[e], owner[e]
                com = self.com.nonzero().flatten()
                M = self.R[com].clone()
                defined = torch.ones(len(com), dtype=torch.bool)
                k = (com == o).nonzero().flatten()
                if len(k):
                    k = int(k[0])
                    if self.n[o] >= 2:
                        M[k] = (self.n[o] * self.R[o] - d) / (self.n[o] - 1)
                    else:
                        defined[k] = False
                cos = torch.full((len(com),), float("-inf"))
                cos[defined] = unit(M[defined]) @ unit(d)
                best = int(com[int(cos.argmax())]) if bool(defined.any()) else -1
                res = torch.zeros(cap, dtype=torch.bool)
                res[com] = cos >= self.rho_r
                moves = (best >= 0 and best != o and bool(res[best])
                         and not bool(self.protect[best]) and not bool(self.protect[o]))
                b = lambda t: t.long()
                ar = torch.arange(cap)
                bits = (1 | (b(self.com) << 1) | (b(ar == o) << 2) | (b(ar == best) << 3) | (b(res) << 4)
                        | (int(moves) << 5) | (b(self.n == 1) << 6) | (b(self.protect) << 7))
                bits = torch.where(self.com, bits, torch.ones_like(bits))      # uncommitted: POOL only
                act = REPLAY[bits]
                takers, givers = (act == TAKE).nonzero().flatten(), ((act == RELEASE) | (act == DISSOLVE_R)).nonzero().flatten()
                assert (len(takers), len(givers)) == ((1, 1) if moves else (0, 0)), "Y5 conservation violated"
                if not moves:
                    continue
                t, g = int(takers[0]), int(givers[0])
                assert t == best and g == o
                dd = float(d @ d)
                self.n[t] += 1
                self.R[t] += (d - self.R[t]) / self.n[t]
                self.sq[t] += dd
                if int(act[g]) == DISSOLVE_R:
                    self.com[g], self.R[g], self.n[g], self.sq[g] = False, 0.0, 0.0, 0.0
                else:
                    self.R[g] = (self.n[g] * self.R[g] - d) / (self.n[g] - 1)
                    self.n[g] -= 1
                    self.sq[g] -= dd
                owner[e] = t
                moved += 1
            moves_log.append(moved)
            counts = torch.bincount(torch.tensor(owner), minlength=cap).float()
            assert bool(torch.equal(counts[self.com], self.n[self.com])) and int(self.n[self.com].sum()) == len(D) \
                and bool(self.com[torch.tensor(owner)].all()), "P5 conservation violated"
            if moved == 0:
                return sweep + 1, True, moves_log
        return max_sweeps, False, moves_log
