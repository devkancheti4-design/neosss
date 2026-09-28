"""One never-ending game per data stream, compared with online backprop.

Every batch is freshly drawn, so no sample is ever seen twice. In the rotating
streams the whole problem slowly turns while the game is being played, so what
was right earlier stops being right later.
"""
import sys
import time

import numpy as np
from sklearn.datasets import make_moons

from experiments import spirals
from progressive_tag import ProgressiveTag
from recursive_experiments import NET, xor

PASSES, EVERY, BATCH = 200_000, 5_000, 64

SOURCES = {
    "moons": lambda n, rng: make_moons(n, noise=0.2, random_state=int(rng.integers(1 << 31))),
    "spirals": lambda n, rng: spirals(n, 0.3, int(rng.integers(1 << 31))),
    "xor": lambda n, rng: xor(n, int(rng.integers(1 << 31))),
}
STREAMS = {
    "spirals, steady": ("spirals", 0.0),
    "moons, rotating": ("moons", 1.0),
    "xor, rotating": ("xor", 1.0),
}


class Stream:
    def __init__(self, source, turns, seed):
        self.make, self.turns = SOURCES[source], turns
        self.rng = np.random.default_rng(seed)
        X, _ = self.make(5000, self.rng)
        self.mu, self.sd = X.mean(0), X.std(0)

    def draw(self, t, n):
        X, y = self.make(n, self.rng)
        a = self.turns * np.pi * t / PASSES          # half a turn per unit of `turns` over the run
        R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        return ((X - self.mu) / self.sd) @ R.T, y


def adam_step(th, X, y, state, lr=0.01):
    W1, b1, W2, b2 = NET.unpack(th)
    h = np.tanh(X @ W1 + b1)
    z = h @ W2 + b2
    p = np.exp(z - z.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    p[np.arange(len(y)), y] -= 1
    p /= len(y)
    dh = (p @ W2.T) * (1 - h ** 2)
    g = np.concatenate([(X.T @ dh).ravel(), dh.sum(0), (h.T @ p).ravel(), p.sum(0)])
    state["k"] += 1
    state["m"] = 0.9 * state["m"] + 0.1 * g
    state["v"] = 0.999 * state["v"] + 0.001 * g * g
    k = state["k"]
    th -= lr * (state["m"] / (1 - 0.9 ** k)) / (np.sqrt(state["v"] / (1 - 0.999 ** k)) + 1e-8)


def run(stream_name, method, seed):
    source, turns = STREAMS[stream_name]
    data, tests = Stream(source, turns, seed), Stream(source, turns, seed + 999)
    theta0 = NET.init(np.random.default_rng(seed))
    if method == "backprop":
        th, state = theta0.copy(), {"k": 0, "m": 0, "v": 0}
        step = lambda X, y: adam_step(th, X, y, state)
        current = lambda: th
    else:
        game = ProgressiveTag(NET, theta0.copy(), levels=2 if method == "progressive tag" else 0, seed=seed)
        step, current = game.play, lambda: game.theta
    curve = []
    for t in range(1, PASSES + 1):
        step(*data.draw(t, BATCH))
        if t % EVERY == 0:
            Xt, yt = tests.draw(t, 1000)
            curve.append(NET.accuracy(current(), Xt, yt))
    extra = ""
    if method == "progressive tag":
        extra = " | " + ", ".join(f"brain {i + 1} kept {b.p.kept}/{b.p.passes}" for i, b in enumerate(game.brains))
    return np.array(curve), extra


if __name__ == "__main__":
    names = sys.argv[1:] or list(STREAMS)
    for name in names:
        for method in ["progressive tag", "tag, brains never change", "backprop"]:
            t0 = time.time()
            curves, extras = [], []
            for seed in (0, 1, 2):
                c, e = run(name, method, seed)
                curves.append(c)
                extras.append(e)
            c = np.mean(curves, 0)
            print(f"{name:16s} {method:26s} over whole run {100 * c.mean():5.1f}%   at end {100 * c[-3:].mean():5.1f}%"
                  f"   ({time.time() - t0:.0f}s){extras[0]}", flush=True)
