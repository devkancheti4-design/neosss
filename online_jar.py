"""THE ONLINE LAW (dotlaw/originals/online.c) on a developed layer whose read cells are frozen.

The layer gets FREE slots next to its developed cells (rows 0..n_old-1 are the old cells, so the
old view W[:n_old] is bit for bit the layer the old concepts read). Free slots never compete. At
each checkpoint (every 2,000 experiences) every slot measures, per the law:
  SLOT     every slot             BORN     the slot holds a cell
  LOCKED   development latch      READ     a concept reads it
  NEXT     lowest free slot       DRIFT    a read, unforked cell with >= 10 wins fits its wins worse
                                           than at the frozen moment (one-sided test, threshold z)
  NOVEL    this window's poorly explained rate > p0 + 3 sqrt(p0 (1 - p0) / 2,000)
  STARVED  zero wins in the last 3 windows and >= 3 windows since birth
Acts: PASS (development law as before), GROW, FORK, PRUNE, EMPTY.
variant "spec": exactly as specified (DRIFT z = 2 per cell; the fork copies w and b).
variant "fixed" (labelled follow-up, law unchanged): DRIFT z set so the chance of a false DRIFT
in a window is the same 0.135% as NOVEL's (Bonferroni over the cells tested), and the fork's
threshold is one EAGER step lower than its parent's, so the copy is not shut out by ties.
"""
import copy
import math
from collections import deque

import torch

import develop_jar as dj
import feature_jar as fj

O_PASS, O_GROW, O_FORK, O_PRUNE, O_EMPTY = range(5)


def online_act(x):
    """Exact port of online_act() in dotlaw/originals/online.c (checked on all 256 bytes)."""
    x &= 0xFF
    sl, bo, lo, rd, nx, dr, nv, sv = [(x >> i) & 1 for i in range(8)]
    terms = [1 - sl, rd, lo, (nx & dr) & (1 - bo), (nx & nv) & (1 - bo), bo & sv, bo]
    m = sum(t << k for k, t in enumerate(terms)) | 128
    p = (m & -m).bit_length() - 1
    return ((p & (p + 2)) >> 2) + ((p + p) & (p - (p >> 1)))


ONL = torch.tensor([online_act(x) for x in range(256)])
NORMAL = torch.distributions.Normal(0.0, 1.0)


def make_online(L, free, variant="spec"):
    """A copy of the developed DevLayer L with `free` free slots appended."""
    O = copy.deepcopy(L)
    O.__class__ = OnlineLayer
    K0, d = L.W.shape
    ext = lambda t, v: torch.cat([t, torch.full((free,) + tuple(t.shape[1:]), v, dtype=t.dtype)])
    O.W, O.w_start = ext(L.W, 0.0), ext(L.w_start, 0.0)
    for name, v in (("b", 0.0), ("rate", 0.0), ("age", 0.0), ("step", dj.S0), ("fit_sum", 0.0), ("fit_n", 0.0),
                    ("fit_prev", float("nan")), ("windows", 0.0), ("wins_window", 0.0), ("jit", 0.0), ("nupd", 0.0),
                    ("empty_streak", 0.0), ("fit_sq", 0.0), ("reopens", 0.0)):
        setattr(O, name, ext(getattr(L, name), v))
    for name in ("locked", "waiting", "used_last"):
        setattr(O, name, ext(getattr(L, name), False))
    O.K, O.n_old, O.variant = K0 + free, K0, variant
    O.born = torch.arange(O.K) < K0
    O.read = torch.zeros(O.K, dtype=torch.bool)
    O.forked = torch.zeros(O.K, dtype=torch.bool)
    O.starve = torch.zeros(O.K)
    O.online_on = False
    O.p0, O.f0 = None, torch.full((O.K,), float("nan"))
    O.on_acts = torch.zeros(5, dtype=torch.long)
    O.unexpl, O.buf, O.last_x = 0, deque(maxlen=256), None
    O.drift_windows, O.novel_windows, O.windows_seen = 0, 0, 0
    return O


class OnlineLayer(dj.DevLayer):
    def present(self, x, ready, depended):
        born = self.born
        a = self.W @ x - self.b
        a[~born] = float("-inf")
        top = torch.topk(a, 7).indices
        win, riv = int(top[0]), top[1:]
        cos_win = float(self.W[win] @ x)
        K = self.K
        target = 1.0 / int(born.sum())
        winner = torch.zeros(K, dtype=torch.bool)
        winner[win] = True
        rival = torch.zeros(K, dtype=torch.bool)
        rival[riv] = True
        nextborn = torch.zeros(K, dtype=torch.bool)
        nextborn[int(torch.argmin(torch.where(born, self.rate, torch.full_like(self.rate, float("inf")))))] = True
        b_ = lambda t: t.long()
        bits = (1 | (b_(winner) << 1) | (b_(rival) << 2) | (b_(self.rate > 2 * target) << 3)
                | (b_(self.rate < 0.1 * target) << 4) | (int(cos_win < 0.5) << 5) | (b_(nextborn) << 6)
                | (b_(self.locked | self.waiting) << 7))
        act = fj.FEAT[bits]
        act[~born] = fj.REST                                   # a free slot is not a cell
        self.feat_acts += torch.bincount(act, minlength=7)
        for code, frac in ((fj.GROW, 1.0), (fj.INHIBIT, -0.25)):
            idx = (act == code).nonzero().flatten()
            if len(idx):
                w0 = self.W[idx]
                w = w0 + (frac * self.step[idx])[:, None] * (x[None] - (w0 @ x)[:, None] * w0)
                w = w / w.norm(dim=1, keepdim=True)
                self.W[idx] = w
                self.jit[idx] += ((w - w0) ** 2).sum(1)
                self.nupd[idx] += 1
        self.b[act == fj.QUIET] += 0.01
        self.b[act == fj.EAGER] -= 0.01
        reb = (act == fj.REBIRTH).nonzero().flatten()
        if len(reb):
            self.newborn(int(reb[0]), x)
        self.age[win] += 1
        self.rate = (1 - self.alpha) * self.rate
        self.rate[win] += self.alpha
        self.wins_window[win] += 1
        self.fit_sum[win] += cos_win
        self.fit_n[win] += 1
        self.fit_sq[win] += cos_win * cos_win
        if cos_win < 0.5:
            self.last_unexplained = x.clone()
            self.unexpl += 1
            self.buf.append(self.last_unexplained)
        self.last_x = x
        self.count += 1
        if self.count % dj.WINDOW == 0:
            self.checkpoint(ready, depended)

    def checkpoint(self, ready, depended):
        acts, parent = None, None
        if self.online_on:
            n = self.fit_n
            mean = torch.where(n > 0, self.fit_sum / n.clamp(min=1), torch.zeros(self.K))
            var = torch.where(n > 1, (self.fit_sq - n * mean ** 2).clamp(min=0) / (n - 1).clamp(min=1), torch.zeros(self.K))
            se = (var / n.clamp(min=1)).sqrt()
            cand = self.read & ~self.forked & (n >= 10) & ~torch.isnan(self.f0)
            m = int(cand.sum())
            z_thr = 2.0 if self.variant == "spec" else (float(NORMAL.icdf(torch.tensor(1 - 0.00135 / max(m, 1)))))
            drifted = cand & (mean < self.f0 - z_thr * se)
            drift = bool(drifted.any())
            if drift:
                z = torch.where(drifted, (self.f0 - mean) / se.clamp(min=1e-12), torch.full_like(mean, float("-inf")))
                parent = int(torch.argmax(z))
            p, p0 = self.unexpl / dj.WINDOW, self.p0
            novel = p > p0 + 3 * math.sqrt(p0 * (1 - p0) / dj.WINDOW)
            self.drift_windows += int(drift)
            self.novel_windows += int(novel)
            self.windows_seen += 1
            nxt = torch.zeros(self.K, dtype=torch.bool)
            free = (~self.born).nonzero().flatten()
            if len(free):
                nxt[int(free[0])] = True
            self.starve = torch.where(self.born & (self.wins_window == 0), self.starve + 1, torch.zeros_like(self.starve))
            starved = self.born & (self.starve >= 3) & (self.windows >= 3)
            b_ = lambda t: t.long()
            bits = (1 | (b_(self.born) << 1) | (b_(self.locked) << 2) | (b_(self.read) << 3) | (b_(nxt) << 4)
                    | (int(drift) << 5) | (int(novel) << 6) | (b_(starved) << 7))
            acts = ONL[bits]
            self.on_acts += torch.bincount(acts, minlength=5)
        super().checkpoint(ready, self.read)                    # the development law, read cells frozen
        if acts is not None:
            for i in (acts == O_PRUNE).nonzero().flatten().tolist():
                self.clear(i)
            for i in (acts == O_GROW).nonzero().flatten().tolist():
                x = self.buf.pop() if self.buf else self.last_x.clone()
                bmed = float(self.b[self.born].median())
                self.newborn(i, x)
                self.b[i], self.born[i], self.locked[i] = bmed, True, False
            for i in (acts == O_FORK).nonzero().flatten().tolist():
                w, bp = self.W[parent].clone(), float(self.b[parent])
                self.newborn(i, w)
                self.b[i] = bp - (0.01 if self.variant == "fixed" else 0.0)
                self.step[i] = dj.S0 / 2
                self.born[i], self.locked[i] = True, False
                self.forked[parent] = True
        self.unexpl = 0

    def clear(self, i):
        self.born[i], self.locked[i], self.waiting[i] = False, False, False
        self.W[i], self.w_start[i], self.b[i], self.rate[i] = 0.0, 0.0, 0.0, 0.0
        self.step[i], self.windows[i], self.starve[i] = dj.S0, 0.0, 0.0
        self.fit_sum[i], self.fit_n[i], self.fit_sq[i], self.wins_window[i] = 0.0, 0.0, 0.0, 0.0
