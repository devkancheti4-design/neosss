"""THE STRUCTURE LAW v2 at scale (predictions: PREDICTIONS_structure_scale.md).   python3 structure_scale_test.py
The user: "test scaling now". The problems the jar just solved, grown 10-100x, with a FIXED amount of data per symbol, so
the share of the table the jar sees shrinks as the problem grows:
  a + b mod p, p = 97 / 997 / 9,973 symbols: 30 p facts to learn (31% / 3% / 0.3% of the p^2 table), 20,000 unseen facts asked (all 6,499 unseen for p = 97)
  n-bit parity, n = 10 / 14 / 20: 50 n strings to learn (49% / 4.3% / 0.1% of the 2^n strings), up to 20,000 unseen asked
THE JAR: THE STRUCTURE LAW v2 (dotlaw/originals/structure2.c) with its body (section 56), one change stated before this run:
  a "new best" (for STALLED) must improve the cell's mean residual by >= 0.001 (section 56: any improvement > 1e-9 counted,
  so creeping cells were never STALLED). Sums are done with bincount (same arithmetic, fast for 300,000 facts); the blamed
  partner is found from the trapped cell's own facts (same rule, no p x p table).
THE RIVAL: backprop. mod p: embeddings (p x 128 for a and for b) -> 256 ReLU -> p, AdamW 1e-3, weight decay 1.0, batch 512;
  parity: n -> 64 ReLU -> 2, Adam 1e-3, batch 128. Each run is capped at 60 s of training; held-out accuracy at the end.
FRESH seeds 30, 31, 32. Writes structure_scale_results.json.
"""
import json
import os
import resource
import time

import numpy as np
import torch
import torch.nn.functional as F

from routed import routing_act  # noqa: F401  (the jar's laws are imported for completeness of the record)
from structure_law import LOCK, MOVE, REOPEN, RESEED, TABLE2

torch.set_num_threads(4)
M, ETA, STALL_ROUNDS, MAX_ROUNDS, MIN_GAIN = 16, 0.5, 5, 1000, 1e-3
TAU = 2 * np.pi
SEEDS = (30, 31, 32)
MLP_SECONDS = 60


def wrap(a):
    return (a + np.pi) % TAU - np.pi


class Jar:
    def __init__(self, S, seed):
        self.rng = np.random.default_rng(seed)
        self.S = S
        self.theta = self.rng.uniform(0, TAU, (S, M))
        self.locked = np.zeros(S, bool); self.protected = np.zeros(S, bool)
        self.best = np.full(S, np.inf); self.since = np.zeros(S, int)
        self.reseeds = np.zeros(S, int); self.reopens = np.zeros(S, int)
        self.acts = np.zeros(6, int); self.ops = 0

    def _sum(self, idx, vals):
        """Per-symbol sums of (F, M) values: one bincount per coordinate."""
        out = np.empty((self.S, M))
        for k in range(M):
            out[:, k] = np.bincount(idx, weights=vals[:, k], minlength=self.S)
        return out

    def consolidate(self, P, W):
        F_, p = P.shape
        n = p + 1
        tol_fit, tol_agree = 0.05 * n / 3, 1 - 0.1 * n / 3
        cells = np.concatenate([P, W[:, None]], 1)
        occ = np.bincount(cells.ravel(), minlength=self.S)
        order = np.argsort(cells.ravel(), kind="stable")                    # facts of each symbol, for blame
        starts = np.concatenate([[0], np.cumsum(occ)])
        fact_of = order // n
        for rnd in range(MAX_ROUNDS):
            th = self.theta
            comp = th[P].sum(1)
            r = 1 - np.cos(comp - th[W]).mean(1)
            C = np.zeros((self.S, M)); Sn = np.zeros((self.S, M))
            rs = np.zeros(self.S)
            for j in range(p):
                t = th[W] - (comp - th[P[:, j]])
                C += self._sum(P[:, j], np.cos(t)); Sn += self._sum(P[:, j], np.sin(t))
                rs += np.bincount(P[:, j], weights=r, minlength=self.S)
            C += self._sum(W, np.cos(comp)); Sn += self._sum(W, np.sin(comp))
            rs += np.bincount(W, weights=r, minlength=self.S)
            self.ops += F_ * M * (p + 3) + F_ * n * M * 5 + self.S * M * 6
            cnt = np.maximum(occ, 1)[:, None]
            consensus = np.arctan2(Sn, C)
            agreement = (np.sqrt(C ** 2 + Sn ** 2) / cnt).mean(1)
            res = rs / np.maximum(occ, 1)
            new_best = res <= self.best - MIN_GAIN
            self.best = np.where(new_best, res, self.best)
            self.since = np.where(new_best, 0, self.since + 1)
            involved = occ >= 2
            fits = involved & (res <= tol_fit)
            agree = involved & (agreement >= tol_agree)
            stalled = involved & (self.since >= STALL_ROUNDS)
            free = ~self.locked & ~self.protected
            trapped = np.flatnonzero(free & involved & ~fits & agree & stalled)
            blamed = np.zeros(self.S, bool)
            ok = self.locked & ~self.protected & (self.reopens < 2)
            for t in trapped:
                partners = np.unique(cells[fact_of[starts[t]:starts[t + 1]]])
                partners = partners[(partners != t) & ok[partners]]
                if len(partners):
                    blamed[partners[np.argmax(res[partners])]] = True
            bits = (1 | (involved.astype(int) << 1) | (fits.astype(int) << 2) | (agree.astype(int) << 3)
                    | (blamed.astype(int) << 4) | (stalled.astype(int) << 5) | (self.locked.astype(int) << 6)
                    | (self.protected.astype(int) << 7))
            act = np.array(TABLE2)[bits]
            self.acts += np.bincount(act, minlength=6)
            mv, rsd, lk, ro = act == MOVE, act == RESEED, act == LOCK, act == REOPEN
            self.theta = np.where(mv[:, None], (th + (ETA / n) * wrap(consensus - th)) % TAU, th)
            k = int(rsd.sum())
            if k:
                self.theta[rsd] = self.rng.uniform(0, TAU, (k, M)); self.reseeds[rsd] += 1
            self.locked |= lk
            self.locked[ro] = False; self.reopens[ro] += 1
            restart = rsd | ro
            self.best[restart] = np.inf; self.since[restart] = 0
            if not (mv.any() or rsd.any() or lk.any() or ro.any()):
                break
        return rnd + 1

    def answer(self, P, wholes):
        out = np.full(len(P), -1)
        land_at = 1 - 0.1 * (P.shape[1] + 1) / 3
        ok = np.flatnonzero(self.locked[P].all(1))
        Wt = self.theta[wholes]
        for i in range(0, len(ok), 2000):
            q = ok[i:i + 2000]
            comp = self.theta[P[q]].sum(1)
            cos = (np.cos(comp) @ np.cos(Wt).T + np.sin(comp) @ np.sin(Wt).T) / M
            self.ops += len(q) * len(wholes) * M * 2
            best = cos.argmax(1)
            land = cos[np.arange(len(q)), best] >= land_at
            out[q[land]] = np.asarray(wholes)[best[land]]
        return out


def score(pred, truth):
    pred, truth = np.asarray(pred), np.asarray(truth)
    return {"right": float(np.mean(pred == truth)), "wrong": float(np.mean((pred >= 0) & (pred != truth))),
            "abstained": float(np.mean(pred < 0))}


def modp_data(p, seed):
    rng = np.random.default_rng(seed)
    n_tr = 30 * p
    n_te = min(20000, p * p - n_tr)                                   # p = 97: every unseen fact (6,499)
    codes = rng.choice(p * p, n_tr + n_te, replace=False)
    a, b = codes // p, codes % p
    P = np.stack([a, b], 1); W = (a + b) % p
    return P[:n_tr], W[:n_tr], P[n_tr:], W[n_tr:]


def parity_data(n, seed):
    rng = np.random.default_rng(seed)
    n_tr = 50 * n
    total = 2 ** n
    n_te = min(20000, total - n_tr)
    codes = rng.choice(total, n_tr + n_te, replace=False)
    X = ((codes[:, None] >> np.arange(n)) & 1)
    P = 2 * np.arange(n)[None, :] + X
    W = 2 * n + X.sum(1) % 2
    return P[:n_tr], W[:n_tr], P[n_tr:], W[n_tr:], X[:n_tr], X[n_tr:]


def jar_run(S, P, W, Pq, Wq, wholes, seed):
    t0 = time.time()
    J = Jar(S, seed)
    rounds = J.consolidate(P, W)
    pred = J.answer(Pq, wholes)
    return {**score(pred, Wq), "rounds": rounds, "locked": float(J.locked.mean()), "reopens": int(J.reopens.sum()),
            "reseeds": int(J.reseeds.sum()), "seconds": time.time() - t0, "ops": J.ops,
            "state_bytes": J.theta.nbytes + J.locked.nbytes}


class Emb(torch.nn.Module):
    def __init__(self, p):
        super().__init__()
        self.ea, self.eb = torch.nn.Embedding(p, 128), torch.nn.Embedding(p, 128)
        self.f = torch.nn.Sequential(torch.nn.ReLU(), torch.nn.Linear(256, 256), torch.nn.ReLU(), torch.nn.Linear(256, p))

    def forward(self, ab):
        return self.f(torch.cat([self.ea(ab[:, 0]), self.eb(ab[:, 1])], 1))


def mlp_run(kind, Xtr, ytr, Xte, yte, p, seed):
    torch.manual_seed(seed)
    if kind == "modp":
        net = Emb(p); opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1.0); bs = 512
        fwd = 256 * 256 + 256 * p
    else:
        net = torch.nn.Sequential(torch.nn.Linear(Xtr.shape[1], 64), torch.nn.ReLU(), torch.nn.Linear(64, 2))
        opt = torch.optim.Adam(net.parameters(), lr=1e-3); bs = 128
        fwd = Xtr.shape[1] * 64 + 64 * 2
    g = torch.Generator().manual_seed(seed)
    t0, steps = time.time(), 0
    while time.time() - t0 < MLP_SECONDS:
        perm = torch.randperm(len(Xtr), generator=g)
        for i in range(0, len(Xtr), bs):
            b = perm[i:i + bs]
            loss = F.cross_entropy(net(Xtr[b]), ytr[b])
            opt.zero_grad(); loss.backward(); opt.step()
            steps += 1
            if time.time() - t0 >= MLP_SECONDS:
                break
    with torch.no_grad():
        pred = torch.cat([net(Xte[i:i + 4096]).argmax(1) for i in range(0, len(Xte), 4096)])
    return {"right": float((pred == yte).float().mean()), "steps": steps, "seconds": time.time() - t0,
            "train_macs": 3 * fwd * bs * steps}


if __name__ == "__main__":
    t_all = time.time()
    res = {"modp": [], "parity": []}
    for p in (97, 997, 9973):
        for seed in SEEDS:
            P, W, Pq, Wq = modp_data(p, seed)
            j = jar_run(p, P, W, Pq, Wq, np.arange(p), seed)
            m = mlp_run("modp", torch.tensor(P), torch.tensor(W), torch.tensor(Pq), torch.tensor(Wq), p, seed)
            res["modp"].append({"p": p, "seed": seed, "train_facts": len(W), "share_of_table": len(W) / p ** 2, "jar": j, "mlp": m})
            print(f"mod {p:5d} seed {seed}: learn {len(W):7d} facts ({100 * len(W) / p ** 2:5.2f}% of the table) | jar right {100 * j['right']:5.1f}% "
                  f"wrong {100 * j['wrong']:4.1f}% abstain {100 * j['abstained']:5.1f}%  {j['rounds']} rounds {j['seconds']:6.1f}s "
                  f"{j['state_bytes'] / 1e6:.2f} MB | backprop {100 * m['right']:5.1f}% ({m['steps']} steps, {m['seconds']:.0f}s)", flush=True)
            json.dump(res, open("structure_scale_results.json", "w"), indent=1)
    for nb in (10, 14, 20):
        for seed in SEEDS:
            P, W, Pq, Wq, Xtr, Xte = parity_data(nb, seed)
            j = jar_run(2 * nb + 2, P, W, Pq, Wq, np.array([2 * nb, 2 * nb + 1]), seed)
            m = mlp_run("parity", torch.tensor(2. * Xtr - 1, dtype=torch.float32), torch.tensor(Xtr.sum(1) % 2),
                        torch.tensor(2. * Xte - 1, dtype=torch.float32), torch.tensor(Xte.sum(1) % 2), 2, seed)
            res["parity"].append({"bits": nb, "seed": seed, "train_strings": len(W), "share": len(W) / 2 ** nb, "jar": j, "mlp": m})
            print(f"parity {nb:2d} bits seed {seed}: learn {len(W):5d} strings ({100 * len(W) / 2 ** nb:6.2f}%) | jar right {100 * j['right']:5.1f}% "
                  f"wrong {100 * j['wrong']:4.1f}% abstain {100 * j['abstained']:5.1f}%  {j['rounds']} rounds {j['seconds']:6.1f}s "
                  f"| backprop {100 * m['right']:5.1f}% ({m['steps']} steps)", flush=True)
            json.dump(res, open("structure_scale_results.json", "w"), indent=1)
    res["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20
    res["wall_seconds"] = time.time() - t_all
    json.dump(res, open("structure_scale_results.json", "w"), indent=1)
    print(f"peak memory {res['peak_rss_mb']:.0f} MB, total {res['wall_seconds']:.0f}s")
