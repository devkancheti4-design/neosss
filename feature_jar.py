"""Feature cells: every thinking-jar cell is born with THE FEATURE LAW (dotlaw/originals/feature.c).

For each replayed experience x (unit length) every cell responds a_i = w_i . x - b_i; the body ranks
responses and measures, per cell:
  FEATURE      every cell here            WINNER   rank 1 (ties: lowest index)
  RIVAL        rank 2-7                   BUSY     win rate > 2 x target (target = 1 / cells)
  IDLE         win rate < 0.1 x target    UNEXPLAINED  the winner's cosine with x < 0.5
  NEXTBORN     the lowest win rate (ties: lowest index)
  MATURE       won >= 500 times since birth AND its feature moved < 1% over its last 100 updates
Acts: FOLLOW, REST, GROW (Oja, toward x), INHIBIT (away), QUIET (b += 0.01), EAGER (b -= 0.01),
REBIRTH (w = x, b = 0, rate and age reset). The representation of x is the top-20 response code.
step="as specified": GROW 0.02, INHIBIT 0.005 (constant). step="decaying": both divided by
(1 + age / 100) (follow-up for the critical period; the law is the same).
"""
import torch

FOLLOW, REST, GROW, INHIBIT, QUIET, EAGER, REBIRTH = range(7)


def feature_act(x):
    """Exact port of feature_act() in dotlaw/originals/feature.c (checked on all 256 bytes)."""
    x &= 0xFF
    fe, wi, rv, bu, idl, ux, nb, ma = [(x >> i) & 1 for i in range(8)]
    winok = wi & (1 - rv)
    terms = [1 - fe, ma, nb & ux & (1 - wi), winok & bu, winok & (1 - bu), rv, idl & (1 - wi) & (1 - rv)]
    m = sum(t << k for k, t in enumerate(terms)) | 128
    p = (m & -m).bit_length() - 1
    return (3 ^ ((p | (p + 1)) >> 1)) ^ (4 - ((p | (5 - p)) >> 2))


FEAT = torch.tensor([feature_act(x) for x in range(256)])


class FeatureCells:
    def __init__(self, born_from, step="as specified", alpha=1e-4, topk=20):
        K, d = born_from.shape
        self.W = born_from / born_from.norm(dim=1, keepdim=True)          # each cell born as an experience
        self.b = torch.zeros(K)
        self.rate = torch.full((K,), 1.0 / K)
        self.age = torch.zeros(K)
        self.updates = torch.zeros(K)
        self.snap = self.W.clone()
        self.mature = torch.zeros(K, dtype=torch.bool)
        self.won_this_pass = torch.zeros(K, dtype=torch.bool)
        self.step, self.alpha, self.topk, self.K = step, alpha, topk, K
        self.acts = torch.zeros(7, dtype=torch.long)

    def present(self, x):
        K = self.K
        a = self.W @ x - self.b
        top = torch.topk(a, 7).indices
        win, riv = int(top[0]), top[1:]
        target = 1.0 / K
        winner = torch.zeros(K, dtype=torch.bool)
        winner[win] = True
        rival = torch.zeros(K, dtype=torch.bool)
        rival[riv] = True
        unexplained = float(self.W[win] @ x) < 0.5
        nextborn = torch.zeros(K, dtype=torch.bool)
        nextborn[int(torch.argmin(self.rate))] = True
        b_ = lambda t: t.long()
        bits = (1 | (b_(winner) << 1) | (b_(rival) << 2) | (b_(self.rate > 2 * target) << 3)
                | (b_(self.rate < 0.1 * target) << 4) | (int(unexplained) << 5) | (b_(nextborn) << 6)
                | (b_(self.mature) << 7))
        act = FEAT[bits]
        self.acts += torch.bincount(act, minlength=7)
        scale = (1 + self.age / 100) if self.step == "decaying" else torch.ones(K)
        moved = torch.zeros(K, dtype=torch.bool)
        for code, lr in ((GROW, 0.02), (INHIBIT, -0.005)):
            idx = (act == code).nonzero().flatten()
            if len(idx):
                w = self.W[idx]
                w = w + (lr / scale[idx])[:, None] * (x[None] - (w @ x)[:, None] * w)
                self.W[idx] = w / w.norm(dim=1, keepdim=True)
                moved[idx] = True
        self.b[act == QUIET] += 0.01
        self.b[act == EAGER] -= 0.01
        born = (act == REBIRTH).nonzero().flatten()
        if len(born):
            i = int(born[0])
            self.W[i], self.b[i], self.rate[i], self.age[i], self.updates[i] = x, 0.0, target, 0.0, 0.0
            self.snap[i] = x
            moved[i] = False
        # win statistics (after acts): the winner's age and every cell's win rate
        self.age[win] += 1
        self.won_this_pass[win] = True
        self.rate = (1 - self.alpha) * self.rate
        self.rate[win] += self.alpha
        # maturity: every 100 updates, compare with the snapshot taken 100 updates ago
        self.updates[moved] += 1
        chk = moved & (self.updates % 100 == 0)
        if bool(chk.any()):
            disp = (self.W[chk] - self.snap[chk]).norm(dim=1)
            self.mature[chk] = (disp < 0.01) & (self.age[chk] >= 500)
            self.snap[chk] = self.W[chk]

    def code(self, X):
        """Top-k response code of many inputs (rows of X, unit length)."""
        A = X @ self.W.T - self.b
        top = torch.topk(A, self.topk, dim=1)
        H = torch.zeros_like(A)
        H.scatter_(1, top.indices, top.values)
        return H
