"""Fashion-MNIST baselines for B3 (predictions: PREDICTIONS_big.md), the fewshot.py protocol:
concept cells on raw (centred) pixels, nearest neighbour, backprop MLP and CNN; settings on 3
practice draws scored on validation, 10 fresh test draws, all 10,000 test images. Plus concept
cells on raw pixels with full data (<= 2,000 concepts, settings on validation)."""
import json
import multiprocessing as mp

import numpy as np
import torch

import concept_jar as cj
import fashion_data as fd
import fewshot as fs

SHOTS, PRACTICE, DRAWS = (1, 5, 10, 50), (100, 101, 102), range(10)


def concept_pool(F, y, idx, rho, ps, seed, cap=2000):
    pool = cj.ConceptPool(cap, F.shape[1], rho)
    g = torch.Generator().manual_seed(seed)
    for _ in range(ps):
        for i in torch.as_tensor(idx)[torch.randperm(len(idx), generator=g)].tolist():
            pool.present(F[i], int(y[i]))
    return pool


def full_job(args):
    rho, ps = args
    torch.set_num_threads(1)
    (Xtr, ytr), (Xva, yva), (Xte, yte) = fd.load()
    mu = Xtr.mean(0)
    pool = concept_pool(Xtr - mu, ytr, np.arange(len(ytr)), rho, ps, 0)
    acc = lambda X, y: (pool.predict(X - mu) == y).float().mean().item()
    return rho, ps, acc(Xva, yva), acc(Xte, yte), int(pool.com.sum())


if __name__ == "__main__":
    torch.set_num_threads(3)
    (Xtr, ytr), (Xva, yva), (Xte, yte) = fd.load()
    mu = Xtr.mean(0)
    C = {"tr": Xtr - mu, "va": Xva - mu, "te": Xte - mu}
    raw = {"tr": Xtr.numpy(), "va": Xva.numpy(), "te": Xte.numpy()}
    yt, yv, ye = ytr.numpy(), yva.numpy(), yte.numpy()
    out = {}

    def concept_fit(tr, ev, c, s):
        pool = concept_pool(C["tr"], ytr, tr, c["rho"], c["ps"], s)
        return pool.predict(C[ev]).numpy()

    methods = {
        "concept cells, raw pixels": ([dict(rho=r, ps=p) for r in (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01) for p in (1, 3)], concept_fit),
        "nearest neighbour (pixels)": ([dict()], lambda tr, ev, c, s: fs.nearest(raw["tr"][tr], yt[tr], raw[ev])),
        "backprop neural network": ([dict(alpha=a) for a in (1e-4, 1e-2, 1.0)], lambda tr, ev, c, s: fs.mlp(raw["tr"][tr], yt[tr], raw[ev], c["alpha"], s)),
        "backprop conv network": ([dict(wd=w) for w in (1e-4, 1e-2)], lambda tr, ev, c, s: fs.cnn(raw["tr"][tr], yt[tr], raw[ev], c["wd"], s)),
    }
    for name, (grid, fit) in methods.items():
        row = {}
        for k in SHOTS:
            best = max(grid, key=lambda c: np.mean([(fit(fs.draw(yt, k, s), "va", c, s) == yv).mean() for s in PRACTICE]))
            accs = np.array([(fit(fs.draw(yt, k, s), "te", best, s) == ye).mean() for s in DRAWS])
            row[k] = {"mean": float(accs.mean()), "spread": float(accs.std())}
        out[name] = row
        print(f"[fashion baselines] {name:28s} " + "  ".join(f"k={k}: {100 * v['mean']:.1f}%" for k, v in row.items()), flush=True)
    with mp.get_context("spawn").Pool(6) as p:
        rows = list(p.imap_unordered(full_job, [(r, ps) for r in (0.5, 0.6, 0.7, 0.8, 0.9) for ps in (1, 2, 3)]))
    best = max(rows, key=lambda r: r[2])
    out["concept cells, raw pixels, full data"] = {"rho": best[0], "passes": best[1], "val": best[2], "test": best[3], "cells": best[4]}
    print(f"[fashion baselines] concept cells on raw pixels, full data: test {100 * best[3]:.1f}% with {best[4]} cells", flush=True)
    json.dump(out, open("fashion_baselines.json", "w"), indent=1)
