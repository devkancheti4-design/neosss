"""Reader + core on never-ending data streams, compared with online backprop."""
import sys
import time

import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

import progressive_experiments as pe
from core_tag import Core, Reader
from recursive_experiments import NET

STEPS, EVERY, BATCH = 6000, 200, 32
pe.PASSES = STEPS                     # the rotating streams turn over the whole run


def run_stream(name, method, seed):
    source, turns = pe.STREAMS[name]
    data, tests = pe.Stream(source, turns, seed), pe.Stream(source, turns, seed + 999)
    curve = []
    if method == "backprop":
        th, state = NET.init(np.random.default_rng(seed)), {"k": 0, "m": 0, "v": 0}
        for t in range(1, STEPS + 1):
            pe.adam_step(th, *data.draw(t, BATCH), state)
            if t % EVERY == 0:
                curve.append(NET.accuracy(th, *tests.draw(t, 1000)))
        return np.array(curve)
    read = Reader(2, 64, seed=seed)
    core = Core(100, 2, passes=20 if method == "reader + core" else 0, seed=seed)
    core.init_from(read(data.draw(0, 1000)[0]))
    for t in range(1, STEPS + 1):
        X, y = data.draw(t, BATCH)
        core.learn(read(X), y)
        if t % EVERY == 0:
            Xt, yt = tests.draw(t, 1000)
            curve.append((core.predict(read(Xt)) == yt).mean())
    return np.array(curve)


def run_digits(method, seed):
    X, y = load_digits(return_X_y=True)
    X = StandardScaler().fit_transform(X)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=seed, stratify=y)
    if method == "backprop":
        return MLPClassifier((64,), max_iter=2000, random_state=seed).fit(Xtr, ytr).score(Xte, yte)
    rng = np.random.default_rng(seed)
    read = Reader(64, 128, scale=1.0, seed=seed)
    core = Core(200, 10, passes=20 if method == "reader + core" else 0, seed=seed)
    core.init_from(read(Xtr))
    for _ in range(STEPS):
        idx = rng.integers(0, len(Xtr), BATCH)
        core.learn(read(Xtr[idx]), ytr[idx])
    return (core.predict(read(Xte)) == yte).mean()


if __name__ == "__main__":
    METHODS = ["reader + core", "reader + core, no passing", "backprop"]
    names = sys.argv[1:] or list(pe.STREAMS) + ["digits"]
    for name in names:
        for method in METHODS:
            t0 = time.time()
            if name == "digits":
                acc = np.mean([run_digits(method, s) for s in (0, 1, 2)])
                print(f"{name:16s} {method:26s} test {100 * acc:5.1f}%   ({time.time() - t0:.0f}s)", flush=True)
            else:
                c = np.mean([run_stream(name, method, s) for s in (0, 1, 2)], 0)
                print(f"{name:16s} {method:26s} over whole run {100 * c.mean():5.1f}%   at end {100 * c[-3:].mean():5.1f}%"
                      f"   ({time.time() - t0:.0f}s)", flush=True)
