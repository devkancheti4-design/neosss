"""THE STRUCTURE LAW v3 (prompt: prompts/structure_law_v3_prompt.md; predictions: PREDICTIONS_structure3.md).
   python3 structure3_test.py
The law dotlaw/originals/structure3.c (verbatim; port structure_law.structure3_act, equal to the C on all 256 bytes) and the
body exactly as the prompt specifies:
  cell        m phases (the jar's size: 16 / 64 / 256), 32-bit floats; LOCKED; best residual; reseed and reopen counts
  ACTIVE      in >= 2 facts                      OUTLIER   residual >= 2 x the median of its partners' residuals and above
  FITS        residual <= 0.05 n / 3                        its fit margin (measured where the law can read it: free,
  AGREE       agreement >= 1 - 0.1 n / 3                    ~FITS, ~AGREE, STALLED; it is inert everywhere else)
  BLAMED      as v2 (for each TRAPPED cell, its locked, unprotected partner with the highest residual, reopened < 2 times)
  STALLED     its residual has not improved by >= 1% of max(its own value, its fit margin) over the last W rounds; W = the
              rounds the global mean residual took for its last 10% fall, 5..200 (5 before any such fall). The prompt said
              "1% of its own value"; the smoke run (mod 97) showed that an exactly solvable structure's residual shrinks by a
              constant fraction towards 0 forever, so it never stalls and never locks (0 locked after 3,000 rounds). Once a
              cell fits, gains below 1% of its fit margin no longer count. Stated before the full run.
  MOVE (0.5 / n) of the way to the consensus; RESEED fresh phases; LOCK; REOPEN keeps the position; <= 3,000 rounds
  answering   only when every part is LOCKED, landing at 1 - 0.1 n / 3
Sums over facts are sparse products (same arithmetic as before). Same data as the scaling test (30 facts per symbol; 50
strings per bit), FRESH seeds 40-42. Backprop is not rerun: the scaling test's backprop numbers (seeds 30-32, same data
sizes) are the reference. The largest size runs at m = 16 and 64 on all seeds and at m = 256 on one seed (time).
Each run stops at 3,000 rounds or 20 minutes, whichever first (a time cap stated before the full run).
Writes structure3_results.json (after every run).
"""
import json
import resource
import time

import numpy as np
import scipy.sparse as sp

from routed import routing_act
from structure_law import LOCK, MOVE, REOPEN, RESEED, TABLE3

ETA, MAX_ROUNDS, TAU = 0.5, 3000, 2 * np.pi
SEEDS = (40, 41, 42)
OUT = "structure3_results.json"


def wrap(a):
    return (a + np.pi) % TAU - np.pi


class Jar:
    def __init__(self, S, m, seed):
        self.rng = np.random.default_rng(seed)
        self.S, self.m = S, m
        self.theta = self.rng.uniform(0, TAU, (S, m)).astype(np.float32)
        self.locked = np.zeros(S, bool); self.protected = np.zeros(S, bool)
        self.reseeds = np.zeros(S, int); self.reopens = np.zeros(S, int)
        self.acts = np.zeros(6, int); self.ops = 0
        self.reseed_share = []

    def consolidate(self, P, W, max_seconds=None, max_rounds=None):
        F_, p = P.shape
        n = p + 1
        tol_fit, tol_agree = 0.05 * n / 3, 1 - 0.1 * n / 3
        cells = np.concatenate([P, W[:, None]], 1)                         # (F, n)
        occ = np.bincount(cells.ravel(), minlength=self.S)
        inc = [sp.csr_matrix((np.ones(F_, np.float32), (cells[:, j], np.arange(F_))), shape=(self.S, F_)) for j in range(n)]
        order = np.argsort(cells.ravel(), kind="stable"); starts = np.concatenate([[0], np.cumsum(occ)]); fact_of = order // n
        hist = np.full((self.S, 201), np.nan, np.float32)                   # per-cell residual, last 201 rounds (ring)
        ghist = []
        active = occ >= 2
        t0 = time.time()
        for rnd in range(max_rounds or MAX_ROUNDS):
            th = self.theta
            comp = th[P].sum(1)                                            # (F, m)
            r = 1 - np.cos(comp - th[W]).mean(1)
            C = np.zeros((self.S, self.m), np.float32); Sn = np.zeros((self.S, self.m), np.float32)
            for j in range(p):
                t = th[W] - (comp - th[P[:, j]])
                C += inc[j] @ np.cos(t); Sn += inc[j] @ np.sin(t)
            C += inc[p] @ np.cos(comp); Sn += inc[p] @ np.sin(comp)
            rs = sum(inc[j] @ r for j in range(n))
            self.ops += F_ * self.m * (p + 3) + F_ * n * self.m * 5 + self.S * self.m * 6
            cnt = np.maximum(occ, 1)[:, None]
            consensus = np.arctan2(Sn, C)
            agreement = (np.sqrt(C ** 2 + Sn ** 2) / cnt).mean(1)
            res = (rs / np.maximum(occ, 1)).astype(np.float32)
            g = float(r.mean()); ghist.append(g)
            Wp = 5                                                         # the system's pace
            for k in range(1, min(200, len(ghist) - 1) + 1):
                if ghist[-1 - k] >= g / 0.9:
                    Wp = max(5, k); break
            else:
                if len(ghist) > 200 and ghist[-201] < g / 0.9:
                    Wp = 200
            hist[:, rnd % 201] = res
            old = hist[:, (rnd - Wp) % 201] if rnd >= Wp else np.full(self.S, np.nan, np.float32)
            stalled = active & ~np.isnan(old) & ((old - res) < 0.01 * np.maximum(old, tol_fit))
            fits = active & (res <= tol_fit)
            agree = active & (agreement >= tol_agree)
            free = active & ~self.locked & ~self.protected
            outlier = np.zeros(self.S, bool)
            for s in np.flatnonzero(free & ~fits & ~agree & stalled):      # where the law reads it
                partners = np.unique(cells[fact_of[starts[s]:starts[s + 1]]]); partners = partners[partners != s]
                if len(partners) and res[s] >= 2 * np.median(res[partners]) and res[s] > tol_fit:
                    outlier[s] = True
            blamed = np.zeros(self.S, bool)
            ok = self.locked & ~self.protected & (self.reopens < 2)
            for s in np.flatnonzero(free & ~fits & agree & stalled):        # trapped cells
                partners = np.unique(cells[fact_of[starts[s]:starts[s + 1]]]); partners = partners[(partners != s) & ok[partners]]
                if len(partners):
                    blamed[partners[np.argmax(res[partners])]] = True
            bits = (active.astype(int) | (outlier.astype(int) << 1) | (fits.astype(int) << 2) | (agree.astype(int) << 3)
                    | (blamed.astype(int) << 4) | (stalled.astype(int) << 5) | (self.locked.astype(int) << 6)
                    | (self.protected.astype(int) << 7))
            act = np.array(TABLE3)[bits]
            self.acts += np.bincount(act, minlength=6)
            mv, rsd, lk, ro = act == MOVE, act == RESEED, act == LOCK, act == REOPEN
            self.theta = np.where(mv[:, None], (th + (ETA / n) * wrap(consensus - th)) % TAU, th).astype(np.float32)
            k = int(rsd.sum())
            if k:
                self.theta[rsd] = self.rng.uniform(0, TAU, (k, self.m)).astype(np.float32); self.reseeds[rsd] += 1
            self.reseed_share.append(k / max(int(active.sum()), 1))
            self.locked |= lk
            self.locked[ro] = False; self.reopens[ro] += 1
            hist[rsd | ro] = np.nan                                        # their record restarts
            if not (mv.any() or rsd.any() or lk.any() or ro.any()):
                break
            if max_seconds and time.time() - t0 > max_seconds:
                break
        return rnd + 1

    def answer(self, P, wholes):
        out = np.full(len(P), -1)
        land_at = 1 - 0.1 * (P.shape[1] + 1) / 3
        ok = np.flatnonzero(self.locked[P].all(1))
        Wt = self.theta[wholes]
        cW, sW = np.cos(Wt), np.sin(Wt)
        for i in range(0, len(ok), 2000):
            q = ok[i:i + 2000]
            comp = self.theta[P[q]].sum(1)
            cos = (np.cos(comp) @ cW.T + np.sin(comp) @ sW.T) / self.m
            best = cos.argmax(1)
            land = cos[np.arange(len(q)), best] >= land_at
            out[q[land]] = np.asarray(wholes)[best[land]]
        return out


def score(pred, truth):
    pred, truth = np.asarray(pred), np.asarray(truth)
    return {"right": float(np.mean(pred == truth)), "wrong": float(np.mean((pred >= 0) & (pred != truth))),
            "abstained": float(np.mean(pred < 0))}


def modp_data(p, seed, random_wholes=False):
    rng = np.random.default_rng(seed)
    n_tr = 30 * p
    n_te = min(20000, p * p - n_tr)
    codes = rng.choice(p * p, n_tr + n_te, replace=False)
    a, b = codes // p, codes % p
    P = np.stack([a, b], 1); W = (a + b) % p
    if random_wholes:
        W = rng.integers(0, p, len(W))
    return P[:n_tr], W[:n_tr], P[n_tr:], W[n_tr:]


def parity_data(n, seed):
    rng = np.random.default_rng(seed)
    n_tr = 50 * n
    n_te = min(20000, 2 ** n - n_tr)
    codes = rng.choice(2 ** n, n_tr + n_te, replace=False)
    X = ((codes[:, None] >> np.arange(n)) & 1)
    return 2 * np.arange(n)[None, :] + X, 2 * n + X.sum(1) % 2, n_tr


def run(S, m, P, W, Pq, Wq, wholes, seed):
    t0 = time.time()
    J = Jar(S, m, seed)
    rounds = J.consolidate(P, W, max_seconds=1200)                     # at most 20 minutes per run (stated before the run)
    pred = J.answer(Pq, wholes)
    share = np.array(J.reseed_share)
    return J, {**score(pred, Wq), "m": m, "rounds": rounds, "locked": float(J.locked.mean()), "reseeds": int(J.reseeds.sum()),
               "reopens": int(J.reopens.sum()), "max_reseed_share_per_round": float(share.max()) if len(share) else 0.0,
               "mean_reseed_share_per_round": float(share.mean()) if len(share) else 0.0, "seconds": time.time() - t0,
               "ops": J.ops, "state_bytes": J.theta.nbytes + J.locked.nbytes}


def line(tag, r):
    return (f"{tag}: right {100 * r['right']:5.1f}% wrong {100 * r['wrong']:4.1f}% abstain {100 * r['abstained']:5.1f}%  "
            f"locked {100 * r['locked']:5.1f}%  {r['rounds']} rounds  reseeds {r['reseeds']} (max {100 * r['max_reseed_share_per_round']:.2f}%/round, "
            f"mean {100 * r['mean_reseed_share_per_round']:.3f}%)  reopens {r['reopens']}  {r['seconds']:.1f}s  {r['state_bytes'] / 1e6:.2f} MB")


if __name__ == "__main__":
    t_all = time.time()
    res = {"modp": [], "parity": [], "random": [], "unseen": [], "forget": []}
    save = lambda: json.dump(res, open(OUT, "w"), indent=1)
    plan = [(97, 16, SEEDS), (997, 16, SEEDS), (9973, 16, SEEDS), (9973, 64, SEEDS), (9973, 256, SEEDS[:1])]
    for nb, m, seeds in [(10, 16, SEEDS), (14, 16, SEEDS), (20, 16, SEEDS), (20, 64, SEEDS), (20, 256, SEEDS)]:
        for seed in seeds:
            Pall, Wall, n_tr = parity_data(nb, seed)
            J, r = run(2 * nb + 2, m, Pall[:n_tr], Wall[:n_tr], Pall[n_tr:], Wall[n_tr:], np.array([2 * nb, 2 * nb + 1]), seed)
            res["parity"].append({"bits": nb, "seed": seed, **r}); save()
            print(line(f"parity {nb:2d} bits m={m:3d} seed {seed}", r), flush=True)
    for p, m, seeds in plan:
        for seed in seeds:
            P, W, Pq, Wq = modp_data(p, seed)
            J, r = run(p, m, P, W, Pq, Wq, np.arange(p), seed)
            res["modp"].append({"p": p, "seed": seed, **r}); save()
            print(line(f"mod {p:5d} m={m:3d} seed {seed}", r), flush=True)
    for seed in SEEDS:
        P, W, Pq, Wq = modp_data(97, seed, random_wholes=True)
        J, r = run(97, 16, P, W, Pq, Wq, np.arange(97), seed)
        res["random"].append({"seed": seed, **r}); save()
        print(line(f"random wholes mod 97 seed {seed}", r), flush=True)
        P, W, Pq, Wq = modp_data(97, seed)
        keep = ~((P == 96).any(1) | (W == 96))
        J = Jar(97, 16, seed); J.consolidate(P[keep], W[keep])
        A, B = np.meshgrid(np.arange(97), np.arange(97), indexing="ij"); Pu = np.stack([A.ravel(), B.ravel()], 1); Wu = Pu.sum(1) % 97
        q = (Pu == 96).any(1)
        u = score(J.answer(Pu[q], np.arange(97)), Wu[q]); res["unseen"].append({"seed": seed, **u}); save()
        print(f"unseen symbol seed {seed}: abstained {100 * u['abstained']:.1f}% wrong {100 * u['wrong']:.1f}%", flush=True)
        J = Jar(97 + 89, 16, seed)
        J.consolidate(P, W)
        before = score(J.answer(Pq, np.arange(97)), Wq)
        for s in range(97):
            bits = int(J.protected[s]) | (int(J.locked[s]) << 1) | (1 << 2) | (1 << 4) | (int(J.protected[s]) << 7)
            if routing_act(bits) == 2:
                J.protected[s] = True
        snap = J.theta[:97].copy()
        P2, W2, Pq2, Wq2 = modp_data(89, seed + 100)
        J.consolidate(P2 + 97, W2 + 97)
        after = score(J.answer(Pq, np.arange(97)), Wq)
        f = {"seed": seed, "before": before, "after": after, "bit_for_bit": bool(np.array_equal(snap, J.theta[:97])),
             "protected": int(J.protected.sum()), "skill2": score(J.answer(Pq2 + 97, np.arange(97, 186)), Wq2 + 97)}
        res["forget"].append(f); save()
        print(f"forget seed {seed}: mod 97 {100 * before['right']:.1f}% -> {100 * after['right']:.1f}%, bit for bit {f['bit_for_bit']}, "
              f"protected {f['protected']}, mod 89 {100 * f['skill2']['right']:.1f}%", flush=True)
    res["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20
    res["wall_seconds"] = time.time() - t_all
    save()
    print(f"peak memory {res['peak_rss_mb']:.0f} MB, total {res['wall_seconds']:.0f}s")
