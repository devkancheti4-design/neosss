"""Test 2, the logic flip (predictions: PREDICTIONS_jar_tests.md).   python3 flip_test.py
MNIST digits on the jar's patch features (saved hybrid MNIST state, section 27). Rule A: even digit ->
RIGHT (1), odd -> LEFT (0). A stream of 60,000 examples: 20,000 under rule A, 20,000 under the
inverted rule B, 20,000 under rule A again. Every learner predicts each example, then learns from it.
"""
import json
import os
import time

import numpy as np
import torch
import torch.nn.functional as F

import bench_real as br
import concept_jar as cj
import online_test as ot

SMOKE = os.environ.get("SMOKE") == "1"
PHASE = 1000 if SMOKE else 20000
torch.set_num_threads(2)
t0 = time.time()
log = lambda s: print(f"[flip] {s}  ({time.time() - t0:.0f}s)", flush=True)

st = torch.load("develop_state_mnist_fix_hybrid.pt", weights_only=False)
L, THR = st["L1"], st["THR"]
(Xtr, ytr), _, _ = [(X.cpu().float().reshape(len(X), 1, 28, 28), y.cpu()) for X, y in br.load("mnist")]
order = torch.randperm(len(ytr), generator=torch.Generator().manual_seed(0))
idx = torch.cat([order, order])[:3 * PHASE]
R = ot.view_rep(L.W, L.b, Xtr[idx], THR)                         # the jar's own features, 512 numbers
digit = ytr[idx]
rule_a = (digit % 2 == 0).long()                                 # even -> RIGHT (1)
target = torch.cat([rule_a[:PHASE], 1 - rule_a[PHASE:2 * PHASE], rule_a[2 * PHASE:]])
mu, sd = R[:1000].mean(0), R[:1000].std(0) + 1e-6                # label-free, from the stream's start
Z = (R - mu) / sd


def jar_stream():
    pool = cj.ConceptPool(4000, R.shape[1], 0.5)
    right = torch.zeros(len(target), dtype=torch.bool)
    for i in range(len(target)):
        if bool(pool.com.any()):
            right[i] = int(pool.predict(R[i:i + 1])[0]) == int(target[i])
        pool.present(R[i], int(target[i]))
    return right, int(pool.com.sum())


def sgd_stream(kind, lr, seed=0):
    torch.manual_seed(seed)
    net = torch.nn.Linear(Z.shape[1], 2) if kind == "logistic" else torch.nn.Sequential(
        torch.nn.Linear(Z.shape[1], 128), torch.nn.ReLU(), torch.nn.Linear(128, 2))
    opt = torch.optim.SGD(net.parameters(), lr=lr)
    right = torch.zeros(len(target), dtype=torch.bool)
    for i in range(len(target)):
        out = net(Z[i:i + 1])
        right[i] = int(out.argmax(1)[0]) == int(target[i])
        loss = F.cross_entropy(out, target[i:i + 1])
        opt.zero_grad()
        loss.backward()
        opt.step()
    return right


def report(right):
    r = right.float().numpy()
    res = {"phase_accuracy": [float(r[p * PHASE:(p + 1) * PHASE].mean()) for p in range(3)],
           "phase_last1000": [float(r[(p + 1) * PHASE - 1000:(p + 1) * PHASE].mean()) for p in range(3)]}
    for name, start in (("flip", PHASE), ("flip_back", 2 * PHASE)):
        seg = r[start:start + PHASE]
        roll = np.convolve(seg, np.ones(100) / 100, mode="valid")
        back = np.flatnonzero(roll >= 0.9)
        res[name] = {"first10": float(seg[:10].mean()), "first100": float(seg[:100].mean()),
                     "examples_to_90pct": int(back[0] + 100) if len(back) else None}
    return res


out = {}
t = time.time()
right, cells = jar_stream()
out["jar"] = {**report(right), "cells": cells, "wall_s": time.time() - t}
log(f"jar: {out['jar']}")
for kind, lrs in (("logistic", (0.001, 0.01, 0.1, 1.0)), ("mlp", (0.001, 0.01, 0.1))):
    runs = {lr: sgd_stream(kind, lr) for lr in lrs}
    lr = max(lrs, key=lambda v: runs[v][:PHASE].float().mean().item())          # chosen on phase A only
    out[kind] = {**report(runs[lr]), "lr": lr, "phase_a_by_lr": {str(v): runs[v][:PHASE].float().mean().item() for v in lrs}}
    log(f"{kind}: {out[kind]}")
if not SMOKE:
    json.dump(out, open("flip_results.json", "w"), indent=1)
log("done")
