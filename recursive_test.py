"""THE RECURSIVE JAR vs THE FLAT JAR vs backprop (design: recursive_jar.py; predictions: PREDICTIONS_recursive.md).
   python3 recursive_test.py [SMOKE]
  parity of n bits, n = 10 / 14 / 20 / 30: learn 50 n strings, answer up to 20,000 unseen; small jars = groups of 5 bits
  digit sum mod 10 of 8-digit numbers: learn 2,000 numbers, answer 20,000 unseen; small jars = pairs of digits
  no structure: 20-bit strings with RANDOM labels (the recursive jar should lock nothing and abstain)
Both jars: structure law v3 and its body (m = 16), concept law in the small jars, at most 20,000 rounds (development: parity 14 was still converging at 3,000) or 20 minutes per
run. Backprop: an MLP (parity: n -> 64 -> 2 on +-1 bits; digits: one-hot 80 -> 128 -> 10), Adam 1e-3, batch 128, 30 s.
FRESH seeds 50-52 (30-bit parity and the random-label check: seed 50 only, for time). Writes recursive_results.json
after every run. Development (seed 49, stated in recursive_jar.py): parts fit only when the fact above fits; margins count
the whole tree; up to 20,000 rounds.
"""
import json
import resource
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

from recursive_jar import FlatJar, RecursiveJar

torch.set_num_threads(2)
SEEDS = (50, 51, 52)
SMOKE = len(sys.argv) > 1


def score(pred, y):
    pred, y = np.asarray(pred), np.asarray(y)
    return {"right": float(np.mean(pred == y)), "wrong": float(np.mean((pred >= 0) & (pred != y))), "abstained": float(np.mean(pred < 0))}


def parity_data(n, seed, random_labels=False):
    rng = np.random.default_rng(seed)
    n_tr = 50 * n
    n_te = min(20000, 2 ** n - n_tr)
    if n <= 16:
        codes = rng.choice(2 ** n, n_tr + n_te, replace=False)
    else:                                                               # no 2^n array: draw, keep distinct, in order
        codes = np.unique(rng.integers(0, 2 ** n, 3 * (n_tr + n_te)))
        codes = rng.permutation(codes)[: n_tr + n_te]
    X = ((codes[:, None] >> np.arange(n)) & 1).astype(int)
    y = X.sum(1) % 2
    if random_labels:
        y = rng.integers(0, 2, len(y))
    return X[:n_tr], y[:n_tr], X[n_tr:], y[n_tr:]


def digit_data(seed):
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 10, (22000, 8))
    y = X.sum(1) % 10
    return X[:2000], y[:2000], X[2000:], y[2000:]


def mlp(Xtr, ytr, Xte, yte, n_classes, onehot, seed, seconds=30):
    torch.manual_seed(seed)
    enc = (lambda X: F.one_hot(torch.tensor(X), 10).float().flatten(1)) if onehot else (lambda X: torch.tensor(2. * X - 1, dtype=torch.float32))
    A, B = enc(Xtr), enc(Xte)
    net = torch.nn.Sequential(torch.nn.Linear(A.shape[1], 128 if onehot else 64), torch.nn.ReLU(), torch.nn.Linear(128 if onehot else 64, n_classes))
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    yt = torch.tensor(ytr)
    t0, g = time.time(), torch.Generator().manual_seed(seed)
    while time.time() - t0 < seconds:
        perm = torch.randperm(len(A), generator=g)
        for i in range(0, len(A), 128):
            b = perm[i:i + 128]
            loss = F.cross_entropy(net(A[b]), yt[b]); opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        return float((net(B).argmax(1).numpy() == yte).mean())


def run_jar(kind, Xtr, ytr, Xte, yte, groups, v, n_ans, seed):
    t0 = time.time()
    if kind == "recursive":
        cap = v ** max(len(g) for g in groups)
        J = RecursiveJar(Xtr.shape[1], groups, v, n_ans, 16, seed, cap)
    else:
        J = FlatJar(Xtr.shape[1], v, n_ans, 16, seed)
    rounds = J.learn(Xtr, ytr, max_rounds=200 if SMOKE else 20000)
    s = score(J.answer(Xte), yte)
    E = J.E
    out = {**s, "rounds": rounds, "seconds": time.time() - t0, "locked_cells": int(E.locked.sum()),
           "reseeds": int(E.reseeds.sum()), "reopens": int(E.reopens.sum()), "max_reseed_share": float(max(E.reseed_share or [0])),
           "acts_FOLLOW_HOLD_MOVE_RESEED_LOCK_REOPEN": E.acts.tolist()}
    if kind == "recursive":
        out["outputs_per_small_jar"] = J.committed.sum(1).tolist()
        out["outputs_used"] = [int(len(np.unique(J.assign(Xtr)[1][:, k]))) for k in range(len(groups))]
        out["concept_acts_FOLLOW_HOLD_LEARN_REPEL_RECRUIT"] = J.con_acts.tolist()
    return out


def fmt(tag, r):
    extra = f" outputs used per small jar {r['outputs_used']}" if "outputs_used" in r else ""
    return (f"{tag}: right {100 * r['right']:5.1f}% wrong {100 * r['wrong']:4.1f}% abstain {100 * r['abstained']:5.1f}%  "
            f"{r['rounds']} rounds {r['seconds']:6.1f}s reseeds {r['reseeds']} reopens {r['reopens']}{extra}")


if __name__ == "__main__":
    t_all = time.time()
    res = {"parity": [], "digits": [], "random": []}
    save = lambda: None if SMOKE else json.dump(res, open("recursive_results.json", "w"), indent=1)
    sizes = (10,) if SMOKE else (10, 14, 20, 30)
    seeds = SEEDS[:1] if SMOKE else SEEDS
    for n in sizes:
        groups = [np.arange(i, min(i + 5, n)) for i in range(0, n, 5)]
        for seed in (seeds[:1] if n == 30 else seeds):                 # 30 bits: one seed (time)
            Xtr, ytr, Xte, yte = parity_data(n, seed)
            rr = run_jar("recursive", Xtr, ytr, Xte, yte, groups, 2, 2, seed)
            fr = run_jar("flat", Xtr, ytr, Xte, yte, groups, 2, 2, seed)
            mb = mlp(Xtr, ytr, Xte, yte, 2, False, seed)
            res["parity"].append({"bits": n, "seed": seed, "recursive": rr, "flat": fr, "backprop": mb}); save()
            print(fmt(f"parity {n:2d} seed {seed} RECURSIVE", rr), flush=True)
            print(fmt(f"parity {n:2d} seed {seed} flat     ", fr) + f" | backprop {100 * mb:5.1f}%", flush=True)
    groups = [np.arange(i, i + 2) for i in range(0, 8, 2)]
    for seed in seeds:
        Xtr, ytr, Xte, yte = digit_data(seed)
        rr = run_jar("recursive", Xtr, ytr, Xte, yte, groups, 10, 10, seed)
        fr = run_jar("flat", Xtr, ytr, Xte, yte, groups, 10, 10, seed)
        mb = mlp(Xtr, ytr, Xte, yte, 10, True, seed)
        res["digits"].append({"seed": seed, "recursive": rr, "flat": fr, "backprop": mb}); save()
        print(fmt(f"digit sum mod 10 seed {seed} RECURSIVE", rr), flush=True)
        print(fmt(f"digit sum mod 10 seed {seed} flat     ", fr) + f" | backprop {100 * mb:5.1f}%", flush=True)
    for seed in seeds[:1]:                                              # one seed (time)
        Xtr, ytr, Xte, yte = parity_data(20, seed, random_labels=True)
        rr = run_jar("recursive", Xtr, ytr, Xte, yte, [np.arange(i, i + 5) for i in range(0, 20, 5)], 2, 2, seed)
        res["random"].append({"seed": seed, "recursive": rr}); save()
        print(fmt(f"random labels 20 bits seed {seed} RECURSIVE", rr), flush=True)
    res["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20
    res["wall_seconds"] = time.time() - t_all
    save()
    print(f"peak memory {res['peak_rss_mb']:.0f} MB, total {res['wall_seconds']:.0f}s")
