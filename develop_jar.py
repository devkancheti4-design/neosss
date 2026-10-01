"""Two layers of feature cells on small patches, developing under THE DEVELOPMENT LAW
(dotlaw/originals/develop.c) with THE FEATURE LAW (dotlaw/originals/feature.c) unchanged inside.

At a checkpoint (every WINDOW experiences of a layer) every cell measures, per the law:
  CELL      every cell             READY     layer 1 always; layer 2 once >= 95% of layer 1 is LOCKED
  LOCKED    latch                  STALLED   window fit rose by <= 0.001 (needs wins in both windows)
  TINY      step <= s_0 / 64       USED      won at least once in the window
  DEPENDED  read by a locked cell above or by a concept     YOUNG  fewer than 2 windows since birth
Acts: WAIT, LEARN, COOL (step / 2), LOCK, RECYCLE (unlock, newborn at s_0), HOLD.
Between checkpoints every experience runs the feature law with MATURE = LOCKED and the cell's step.
"""
import torch
import torch.nn.functional as F

import feature_jar as fj

FOLLOW, WAIT, LEARN, COOL, LOCK, RECYCLE, HOLD = range(7)
S0, WINDOW = 0.02, 2000


def develop_act(x):
    """Exact port of develop_act() in dotlaw/originals/develop.c (checked on all 256 bytes)."""
    x &= 0xFF
    ce, re, lo, st, ti, us, de, yo = [(x >> i) & 1 for i in range(8)]
    live = us | de
    stop = re & (1 - yo) & st
    terms = [1 - ce, lo & live, lo & (1 - live), 1 - re, stop & ti, stop & (1 - ti)]
    m = sum(t << k for k, t in enumerate(terms)) | 64
    p = (m & -m).bit_length() - 1
    return (p + (4 | ((2 - p) >> 2))) ^ (p | (2 + ((16 - p) >> 3)))


DEV = torch.tensor([develop_act(x) for x in range(256)])

PASS, KEEP_T, QUIETER, EAGER_T, RETIRE = range(5)
B_MIN = -0.5


def tenure_act(x):
    """Exact port of tenure_act() in dotlaw/originals/tenure.c (checked on all 256 bytes)."""
    x &= 0xFF
    ce, lo, bu, idl, em, st, fl, de = [(x >> i) & 1 for i in range(8)]
    terms = [1 - (ce & lo), de, bu, st & fl, st, idl & (1 - fl)]
    m = sum(t << k for k, t in enumerate(terms)) | 64
    p = (m & -m).bit_length() - 1
    return (p & (6 - (p >> 1))) + (p | (0 - (p >> 2)))


TEN = torch.tensor([tenure_act(x) for x in range(256)])


class DevLayer:
    def __init__(self, born, alpha=1e-4, topk=20, tenure=False, stall="fit", freeze=False):
        K, d = born.shape
        self.stall, self.freeze = stall, freeze
        self.jit, self.nupd = torch.zeros(K), torch.zeros(K)       # sum |dw|^2 and update count in the window
        self.waiting = torch.zeros(K, dtype=torch.bool)
        self.tenure = tenure
        self.empty_streak = torch.zeros(K)
        self.locked_recycles = 0
        self.ten_acts = torch.zeros(5, dtype=torch.long)
        self.K, self.topk, self.alpha = K, topk, alpha
        self.W = born / born.norm(dim=1, keepdim=True)
        self.b = torch.zeros(K)
        self.rate = torch.full((K,), 1.0 / K)
        self.age = torch.zeros(K)
        self.step = torch.full((K,), S0)
        self.locked = torch.zeros(K, dtype=torch.bool)
        self.fit_sum, self.fit_n = torch.zeros(K), torch.zeros(K)
        self.fit_prev = torch.full((K,), float("nan"))
        self.windows = torch.zeros(K)
        self.wins_window = torch.zeros(K)
        self.used_last = torch.ones(K, dtype=torch.bool)
        self.count = 0
        self.last_unexplained = None
        self.feat_acts, self.dev_acts = torch.zeros(7, dtype=torch.long), torch.zeros(7, dtype=torch.long)
        self.w_start = self.W.clone()

    def newborn(self, i, x):
        self.W[i], self.b[i], self.rate[i], self.age[i] = x, 0.0, 1.0 / self.K, 0.0
        self.step[i], self.windows[i] = S0, 0.0
        self.fit_sum[i], self.fit_n[i], self.fit_prev[i] = 0.0, 0.0, float("nan")
        self.empty_streak[i] = 0.0
        self.w_start[i], self.jit[i], self.nupd[i], self.waiting[i] = x, 0.0, 0.0, False

    def present(self, x, ready, depended):
        K = self.K
        a = self.W @ x - self.b
        top = torch.topk(a, 7).indices
        win, riv = int(top[0]), top[1:]
        cos_win = float(self.W[win] @ x)
        target = 1.0 / K
        winner = torch.zeros(K, dtype=torch.bool)
        winner[win] = True
        rival = torch.zeros(K, dtype=torch.bool)
        rival[riv] = True
        nextborn = torch.zeros(K, dtype=torch.bool)
        nextborn[int(torch.argmin(self.rate))] = True
        b_ = lambda t: t.long()
        bits = (1 | (b_(winner) << 1) | (b_(rival) << 2) | (b_(self.rate > 2 * target) << 3)
                | (b_(self.rate < 0.1 * target) << 4) | (int(cos_win < 0.5) << 5) | (b_(nextborn) << 6)
                | (b_(self.locked | self.waiting) << 7))                 # a waiting cell is not learning
        act = fj.FEAT[bits]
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
        born = (act == fj.REBIRTH).nonzero().flatten()
        if len(born):
            self.newborn(int(born[0]), x)
        self.age[win] += 1
        self.rate = (1 - self.alpha) * self.rate
        self.rate[win] += self.alpha
        self.wins_window[win] += 1
        self.fit_sum[win] += cos_win
        self.fit_n[win] += 1
        if cos_win < 0.5:
            self.last_unexplained = x.clone()
        self.count += 1
        if self.count % WINDOW == 0:
            self.checkpoint(ready, depended)

    def checkpoint(self, ready, depended):
        fit = torch.where(self.fit_n > 0, self.fit_sum / self.fit_n.clamp(min=1), torch.full_like(self.fit_sum, float("nan")))
        both = ~torch.isnan(fit) & ~torch.isnan(self.fit_prev)
        if self.stall == "stat":    # jittering, not drifting: net movement no larger than random-walk jitter
            net = (self.W - self.w_start).norm(dim=1)
            stalled = (self.nupd >= 10) & (net <= 2 * self.jit.sqrt())
        else:
            stalled = both & ((fit - self.fit_prev) <= 0.001)
        young = self.windows < 2
        tiny = self.step <= S0 / 64
        used = self.wins_window >= 1
        dep = depended() if callable(depended) else depended
        b_ = lambda t: t.long()
        rdy = torch.full((self.K,), bool(ready))
        if self.freeze:             # an unlocked cell that something reads is not READY: the law gives WAIT
            rdy = rdy & ~(dep & ~self.locked)
        bits = (1 | (b_(rdy) << 1) | (b_(self.locked) << 2) | (b_(stalled) << 3) | (b_(tiny) << 4)
                | (b_(used) << 5) | (b_(dep) << 6) | (b_(young) << 7))
        act = DEV[bits]
        self.dev_acts += torch.bincount(act, minlength=7)
        self.empty_streak = torch.where(self.wins_window == 0, self.empty_streak + 1, torch.zeros_like(self.empty_streak))
        if self.tenure:
            # THE TENURE LAW decides for every locked cell (it replaces the development law's HOLD/RECYCLE)
            target = WINDOW / self.K
            tb = (1 | (b_(self.locked) << 1) | (b_(self.wins_window > 2 * target) << 2)
                  | (b_(self.wins_window < 0.5 * target) << 3) | (b_(self.wins_window == 0) << 4)
                  | (b_(self.empty_streak >= 3) << 5) | (b_(self.b <= B_MIN) << 6) | (b_(dep) << 7))
            tact = TEN[tb]
            self.ten_acts += torch.bincount(tact, minlength=5)
            act = torch.where(self.locked, torch.full_like(act, HOLD), act)   # locked: no development act
            self.b[tact == QUIETER] += 0.02
            eager = tact == EAGER_T
            self.b[eager] = torch.clamp(self.b[eager] - 0.02, min=B_MIN)
            retire = (tact == RETIRE).nonzero().flatten().tolist()
        else:
            retire = []
        self.step[act == COOL] /= 2
        self.locked[act == LOCK] = True
        for i in (act == RECYCLE).nonzero().flatten().tolist() + retire:
            self.locked[i] = False
            self.locked_recycles += 1
            x = self.last_unexplained if self.last_unexplained is not None else self.W[i]
            self.newborn(i, x)
        self.waiting = (act == WAIT) & ~self.locked
        self.used_last = used.clone()
        self.w_start = self.W.clone(); self.jit.zero_(); self.nupd.zero_()
        self.fit_prev = torch.where(torch.isnan(fit), self.fit_prev, fit)
        self.fit_sum.zero_(); self.fit_n.zero_(); self.wins_window.zero_()
        self.windows += 1

    def freeze_read(self, dep):
        """An extra checkpoint for unlocked cells that something now reads: measured not READY, so the
        development law decides WAIT for them (D2). Other cells are not evaluated."""
        sel = dep & ~self.locked
        if not bool(sel.any()):
            return 0
        b_ = lambda t: t.long()
        bits = 1 | (0 << 1) | (b_(self.locked) << 2) | (b_(dep) << 6) | (b_(self.windows < 2) << 7)
        act = DEV[bits]
        self.dev_acts += torch.bincount(act[sel], minlength=7)
        self.waiting = self.waiting | (sel & (act == WAIT))
        return int((sel & (act == WAIT)).sum())

    def code(self, P, valid):
        """Top-k response code for patches P (..., d); invalid (blank) patches give a zero code."""
        A = P @ self.W.T - self.b
        top = torch.topk(A, self.topk, dim=-1)
        H = torch.zeros_like(A).scatter_(-1, top.indices, top.values)
        return H * valid[..., None]


def patches(imgs, p):
    """imgs (B, C, H, W) -> unit, mean-removed patches (B, L, C*p*p) and their norms (B, L)."""
    P = F.unfold(imgs, p).transpose(1, 2)
    P = P - P.mean(-1, keepdim=True)
    n = P.norm(dim=-1)
    return P / (n[..., None] + 1e-8), n


def layer1_pooled(L1, imgs, p, thr):
    P, n = patches(imgs, p)
    H = L1.code(P, (n >= thr).float())                       # (B, L, K1)
    side = int(round(H.shape[1] ** 0.5))
    H = H.transpose(1, 2).reshape(len(imgs), L1.K, side, side)
    return F.adaptive_max_pool2d(H, 4)                       # (B, K1, 4, 4)


def layer2_inputs(pooled):
    Q = F.unfold(pooled, 2).transpose(1, 2)                  # (B, 9, 4*K1)
    Q = Q - Q.mean(-1, keepdim=True)
    n = Q.norm(dim=-1)
    return Q / (n[..., None] + 1e-8), n


def represent(L1, L2, imgs, p, thr, use_l2):
    pooled = layer1_pooled(L1, imgs, p, thr)
    r1 = F.adaptive_max_pool2d(pooled, 2).flatten(1)          # 4 x K1
    if use_l2:
        Q, n = layer2_inputs(pooled)
        r2 = L2.code(Q, (n > 1e-6).float()).max(1).values     # K2
    else:
        r2 = torch.zeros(len(imgs), L2.K)
    return torch.cat([r1, r2], 1)
