"""CPU benchmark: the jar vs backprop MLP, backprop CNN and Forward-Forward (predictions:
PREDICTIONS_cpu_bench.md).   python3 bench_cpu.py [threads]
MNIST, full data and 10 examples per class. Settings are the ones picked on validation earlier
(no tuning here). Per method: test accuracy; training multiply-adds counted from the work done;
training wall-clock and CPU seconds; inference multiply-adds per image; latency for 1 image and
for 10,000 images.
"""
import json
import platform
import subprocess
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

import bench_real as br
import concept_jar as cj
import develop_jar as dj
import fewshot as fs

THREADS = int(sys.argv[1]) if len(sys.argv) > 1 else 8
torch.set_num_threads(THREADS)
P, K1, PASSES, SEED = 7, 128, 20, 0
t_start = time.time()
log = lambda s: print(f"[bench] {s}  ({time.time() - t_start:.0f}s)", flush=True)
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
out = {"machine": {"chip": sh("sysctl -n machdep.cpu.brand_string"), "cores": sh("sysctl -n hw.ncpu"),
                   "macos": platform.mac_ver()[0], "torch": torch.__version__, "threads": THREADS,
                   "power": sh("pmset -g batt | head -1")}, "methods": {}}
save = lambda: None if SMOKE else json.dump(out, open("bench_cpu_results.json", "w"), indent=1)

(Xtr, ytr), (Xva, yva), (Xte, yte) = [(X.cpu().float().reshape(len(X), 1, 28, 28), y.cpu()) for X, y in br.load("mnist")]
import os
SMOKE = os.environ.get("SMOKE") == "1"                    # tiny run to catch bugs, not a result
FF_EPOCHS, FF_FEW_STEPS = 60, 300
if SMOKE:
    PASSES, FF_EPOCHS, FF_FEW_STEPS = 1, 1, 3
    Xtr, ytr, Xva, yva, Xte, yte = Xtr[:3000], ytr[:3000], Xva[:500], yva[:500], Xte[:1000], yte[:1000]
yy = ytr.numpy()
def draw(k, seed):                                       # develop_test.py's draw (section 21 / 27)
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.choice(np.flatnonzero(yy == c), k, replace=False) for c in range(10)])
DRAWS = [draw(10, s) for s in range(2 if SMOKE else 10)]


class Clock:
    def __enter__(self):
        self.w, self.c = time.perf_counter(), time.process_time()
        return self

    def __exit__(self, *a):
        self.wall, self.cpu = time.perf_counter() - self.w, time.process_time() - self.c


def latency(fn, X):
    fn(X[:1])
    one = []
    for i in range(20):
        t = time.perf_counter()
        fn(X[i:i + 1])
        one.append(time.perf_counter() - t)
    t = time.perf_counter()
    fn(X)
    return {"one_image_ms": 1000 * float(np.median(one)), "10000_images_s": time.perf_counter() - t}


# ------------------------------------------------------------------ the jar
def jar():
    res = {}
    with Clock() as dev:
        g = torch.Generator().manual_seed(SEED)
        _, nsample = dj.patches(Xtr[torch.randperm(len(Xtr), generator=g)[:2000]], P)
        THR = 0.1 * float(nsample.mean())
        born = []
        while len(born) < K1:
            i = int(torch.randint(len(Xtr), (1,), generator=g))
            Pt, n = dj.patches(Xtr[i:i + 1], P)
            ok = (n[0] >= THR).nonzero().flatten()
            if len(ok):
                born.append(Pt[0, int(ok[torch.randint(len(ok), (1,), generator=g)])])
        L1 = dj.DevLayer(torch.stack(born), stall="fit", freeze=True)
        none = torch.zeros(K1, dtype=torch.bool)
        for p in range(PASSES):
            rng = torch.Generator().manual_seed(100 * SEED + p + 1)
            for i in torch.randperm(len(Xtr), generator=rng).tolist():
                Pt, n = dj.patches(Xtr[i:i + 1], P)
                ok = (n[0] >= THR).nonzero().flatten()
                for j in ok[torch.randperm(len(ok), generator=rng)[:4]].tolist():
                    L1.present(Pt[0, j], True, none)
            log(f"jar development pass {p + 1}/{PASSES}: locked {100 * float(L1.locked.float().mean()):.1f}%")
    d = Pt.shape[-1]
    acts = L1.feat_acts
    pres = int(acts.sum()) // K1
    dev_macs = pres * K1 * d + int(acts[dj.fj.GROW] + acts[dj.fj.INHIBIT]) * 3 * d
    res["development"] = {"wall_s": dev.wall, "cpu_s": dev.cpu, "presentations": pres, "macs": dev_macs}
    placeholder = dj.DevLayer(torch.randn(K1, 4 * K1))
    rep = lambda X: torch.cat([dj.represent(L1, placeholder, X[i:i + 500], P, THR, False) for i in range(0, len(X), 500)])
    L = (28 - P + 1) ** 2
    rep_macs = L * K1 * d                                   # per image
    with Clock() as rc:
        Rtr, Rte = rep(Xtr), rep(Xte)
    res["representations"] = {"wall_s": rc.wall, "macs": rep_macs * (len(Xtr) + len(Xte))}
    counter = {"m": 0}

    def train_pool(R, y, idx, rho, ps):
        pool = cj.ConceptPool(2000, R.shape[1], rho)
        orig = pool.present

        def present(x, lab=None):
            counter["m"] += int(pool.com.sum()) * x.numel()
            orig(x, lab)
        g2 = torch.Generator().manual_seed(SEED)
        for _ in range(ps):
            for i in torch.as_tensor(idx)[torch.randperm(len(idx), generator=g2)].tolist():
                present(R[i], int(y[i]))
        counter["m"] += int(pool.acts[[cj.LEARN, cj.REPEL]].sum()) * 2 * R.shape[1]
        return pool
    with Clock() as cc:
        pool = train_pool(Rtr, ytr, np.arange(len(ytr)), 0.5, 2)
    cells = int(pool.com.sum())
    acc = (pool.predict(Rte) == yte).float().mean().item()
    inf = rep_macs + cells * Rtr.shape[1]
    res["full"] = {"accuracy": acc, "concept_cells": cells, "concept_wall_s": cc.wall, "concept_macs": counter["m"],
                   "train_wall_s": dev.wall + rc.wall * len(Xtr) / (len(Xtr) + len(Xte)) + cc.wall,
                   "train_macs": dev_macs + rep_macs * len(Xtr) + counter["m"], "inference_macs_per_image": inf,
                   "latency": latency(lambda X: pool.predict(rep(X)), Xte)}
    log(f"jar full data: {100 * acc:.2f}% with {cells} cells")
    few = []
    for idx in DRAWS:
        counter["m"] = 0
        with Clock() as fc:
            p10 = train_pool(Rtr, ytr, idx, 1.01, 3)
        few.append(((p10.predict(Rte) == yte).float().mean().item(), fc.wall, counter["m"] + rep_macs * len(idx)))
    res["ten_per_class"] = {"accuracy": float(np.mean([f[0] for f in few])), "labelled_train_wall_s": float(np.mean([f[1] for f in few])),
                            "labelled_train_macs": float(np.mean([f[2] for f in few])), "plus_unlabelled_feature_learning_macs": dev_macs,
                            "inference_macs_per_image": rep_macs + 100 * Rtr.shape[1]}
    log(f"jar 10 per class: {100 * res['ten_per_class']['accuracy']:.2f}%")
    return res


# ------------------------------------------------------------------ backprop
def backprop(net, fwd_macs, epochs, name):
    torch.manual_seed(SEED)
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    g = torch.Generator().manual_seed(SEED)
    with Clock() as c:
        for _ in range(epochs):
            perm = torch.randperm(len(Xtr), generator=g)
            for i in range(0, len(Xtr), 128):
                b = perm[i:i + 128]
                loss = F.cross_entropy(net(Xtr[b]), ytr[b])
                opt.zero_grad()
                loss.backward()
                opt.step()
    pred = lambda X: torch.cat([net(X[i:i + 2000]).argmax(1) for i in range(0, len(X), 2000)])
    with torch.no_grad():
        acc = (pred(Xte) == yte).float().mean().item()
        lat = latency(pred, Xte)
    log(f"{name} full data: {100 * acc:.2f}%  ({c.wall:.0f}s)")
    return {"accuracy": acc, "train_wall_s": c.wall, "train_cpu_s": c.cpu, "train_macs": 3 * fwd_macs * len(Xtr) * epochs,
            "inference_macs_per_image": fwd_macs, "latency": lat}


MLP_FWD = 784 * 256 + 256 * 128 + 128 * 10
CNN_FWD = 26 * 26 * 16 * 9 + 11 * 11 * 32 * 16 * 9 + 32 * 5 * 5 * 10


def mlp():
    torch.manual_seed(SEED)
    net = torch.nn.Sequential(torch.nn.Flatten(), torch.nn.Linear(784, 256), torch.nn.ReLU(), torch.nn.Linear(256, 128),
                              torch.nn.ReLU(), torch.nn.Linear(128, 10))
    return {"full": backprop(net, MLP_FWD, 10, "MLP")}


def cnn():
    torch.manual_seed(SEED)
    res = {"full": backprop(fs.CNN(), CNN_FWD, 5, "CNN")}
    few = []
    Xf = Xte.reshape(len(Xte), -1).numpy()
    for s, idx in enumerate(DRAWS):
        with Clock() as c:
            pred = fs.cnn(Xtr[idx].reshape(len(idx), -1).numpy(), ytr[idx].numpy(), Xf, 1e-3, s)
        few.append(((torch.from_numpy(pred) == yte).float().mean().item(), c.wall))
    res["ten_per_class"] = {"accuracy": float(np.mean([f[0] for f in few])), "labelled_train_wall_s": float(np.mean([f[1] for f in few])),
                            "labelled_train_macs": 150 * 100 * 3 * CNN_FWD, "inference_macs_per_image": CNN_FWD}
    log(f"CNN 10 per class: {100 * res['ten_per_class']['accuracy']:.2f}%")
    return res


# ------------------------------------------------------------------ Forward-Forward (as ff_test.py)
FF_SIZES, FF_M = (2000, 2000, 2000, 2000), 784 * 2000 + 3 * 2000 * 2000


def ff_embed(X, y):
    Z = X.reshape(len(X), -1).clone()
    Z[:, :10] = 0.0
    Z[torch.arange(len(Z)), y] = Z.max(1).values
    return Z


class FF:
    def __init__(self, lr):
        torch.manual_seed(SEED)
        dims = (784,) + FF_SIZES
        self.layers = [torch.nn.Linear(a, b) for a, b in zip(dims[:-1], dims[1:])]
        self.opts = [torch.optim.Adam(l.parameters(), lr=lr) for l in self.layers]
        self.macs = 0

    @torch.no_grad()
    def goodness(self, X):
        self.macs += 10 * len(X) * FF_M
        good = torch.zeros(len(X), 10)
        for c in range(10):
            h = ff_embed(X, torch.full((len(X),), c))
            for k, layer in enumerate(self.layers):
                h = F.relu(layer(h / (h.norm(dim=1, keepdim=True) + 1e-8)))
                if k >= 1:
                    good[:, c] += h.pow(2).mean(1)
        return good

    def step(self, X, y, g):
        gd = self.goodness(X)
        gd[torch.arange(len(y)), y] = float("-inf")
        wrong = torch.multinomial(torch.softmax(gd, 1), 1, generator=g).squeeze(1)
        hp, hn = ff_embed(X, y), ff_embed(X, wrong)
        self.macs += 4 * len(X) * FF_M                     # forward pos + neg, weight gradients pos + neg
        for layer, opt in zip(self.layers, self.opts):
            hp = hp / (hp.norm(dim=1, keepdim=True) + 1e-8)
            hn = hn / (hn.norm(dim=1, keepdim=True) + 1e-8)
            ap, an = F.relu(layer(hp)), F.relu(layer(hn))
            loss = (F.softplus(2.0 - ap.pow(2).mean(1)) + F.softplus(an.pow(2).mean(1) - 2.0)).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            hp, hn = ap.detach(), an.detach()

    def predict(self, X):
        return torch.cat([self.goodness(X[i:i + 1000]).argmax(1) for i in range(0, len(X), 1000)])


def ff():
    res = {}
    m = FF(0.1)
    g = torch.Generator().manual_seed(SEED)
    best = (-1.0, None, 0)
    with Clock() as c:
        for ep in range(FF_EPOCHS):
            for opt in m.opts:
                for grp in opt.param_groups:
                    grp["lr"] = 0.1 * min(1.0, 2 * (FF_EPOCHS - ep) / FF_EPOCHS)
            perm = torch.randperm(len(Xtr), generator=g)
            for i in range(0, len(Xtr), 100):
                b = perm[i:i + 100]
                m.step(Xtr[b], ytr[b], g)
            v = (m.predict(Xva) == yva).float().mean().item()
            if v > best[0]:
                best = (v, (m.predict(Xte) == yte).float().mean().item(), ep + 1)
            log(f"FF epoch {ep + 1}/{FF_EPOCHS}: validation {100 * v:.2f}%")
    res["full"] = {"accuracy": best[1], "best_epoch": best[2], "train_wall_s": c.wall, "train_cpu_s": c.cpu,
                   "train_macs": m.macs, "inference_macs_per_image": 10 * FF_M, "latency": latency(m.predict, Xte)}
    log(f"FF full data: {100 * best[1]:.2f}%  ({c.wall:.0f}s)")
    few = []
    for s, idx in enumerate(DRAWS):
        f = FF(0.1)
        g2 = torch.Generator().manual_seed(s)
        with Clock() as c2:
            for _ in range(FF_FEW_STEPS):
                f.step(Xtr[idx], ytr[idx], g2)
        few.append(((f.predict(Xte) == yte).float().mean().item(), c2.wall, FF_FEW_STEPS * 14 * len(idx) * FF_M))
    res["ten_per_class"] = {"accuracy": float(np.mean([x[0] for x in few])), "labelled_train_wall_s": float(np.mean([x[1] for x in few])),
                            "labelled_train_macs": few[0][2], "inference_macs_per_image": 10 * FF_M}
    log(f"FF 10 per class: {100 * res['ten_per_class']['accuracy']:.2f}%")
    return res


for name, fn in (("jar", jar), ("MLP", mlp), ("CNN", cnn), ("Forward-Forward", ff)):
    out["methods"][name] = fn()
    save()
log("done")
