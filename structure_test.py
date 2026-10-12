"""THE STRUCTURE LAW on the tests the jar failed (prompt: prompts/structure_law_prompt.md; predictions:
PREDICTIONS_structure.md).   python3 structure_test.py
The body exactly as the prompt specifies:
  symbol cell   one per symbol seen in a fact; a POSITION of m = 16 phases, a LOCKED latch, its residual record, a
                reseed count
  fact          PARTS compose to a WHOLE: theta(P) = sum of the parts' phases (mod 2 pi); residual
                r = 1 - mean_k cos(theta(P)_k - theta(whole)_k)
  targets       a part s: theta(whole) - theta(P without s); the whole: theta(P). Consensus = circular mean of the targets
                (per coordinate); agreement = mean resultant length (mean over coordinates)
  facts (bits)  SYMBOL; INVOLVED (>= 2 facts); FITS (mean residual <= 0.05); AGREE (agreement >= 0.9); IMPROVING (mean
                residual fell by >= 0.01 since the last round); STUCK (not fallen for 5 rounds in a row, and not FITS);
                LOCKED; PROTECTED (claimed by THE ROUTING LAW at the end of a finished skill)
  acts          all at once: MOVE half way to the consensus; RESEED fresh random phases (record restarts); LOCK
  rounds        after each batch of facts, until a round changes nothing or 200 rounds
  answering     only when EVERY part is LOCKED: compose, give the closest whole if its mean cosine >= 0.9; else abstain
Each skill's facts arrive as one batch. 5 seeds. Writes structure_results.json.
BODY VERSION 2 (VERSION=2; the law is unchanged; the user: "fix parity and test again"):
  MOVE steps 0.5 / (cells in a fact) of the way (version 1: 0.5): the 11 cells of a parity fact corrected the same error
  at once and overshot ~5x; STUCK = no new best mean residual for 5 rounds (version 1: not fallen for 5 rounds in a row,
  which an oscillating cell never met); at most 1,000 rounds (smaller steps need more). Writes structure_results_v2.json.
BODY VERSION 3 (VERSION=3; the law unchanged): as version 2, and FITS's tolerance grows with the cells in a fact,
  0.05 x (cells in the fact) / 3 (0.05 for a + b; 0.183 for 10-bit parity): each cell's phase error adds into the
  composition, so equal precision per cell gives a residual in proportion to the cells. Found on seeds 0-4 after
  version 2 (parity structure on 7-11 of 16 coordinates, residual flat at 0.048-0.055 against 0.05); judged on FRESH
  seeds 5-9 (SEEDS=5). Writes structure_results_v3.json.
BODY VERSION 4 (VERSION=4; the law unchanged): as version 3, and AGREE's margin scales the same way, agreement >=
  1 - 0.1 x (cells in the fact) / 3 (0.9 for a + b, as before; 0.633 for parity). Version 3 broke the body fact the law
  relies on (FITS => AGREE): parity cells fitted the looser tolerance with agreement under 0.9, the law answered the word
  it calls unreachable (S4b, HOLD), and every cell waited. Agreement is about 1 - residual for centred errors, so scaling
  both margins together keeps FITS => AGREE for any fact size. Found on seeds 5-9; judged on FRESH seeds 10-14.
BODY VERSION 5 (VERSION=5; the law unchanged): as version 4, and the answer's landing margin scales the same way, mean
  cosine >= 1 - 0.1 x (cells in the question + its whole) / 3 (0.9 for a + b, as before; 0.633 for parity). Version 4
  locked parity's cells but abstained on 92-99%: on seeds 10-11 the closest whole was right on 100% of held-out strings at
  cosine ~0.77 (the other whole ~0.17), under the fixed 0.9. Found on seeds 10-11; judged on FRESH seeds 15-19.
  All three margins (FITS, AGREE, LANDS) now follow one rule: equal precision per cell.
  T1 a + b mod 97: learn a random half of the 9,409 facts, answer the other half
  T2 10-bit parity: learn a random half of the 1,024 strings, answer the other half
  T3 a + b mod 97 from 20% of the table
  T4 random wholes (no structure): how many cells lock, how many held-out questions are answered; questions with a symbol
     never seen in any fact
  T5 learn a + b mod 97 (routing claims its locked cells), then a + b mod 89 on new symbols; skill 1's positions unchanged?
  T6 cost: arithmetic operations counted (each add, multiply, cos, sin, atan2, sqrt = 1), seconds, bytes
"""
import json
import os
import time

import numpy as np

from routed import routing_act
from structure_law import FOLLOW, HOLD, LOCK, MOVE, REOPEN, RESEED, TABLE, TABLE2

M, ETA, TOL_FIT, TOL_AGREE, TOL_IMPROVE, STUCK_ROUNDS, MAX_ROUNDS, LAND = 16, 0.5, 0.05, 0.9, 0.01, 5, 200, 0.9
VERSION = int(os.environ.get("VERSION", 1))
SEED0 = int(os.environ.get("SEEDS", 0))
LAW_VERSION = int(os.environ.get("LAW", 1))                            # LAW=2: THE STRUCTURE LAW v2 and its body
if VERSION >= 2 or LAW_VERSION == 2:
    MAX_ROUNDS = 1000
TAU = 2 * np.pi
CLAIM = 2


def wrap(a):
    return (a + np.pi) % TAU - np.pi


class Jar:
    def __init__(self, n_symbols, seed):
        self.rng = np.random.default_rng(seed)
        self.S = n_symbols
        self.theta = self.rng.uniform(0, TAU, (n_symbols, M))
        self.locked = np.zeros(n_symbols, bool)
        self.protected = np.zeros(n_symbols, bool)
        self.prev = np.full(n_symbols, np.nan)
        self.not_fallen = np.zeros(n_symbols, int)
        self.best = np.full(n_symbols, np.inf)                         # version 2: the best mean residual so far
        self.reseeds = np.zeros(n_symbols, int)
        self.acts = np.zeros(5, int)
        self.ops = 0
        self.rounds = []

    def consolidate(self, P, W):
        """P: (F, p) part symbols, W: (F,) wholes. Rounds of THE STRUCTURE LAW until nothing changes or 200 rounds."""
        F, p = P.shape
        occ = np.bincount(np.concatenate([P.ravel(), W]), minlength=self.S)
        for rnd in range(MAX_ROUNDS):
            th = self.theta
            comp = th[P].sum(1)                                            # (F, M)
            r = 1 - np.cos(comp - th[W]).mean(1)                           # (F,)
            self.ops += F * M * (p + 3)
            C = np.zeros((self.S, M)); Sn = np.zeros((self.S, M)); rs = np.zeros(self.S)
            for j in range(p):
                t = th[W] - (comp - th[P[:, j]])
                np.add.at(C, P[:, j], np.cos(t)); np.add.at(Sn, P[:, j], np.sin(t)); np.add.at(rs, P[:, j], r)
            np.add.at(C, W, np.cos(comp)); np.add.at(Sn, W, np.sin(comp)); np.add.at(rs, W, r)
            self.ops += F * (p + 1) * M * 5
            cnt = np.maximum(occ, 1)[:, None]
            consensus = np.arctan2(Sn, C)
            agreement = (np.sqrt(C ** 2 + Sn ** 2) / cnt).mean(1)
            res = rs / np.maximum(occ, 1)
            self.ops += self.S * M * 6
            involved = occ >= 2
            fits = involved & (res <= (TOL_FIT * (p + 1) / 3 if VERSION >= 3 else TOL_FIT))
            agree = involved & (agreement >= (1 - (1 - TOL_AGREE) * (p + 1) / 3 if VERSION >= 4 else TOL_AGREE))
            improving = involved & ~np.isnan(self.prev) & (self.prev - res >= TOL_IMPROVE)
            if VERSION >= 2:
                fell = res < self.best - 1e-9                                  # a new best
                self.best = np.minimum(self.best, res)
            else:
                fell = ~np.isnan(self.prev) & (res < self.prev)
            self.not_fallen = np.where(fell, 0, self.not_fallen + 1)
            stuck = involved & (self.not_fallen >= STUCK_ROUNDS) & ~fits
            bits = (1 | (involved.astype(int) << 1) | (fits.astype(int) << 2) | (agree.astype(int) << 3)
                    | (improving.astype(int) << 4) | (stuck.astype(int) << 5) | (self.locked.astype(int) << 6)
                    | (self.protected.astype(int) << 7))
            act = np.array(TABLE)[bits]
            self.acts += np.bincount(act, minlength=5)
            mv, rsd, lk = act == MOVE, act == RESEED, act == LOCK
            eta = ETA / (p + 1) if VERSION >= 2 else ETA                      # version 2: shared by the fact's cells
            self.theta = np.where(mv[:, None], (th + eta * wrap(consensus - th)) % TAU, th)
            n = int(rsd.sum())
            if n:
                self.theta[rsd] = self.rng.uniform(0, TAU, (n, M))
                self.reseeds[rsd] += 1
            self.locked |= lk
            self.prev = np.where(rsd, np.nan, res)
            self.not_fallen[rsd] = 0
            self.best[rsd] = np.inf
            self.rounds.append({"move": int(mv.sum()), "reseed": n, "lock": int(lk.sum()), "mean_residual": float(r.mean())})
            if not (mv.any() or rsd.any() or lk.any()):
                break
        return rnd + 1

    def answer(self, P, wholes):
        """Answers for queries (Q, p); -1 = abstain. wholes: the symbols that can be answers."""
        out = np.full(len(P), -1)
        land_at = 1 - (1 - LAND) * (P.shape[1] + 1) / 3 if (VERSION >= 5 or isinstance(self, Jar2)) else LAND
        ok = self.locked[P].all(1)
        if ok.any():
            comp = self.theta[P[ok]].sum(1)                                # (q, M)
            Wt = self.theta[wholes]                                       # (w, M)
            cos = np.cos(comp[:, None, :] - Wt[None, :, :]).mean(2)        # (q, w)
            self.ops += int(ok.sum()) * len(wholes) * M * 2
            best = cos.argmax(1)
            land = cos[np.arange(len(best)), best] >= land_at
            out[np.flatnonzero(ok)[land]] = np.asarray(wholes)[best[land]]
        return out

    def route(self, symbols):
        """THE ROUTING LAW at the end of a finished skill: its locked symbol cells are claimed (PROTECTED)."""
        acts = [0, 0, 0, 0]
        for s in symbols:
            bits = int(self.protected[s]) | (int(self.locked[s]) << 1) | (1 << 2) | (1 << 4) | (int(self.protected[s]) << 7)
            a = routing_act(bits)
            acts[a] += 1
            if a == CLAIM:
                self.protected[s] = True
        return acts


class Jar2(Jar):
    """THE STRUCTURE LAW v2 (dotlaw/originals/structure2.c) with the body of prompts/structure_law_v2_prompt.md (LAW=2)."""

    def __init__(self, n_symbols, seed):
        super().__init__(n_symbols, seed)
        self.acts = np.zeros(6, int)
        self.reopens = np.zeros(n_symbols, int)
        self.since_best = np.zeros(n_symbols, int)
        self.trapped_seen = 0

    def consolidate(self, P, W):
        F, p = P.shape
        n = p + 1                                                          # cells per fact (all facts here alike)
        tol_fit, tol_agree = 0.05 * n / 3, 1 - 0.1 * n / 3
        occ = np.bincount(np.concatenate([P.ravel(), W]), minlength=self.S)
        cells = np.concatenate([P, W[:, None]], 1)                         # (F, n)
        adj = np.zeros((self.S, self.S), bool)                             # partners: cells sharing a fact
        for j in range(n):
            for k in range(n):
                if j != k:
                    adj[cells[:, j], cells[:, k]] = True
        for rnd in range(MAX_ROUNDS):
            th = self.theta
            comp = th[P].sum(1)
            r = 1 - np.cos(comp - th[W]).mean(1)
            C = np.zeros((self.S, M)); Sn = np.zeros((self.S, M)); rs = np.zeros(self.S)
            for j in range(p):
                t = th[W] - (comp - th[P[:, j]])
                np.add.at(C, P[:, j], np.cos(t)); np.add.at(Sn, P[:, j], np.sin(t)); np.add.at(rs, P[:, j], r)
            np.add.at(C, W, np.cos(comp)); np.add.at(Sn, W, np.sin(comp)); np.add.at(rs, W, r)
            self.ops += F * M * (p + 3) + F * n * M * 5 + self.S * M * 6
            cnt = np.maximum(occ, 1)[:, None]
            consensus = np.arctan2(Sn, C)
            agreement = (np.sqrt(C ** 2 + Sn ** 2) / cnt).mean(1)
            res = rs / np.maximum(occ, 1)
            new_best = res < self.best - 1e-9
            self.best = np.minimum(self.best, res)
            self.since_best = np.where(new_best, 0, self.since_best + 1)
            involved = occ >= 2
            fits = involved & (res <= tol_fit)
            agree = involved & (agreement >= tol_agree)
            stalled = involved & (self.since_best >= STUCK_ROUNDS)
            free = ~self.locked & ~self.protected
            trapped = free & involved & ~fits & agree & stalled
            self.trapped_seen += int(trapped.sum())
            blamed = np.zeros(self.S, bool)
            cand_ok = self.locked & ~self.protected & (self.reopens < 2)
            for t in np.flatnonzero(trapped):
                c = np.flatnonzero(adj[t] & cand_ok)
                if len(c):
                    blamed[c[np.argmax(res[c])]] = True                     # argmax: ties go to the lowest index
            bits = (1 | (involved.astype(int) << 1) | (fits.astype(int) << 2) | (agree.astype(int) << 3)
                    | (blamed.astype(int) << 4) | (stalled.astype(int) << 5) | (self.locked.astype(int) << 6)
                    | (self.protected.astype(int) << 7))
            act = np.array(TABLE2)[bits]
            self.acts += np.bincount(act, minlength=6)
            mv, rsd, lk, ro = act == MOVE, act == RESEED, act == LOCK, act == REOPEN
            self.theta = np.where(mv[:, None], (th + (ETA / n) * wrap(consensus - th)) % TAU, th)
            k = int(rsd.sum())
            if k:
                self.theta[rsd] = self.rng.uniform(0, TAU, (k, M))
                self.reseeds[rsd] += 1
            self.locked |= lk
            self.locked[ro] = False
            self.reopens[ro] += 1
            restart = rsd | ro
            self.best[restart] = np.inf
            self.since_best[restart] = 0
            self.rounds.append({"move": int(mv.sum()), "reseed": k, "lock": int(lk.sum()), "reopen": int(ro.sum()),
                                "trapped": int(trapped.sum()), "mean_residual": float(r.mean())})
            if not (mv.any() or rsd.any() or lk.any() or ro.any()):
                break
        return rnd + 1


JAR = Jar2 if LAW_VERSION == 2 else Jar


def score(pred, truth):
    pred, truth = np.asarray(pred), np.asarray(truth)
    return {"right": float(np.mean(pred == truth)), "wrong": float(np.mean((pred >= 0) & (pred != truth))),
            "abstained": float(np.mean(pred < 0))}


def modadd(p, offset=0):
    A, B = np.meshgrid(np.arange(p), np.arange(p), indexing="ij")
    A, B = A.ravel(), B.ravel()
    return np.stack([A + offset, B + offset], 1), (A + B) % p + offset


def t_modadd(seed, frac, random_wholes=False):
    P, W = modadd(97)
    if random_wholes:
        W = np.random.default_rng(1000 + seed).integers(0, 97, len(W))
    perm = np.random.default_rng(seed).permutation(len(W))
    k = int(round(frac * len(W)))
    tr, te = perm[:k], perm[k:]
    if frac == 0.5:
        tr, te = perm[: len(W) // 2], perm[len(W) // 2:]
    J = JAR(97, seed)
    t0 = time.time()
    rounds = J.consolidate(P[tr], W[tr])
    pred = J.answer(P[te], np.arange(97))
    return J, {**score(pred, W[te]), "rounds": rounds, "locked": float(J.locked.mean()), "reseeds": int(J.reseeds.sum()),
               "reopens": int(getattr(J, "reopens", np.zeros(1)).sum()), "max_reopens_one_cell": int(getattr(J, "reopens", np.zeros(1)).max()),
               "acts_FOLLOW_HOLD_MOVE_RESEED_LOCK": J.acts.tolist(), "seconds": time.time() - t0, "ops": J.ops,
               "bytes": J.theta.nbytes + J.locked.nbytes}


def t_parity(seed):
    n = 10
    X = np.array([[(i >> b) & 1 for b in range(n)] for i in range(2 ** n)])
    P = 2 * np.arange(n)[None, :] + X                                     # symbol 2b + value: "bit b is value"
    W = 2 * n + X.sum(1) % 2                                              # 20 = "even", 21 = "odd"
    perm = np.random.default_rng(seed).permutation(2 ** n)
    tr, te = perm[: 2 ** (n - 1)], perm[2 ** (n - 1):]
    J = JAR(2 * n + 2, seed)
    t0 = time.time()
    rounds = J.consolidate(P[tr], W[tr])
    pred = J.answer(P[te], np.array([2 * n, 2 * n + 1]))
    return {**score(pred, W[te]), "rounds": rounds, "locked": float(J.locked.mean()), "reseeds": int(J.reseeds.sum()),
            "reopens": int(getattr(J, "reopens", np.zeros(1)).sum()), "max_reopens_one_cell": int(getattr(J, "reopens", np.zeros(1)).max()),
            "acts_FOLLOW_HOLD_MOVE_RESEED_LOCK": J.acts.tolist(), "seconds": time.time() - t0, "ops": J.ops}


def t_unseen(seed):
    """Questions with a symbol never seen in any fact: learn the half of mod 97 that never mentions symbol 96."""
    P, W = modadd(97)
    keep = ~((P == 96).any(1) | (W == 96))
    J = JAR(97, seed)
    J.consolidate(P[keep], W[keep])
    q = (P == 96).any(1)
    pred = J.answer(P[q], np.arange(97))
    return score(pred, W[q])


def t_forget(seed):
    P1, W1 = modadd(97)
    P2, W2 = modadd(89, offset=97)
    perm = np.random.default_rng(seed).permutation(len(W1))
    tr, te = perm[: len(W1) // 2], perm[len(W1) // 2:]
    J = JAR(97 + 89, seed)
    J.consolidate(P1[tr], W1[tr])
    before = score(J.answer(P1[te], np.arange(97)), W1[te])
    route = J.route(range(97))
    snap = J.theta[:97].copy(), J.locked[:97].copy()
    perm2 = np.random.default_rng(seed + 1).permutation(len(W2))
    J.consolidate(P2[perm2[: len(W2) // 2]], W2[perm2[: len(W2) // 2]])
    after = score(J.answer(P1[te], np.arange(97)), W1[te])
    second = score(J.answer(P2[perm2[len(W2) // 2:]], np.arange(97, 97 + 89)), W2[perm2[len(W2) // 2:]])
    unchanged = bool(np.array_equal(snap[0], J.theta[:97]) and np.array_equal(snap[1], J.locked[:97]))
    return {"skill1_before": before, "skill1_after": after, "skill2": second, "skill1_positions_bit_for_bit": unchanged,
            "routing_acts_TUNE_KEEP_CLAIM_FREE": route, "protected": int(J.protected.sum())}


if __name__ == "__main__":
    t_all = time.time()
    res = {"T1": [], "T2": [], "T3": [], "T4_random": [], "T4_unseen": [], "T5": []}
    for s in range(SEED0, SEED0 + 5):
        J, r1 = t_modadd(s, 0.5)
        res["T1"].append(r1)
        print(f"T1 seed {s}: right {100 * r1['right']:5.1f}% wrong {100 * r1['wrong']:5.1f}% abstain {100 * r1['abstained']:5.1f}%  "
              f"locked {100 * r1['locked']:5.1f}%  rounds {r1['rounds']}  reseeds {r1['reseeds']}  reopens {r1['reopens']} (max {r1['max_reopens_one_cell']})  {r1['seconds']:.1f}s", flush=True)
    for s in range(SEED0, SEED0 + 5):
        r = t_parity(s)
        res["T2"].append(r)
        print(f"T2 seed {s}: right {100 * r['right']:5.1f}% wrong {100 * r['wrong']:5.1f}% abstain {100 * r['abstained']:5.1f}%  "
              f"locked {100 * r['locked']:5.1f}%  rounds {r['rounds']}  reseeds {r['reseeds']}  reopens {r['reopens']} (max {r['max_reopens_one_cell']})", flush=True)
    for s in range(SEED0, SEED0 + 5):
        _, r = t_modadd(s, 0.2)
        res["T3"].append(r)
        print(f"T3 seed {s}: right {100 * r['right']:5.1f}% wrong {100 * r['wrong']:5.1f}% abstain {100 * r['abstained']:5.1f}%  locked {100 * r['locked']:5.1f}%", flush=True)
    for s in range(SEED0, SEED0 + 5):
        _, r = t_modadd(s, 0.5, random_wholes=True)
        res["T4_random"].append(r)
        u = t_unseen(s)
        res["T4_unseen"].append(u)
        print(f"T4 seed {s}: random wholes: locked {100 * r['locked']:5.1f}%  answered {100 * (1 - r['abstained']):5.1f}% "
              f"(wrong {100 * r['wrong']:5.1f}%) | unseen symbol: abstain {100 * u['abstained']:5.1f}% wrong {100 * u['wrong']:5.1f}%", flush=True)
    for s in range(SEED0, SEED0 + 5):
        r = t_forget(s)
        res["T5"].append(r)
        print(f"T5 seed {s}: skill 1 {100 * r['skill1_before']['right']:5.1f}% -> {100 * r['skill1_after']['right']:5.1f}%  positions unchanged "
              f"{r['skill1_positions_bit_for_bit']}  skill 2 {100 * r['skill2']['right']:5.1f}%  protected {r['protected']}", flush=True)
    t1 = res["T1"]
    print(f"T6 T1 cost: {np.mean([r['ops'] for r in t1]):.3g} operations (MLP 4.7e12 multiply-adds), "
          f"{np.mean([r['seconds'] for r in t1]):.1f} s, {np.mean([r['bytes'] for r in t1]) / 1024:.1f} KB")
    name = ("structure2_results" if LAW_VERSION == 2 else ("structure_results" if VERSION == 1 else f"structure_results_v{VERSION}"))
    json.dump(res, open(f"{name}{'_s' + str(SEED0) if SEED0 else ''}.json", "w"), indent=1)
    print(f"total {time.time() - t_all:.0f}s")
