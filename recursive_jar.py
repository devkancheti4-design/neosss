"""THE RECURSIVE JAR: one big jar whose dots are small jars of cells (the user: "what if those dots inside the jar are also
jars with cells: 1 big jar, many small jars, relating: a recursive model"; "yes, design recursive jar and test").

No new law. The SAME laws run at every level:
  structure law v3  (dotlaw/originals/structure3.c) every symbol cell of every jar, in shared consolidation rounds
  concept law       (dotlaw/originals/concept.c) in each small jar: which OUTPUT cell a pattern of its inputs belongs to
  routing law       (dotlaw/originals/routing.c) protects a finished skill's locked cells (as in the flat jar)

A SMALL JAR owns a group of input symbols (e.g. 5 bits: the cells "bit i is 0/1" of its bits) and a pool of OUTPUT cells.
For each pattern of its group seen in training, it composes its inputs' phases, and the CONCEPT LAW (no teacher) decides:
a committed output that WINS (closest) and RESONATES (mean cosine >= its landing margin) takes the pattern (LEARN); if none
resonates, the lowest free output slot is RECRUITED at the pattern's composition. (The concept law decides only the
assignment; positions belong to the structure law.) Patterns whose compositions coincide share an output: the small jar
can compress what it sees. Assignments are revisited every round.
THE BIG JAR's facts: the small jars' OUTPUT cells (one per group, for this example) compose to the ANSWER cell. The small
jars' facts: the group's input cells compose to the output the concept law chose. A small fact counts as fitting only when
the big fact of the same example fits too (its residual is the larger of the two): a part fits only if the fact above its
whole fits. (Found in development on seed 49: without it, every output is born at its pattern's composition, the small
facts are exact at once, the input cells LOCK at random positions in the first rounds, and nothing above can ever fit.)
Margins count the whole tree: an answer composes outputs that carry their own small jars' errors, so fit, agreement and
the answer's landing use n = all inputs + all outputs + the answer (development on seed 49: with the big facts' own 3
cells, the answers sat at residual 0.055 against 0.05 and never locked, while every small jar had already compressed its
32 patterns into outputs that each held ONE group parity). The assignment of a pattern to an output keeps the small jar's
own margin. An output cell is a WHOLE below and a
PART above, so the structure law's targets flow both ways in the same rounds. Facts of different sizes are handled as the
v3 body does for one size: margins and MOVE steps use each cell's mean fact size n.
ANSWERING (body; changes nothing): an unseen example is answered only when every input cell of it is LOCKED, each group's
composition lands on a LOCKED output of its small jar, and the outputs' composition lands on a LOCKED answer; otherwise the
jar abstains.
The FLAT JAR (for comparison) is the same engine with one fact per example: all inputs compose to the answer.
"""
import time

import numpy as np
import scipy.sparse as sp

from concept_jar import CON, LEARN, RECRUIT
from structure_law import LOCK, MOVE, REOPEN, RESEED, TABLE3

ETA, TAU = 0.5, 2 * np.pi


def wrap(a):
    return (a + np.pi) % TAU - np.pi


class Engine:
    """THE STRUCTURE LAW v3 with its body (as structure3_test.py), for facts of several sizes at once."""

    def __init__(self, S, m, seed):
        self.rng = np.random.default_rng(seed)
        self.S, self.m = S, m
        self.theta = self.rng.uniform(0, TAU, (S, m)).astype(np.float32)
        self.locked = np.zeros(S, bool); self.protected = np.zeros(S, bool)
        self.reseeds = np.zeros(S, int); self.reopens = np.zeros(S, int)
        self.acts = np.zeros(6, int)
        self.hist = np.full((S, 201), np.nan, np.float32)
        self.ghist, self.rnd = [], 0
        self.reseed_share = []

    def round(self, groups, couple=None, margin_n=None):
        """groups: list of (cells (F, n) int array: parts then the whole in the last column). One consolidation round.
        couple: list of (lower group index, upper group index, link (F_lower,)): a lower fact counts as fitting only when
        the upper fact of the same example fits too (its residual is the larger of the two).
        margin_n: the number of cells the fit / agreement margins count (default: each cell's mean fact size)."""
        S, m = self.S, self.m
        th = self.theta
        C = np.zeros((S, m), np.float32); Sn = np.zeros((S, m), np.float32)
        rs = np.zeros(S); occ = np.zeros(S); nsum = np.zeros(S)
        allr = []
        comps = []
        for cells in groups:
            P, W = cells[:, :-1], cells[:, -1]
            comp = th[P].sum(1)
            comps.append(comp)
            allr.append(1 - np.cos(comp - th[W]).mean(1))
        rcoupled = list(allr)
        for lo, up, link in (couple or []):
            rcoupled[lo] = np.maximum(allr[lo], allr[up][link])                # a part fits only if the fact above fits
        for cells, comp, r in zip(groups, comps, rcoupled):
            F_, n = cells.shape
            P, W = cells[:, :-1], cells[:, -1]
            for j in range(n):
                inc = sp.csr_matrix((np.ones(F_, np.float32), (cells[:, j], np.arange(F_))), shape=(S, F_))
                t = comp if j == n - 1 else th[W] - (comp - th[P[:, j]])
                C += inc @ np.cos(t); Sn += inc @ np.sin(t)
                rs += inc @ r
                c = np.bincount(cells[:, j], minlength=S)
                occ += c; nsum += c * n
        n_cell = np.where(occ > 0, nsum / np.maximum(occ, 1), 3)
        n_margin = n_cell if margin_n is None else np.full(S, float(margin_n))
        tol_fit, tol_agree = 0.05 * n_margin / 3, 1 - 0.1 * n_margin / 3
        consensus = np.arctan2(Sn, C)
        agreement = (np.sqrt(C ** 2 + Sn ** 2) / np.maximum(occ, 1)[:, None]).mean(1)
        res = (rs / np.maximum(occ, 1)).astype(np.float32)
        g = float(np.concatenate(allr).mean()); self.ghist.append(g)
        Wp = 5
        for k in range(1, min(200, len(self.ghist) - 1) + 1):
            if self.ghist[-1 - k] >= g / 0.9:
                Wp = max(5, k); break
        else:
            if len(self.ghist) > 200 and self.ghist[-201] < g / 0.9:
                Wp = 200
        rnd = self.rnd
        self.hist[:, rnd % 201] = res
        old = self.hist[:, (rnd - Wp) % 201] if rnd >= Wp else np.full(S, np.nan, np.float32)
        active = occ >= 2
        stalled = active & ~np.isnan(old) & ((old - res) < 0.01 * np.maximum(old, tol_fit))
        fits = active & (res <= tol_fit)
        agree = active & (agreement >= tol_agree)
        free = active & ~self.locked & ~self.protected
        # partners (cells sharing a fact), only where the law reads OUTLIER or BLAMED
        need = np.flatnonzero(free & ~fits & stalled)
        outlier = np.zeros(S, bool); blamed = np.zeros(S, bool)
        if len(need):
            ok = self.locked & ~self.protected & (self.reopens < 2)
            for s in need:
                ps = np.unique(np.concatenate([cells[(cells == s).any(1)].ravel() for cells in groups]))
                ps = ps[ps != s]
                if not len(ps):
                    continue
                if agree[s]:                                               # trapped: blame a locked partner
                    q = ps[ok[ps]]
                    if len(q):
                        blamed[q[np.argmax(res[q])]] = True
                elif res[s] >= 2 * np.median(res[ps]) and res[s] > tol_fit[s]:
                    outlier[s] = True
        bits = (active.astype(int) | (outlier.astype(int) << 1) | (fits.astype(int) << 2) | (agree.astype(int) << 3)
                | (blamed.astype(int) << 4) | (stalled.astype(int) << 5) | (self.locked.astype(int) << 6)
                | (self.protected.astype(int) << 7))
        act = np.array(TABLE3)[bits]
        self.acts += np.bincount(act, minlength=6)
        mv, rsd, lk, ro = act == MOVE, act == RESEED, act == LOCK, act == REOPEN
        step = (ETA / np.maximum(n_cell, 1))[:, None]
        self.theta = np.where(mv[:, None], (th + step * wrap(consensus - th)) % TAU, th).astype(np.float32)
        k = int(rsd.sum())
        if k:
            self.theta[rsd] = self.rng.uniform(0, TAU, (k, m)).astype(np.float32); self.reseeds[rsd] += 1
        self.reseed_share.append(k / max(int(active.sum()), 1))
        self.locked |= lk
        self.locked[ro] = False; self.reopens[ro] += 1
        self.hist[rsd | ro] = np.nan
        self.rnd += 1
        return bool(mv.any() or rsd.any() or lk.any() or ro.any())

    def similarity(self, comp, cells):
        """Mean cosine between compositions (q, m) and cells' positions."""
        T = self.theta[cells]
        return (np.cos(comp) @ np.cos(T).T + np.sin(comp) @ np.sin(T).T) / self.m


class RecursiveJar:
    """groups: list of arrays of input positions (which columns of an example form each small jar)."""

    def __init__(self, n_inputs, groups, symbols_per_input, n_answers, m, seed, capacity):
        self.groups = [np.asarray(g) for g in groups]
        self.v = symbols_per_input
        self.I = n_inputs * symbols_per_input                               # input cells: position i, value v -> i * v + v
        self.out0 = self.I                                                  # output slots: capacity per small jar
        self.cap = capacity
        self.ans0 = self.I + len(self.groups) * capacity
        self.A = n_answers
        self.E = Engine(self.ans0 + n_answers, m, seed)
        self.committed = np.zeros((len(self.groups), capacity), bool)
        self.con_acts = np.zeros(5, int)
        self.land_small = [1 - 0.1 * (len(g) + 1) / 3 for g in self.groups]
        # margins through the tree: an answer composes outputs that carry their own small jars' errors, so the big jar's
        # fit, agreement and landing count every cell under a fact (all inputs, all outputs, the answer)
        self.n_tree = sum(len(g) for g in self.groups) + len(self.groups) + 1
        self.land_big = 1 - 0.1 * self.n_tree / 3

    def in_cells(self, X):
        return np.arange(X.shape[1])[None, :] * self.v + X

    def assign(self, X):
        """THE CONCEPT LAW in every small jar: each distinct pattern of its group -> one output cell."""
        cells = self.in_cells(X)
        out = np.zeros((len(X), len(self.groups)), int)
        for k, g in enumerate(self.groups):
            pats, inv = np.unique(X[:, g], axis=0, return_inverse=True)
            inv = inv.ravel()
            pc = np.arange(len(g))[None, :] * 0 + (g[None, :] * self.v + pats)  # input cells of each pattern
            comp = self.E.theta[pc].sum(1)
            choice = np.zeros(len(pats), int)
            for i in range(len(pats)):
                com = np.flatnonzero(self.committed[k])
                slots = self.out0 + k * self.cap + com
                sims = self.E.similarity(comp[i:i + 1], slots)[0] if len(com) else np.array([])
                win = int(np.argmax(sims)) if len(com) else -1
                res = len(com) > 0 and sims[win] >= self.land_small[k]
                free = np.flatnonzero(~self.committed[k])
                nf = free[0] if len(free) else -1
                need = not res
                # concept law bytes for the winner and for the next free slot (POOL | COMMITTED<<1 | WIN<<2 | RESONATE<<3
                # | TEACH<<4 | RIGHT<<5 | NEXTFREE<<6 | NEED<<7); no teacher
                if win >= 0:
                    a = int(CON[1 | (1 << 1) | (1 << 2) | (int(res) << 3) | (int(need) << 7)])
                    self.con_acts[a] += 1
                    if a == LEARN:
                        choice[i] = self.out0 + k * self.cap + com[win]
                        continue
                if nf >= 0:
                    a = int(CON[1 | (1 << 6) | (int(need) << 7)])
                    self.con_acts[a] += 1
                    if a == RECRUIT:
                        self.committed[k, nf] = True
                        slot = self.out0 + k * self.cap + nf
                        self.E.theta[slot] = comp[i] % TAU                   # born at the pattern's composition
                        self.E.locked[slot] = False
                        choice[i] = slot
                        continue
                choice[i] = self.out0 + k * self.cap + com[win] if win >= 0 else -1
            out[:, k] = choice[inv]
        return cells, out

    def facts(self, X, y):
        """[small facts of every small jar, big facts], and the coupling: each small fact's example's big fact."""
        cells, out = self.assign(X)
        keep = (out >= 0).all(1)
        idx = np.flatnonzero(keep)
        big = np.concatenate([out[idx], (self.ans0 + y[idx])[:, None]], 1)
        smalls, links = [], []
        for k, g in enumerate(self.groups):
            smalls.append(np.concatenate([cells[idx][:, g], out[idx][:, [k]]], 1))
            links.append(np.arange(len(idx)))
        sizes = {}
        for f, l in zip(smalls, links):
            sizes.setdefault(f.shape[1], ([], []))
            sizes[f.shape[1]][0].append(f); sizes[f.shape[1]][1].append(l)
        groups = [np.concatenate(v[0]) for v in sizes.values()]
        couple = [(i, len(groups), np.concatenate(v[1])) for i, v in enumerate(sizes.values())]
        return groups + [big], couple

    def learn(self, X, y, max_rounds=3000, max_seconds=1200):
        t0 = time.time()
        for rnd in range(max_rounds):
            groups, couple = self.facts(X, y)
            changed = self.E.round(groups, couple, margin_n=self.n_tree)
            if not changed or time.time() - t0 > max_seconds:
                break
        return rnd + 1

    def answer(self, X):
        E = self.E
        cells = self.in_cells(X)
        pred = np.full(len(X), -1)
        ok = E.locked[cells].all(1)
        outs = np.full((len(X), len(self.groups)), -1)
        for k, g in enumerate(self.groups):
            com = np.flatnonzero(self.committed[k])
            slots = self.out0 + k * self.cap + com
            slots = slots[E.locked[slots]]
            if not len(slots):
                ok[:] = False
                continue
            comp = E.theta[cells[:, g]].sum(1)
            sims = E.similarity(comp, slots)
            best = sims.argmax(1)
            lands = sims[np.arange(len(X)), best] >= self.land_small[k]
            outs[:, k] = np.where(lands, slots[best], -1)
            ok &= lands
        idx = np.flatnonzero(ok)
        if len(idx):
            comp = E.theta[outs[idx]].sum(1)
            ans = self.ans0 + np.arange(self.A)
            ans = ans[E.locked[ans]]
            if len(ans):
                sims = E.similarity(comp, ans)
                best = sims.argmax(1)
                lands = sims[np.arange(len(idx)), best] >= self.land_big
                pred[idx[lands]] = ans[best[lands]] - self.ans0
        return pred


class FlatJar:
    """The same engine, one fact per example: all input cells compose to the answer (the flat jar)."""

    def __init__(self, n_inputs, symbols_per_input, n_answers, m, seed):
        self.v, self.I, self.A = symbols_per_input, n_inputs * symbols_per_input, n_answers
        self.E = Engine(self.I + n_answers, m, seed)

    def learn(self, X, y, max_rounds=3000, max_seconds=1200):
        cells = np.concatenate([np.arange(X.shape[1])[None, :] * self.v + X, (self.I + y)[:, None]], 1)
        t0 = time.time()
        for rnd in range(max_rounds):
            if not self.E.round([cells]) or time.time() - t0 > max_seconds:
                break
        return rnd + 1

    def answer(self, X):
        E = self.E
        cells = np.arange(X.shape[1])[None, :] * self.v + X
        pred = np.full(len(X), -1)
        idx = np.flatnonzero(E.locked[cells].all(1))
        ans = self.I + np.arange(self.A)
        ans = ans[E.locked[ans]]
        if len(idx) and len(ans):
            sims = E.similarity(E.theta[cells[idx]].sum(1), ans)
            best = sims.argmax(1)
            lands = sims[np.arange(len(idx)), best] >= 1 - 0.1 * (X.shape[1] + 1) / 3
            pred[idx[lands]] = ans[best[lands]] - self.I
        return pred
