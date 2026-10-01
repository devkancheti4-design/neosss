"""Feature law tests G1-G6 (targets: prompts/feature_law_prompt.md; protocol and predictions:
PREDICTIONS_feature.md).   python3 feature_test.py mnist|cifar10 "as specified"|decaying
"""
import json
import sys
import time

import numpy as np
import torch

import bench_real as br
import concept_jar as cj
import feature_jar as fj

torch.set_num_threads(2)
DATA, STEP = sys.argv[1], sys.argv[2]
K, MAXP = 1000, (20 if DATA == "mnist" else 10)
SHOTS, PRACTICE, DRAWS = (1, 5, 10, 50), (100, 101, 102), range(10)
RHOS_FEW, PASSES_FEW = (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01), (1, 3)
RHOS_FULL, PASSES_FULL = (0.5, 0.6, 0.7, 0.8, 0.9), (1, 2, 3)
out = {"data": DATA, "step": STEP, "cells": K}
t0 = time.time()
log = lambda s: print(f"[{DATA} | {STEP}] {s}  ({time.time() - t0:.0f}s)", flush=True)

(Xtr, ytr), (Xva, yva), (Xte, yte) = [(X.cpu().reshape(len(X), -1).float(), y.cpu()) for X, y in br.load(DATA)]
mu = Xtr.mean(0)
unit = lambda X: X / (X.norm(dim=1, keepdim=True) + 1e-12)
Utr, Uva, Ute = unit(Xtr - mu), unit(Xva - mu), unit(Xte - mu)

# ---------------------------------------------------------------- development (no labels)
g = torch.Generator().manual_seed(0)
fc = fj.FeatureCells(Utr[torch.randperm(len(Utr), generator=g)[:K]].clone(), step=STEP)
passes = []
for p in range(MAXP):
    fc.won_this_pass[:] = False
    for i in torch.randperm(len(Utr), generator=torch.Generator().manual_seed(p + 1)).tolist():
        fc.present(Utr[i])
    passes.append({"pass": p + 1, "mature": fc.mature.float().mean().item(), "won": fc.won_this_pass.float().mean().item()})
    log(f"pass {p + 1}: mature {100 * passes[-1]['mature']:.1f}%, cells that won {100 * passes[-1]['won']:.1f}%")
    if passes[-1]["mature"] >= 0.95:
        break
out["development"] = passes
out["acts"] = dict(zip(["FOLLOW", "REST", "GROW", "INHIBIT", "QUIET", "EAGER", "REBIRTH"], fc.acts.tolist()))
S = fc.W @ fc.W.T
out["G5_won_last_pass"] = passes[-1]["won"]
out["G6_mean_abs_cos"] = float(S[~torch.eye(K, dtype=torch.bool)].abs().mean())
out["mature"] = passes[-1]["mature"]
log(f"G5 cells that won in the last pass {100 * out['G5_won_last_pass']:.1f}%;  G6 mean |cos| {out['G6_mean_abs_cos']:.3f};  "
    f"mature {100 * out['mature']:.1f}%")

Htr, Hva, Hte = fc.code(Utr), fc.code(Uva), fc.code(Ute)


# ---------------------------------------------------------------- concept cells on top (with labels)
def train_pool(F, y, idx, rho, ps, seed, cap=2000):
    pool = cj.ConceptPool(cap, F.shape[1], rho)
    gg = torch.Generator().manual_seed(seed)
    for _ in range(ps):
        for i in torch.as_tensor(idx)[torch.randperm(len(idx), generator=gg)].tolist():
            pool.present(F[i], int(y[i]))
    return pool


acc = lambda pool, F, y: (pool.predict(F) == y).float().mean().item()


def draw(k, seed):
    rng = np.random.default_rng(seed)
    yy = ytr.numpy()
    return np.concatenate([rng.choice(np.flatnonzero(yy == c), k, replace=False) for c in range(10)])


def full(Ftr, Fva, Fte):
    grid = []
    for rho in RHOS_FULL:
        for ps in PASSES_FULL:
            pool = train_pool(Ftr, ytr, np.arange(len(ytr)), rho, ps, 0)
            grid.append({"rho": rho, "passes": ps, "val": acc(pool, Fva, yva), "cells": int(pool.com.sum()), "pool": pool})
    best = max(grid, key=lambda r: r["val"])
    return {"rho": best["rho"], "passes": best["passes"], "val": best["val"], "test": acc(best["pool"], Fte, yte),
            "cells": best["cells"]}, best["pool"]


if DATA == "mnist":
    few = {}
    for k in SHOTS:
        grid = [(r, ps) for r in RHOS_FEW for ps in PASSES_FEW]
        vals = {c: np.mean([acc(train_pool(Htr, ytr, draw(k, s), c[0], c[1], s), Hva, yva) for s in PRACTICE]) for c in grid}
        r, ps = max(grid, key=lambda c: vals[c])
        accs = np.array([acc(train_pool(Htr, ytr, draw(k, s), r, ps, s), Hte, yte) for s in DRAWS])
        few[k] = {"mean": float(accs.mean()), "spread": float(accs.std()), "rho": r, "passes": ps}
        log(f"G1 few-shot k = {k:2d}: {100 * accs.mean():.1f}% +- {100 * accs.std():.1f}  (concept cells on raw pixels: "
            f"{ {1: 48.3, 5: 67.8, 10: 75.5, 50: 86.9}[k] }%)")
    out["G1_fewshot"] = few

res, pool = full(Htr, Hva, Hte)
out["G2G3_full_on_features"] = res
log(f"{'G2' if DATA == 'mnist' else 'G3'} full data on learned features: test {100 * res['test']:.1f}% with {res['cells']} "
    f"concept cells (rho {res['rho']}, {res['passes']} passes)")
if DATA == "cifar10":
    raw, _ = full(Utr, Uva, Ute)
    out["G3_full_on_raw_pixels"] = raw
    log(f"G3 baseline, concept cells on raw pixels: test {100 * raw['test']:.1f}% with {raw['cells']} cells")

# ---------------------------------------------------------------- G4: 5 more passes
W0, b0 = fc.W.clone(), fc.b.clone()
before = acc(pool, Hte, yte)
for p in range(5):
    for i in torch.randperm(len(Utr), generator=torch.Generator().manual_seed(1000 + p)).tolist():
        fc.present(Utr[i])
same = (fc.W == W0).all(1) & (fc.b == b0)
after = acc(pool, fc.code(Ute), yte)
out["G4"] = {"features_unchanged": float(same.float().mean()), "all_unchanged": bool(same.all()),
             "mature_cells_unchanged": bool(same[fc.mature].all()) if bool(fc.mature.any()) else None,
             "concept_test_before": before, "concept_test_after": after}
log(f"G4 after 5 more passes: {100 * same.float().mean():.1f}% of features bit-for-bit unchanged; concept test "
    f"{100 * before:.1f}% -> {100 * after:.1f}%")
json.dump(out, open(f"feature_results_{DATA}_{STEP.replace(' ', '_')}.json", "w"), indent=1)
