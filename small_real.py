"""The jar in place of a neural network, on small real datasets.

The jar: 500 players, everyone hunts one free player, never reset. A fixed input
network pushes each input into the jar; the answer is read from the energy the
movement gives off by a closed-form linear readout. Its rival: a regular neural
network trained by backprop. Also shown for context: a linear model on the raw
features, and the same readout on random features.

5 random train / validation / test splits per dataset; settings for every model
are picked on validation, test is scored once.
"""
import itertools
import multiprocessing as mp
import sys
import time
import warnings

import numpy as np
import torch
from sklearn.datasets import fetch_covtype, load_breast_cancer, load_digits, load_wine
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

from chase_game import ChaseGame

SEEDS = range(5)


def data(name):
    if name == "breast cancer":
        return load_breast_cancer(return_X_y=True)
    if name == "wine":
        return load_wine(return_X_y=True)
    if name == "digits":
        return load_digits(return_X_y=True)
    X, y = fetch_covtype(return_X_y=True, download_if_missing=False)
    idx = np.random.default_rng(0).choice(len(X), 20000, replace=False)
    return X[idx], y[idx] - 1


def split(name, seed):
    X, y = data(name)
    Xa, Xte, ya, yte = train_test_split(X, y, test_size=0.2, random_state=seed, stratify=y)
    Xtr, Xva, ytr, yva = train_test_split(Xa, ya, test_size=0.25, random_state=seed, stratify=ya)
    s = StandardScaler().fit(Xtr)
    return [(s.transform(A).astype(np.float32), b) for A, b in ((Xtr, ytr), (Xva, yva), (Xte, yte))]


def readout(F, parts):
    """Closed-form linear readout; strength picked on validation. Returns (val acc, test acc)."""
    (Ftr, ytr), (Fva, yva), (Fte, yte) = [(F[i], y) for i, (_, y) in zip(range(3), parts)]
    mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6
    Z = [np.hstack([(A - mu) / sd, np.ones((len(A), 1))]) for A in (Ftr, Fva, Fte)]
    Y = np.eye(ytr.max() + 1)[ytr]
    G, b = Z[0].T @ Z[0], Z[0].T @ Y
    best = None
    for lam in (1e-2, 1, 10, 100, 1000, 1e4):
        W = np.linalg.solve(G + lam * np.eye(len(G)), b)
        va, te = ((Z[1] @ W).argmax(1) == yva).mean(), ((Z[2] @ W).argmax(1) == yte).mean()
        if best is None or va > best[0]:
            best = (va, te)
    return best


def jar_features(parts, seed, push, ticks, read):
    """One jar plays straight through train, validation and test, never reset."""
    game = ChaseGame(500, 1, parts[0][0].shape[1], ticks=ticks, push=push, one_free=True, read=read, seed=seed)
    return [np.stack([game.present(torch.from_numpy(x[None]))[0].numpy() for x in X]) for X, _ in parts]


def job(args):
    name, seed, model, cfg = args
    torch.set_num_threads(1)
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    parts = split(name, seed)
    if model.startswith("jar"):
        F = jar_features(parts, seed, read="energy" if "energy" in model else "state", **cfg)
        res = readout(F, parts)
    elif model.startswith("backprop"):
        (Xtr, ytr), (Xva, yva), (Xte, yte) = parts
        net = MLPClassifier((cfg["hidden"],), alpha=cfg["alpha"], max_iter=600, random_state=seed).fit(Xtr, ytr)
        res = (net.score(Xva, yva), net.score(Xte, yte))
    elif model.startswith("random"):
        rng = np.random.default_rng(seed)
        W = rng.normal(0, 1 / np.sqrt(parts[0][0].shape[1]), (parts[0][0].shape[1], 2500))
        b = rng.normal(0, 1, 2500)
        res = readout([np.tanh(X @ W + b) for X, _ in parts], parts)
    else:
        res = readout([X for X, _ in parts], parts)
    return name, seed, model, res


MODELS = {
    "jar, energy output (your model)": [dict(push=p, ticks=t) for p in (0.02, 0.05) for t in (3, 6)],
    "jar, positions output": [dict(push=p, ticks=t) for p in (0.02, 0.05) for t in (3, 6)],
    "backprop neural network": [dict(hidden=h, alpha=a) for h in (64, 256) for a in (1e-4, 1e-2)],
    "random features, same readout": [dict()],
    "linear on raw features": [dict()],
}

if __name__ == "__main__":
    names = ["breast cancer", "wine", "digits", "forest cover (20k)"]
    t0 = time.time()
    jobs = [(n, s, m, c) for n in names for s in SEEDS for m, cs in MODELS.items() for c in cs]
    jobs.sort(key=lambda j: (j[0] != "forest cover (20k)", not j[2].startswith("jar")))
    best = {}
    with mp.get_context("spawn").Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as pool:
        for n, s, m, (va, te) in pool.imap_unordered(job, jobs):
            if (n, s, m) not in best or va > best[(n, s, m)][0]:
                best[(n, s, m)] = (va, te)
    print(f"test accuracy, mean ± spread over {len(SEEDS)} splits (higher is better); {time.time() - t0:.0f}s\n")
    print(f"{'model':34s}" + "".join(f"{n:>22s}" for n in names))
    for m in MODELS:
        cells = [np.array([best[(n, s, m)][1] for s in SEEDS]) for n in names]
        print(f"{m:34s}" + "".join(f"{100 * v.mean():>14.1f}% ± {100 * v.std():.1f}" for v in cells))
