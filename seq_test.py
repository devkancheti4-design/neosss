"""Test 1, the never-ending sequence (predictions: PREDICTIONS_jar_tests.md).   SEED=0 python3 seq_test.py
10 tasks seen once each, no replay: Split-MNIST {0,1} .. {8,9}, then Split-Fashion {0,1} .. {8,9}
(labels 10-19). The jar's feature cells develop on task 1's images only and are then frozen; each task
adds its own concept pool. Baselines: a backprop CNN with one 20-way head trained task after task, and
the same CNN trained on everything at once.
"""
import json
import os
import time

import numpy as np
import torch
import torch.nn.functional as F

import bench_real as br
import develop_test as dt
import fashion_data as fd
import online_test as ot

SEED = int(os.environ.get("SEED", 0))
SMOKE = os.environ.get("SMOKE") == "1"
torch.set_num_threads(4)
t0 = time.time()
log = lambda s: print(f"[seq s{SEED}] {s}  ({time.time() - t0:.0f}s)", flush=True)
shape = (1, 28, 28)
M = [(X.cpu().float().reshape(len(X), *shape), y.cpu()) for X, y in br.load("mnist")]
Fa = [(X.cpu().float().reshape(len(X), *shape), y.cpu() + 10) for X, y in fd.load()]
TASKS = []
for src, base in ((M, 0), (Fa, 10)):
    for a in range(0, 10, 2):
        cls = (base + a, base + a + 1)
        TASKS.append([(X[(y == cls[0]) | (y == cls[1])], y[(y == cls[0]) | (y == cls[1])]) for X, y in (src[0], src[2])])
if SMOKE:
    ot.PASSES1 = 1
    TASKS = [[(X[:300], y[:300]) for X, y in t] for t in TASKS]
out = {"seed": SEED, "tasks": [[int(c) for c in torch.unique(t[0][1])] for t in TASKS]}


# ------------------------------------------------------------------ the jar
def jar():
    X1 = TASKS[0][0][0]
    THR = ot.thr_of(X1, SEED)
    L = ot.develop(X1, THR, SEED, log)                      # feature cells develop on task 1 only
    W, b = L.W.clone(), L.b.clone()                          # then frozen: nothing changes them again
    rep = lambda X: ot.view_rep(W, b, X, THR)
    pools, first, rows = [], None, []
    for t, ((Xtr, ytr), (Xte, yte)) in enumerate(TASKS):
        Rtr = rep(Xtr)
        pools.append(dt.train_pool(Rtr, ytr, np.arange(len(ytr)), 0.5, 2, SEED))
        R = [rep(TASKS[s][1][0]) for s in range(t + 1)]
        own = [(pools[s].predict(R[s]) == TASKS[s][1][1]).float().mean().item() for s in range(t + 1)]
        p1 = pools[0].predict(R[0])
        if first is None:
            first = p1.clone()
        Rall, yall = torch.cat(R), torch.cat([TASKS[s][1][1] for s in range(t + 1)])
        best = [ot.best_cos(p, Rall) for p in pools]
        cos = torch.stack([c for c, _ in best], 1)
        lab = torch.stack([l for _, l in best], 1)
        allc = (lab[torch.arange(len(yall)), cos.argmax(1)] == yall).float().mean().item()
        rows.append({"after_task": t + 1, "task1_own": own[0], "task1_identical": bool(torch.equal(p1, first)),
                     "own_each": own, "all_seen_classes": allc, "cells": int(pools[-1].com.sum())})
        log(f"jar after task {t + 1}: task 1 {100 * own[0]:.2f}% (identical {rows[-1]['task1_identical']}), "
            f"mean own {100 * np.mean(own):.2f}%, all seen classes together {100 * allc:.2f}%")
    return rows


# ------------------------------------------------------------------ backprop CNN
class CNN(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.f = torch.nn.Sequential(torch.nn.Conv2d(1, 16, 3), torch.nn.ReLU(), torch.nn.MaxPool2d(2),
                                     torch.nn.Conv2d(16, 32, 3), torch.nn.ReLU(), torch.nn.MaxPool2d(2),
                                     torch.nn.Flatten(), torch.nn.Linear(32 * 5 * 5, 20))

    def forward(self, x):
        return self.f(x)


def fit(net, X, y, epochs, seed):
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    g = torch.Generator().manual_seed(seed)
    for _ in range(1 if SMOKE else epochs):
        perm = torch.randperm(len(X), generator=g)
        for i in range(0, len(X), 64):
            b = perm[i:i + 64]
            loss = F.cross_entropy(net(X[b]), y[b])
            opt.zero_grad()
            loss.backward()
            opt.step()


@torch.no_grad()
def acc(net, X, y, classes):
    logits = net(X)[:, classes]
    return (torch.as_tensor(classes)[logits.argmax(1)] == y).float().mean().item()


def cnn():
    torch.manual_seed(SEED)
    net = CNN()
    rows, seen = [], []
    for t, ((Xtr, ytr), (Xte, yte)) in enumerate(TASKS):
        fit(net, Xtr, ytr, 2, SEED + t)
        seen += out["tasks"][t]
        own = [acc(net, TASKS[s][1][0], TASKS[s][1][1], out["tasks"][s]) for s in range(t + 1)]
        Xall = torch.cat([TASKS[s][1][0] for s in range(t + 1)])
        yall = torch.cat([TASKS[s][1][1] for s in range(t + 1)])
        rows.append({"after_task": t + 1, "task1_own": own[0], "own_each": own, "all_seen_classes": acc(net, Xall, yall, seen)})
        log(f"CNN in sequence after task {t + 1}: task 1 {100 * own[0]:.2f}%, mean own {100 * np.mean(own):.2f}%, "
            f"all seen classes together {100 * rows[-1]['all_seen_classes']:.2f}%")
    torch.manual_seed(SEED)
    joint = CNN()
    fit(joint, torch.cat([t[0][0] for t in TASKS]), torch.cat([t[0][1] for t in TASKS]), 2, SEED)
    Xall, yall = torch.cat([t[1][0] for t in TASKS]), torch.cat([t[1][1] for t in TASKS])
    j = acc(joint, Xall, yall, list(range(20)))
    log(f"CNN trained on everything at once: all 20 classes {100 * j:.2f}%")
    return rows, j


out["jar"] = jar()
out["cnn_sequence"], out["cnn_joint_all20"] = cnn()
if not SMOKE:
    json.dump(out, open(f"seq_results_s{SEED}.json", "w"), indent=1)
log("done")
