"""Grow brains recursively, then compare tag-trained networks with backprop."""
import time

import numpy as np
from sklearn.datasets import make_circles, make_moons
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from experiments import spirals
from recursive_tag import BRAIN, MLP, grow_brains, play_network

NET = MLP([2, 12, 2])


def xor(n, seed):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, n)
    flip = rng.integers(0, 2, n)
    centers = np.array([[1, 1], [-1, -1], [1, -1], [-1, 1]])[2 * y + flip]
    return centers + 0.45 * rng.normal(size=(n, 2)), y


MAKERS = {
    "moons": lambda s: make_moons(600, noise=0.2, random_state=s),
    "circles": lambda s: make_circles(600, noise=0.1, factor=0.5, random_state=s),
    "xor": lambda s: xor(600, s),
    "spirals": lambda s: spirals(600, 0.3, s),
}


def task(name, seed):
    X, y = MAKERS[name](seed)
    X = StandardScaler().fit_transform(X)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=seed, stratify=y)
    return {"name": name, "seed": seed, "Xtr": Xtr, "ytr": ytr, "Xte": Xte, "yte": yte,
            "theta0": NET.init(np.random.default_rng(seed)), "neighbors": NET.neighbors()}


def backprop(t, steps, lr=0.01):
    """The usual way: gradients of the loss, nudged with Adam."""
    th, m, v = t["theta0"].copy(), 0, 0
    X, y = t["Xtr"], t["ytr"]
    for k in range(1, steps + 1):
        W1, b1, W2, b2 = NET.unpack(th)
        h = np.tanh(X @ W1 + b1)
        z = h @ W2 + b2
        p = np.exp(z - z.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        p[np.arange(len(y)), y] -= 1
        p /= len(y)
        dh = (p @ W2.T) * (1 - h ** 2)
        g = np.concatenate([(X.T @ dh).ravel(), dh.sum(0), (h.T @ p).ravel(), p.sum(0)])
        m = 0.9 * m + 0.1 * g
        v = 0.999 * v + 0.001 * g * g
        th -= lr * (m / (1 - 0.9 ** k)) / (np.sqrt(v / (1 - 0.999 ** k)) + 1e-8)
    return th


if __name__ == "__main__":
    t0 = time.time()
    train_tasks = [task("moons", 100), task("circles", 101), task("xor", 102)]
    brains = grow_brains(NET, train_tasks, levels=3, inner_passes=150, outer_passes=1500,
                         log=lambda m: print(f"[{time.time() - t0:5.0f}s] {m}", flush=True))
    np.save("brains.npy", np.array(brains))

    PASSES = 5000
    print(f"\nHeld-out networks, {PASSES} tag passes each (each pass = 1 forward run), 3 seeds")
    print(f"{'dataset':8s} {'method':26s} {'train loss':>10s} {'test acc':>9s}")
    for name in MAKERS:
        tasks = [task(name, s) for s in (0, 1, 2)]
        rows = [(f"tag, brain level {i}", dict(brain=b)) for i, b in enumerate(brains)]
        rows.append(("tag, no logic (random pass)", dict(brain=brains[0], logic=False)))
        for label, kw in rows:
            res = [play_network(NET, t, kw["brain"], PASSES, seed=t["seed"], logic=kw.get("logic", True)) for t in tasks]
            loss = np.mean([r[1] for r in res])
            acc = np.mean([NET.accuracy(r[0], t["Xte"], t["yte"]) for r, t in zip(res, tasks)])
            print(f"{name:8s} {label:26s} {loss:10.4f} {100 * acc:8.1f}%", flush=True)
        for steps in (500, 2000):
            ths = [backprop(t, steps) for t in tasks]
            loss = np.mean([NET.loss(th, t["Xtr"], t["ytr"]) for th, t in zip(ths, tasks)])
            acc = np.mean([NET.accuracy(th, t["Xte"], t["yte"]) for th, t in zip(ths, tasks)])
            print(f"{name:8s} {f'backprop, {steps} steps':26s} {loss:10.4f} {100 * acc:8.1f}%", flush=True)
    print(f"\ndone in {time.time() - t0:.0f}s")
