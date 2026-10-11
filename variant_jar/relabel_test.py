"""Test 2 again, with THE RELABEL LAW (variant_jar/prompts/relabel_law_prompt.md; predictions variant_jar/predictions/PREDICTIONS_relabel_bind.md).
   python3 variant_jar/relabel_test.py        (SMOKE=1: tiny bug-check run)
Same stream as flip_test.py: MNIST on the jar's patch features, rule even -> RIGHT for 20,000 examples,
inverted for 20,000, back for 20,000; predict, then learn. The relabel law runs for the winning cell
before the concept law. Also: K4 (5% label noise, no flip) and K5 (protected cells unchanged).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # the main jar's modules
os.chdir(sys.path[0])                                                             # and its data

import json
import time
from collections import deque

import numpy as np
import torch

import bench_real as br
import concept_jar as cj
import variant_laws as le
import online_test as ot

SMOKE = os.environ.get("SMOKE") == "1"
PHASE = 1000 if SMOKE else 20000
torch.set_num_threads(2)
t0 = time.time()
log = lambda s: print(f"[relabel] {s}  ({time.time() - t0:.0f}s)", flush=True)
st = torch.load("develop_state_mnist_fix_hybrid.pt", weights_only=False)
L, THR = st["L1"], st["THR"]
(Xtr, ytr), _, _ = [(X.cpu().float().reshape(len(X), 1, 28, 28), y.cpu()) for X, y in br.load("mnist")]
order = torch.randperm(len(ytr), generator=torch.Generator().manual_seed(0))
idx = torch.cat([order, order])[:3 * PHASE]
R = ot.view_rep(L.W, L.b, Xtr[idx], THR)
rule_a = (ytr[idx] % 2 == 0).long()
FLIP = torch.cat([rule_a[:PHASE], 1 - rule_a[PHASE:2 * PHASE], rule_a[2 * PHASE:]])
WINDOW, RHO = 50, 0.5


def run(target, relabel=True, protect_after=None, protect_frac=0.0):
    pool = cj.ConceptPool(4000, R.shape[1], RHO)
    hist = {}                                     # cell -> last 4 wins: was the cell wrong at that win
    last = torch.full((4000,), -10 ** 9)
    record = deque()                              # (t, cell, old, new)
    right = torch.zeros(len(target), dtype=torch.bool)
    relabels, snap = 0, None
    for t in range(len(target)):
        x, y = R[t], int(target[t])
        if protect_after is not None and t == protect_after:
            com = pool.com.nonzero().flatten()
            chosen = com[torch.randperm(len(com), generator=torch.Generator().manual_seed(1))[:max(1, int(protect_frac * len(com)))]]
            pool.frozen[chosen] = True
            snap = (chosen, pool.P[chosen].clone(), pool.label[chosen].clone())
        if not bool(pool.com.any()):
            pool.present(x, y)
            continue
        idxc = pool.com.nonzero().flatten()
        xn = x / (x.norm() + 1e-12)
        s = pool.U[idxc] @ xn
        w = int(idxc[int(torch.argmax(s))])
        right[t] = int(pool.label[w]) == y
        while record and record[0][0] < t - WINDOW:
            record.popleft()
        if relabel:
            lab = int(pool.label[w])
            wrong = lab != y
            h = hist.setdefault(w, deque(maxlen=4))
            h.append(wrong)
            evidence = wrong and sum(h) >= 3                  # 3 of the last 4 wins wrong (binary task: same label)
            neigh = wrong and any(old == lab and new == y and float(pool.U[c] @ pool.U[w]) >= RHO
                                  for (_, c, old, new) in record if c != w)
            prot = bool(pool.frozen[w])
            cool = (t - int(last[w])) <= WINDOW
            bits = 1 | (1 << 1) | (1 << 2) | (int(wrong) << 3) | (int(evidence) << 4) | (int(neigh) << 5) \
                | (int(prot) << 6) | (int(cool) << 7)
            if int(le.RLB[bits]) == le.RELABEL:
                record.append((t, w, lab, y))
                pool.label[w] = y
                hist[w] = deque(maxlen=4)
                last[w] = t
                relabels += 1
        pool.present(x, y)                                    # then the concept law (LEARN after a relabel)
    out = {"right": right, "cells": int(pool.com.sum()), "relabels": relabels}
    if snap is not None:
        c, P, lab = snap
        out["protected_unchanged"] = bool(torch.equal(pool.P[c], P) and torch.equal(pool.label[c], lab))
        out["protected_cells"] = int(len(c))
    return out


def report(right):
    r = right.float().numpy()
    res = {"phase_accuracy": [float(r[p * PHASE:(p + 1) * PHASE].mean()) for p in range(3)]}
    for name, start in (("flip", PHASE), ("flip_back", 2 * PHASE)):
        seg = r[start:start + PHASE]
        roll = np.convolve(seg, np.ones(100) / 100, mode="valid")
        back = np.flatnonzero(roll >= 0.9)
        res[name] = {"first10": float(seg[:10].mean()), "first100": float(seg[:100].mean()),
                     "examples_to_90pct": int(back[0] + 100) if len(back) else None}
    return res


out = {}
a = run(FLIP)
out["relabel_flip"] = {**report(a["right"]), "cells": a["cells"], "relabels": a["relabels"]}
log(f"jar + relabel law, flip stream: {out['relabel_flip']}")
g = torch.Generator().manual_seed(5)
noisy = rule_a[:PHASE].clone()
flip_mask = torch.rand(PHASE, generator=g) < 0.05
noisy[flip_mask] = 1 - noisy[flip_mask]
for name, rl in (("noise_concept_law_alone", False), ("noise_with_relabel", True)):
    b = run(noisy, relabel=rl)
    acc_clean = (b["right"].float()[~flip_mask]).mean().item()           # scored against the true rule
    out[name] = {"accuracy_vs_true_rule": float((b["right"] == ~flip_mask).float().mean()), "accuracy_on_clean_labels": acc_clean,
                 "cells": b["cells"], "relabels": b["relabels"], "relabel_share_of_cells": b["relabels"] / max(b["cells"], 1)}
    log(f"{name}: {out[name]}")
c = run(FLIP, protect_after=PHASE, protect_frac=0.05)
out["protected_check"] = {"protected_cells": c["protected_cells"], "unchanged_bit_for_bit": c["protected_unchanged"],
                          **report(c["right"])}
log(f"K5 protected 5% of cells after phase A: {out['protected_check']}")
if not SMOKE:
    json.dump(out, open("variant_jar/results/relabel_results.json", "w"), indent=1)
log("done")
