"""CLASSIC LEARNING TESTS of jar learning (predictions: PREDICTIONS_learning.md).   python3 learning_tests.py
The user: "it's a new way of learning, jar learning, just like ML; those are the tests I want".
Small, exact, low memory. The jar learns with its own verified laws only (ports unchanged); rival: a backprop MLP.
  L1 HELD-OUT ARITHMETIC  a + b mod 97 from one-hot symbols: learn from a random half of the 9,409 facts (10% of that half
                          kept for validation), answer the other half. 3 seeds.
  L2 XOR AND PARITY       XOR (all 4 cases); 10-bit parity, learn from a random half of the 1,024 strings, answer the
                          other half. 5 seeds.
  L3 LEARNING CURVES      sklearn's 8x8 digits (1,797 images, ships with sklearn): 1 / 5 / 10 / 50 examples per class
                          from a pool of 1,000, tested on the other 797. 10 draws.
  L4 NUMBER SEQUENCES     arithmetic (+d), Fibonacci-like (x[n+1] = x[n] + x[n-1]) and geometric (x2, x3) sequences of
                          integers < 256; learn from training sequences, continue NEW ones (unseen d, starts, first terms)
                          from their first 4 terms: the 5th term, exactly. 5 seeds.
THE JAR: L1-L3 the concept law with a teacher (every example shown once; vigilance rho in {0.5, 0.7, 0.9, 1.01} picked on
validation, 1.01 = one cell per example); L4 THE INFERENCE LAW D = B + C - A (mod 256) over a pattern cell (A, B, C), each
drawn from {0, x[n-2], x[n-1], x[n]} (64 cells): training counts how often each cell predicts the next term right; for a new
sequence the jar uses the most-credited cell that reproduces its 4th term from the first 3, or ABSTAINS when none does.
THE MLP: Adam (L1: AdamW, weight decay 1.0, 5,000 full-batch steps, the step picked on validation); training multiply-adds
= 3 x forward per example per step. Writes learning_results.json.
"""
import json
import time

import numpy as np
import torch
import torch.nn.functional as F

import concept_jar as cj
import inference_law as ls

torch.set_num_threads(1)
RHOS = (0.5, 0.7, 0.9, 1.01)


def unit(x):
    return x / (x.norm(dim=-1, keepdim=True) + 1e-12)


# ------------------------------------------------------------ the jar's learner (L1-L3): the concept law
def jar_fit(X, y, rho, seed):
    pool = cj.ConceptPool(len(X) + 10, X.shape[1], rho)
    macs = 0
    for i in np.random.default_rng(seed).permutation(len(X)).tolist():
        macs += int(pool.com.sum()) * X.shape[1] + 2 * X.shape[1]
        pool.present(X[i], int(y[i]))
    return pool, macs


def jar_pick(Xtr, ytr, Xva, yva, seed, rhos=RHOS):
    best = None
    for rho in rhos:
        pool, macs = jar_fit(Xtr, ytr, rho, seed)
        va = float((pool.predict(Xva) == yva).float().mean()) if len(Xva) else 0.0
        if best is None or va > best[0]:
            best = (va, rho, pool, macs)
    return best


# ------------------------------------------------------------ the rival: a backprop MLP
def mlp_fit(Xtr, ytr, Xva, yva, hidden, steps, lr, wd, seed, out=None, check=50):
    torch.manual_seed(seed)
    out = out or int(ytr.max()) + 1
    net = torch.nn.Sequential(torch.nn.Linear(Xtr.shape[1], hidden), torch.nn.ReLU(), torch.nn.Linear(hidden, out))
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=wd)
    fwd = Xtr.shape[1] * hidden + hidden * out
    best = (-1.0, None, 0)
    for s in range(1, steps + 1):
        loss = F.cross_entropy(net(Xtr), ytr)
        opt.zero_grad(); loss.backward(); opt.step()
        if s % check == 0 or s == steps:
            with torch.no_grad():
                va = float((net(Xva).argmax(1) == yva).float().mean()) if len(Xva) else float((net(Xtr).argmax(1) == ytr).float().mean())
            if va > best[0]:
                best = (va, {k: v.clone() for k, v in net.state_dict().items()}, s)
    net.load_state_dict(best[1])
    return net, best[2], 3 * fwd * len(Xtr) * best[2]


def acc(pred, y):
    return float((pred == y).float().mean())


# ------------------------------------------------------------ L1
def l1(seed):
    p = 97
    A, B = np.meshgrid(np.arange(p), np.arange(p), indexing="ij")
    A, B = A.ravel(), B.ravel()
    X = unit(torch.cat([F.one_hot(torch.tensor(A), p), F.one_hot(torch.tensor(B), p)], 1).float())
    y = torch.tensor((A + B) % p)
    perm = np.random.default_rng(seed).permutation(len(X))
    half = len(X) // 2
    tr, te = perm[:half], perm[half:]
    va, tr2 = tr[: half // 10], tr[half // 10:]
    va_acc, rho, pool, macs = jar_pick(X[tr2], y[tr2], X[va], y[va], seed)
    jar = {"test": acc(pool.predict(X[te]), y[te]), "rho": rho, "train_macs": macs, "cells": int(pool.com.sum())}
    t0 = time.time()
    net, step, m = mlp_fit(X[tr2], y[tr2], X[va], y[va], 256, 5000, 1e-3, 1.0, seed, out=p, check=100)
    with torch.no_grad():
        mlp = {"test": acc(net(X[te]).argmax(1), y[te]), "steps": step, "train_macs": m, "seconds": time.time() - t0}
    return {"jar": jar, "mlp": mlp, "chance": 1 / p}


# ------------------------------------------------------------ L2
def l2(seed):
    Xx = torch.tensor([[-1., -1.], [-1., 1.], [1., -1.], [1., 1.]])
    yx = torch.tensor([0, 1, 1, 0])
    pool, macs = jar_fit(unit(Xx), yx, 1.01, seed)
    xor_jar = acc(pool.predict(unit(Xx)), yx)
    net, step, m = mlp_fit(Xx, yx, Xx, yx, 8, 2000, 1e-2, 0.0, seed, out=2, check=10)
    with torch.no_grad():
        xor_mlp = acc(net(Xx).argmax(1), yx)
    torch.manual_seed(seed)
    lin = torch.nn.Linear(2, 2)
    o = torch.optim.Adam(lin.parameters(), lr=0.05)
    for _ in range(2000):
        l = F.cross_entropy(lin(Xx), yx); o.zero_grad(); l.backward(); o.step()
    with torch.no_grad():
        o_ = lin(Xx)
        margin = (o_[torch.arange(4), yx] - o_[torch.arange(4), 1 - yx])
        xor_lin = float((margin > 1e-6).float().mean())          # a tie (equal outputs) is not an answer
    n = 10
    bits = torch.tensor([[1. if (i >> k) & 1 else -1. for k in range(n)] for i in range(2 ** n)])
    y = torch.tensor([bin(i).count("1") % 2 for i in range(2 ** n)])
    perm = np.random.default_rng(seed).permutation(2 ** n)
    tr, te = perm[: 2 ** (n - 1)], perm[2 ** (n - 1):]
    va, tr2 = tr[:51], tr[51:]
    _, rho, pool, pm = jar_pick(unit(bits[tr2]), y[tr2], unit(bits[va]), y[va], seed)
    par_jar = acc(pool.predict(unit(bits[te])), y[te])
    net, step2, m2 = mlp_fit(bits[tr2], y[tr2], bits[va], y[va], 64, 3000, 1e-3, 0.0, seed, out=2, check=50)
    with torch.no_grad():
        par_mlp = acc(net(bits[te]).argmax(1), y[te])
    return {"xor": {"jar": xor_jar, "jar_macs": macs, "mlp": xor_mlp, "mlp_steps": step, "mlp_macs": m, "linear": xor_lin},
            "parity10": {"jar": par_jar, "jar_rho": rho, "jar_macs": pm, "mlp": par_mlp, "mlp_steps": step2, "mlp_macs": m2}}


# ------------------------------------------------------------ L3
def l3(draw):
    from sklearn.datasets import load_digits
    d = load_digits()
    X = torch.tensor(d.data, dtype=torch.float32)
    y = torch.tensor(d.target)
    perm = np.random.default_rng(1234).permutation(len(X))
    pool_idx, test_idx = perm[:1000], perm[1000:]
    Xu = unit(X - X[pool_idx].mean(0))
    out = {}
    rng = np.random.default_rng(draw)
    for k in (1, 5, 10, 50):
        idx = np.concatenate([rng.choice(pool_idx[y[pool_idx].numpy() == c], k, replace=False) for c in range(10)])
        pool, macs = jar_fit(Xu[idx], y[idx], 1.01, draw)
        ja = acc(pool.predict(Xu[test_idx]), y[test_idx])
        net, step, m = mlp_fit(X[idx] / 16, y[idx], X[idx] / 16, y[idx], 64, 500, 1e-2, 0.0, draw, out=10, check=10)
        with torch.no_grad():
            ma = acc(net(X[test_idx] / 16).argmax(1), y[test_idx])
        out[k] = {"jar": ja, "jar_macs": macs, "mlp": ma, "mlp_steps": step, "mlp_macs": m}
    return out


# ------------------------------------------------------------ L4
def sequences(kind, rng, n, split):
    out = []
    while len(out) < n:
        if kind == "arithmetic":
            a = int(rng.integers(0, 40)); d = int(rng.integers(1, 11) if split == "train" else rng.integers(11, 21))
            s = [a + i * d for i in range(5)]
        elif kind == "fibonacci":
            lo, hi = (0, 8) if split == "train" else (8, 16)
            s = [int(rng.integers(lo, hi)), int(rng.integers(lo, hi))]
            while len(s) < 5:
                s.append(s[-1] + s[-2])
        else:
            a = int(rng.integers(1, 4) if split == "train" else rng.integers(4, 8)); r = int(rng.integers(2, 4))
            s = [a * r ** i for i in range(5)]
        if max(s) < 256:
            out.append(s)
    return out


def cell_predict(cell, s, n):
    """THE INFERENCE LAW: D = B + C - A (mod 256), with A, B, C taken from {0, s[n-2], s[n-1], s[n]}."""
    pick = lambda j: 0 if j == 0 else s[n + j - 3]
    A, B, C = (pick(j) for j in cell)
    return ls.inference(A | (B << 8) | (C << 16))


def l4(seed):
    rng = np.random.default_rng(seed)
    kinds = ("arithmetic", "fibonacci", "geometric")
    cells = [(a, b, c) for a in range(4) for b in range(4) for c in range(4)]
    train = {k: sequences(k, rng, 30, "train") for k in kinds}
    test = {k: sequences(k, rng, 30, "test") for k in kinds}
    credit = np.zeros(len(cells))
    for k in kinds:
        for s in train[k]:
            for n in (2, 3):
                for ci, cell in enumerate(cells):
                    credit[ci] += cell_predict(cell, s, n) == s[n + 1]
    order = np.argsort(-credit, kind="stable")
    jar = {}
    for k in kinds:
        right = wrong = abst = 0
        for s in test[k]:
            use = next((ci for ci in order if credit[ci] > 0 and cell_predict(cells[ci], s, 2) == s[3]), None)
            if use is None:
                abst += 1
            elif cell_predict(cells[use], s, 3) == s[4]:
                right += 1
            else:
                wrong += 1
        jar[k] = {"right": right / 30, "wrong": wrong / 30, "abstained": abst / 30}
    win = lambda S: (torch.tensor([[s[n - 2], s[n - 1], s[n]] for s in S for n in (2, 3)], dtype=torch.float32) / 255,
                     torch.tensor([s[n + 1] for s in S for n in (2, 3)], dtype=torch.float32) / 255)
    Xtr = torch.cat([win(train[k])[0] for k in kinds]); ytr = torch.cat([win(train[k])[1] for k in kinds])
    torch.manual_seed(seed)
    net = torch.nn.Sequential(torch.nn.Linear(3, 64), torch.nn.ReLU(), torch.nn.Linear(64, 64), torch.nn.ReLU(), torch.nn.Linear(64, 1))
    opt = torch.optim.Adam(net.parameters(), lr=1e-2)
    for _ in range(3000):
        l = F.mse_loss(net(Xtr).squeeze(1), ytr); opt.zero_grad(); l.backward(); opt.step()
    mlp = {}
    with torch.no_grad():
        for k in kinds:
            Xt = torch.tensor([[s[1], s[2], s[3]] for s in test[k]], dtype=torch.float32) / 255
            pred = torch.round(net(Xt).squeeze(1) * 255).long()
            truth = torch.tensor([s[4] for s in test[k]])
            mlp[k] = {"right": acc(pred, truth), "wrong": 1 - acc(pred, truth), "abstained": 0.0}
    top = [cells[i] for i in order[:3]]
    return {"jar": jar, "mlp": mlp, "top_cells": [list(c) for c in top], "credit_top": [int(credit[i]) for i in order[:3]],
            "jar_train_macs": 0, "mlp_train_macs": 3 * (3 * 64 + 64 * 64 + 64) * len(Xtr) * 3000}


if __name__ == "__main__":
    t0 = time.time()
    res = {"L1": [l1(s) for s in range(3)]}
    print(f"L1 a + b mod 97, held-out half (chance 1.0%)  [{time.time() - t0:.0f}s]")
    for r in res["L1"]:
        print(f"   jar {100 * r['jar']['test']:5.1f}% (rho {r['jar']['rho']}, {r['jar']['train_macs']:.2g} MACs)   "
              f"MLP {100 * r['mlp']['test']:5.1f}% (step {r['mlp']['steps']}, {r['mlp']['train_macs']:.2g} MACs)")
    res["L2"] = [l2(s) for s in range(5)]
    print(f"L2 XOR: jar {[r['xor']['jar'] for r in res['L2']]}  MLP {[r['xor']['mlp'] for r in res['L2']]}  linear {[r['xor']['linear'] for r in res['L2']]}")
    print(f"   10-bit parity held-out: jar {[round(100 * r['parity10']['jar'], 1) for r in res['L2']]}  MLP {[round(100 * r['parity10']['mlp'], 1) for r in res['L2']]}")
    res["L3"] = [l3(d) for d in range(10)]
    print("L3 digits 8x8, examples per class: jar vs MLP (mean of 10 draws), training MACs")
    for k in (1, 5, 10, 50):
        j = np.mean([r[k]["jar"] for r in res["L3"]]); m = np.mean([r[k]["mlp"] for r in res["L3"]])
        jm = np.mean([r[k]["jar_macs"] for r in res["L3"]]); mm = np.mean([r[k]["mlp_macs"] for r in res["L3"]])
        print(f"   {k:2d}: jar {100 * j:5.1f}% ({jm:.2g})   MLP {100 * m:5.1f}% ({mm:.2g})")
    res["L4"] = [l4(s) for s in range(5)]
    print(f"L4 continue NEW sequences (5th term exact), mean of 5 seeds; jar's top cells {res['L4'][0]['top_cells']}")
    for k in ("arithmetic", "fibonacci", "geometric"):
        f = lambda who, key: 100 * np.mean([r[who][k][key] for r in res["L4"]])
        print(f"   {k:10s} jar right {f('jar', 'right'):5.1f}% wrong {f('jar', 'wrong'):5.1f}% abstain {f('jar', 'abstained'):5.1f}%   "
              f"MLP right {f('mlp', 'right'):5.1f}% wrong {f('mlp', 'wrong'):5.1f}%")
    json.dump(res, open("learning_results.json", "w"), indent=1, default=str)
    print(f"total {time.time() - t0:.0f}s")
