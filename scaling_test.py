"""THE SCALING TEST: is the jar a learning method that is better, cheaper and scales? (predictions: PREDICTIONS_scaling.md)
   python3 scaling_test.py [workers]          SMOKE=1 for a tiny bug-catching run (not a result)

The user: "the jar itself is a new kind of learning method, like 2012, and better and cheap and can scale up easily".
2012 showed a new method beating the old one on images AND improving as data and size grew. So, on images:
  data     MNIST, Fashion-MNIST, CIFAR-10; each method sees N training images: 1%, 10%, 100% of the training split
           (a fixed random order; the same images for every method)
  the jar  (no gradients) feature cells on patches under the development law with the feature law inside (develop_jar.py,
           as in sections 21 / 32), 20 passes over its N images, 4 patches per image; concept cells (concept law) name the
           pooled codes. SIZE = feature cells K1 in {32, 128, 512}; concept cells grow with the data (cap 20,000).
  backprop MLP (two hidden layers w, w/2; w in {64, 256, 1024}) and CNN (conv-pool-conv-pool-linear, channels 16/32 and
           32/64), Adam 1e-3, batch 128.
  settings each method picks on VALIDATION only: the jar's concept vigilance rho {0.5, 0.7, 0.9, 1.01} x passes {1, 2};
           backprop's epochs {5, 15} (checkpoints of one run). Test accuracy is read once, for the picked setting.
  cost     training multiply-adds counted from the work done (backprop: 3 x forward per image per epoch; the jar: every
           response, update, code and concept comparison, as section 32), CPU seconds, wall-clock (6 jobs at a time,
           2 threads each, the same for every method), inference multiply-adds per image.
Seeds: 0 everywhere; seeds 1 and 2 as well at 1% (small samples vary most).
LIGHT=1 (the user chose "both" after the full run ran the machine out of memory): one job at a time (4 threads), the jar at
  32 and 128 feature cells, one MLP (256) and one CNN (16/32), rho {0.5, 0.7, 0.9} with 1 pass, seed 0 only; the jar
  develops for 5 passes (as FAST). Writes scaling_light_results.json.
BIG=1 (the user: "big jar scales more, so with big data it wins"; "yes, test 512 image jar"): the jar alone at 512 feature
  cells, 10% and 100% of the data, settings as LIGHT; compared with the LIGHT run's 32 / 128-cell jars and backprop.
  Writes scaling_big_results.json.
FAST (the user: "i want fast results"; changed before any result, after 26 min of a run with nothing finished):
  the jar develops for 5 passes (was 20) and, at 100% data, does not try rho 1.01 (one concept cell per image, 20,000
  cells: a nearest-neighbour memory, the slowest setting); jobs run smallest first on 12 workers of 1 thread.
Writes scaling_results.json (every job) and prints the summary tables.
"""
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

SMOKE = os.environ.get("SMOKE") == "1"
DATASETS = ("mnist", "fashion", "cifar10")
FRACS = (0.01, 0.1, 1.0)
K1S = (32, 128, 512)
WIDTHS = (64, 256, 1024)
CNNS = ((16, 32), (32, 64))
RHOS, CPASSES = (0.5, 0.7, 0.9, 1.01), (1, 2)
EPOCHS = (5, 15)
PASSES = 5
OUT = "scaling_results.json"
LIGHT = os.environ.get("LIGHT") == "1"
if LIGHT:   # the user: "both" (structure scaling, then a lighter image scaling: the full one ran the machine out of memory)
    K1S, WIDTHS, CNNS = (32, 128), (256,), ((16, 32),)
    RHOS, CPASSES = (0.5, 0.7, 0.9), (1,)
    OUT = "scaling_light_results.json"
BIG = os.environ.get("BIG") == "1"
if BIG:     # the user: "big jar scales more, so with big data it wins" -> "yes, test 512 image jar"
    K1S, FRACS = (512,), (0.1, 1.0)
    RHOS, CPASSES = (0.5, 0.7, 0.9), (1,)
    OUT = "scaling_big_results.json"


def load(name):
    import bench_real as br
    import fashion_data
    shape = (3, 32, 32) if name == "cifar10" else (1, 28, 28)
    parts = fashion_data.load() if name == "fashion" else br.load(name)
    (Xtr, ytr), (Xva, yva), (Xte, yte) = [(X.cpu().float().reshape(len(X), *shape), y.cpu()) for X, y in parts]
    if SMOKE:
        Xtr, ytr, Xva, yva, Xte, yte = Xtr[:3000], ytr[:3000], Xva[:500], yva[:500], Xte[:500], yte[:500]
    order = torch.randperm(len(Xtr), generator=torch.Generator().manual_seed(2026))
    return Xtr[order], ytr[order], Xva, yva, Xte, yte


class Clock:
    def __enter__(self):
        self.w, self.c = time.perf_counter(), time.process_time()
        return self

    def __exit__(self, *a):
        self.wall, self.cpu = time.perf_counter() - self.w, time.process_time() - self.c


def jar_job(name, n, K1, seed):
    import concept_jar as cj
    import develop_jar as dj
    Xtr, ytr, Xva, yva, Xte, yte = load(name)
    Xtr, ytr = Xtr[:n], ytr[:n]
    P = 5 if name == "cifar10" else 7
    passes = 1 if SMOKE else PASSES
    with Clock() as dev:
        g = torch.Generator().manual_seed(seed)
        _, nsample = dj.patches(Xtr[torch.randperm(len(Xtr), generator=g)[:2000]], P)
        THR = 0.1 * float(nsample.mean())
        born = []
        while len(born) < K1:
            i = int(torch.randint(len(Xtr), (1,), generator=g))
            Pt, nn_ = dj.patches(Xtr[i:i + 1], P)
            ok = (nn_[0] >= THR).nonzero().flatten()
            if len(ok):
                born.append(Pt[0, int(ok[torch.randint(len(ok), (1,), generator=g)])])
        L1 = dj.DevLayer(torch.stack(born), stall="fit", freeze=True)
        none = torch.zeros(K1, dtype=torch.bool)
        for p in range(passes):
            rng = torch.Generator().manual_seed(100 * seed + p + 1)
            for i in torch.randperm(len(Xtr), generator=rng).tolist():
                Pt, nn_ = dj.patches(Xtr[i:i + 1], P)
                ok = (nn_[0] >= THR).nonzero().flatten()
                for j in ok[torch.randperm(len(ok), generator=rng)[:4]].tolist():
                    L1.present(Pt[0, j], True, none)
    d = Pt.shape[-1]
    acts = L1.feat_acts
    pres = int(acts.sum()) // K1
    dev_macs = pres * K1 * d + int(acts[dj.fj.GROW] + acts[dj.fj.INHIBIT]) * 3 * d
    placeholder = dj.DevLayer(torch.randn(K1, 4 * K1))
    rep = lambda X: torch.cat([dj.represent(L1, placeholder, X[i:i + 500], P, THR, False)[:, : 4 * K1] for i in range(0, len(X), 500)])
    side = Xtr.shape[-1] - P + 1
    rep_macs = side * side * K1 * d
    with Clock() as rc:
        Rtr, Rva, Rte = rep(Xtr), rep(Xva), rep(Xte)
    rc_train = rc.wall * len(Xtr) / (len(Xtr) + len(Xva) + len(Xte))
    best = None
    for rho in (RHOS if n < 40000 else tuple(r for r in RHOS if r <= 1.0)):
        for ps in CPASSES:
            pool = cj.ConceptPool(20000, Rtr.shape[1], rho)
            m = {"macs": 0}
            orig = pool.present

            def present(x, lab=None, pool=pool, orig=orig, m=m):
                m["macs"] += int(pool.com.sum()) * x.numel()
                orig(x, lab)
            g2 = torch.Generator().manual_seed(seed)
            with Clock() as cc:
                for _ in range(ps):
                    for i in torch.randperm(len(Rtr), generator=g2).tolist():
                        present(Rtr[i], int(ytr[i]))
            m["macs"] += int(pool.acts[[cj.LEARN, cj.REPEL]].sum()) * 2 * Rtr.shape[1]
            va = (pool.predict(Rva) == yva).float().mean().item()
            if best is None or va > best["val"]:
                te = (pool.predict(Rte) == yte).float().mean().item()
                cells = int(pool.com.sum())
                best = {"val": va, "test": te, "rho": rho, "passes": ps, "concept_cells": cells, "concept_macs": m["macs"],
                        "concept_wall_s": cc.wall, "concept_cpu_s": cc.cpu}
    return {"method": "jar", "size": K1, "params_like": K1 * d + best["concept_cells"] * 4 * K1,
            "train_macs": dev_macs + rep_macs * len(Xtr) + best["concept_macs"],
            "train_wall_s": dev.wall + rc_train + best["concept_wall_s"], "train_cpu_s": dev.cpu + best["concept_cpu_s"],
            "inference_macs_per_image": rep_macs + best["concept_cells"] * 4 * K1,
            "development": {"presentations": pres, "macs": dev_macs, "wall_s": dev.wall, "locked": float(L1.locked.float().mean())},
            **best}


class CNN(torch.nn.Module):
    def __init__(self, c_in, side, a, b):
        super().__init__()
        s = ((side - 2) // 2 - 2) // 2
        self.f = torch.nn.Sequential(torch.nn.Conv2d(c_in, a, 3), torch.nn.ReLU(), torch.nn.MaxPool2d(2),
                                     torch.nn.Conv2d(a, b, 3), torch.nn.ReLU(), torch.nn.MaxPool2d(2),
                                     torch.nn.Flatten(), torch.nn.Linear(b * s * s, 10))
        s1 = side - 2
        self.fwd = s1 * s1 * a * c_in * 9 + (s1 // 2 - 2) ** 2 * b * a * 9 + b * s * s * 10

    def forward(self, x):
        return self.f(x)


def backprop_job(name, n, kind, size, seed):
    Xtr, ytr, Xva, yva, Xte, yte = load(name)
    Xtr, ytr = Xtr[:n], ytr[:n]
    torch.manual_seed(seed)
    c_in, side = Xtr.shape[1], Xtr.shape[-1]
    if kind == "MLP":
        w = size
        dim = c_in * side * side
        net = torch.nn.Sequential(torch.nn.Flatten(), torch.nn.Linear(dim, w), torch.nn.ReLU(), torch.nn.Linear(w, w // 2),
                                  torch.nn.ReLU(), torch.nn.Linear(w // 2, 10))
        fwd = dim * w + w * (w // 2) + (w // 2) * 10
    else:
        net = CNN(c_in, side, *size)
        fwd = net.fwd
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    g = torch.Generator().manual_seed(seed)
    pred = lambda X: torch.cat([net(X[i:i + 2000]).argmax(1) for i in range(0, len(X), 2000)])
    best, wall, cpu = None, 0.0, 0.0
    for ep in range(1, max(EPOCHS) + 1 if not SMOKE else 2):
        with Clock() as c:
            perm = torch.randperm(len(Xtr), generator=g)
            for i in range(0, len(Xtr), 128):
                b = perm[i:i + 128]
                loss = F.cross_entropy(net(Xtr[b]), ytr[b])
                opt.zero_grad()
                loss.backward()
                opt.step()
        wall += c.wall
        cpu += c.cpu
        if ep in EPOCHS or SMOKE:
            with torch.no_grad():
                va = (pred(Xva) == yva).float().mean().item()
                if best is None or va > best["val"]:
                    best = {"val": va, "test": (pred(Xte) == yte).float().mean().item(), "epochs": ep,
                            "train_macs": 3 * fwd * len(Xtr) * ep, "train_wall_s": wall, "train_cpu_s": cpu}
    return {"method": kind, "size": size if kind == "MLP" else list(size), "params_like": sum(p.numel() for p in net.parameters()),
            "inference_macs_per_image": fwd, **best}


def job(args):
    torch.set_num_threads(4 if (LIGHT or BIG) else 1)
    kind, name, frac, size, seed = args
    n_total = {"mnist": 55000, "fashion": 55000, "cifar10": 45000}[name] if not SMOKE else 3000
    n = max(int(round(frac * n_total)), 50)
    t0 = time.time()
    try:
        r = jar_job(name, n, size, seed) if kind == "jar" else backprop_job(name, n, kind, size, seed)
    except Exception as e:
        r = {"method": kind, "error": repr(e)}
    r.update({"data": name, "fraction": frac, "n": n, "seed": seed, "job_seconds": time.time() - t0})
    print(f"[scaling] {name:8s} {frac:5.0%} n={n:6d} {kind:4s} size {str(size):9s} seed {seed}: test "
          f"{100 * r.get('test', float('nan')):.2f}%  macs {r.get('train_macs', 0):.3g}  {r['job_seconds']:.0f}s", flush=True)
    return r


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else (1 if (LIGHT or BIG) else 12)
    jobs = []
    for name in DATASETS:
        for frac in FRACS:
            seeds = (0,) if (LIGHT or BIG) else ((0, 1, 2) if frac == 0.01 else (0,))
            for seed in seeds:
                jobs += [("jar", name, frac, k, seed) for k in K1S]
                if not BIG:                                   # BIG: the jar only (backprop is in the light run)
                    jobs += [("MLP", name, frac, w, seed) for w in WIDTHS]
                    jobs += [("CNN", name, frac, c, seed) for c in CNNS]
    if SMOKE:
        jobs = [j for j in jobs if j[1] != "fashion" and j[3] in (32, 64, (16, 32)) and j[4] == 0]
    cost = lambda j: (j[2] * (4 if j[0] == "jar" else 1) * (j[3] if j[0] == "jar" else 1))
    jobs.sort(key=cost)                                                # smallest first: results come in early
    t0 = time.time()
    with mp.get_context("spawn").Pool(workers) as pool:
        results = list(pool.imap_unordered(job, jobs))
    out = {"jobs": results, "workers": workers, "wall_seconds": time.time() - t0, "smoke": SMOKE}
    json.dump(out, open(OUT if not SMOKE else "scaling_smoke.json", "w"), indent=1)
    # summary: per dataset and fraction, the best of each method (by validation) at seed 0
    for name in DATASETS:
        print(f"\n{name}")
        for frac in FRACS:
            row = []
            for m in ("jar", "MLP", "CNN"):
                rs = [r for r in results if r["data"] == name and r["fraction"] == frac and r["method"] == m and r["seed"] == 0 and "test" in r]
                if rs:
                    b = max(rs, key=lambda r: r["val"])
                    row.append(f"{m} {100 * b['test']:.2f}% ({b['train_macs']:.2g} MACs, size {b['size']})")
            print(f"  {frac:5.0%}: " + " | ".join(row))
    print(f"\nwall {time.time() - t0:.0f}s")
