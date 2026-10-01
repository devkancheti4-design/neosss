"""Fine-tuning rematch (predictions: PREDICTIONS_rivals2.md, part A). Same task, splits, seeds and
budget as finetune.py. The concept law replaces the tuned part on frozen features; MeZO and backprop
are rerun with their original grids. Budget for concept cells = feature-extraction network runs plus
all concept-cell multiply-adds converted to network-run equivalents.
"""
import json
import math
import time

import numpy as np
import torch

import concept_jar as cj
import finetune as ft

torch.set_num_threads(4)
RUN_MACS = 256 * (784 * 256 + 256 * 128 + 128 * 5)          # one network run on a batch of 256
RHOS, PASSES = (0.5, 0.6, 0.7, 0.8, 0.9), (1, 2, 3)
t0 = time.time()
A, B = ft.tasks()
(Xtr, ytr), (Xva, yva), (Xte, yte) = B
out = {}


class CountingPool(cj.ConceptPool):
    """The concept law exactly as concept_jar.ConceptPool, counting multiply-adds."""
    macs = 0

    def present(self, x, y=None):
        CountingPool.macs += int(self.com.sum()) * x.numel()
        super().present(x, y)

    def predict(self, X, allowed=None):
        CountingPool.macs += len(X) * int(self.com.sum()) * X.shape[1]
        return super().predict(X, allowed)


for which in ("answer layer", "last two layers"):
    rows = {"concept law (newer laws)": [], "MeZO-style forward-only": [], "backprop fine-tuning": []}
    for seed in ft.SEEDS:
        net = ft.pretrain(A, seed)
        tu = ft.Tunable(net, which, seed)
        with torch.no_grad():
            Htr, Hva, Hte = tu.front(Xtr), tu.front(Xva), tu.front(Xte)
        feat_runs = math.ceil(len(Xtr) / 256)
        best = None
        for rho in RHOS:
            for ps in PASSES:
                CountingPool.macs = 0
                pool = CountingPool(2000, Htr.shape[1], rho)
                g = torch.Generator().manual_seed(seed)
                for _ in range(ps):
                    for i in torch.randperm(len(Htr), generator=g).tolist():
                        pool.present(Htr[i], int(ytr[i]))
                train_macs = CountingPool.macs
                va = (pool.predict(Hva) == yva).float().mean().item()
                if best is None or va > best["val"]:
                    te = (pool.predict(Hte) == yte).float().mean().item()
                    best = {"val": va, "test": te, "rho": rho, "passes": ps, "cells": int(pool.com.sum()),
                            "budget_runs": feat_runs + train_macs / RUN_MACS}
        rows["concept law (newer laws)"].append(best)
        for name, fn, grid in (("MeZO-style forward-only", ft.run_mezo, (1e-5, 1e-4, 1e-3)),
                               ("backprop fine-tuning", ft.run_backprop, (1e-3, 3e-3))):
            bestr = None
            for setting in grid:
                final = {}

                def check(runs, theta):
                    if "val" not in final and runs >= ft.BUDGET:
                        final["val"] = tu.accuracy(theta, Hva, yva)
                        final["test"] = tu.accuracy(theta, Hte, yte)
                fn(tu, Htr, ytr, check, setting, seed)
                if bestr is None or final["val"] > bestr["val"]:
                    bestr = {"val": final["val"], "test": final["test"], "setting": setting}
            rows[name].append(bestr)
        print(f"[{which}] seed {seed}: concept {100 * best['test']:.1f}% (budget {best['budget_runs']:.0f} run-equivalents), "
              f"MeZO {100 * rows['MeZO-style forward-only'][-1]['test']:.1f}%, backprop {100 * rows['backprop fine-tuning'][-1]['test']:.1f}%"
              f"  ({time.time() - t0:.0f}s)", flush=True)
    out[which] = {k: {"test_mean": float(np.mean([r["test"] for r in v])), "runs": v} for k, v in rows.items()}
    print(f"[{which}] TEST, mean of 3 seeds: " + ", ".join(f"{k} {100 * v['test_mean']:.1f}%" for k, v in out[which].items())
          + f"   (earlier jar optimizer with dot + direction laws: {'85.9' if which == 'answer layer' else '91.1'}%)", flush=True)
json.dump(out, open("finetune_v2_results.json", "w"), indent=1, default=str)
