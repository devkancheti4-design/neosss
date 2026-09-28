"""Tipping-point test: does the jar compute best at the edge between two kinds of behaviour?

Sweep how hard the players chase the free one, from not at all to very hard. At each
level measure the crowd's behaviour (how spread out it is, how much that spread
flickers over time, how often catches happen) and its computing power (memory
capacity, and prediction error on chaotic signals). Research on swarm computers
found computing power peaks near a phase transition, where the flicker peaks.
"""
import multiprocessing as mp
import sys
import time

import numpy as np
import torch

import time_bench as tb

HUNTS = (0.0, 0.002, 0.005, 0.01, 0.02, 0.03, 0.04, 0.06, 0.08, 0.12)
SEEDS = (0, 1, 2)
N, LAGS = 500, 40
TOTAL = tb.WASH + tb.TRAIN + tb.VAL + tb.TEST + 50


def features(X, hunt, seed):
    F = tb.features_game(X, players=N, push=0.05, ticks=3, one_free=True, read="both", hunt=hunt, seed=seed)
    energy, pos, u = F[:, :5 * N], F[:, 5 * N:8 * N], F[:, -1:]
    p = pos.reshape(len(F), N, 3)
    spread = np.linalg.norm(p - p.mean(1, keepdims=True), axis=2).mean(1)
    catches = F[:, 4 * N:5 * N].sum(1)
    return np.hstack([energy, u]), np.hstack([pos, u]), spread, catches


def memory_capacity(F, X, sl):
    """How many past inputs the readout can recover: sum over lags of how well each is recalled (0 to 1)."""
    total = 0.0
    for k in range(1, LAGS + 1):
        Y = np.concatenate([np.zeros(k), X[:-k]])
        _, err = tb.ridge_score(F, Y, sl)
        total += max(0.0, 1 - err ** 2)
    return total


def job(args):
    hunt, seed, task = args
    torch.set_num_threads(1)
    if task == "memory":
        rng = np.random.default_rng(seed)
        X = rng.uniform(-1, 1, TOTAL)
        sl = (slice(tb.WASH, tb.WASH + tb.TRAIN), slice(tb.WASH + tb.TRAIN, tb.WASH + tb.TRAIN + tb.VAL),
              slice(tb.WASH + tb.TRAIN + tb.VAL, TOTAL))
        Fe, Fp, spread, catches = features(X, hunt, seed)
        out = {"memory, energy": memory_capacity(Fe, X, sl), "memory, positions": memory_capacity(Fp, X, sl),
               "spread": spread[tb.WASH:].mean(), "flicker": spread[tb.WASH:].std(), "catches": catches[tb.WASH:].mean()}
    else:
        gen, h = {"MG 1": (tb.mackey_glass, 1), "MG 20": (tb.mackey_glass, 20), "Lorenz 10": (tb.lorenz, 10)}[task]
        X, Y, sl = tb.splits(gen(TOTAL, seed=seed), h)
        Fe, Fp, _, _ = features(X, hunt, seed)
        out = {f"{task}, energy": tb.ridge_score(Fe, Y, sl)[1], f"{task}, positions": tb.ridge_score(Fp, Y, sl)[1]}
    return hunt, seed, out


if __name__ == "__main__":
    t0 = time.time()
    jobs = [(h, s, t) for h in HUNTS for s in SEEDS for t in ("memory", "MG 1", "MG 20", "Lorenz 10")]
    res = {}
    with mp.get_context("spawn").Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 10) as pool:
        for hunt, seed, out in pool.imap_unordered(job, jobs):
            for k, v in out.items():
                res.setdefault((hunt, k), []).append(v)
    m = lambda h, k: np.mean(res[(h, k)])
    print(f"mean over {len(SEEDS)} seeds; {time.time() - t0:.0f}s\n")
    print("crowd behaviour and memory (memory: higher is better, max 40)")
    print(f"{'chase strength':>15s} {'spread':>8s} {'flicker':>8s} {'catches/step':>13s} {'memory (energy)':>16s} {'memory (positions)':>19s}")
    for h in HUNTS:
        print(f"{h:15.3f} {m(h, 'spread'):8.3f} {m(h, 'flicker'):8.4f} {m(h, 'catches'):13.3f} "
              f"{m(h, 'memory, energy'):16.2f} {m(h, 'memory, positions'):19.2f}")
    print("\nprediction error (lower is better)")
    cols = [f"{t}, {r}" for t in ("MG 1", "MG 20", "Lorenz 10") for r in ("energy", "positions")]
    print(f"{'chase strength':>15s}" + "".join(f"{c:>21s}" for c in cols))
    for h in HUNTS:
        print(f"{h:15.3f}" + "".join(f"{m(h, c):21.4f}" for c in cols))
    tip = max(HUNTS, key=lambda h: m(h, "flicker"))
    print(f"\nflicker peaks at chase strength {tip} (the tipping point); best memory (positions) at "
          f"{max(HUNTS, key=lambda h: m(h, 'memory, positions'))}; best Lorenz 10 (positions) at "
          f"{min(HUNTS, key=lambda h: m(h, 'Lorenz 10, positions'))}")
