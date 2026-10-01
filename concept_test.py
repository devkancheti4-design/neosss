"""Concept law tests (predictions: PREDICTIONS_concept.md; targets S1-S3 in prompts/concept_law_prompt.md).

S1  few examples: k labelled digits per class (1, 5, 10, 50); settings picked on 3 practice
    draws scored on validation; 10 fresh draws scored on all 10,000 test images (fewshot.py).
S2  full data: <= 2,000 concept cells, settings picked on validation, scored on the test set.
S3  no forgetting: digits 0-4, then 5-9; 0-4 accuracy before and after, prototype drift, and a
    variant with old concepts frozen (routing-law KEEP).
Features: MNIST pixels as in bench_real.load, centred by the mean unlabelled training image.
"""
import json
import multiprocessing as mp
import sys
import time

import numpy as np
import torch

import bench_real as br
import concept_jar as cj

SHOTS, PRACTICE, DRAWS = (1, 5, 10, 50), (100, 101, 102), range(10)
RHOS, PASSES = (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01), (1, 3)
CAP = 2000
_D = {}


def data():
    if not _D:
        (Xtr, ytr), (Xva, yva), (Xte, yte) = [(X.cpu(), y.cpu()) for X, y in br.load("mnist")]
        mu = Xtr.mean(0)
        _D.update(Xtr=Xtr - mu, ytr=ytr, Xva=Xva - mu, yva=yva, Xte=Xte - mu, yte=yte,
                  raw_tr=Xtr, raw_va=Xva, raw_te=Xte)
    return _D


def draw(y, k, seed):
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.choice(np.flatnonzero(y == c), k, replace=False) for c in range(10)])


def train(idx, rho, passes, seed, cap=CAP, pool=None):
    d = data()
    pool = pool or cj.ConceptPool(cap, d["Xtr"].shape[1], rho)
    g = torch.Generator().manual_seed(seed)
    for _ in range(passes):
        for i in torch.as_tensor(idx)[torch.randperm(len(idx), generator=g)].tolist():
            pool.present(d["Xtr"][i], int(d["ytr"][i]))
    return pool


def nearest(Xa, ya, Xb):
    out = []
    for i in range(0, len(Xb), 2000):
        d2 = (Xb[i:i + 2000] ** 2).sum(1)[:, None] + (Xa ** 2).sum(1)[None] - 2 * Xb[i:i + 2000] @ Xa.T
        out.append(ya[d2.argmin(1)])
    return torch.cat(out)


def fewshot_job(args):
    k, rho, passes, seed, split = args
    torch.set_num_threads(1)
    d = data()
    idx = draw(d["ytr"].numpy(), k, seed)
    pool = train(idx, rho, passes, seed)
    X, y = (d["Xva"], d["yva"]) if split == "val" else (d["Xte"], d["yte"])
    return args, (pool.predict(X) == y).float().mean().item(), int(pool.com.sum())


def s1(workers):
    d = data()
    res = {}
    with mp.get_context("spawn").Pool(workers) as p:
        for k in SHOTS:
            grid = [(rho, ps) for rho in RHOS for ps in PASSES]
            val = {}
            for (kk, rho, ps, seed, _), acc, _ in p.imap_unordered(fewshot_job, [(k, r, ps, s, "val") for r, ps in grid for s in PRACTICE]):
                val.setdefault((rho, ps), []).append(acc)
            rho, ps = max(grid, key=lambda c: np.mean(val[c]))
            out = list(p.imap_unordered(fewshot_job, [(k, rho, ps, s, "test") for s in DRAWS]))
            accs = np.array([a for _, a, _ in out])
            cells = np.mean([c for _, _, c in out])
            # baselines on the same draws: pixel nearest neighbour (as in fewshot.py) and cosine nearest neighbour
            nn = np.array([(nearest(d["raw_tr"][draw(d["ytr"].numpy(), k, s)], d["ytr"][draw(d["ytr"].numpy(), k, s)], d["raw_te"]) == d["yte"]).float().mean().item() for s in DRAWS])
            res[k] = {"concept": float(accs.mean()), "spread": float(accs.std()), "rho": rho, "passes": ps,
                      "cells": float(cells), "nearest_neighbour": float(nn.mean())}
            print(f"S1  k = {k:2d}: concept cells {100 * accs.mean():5.1f}% ± {100 * accs.std():.1f}  "
                  f"(rho {rho}, {ps} passes, {cells:.0f} cells)   nearest neighbour {100 * nn.mean():5.1f}%", flush=True)
    return res


def full_job(args):
    rho, passes = args
    torch.set_num_threads(1)
    d = data()
    t0 = time.time()
    pool = train(np.arange(len(d["ytr"])), rho, passes, seed=0)
    return args, (pool.predict(d["Xva"]) == d["yva"]).float().mean().item(), \
        (pool.predict(d["Xte"]) == d["yte"]).float().mean().item(), int(pool.com.sum()), pool.acts.tolist(), time.time() - t0


def s2(workers):
    grid = [(rho, ps) for rho in (0.5, 0.6, 0.7, 0.8, 0.9) for ps in (1, 2, 3)]
    rows = []
    with mp.get_context("spawn").Pool(workers) as p:
        for (rho, ps), va, te, cells, acts, secs in p.imap_unordered(full_job, grid):
            rows.append({"rho": rho, "passes": ps, "val": va, "test": te, "cells": cells, "acts": acts, "seconds": secs})
            print(f"  S2 rho {rho} passes {ps}: val {100 * va:.1f}%  test {100 * te:.1f}%  cells {cells}  ({secs:.0f}s)", flush=True)
    best = max(rows, key=lambda r: r["val"])
    print(f"S2  picked on validation: rho {best['rho']}, {best['passes']} passes -> test {100 * best['test']:.1f}% "
          f"with {best['cells']} cells (target >= 95% with <= {CAP})", flush=True)
    return {"grid": rows, "picked": best}


def s3(rho, passes, cap=CAP):
    d = data()
    old, new = [0, 1, 2, 3, 4], [5, 6, 7, 8, 9]
    ytr = d["ytr"]
    i_old = torch.isin(ytr, torch.tensor(old)).nonzero().flatten().numpy()
    i_new = torch.isin(ytr, torch.tensor(new)).nonzero().flatten().numpy()
    te_old = torch.isin(d["yte"], torch.tensor(old))
    te_new = ~te_old
    out = {}
    for frozen in (False, True):
        pool = train(i_old, rho, passes, seed=0, cap=cap)
        before = (pool.predict(d["Xte"][te_old]) == d["yte"][te_old]).float().mean().item()
        P0, old_cells = pool.P.clone(), pool.com.clone()
        if frozen:
            pool.frozen = old_cells.clone()
        train(i_new, rho, passes, seed=1, pool=pool)
        after = (pool.predict(d["Xte"][te_old]) == d["yte"][te_old]).float().mean().item()
        after_own = (pool.predict(d["Xte"][te_old], allowed=old) == d["yte"][te_old]).float().mean().item()
        new_acc = (pool.predict(d["Xte"][te_new]) == d["yte"][te_new]).float().mean().item()
        moved = ((pool.P[old_cells] - P0[old_cells]).abs().sum(1) > 0).sum().item()
        key = "frozen old concepts" if frozen else "law as written"
        out[key] = {"old_before": before, "old_after": after, "old_after_old_concepts_only": after_own,
                    "new_after": new_acc, "old_cells": int(old_cells.sum()), "old_cells_moved": moved}
        print(f"S3  {key:20s}: digits 0-4 {100 * before:.1f}% -> {100 * after:.1f}% "
              f"(reading only old concepts: {100 * after_own:.1f}%); digits 5-9 {100 * new_acc:.1f}%; "
              f"old concepts moved {moved} of {int(old_cells.sum())}", flush=True)
    return out


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    parts = sys.argv[2:] or ["s1", "s2", "s3"]
    torch.set_num_threads(1)
    import os
    out = json.load(open("concept_results.json")) if os.path.exists("concept_results.json") else {}
    if "s1" in parts:
        out["S1"] = s1(workers)
    if "s2" in parts:
        out["S2"] = s2(workers)
    if "s3" in parts:
        p = out["S2"]["picked"]
        out["S3"] = s3(p["rho"], p["passes"])
    json.dump(out, open("concept_results.json", "w"), indent=1)
