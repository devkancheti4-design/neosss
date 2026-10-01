"""Finish the development-law evaluations from saved representations (the session restart killed
the runs after development). Same protocol as develop_test.py.   python3 develop_eval.py mnist|cifar10"""
import json
import multiprocessing as mp
import sys

import numpy as np
import torch

import develop_test as dt

if __name__ == "__main__":
    DATA = sys.argv[1]
    torch.set_num_threads(2)
    path = f"develop_reps_{DATA}.pt"
    d = torch.load(path)
    out = {"data": DATA, "from": path}
    if DATA in ("mnist", "fashion"):
        Rtr, ytr, Rva, yva, Rte, yte = d["Rtr"], d["ytr"], d["Rva"], d["yva"], d["Rte"], d["yte"]
        def draw(k, seed):
            rng = np.random.default_rng(seed)
            yy = ytr.numpy()
            return np.concatenate([rng.choice(np.flatnonzero(yy == c), k, replace=False) for c in range(10)])
        acc = lambda pool, F, y: (pool.predict(F) == y).float().mean().item()
        few = {}
        for k in dt.SHOTS:
            grid = [(r, ps) for r in dt.RHOS_FEW for ps in dt.PASSES_FEW]
            vals = {c: np.mean([acc(dt.train_pool(Rtr, ytr, draw(k, s), c[0], c[1], s), Rva, yva) for s in dt.PRACTICE]) for c in grid}
            r, ps = max(grid, key=lambda c: vals[c])
            accs = np.array([acc(dt.train_pool(Rtr, ytr, draw(k, s), r, ps, s), Rte, yte) for s in dt.DRAWS])
            few[k] = {"mean": float(accs.mean()), "spread": float(accs.std()), "rho": r, "passes": ps}
            print(f"[eval {DATA}] few-shot k = {k:2d}: {100 * accs.mean():.1f}% +- {100 * accs.std():.1f}", flush=True)
        out["fewshot"] = few
    with mp.get_context("spawn").Pool(6) as p:
        rows = list(p.imap_unordered(dt.grid_job, [(path, r, ps) for r in dt.RHOS_FULL for ps in dt.PASSES_FULL]))
    best = max(rows, key=lambda r: r[2])
    out["full_grid"] = rows
    out["full"] = {"rho": best[0], "passes": best[1], "val": best[2], "test": best[3], "cells": best[4]}
    print(f"[eval {DATA}] full data: test {100 * best[3]:.1f}% with {best[4]} concept cells (rho {best[0]}, {best[1]} passes)", flush=True)
    json.dump(out, open(f"develop_eval_{DATA}.json", "w"), indent=1)
