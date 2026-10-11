"""Test 2 again, with THE RELABEL LAW v2 (variant_jar/prompts/relabel_law_v2_prompt.md; predictions variant_jar/predictions/PREDICTIONS_relabel2.md).
   python3 variant_jar/relabel2_test.py        (SMOKE=1: tiny bug-check run)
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
log = lambda s: print(f"[relabel2] {s}  ({time.time() - t0:.0f}s)", flush=True)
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
    hist = {}                                     # cell -> last 4 wins: wrong toward the label taught then
    last = torch.full((4000,), -10 ** 9)
    prev = torch.full((4000,), -1)
    since = {}                                    # cell -> [right, wrong toward previous label] since its relabel
    record = []                                   # [t, cell, old, new, confirmed]
    right = torch.zeros(len(target), dtype=torch.bool)
    relabels = reverts = 0
    snap = None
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
        lab = int(pool.label[w])
        right[t] = lab == y
        record = [r for r in record if r[0] >= t - WINDOW]
        if relabel:
            wrong = lab != y
            h = hist.setdefault(w, deque(maxlen=4))
            h.append(y if wrong else None)
            recent = (t - int(last[w])) <= WINDOW
            if recent:
                sc = since.setdefault(w, [0, 0])
                if y == lab:
                    sc[0] += 1
                elif y == int(prev[w]):
                    sc[1] += 1
                if sc[0] >= 2:
                    for r in record:
                        if r[1] == w and r[3] == lab:
                            r[4] = True
            sc = since.get(w, [0, 0])
            undone = recent and sc[1] >= 2 and sc[0] == 0
            evidence = wrong and sum(1 for v in h if v == y) >= 3
            conf_nb = wrong and any(r[4] and r[2] == lab and r[3] == y and r[1] != w and float(pool.U[r[1]] @ pool.U[w]) >= RHO
                                    for r in record)
            regime = wrong and sum(1 for r in record if r[4] and r[2] == lab and r[3] == y) >= 3
            prot = bool(pool.frozen[w])
            bits = 1 | (int(wrong) << 1) | (int(evidence) << 2) | (int(conf_nb) << 3) | (int(regime) << 4) \
                | (int(prot) << 5) | (int(recent) << 6) | (int(undone) << 7)
            act = int(le.RLB2[bits])
            if act == le.R2_RELABEL:
                prev[w] = lab
                pool.label[w] = y
                hist[w] = deque(maxlen=4)
                record.append([t, w, lab, y, False])
                last[w] = t
                since[w] = [0, 0]
                relabels += 1
            elif act == le.R2_REVERT:
                pool.label[w] = prev[w]
                record = [r for r in record if r[1] != w]
                last[w] = -10 ** 9
                since[w] = [0, 0]
                reverts += 1
        pool.present(x, y)                                    # then the concept law
    out = {"right": right, "cells": int(pool.com.sum()), "relabels": relabels, "reverts": reverts}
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
out["relabel_flip"] = {**report(a["right"]), "cells": a["cells"], "relabels": a["relabels"], "reverts": a["reverts"]}
log(f"jar + relabel law v2, flip stream: {out['relabel_flip']}")
g = torch.Generator().manual_seed(5)
noisy = rule_a[:PHASE].clone()
flip_mask = torch.rand(PHASE, generator=g) < 0.05
noisy[flip_mask] = 1 - noisy[flip_mask]
for name, rl in (("noise_concept_law_alone", False), ("noise_with_relabel", True)):
    b = run(noisy, relabel=rl)
    acc_clean = (b["right"].float()[~flip_mask]).mean().item()           # scored against the true rule
    out[name] = {"accuracy_vs_true_rule": float((b["right"] == ~flip_mask).float().mean()), "accuracy_on_clean_labels": acc_clean,
                 "cells": b["cells"], "relabels": b["relabels"], "reverts": b["reverts"],
                 "net_relabel_share_of_cells": (b["relabels"] - b["reverts"]) / max(b["cells"], 1)}
    log(f"{name}: {out[name]}")
c = run(FLIP, protect_after=PHASE, protect_frac=0.05)
out["protected_check"] = {"protected_cells": c["protected_cells"], "unchanged_bit_for_bit": c["protected_unchanged"],
                          **report(c["right"])}
log(f"K5 protected 5% of cells after phase A: {out['protected_check']}")
if not SMOKE:
    json.dump(out, open("variant_jar/results/relabel2_results.json", "w"), indent=1)
log("done")
