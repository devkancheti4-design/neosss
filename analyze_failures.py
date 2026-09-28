"""Why do some replication seeds fail? Compare the 10 saved jars (replicate/jar_seed*.pt).

For each jar, on the same continuous-stream test at delay 100:
1. what the laws built: memory cells (out of the chase and ignoring noise), oscillators
   (friction near 1 with a bowl pull), and their settings;
2. which players carry the symbol: each player alone, how well its position predicts it;
3. signal vs drift: how far the symbol moves each player vs how far it moves during the delay;
4. interference: when the jar answers wrong, how often is it the previous episode's symbol?
"""
import json

import numpy as np
import torch

import recall_optout as ro
import recall_test as rt

import os
import sys

D = 100
DIR = os.environ.get("DIR", "replicate")


def analyze(seed):
    theta = torch.load(f"{DIR}/jar_seed{seed}.pt")
    res = json.load(open(f"{DIR}/seed{seed}.json"))
    b, f, g, h, n, p = [v[0].numpy() for v in ro.settings(theta[None])]
    cells = (p < 0.5) & (n < 0.5)
    osc = (f > 0.95) & (b > 0.01)
    X, y = rt.make_episodes(rt.TRAIN + rt.VAL + rt.TEST, D, seed=10 ** 7 + 1000 * seed + D)
    s = [v.expand(rt.GAMES, ro.N) for v in ro.settings(theta[None])]
    jar = ro.OptOutJar(s, ro.RecallTask(D, seed).W_in, seed=seed)
    n_ep, T = len(X), X.shape[1]
    per = n_ep // rt.GAMES
    order = np.arange(n_ep).reshape(per, rt.GAMES)
    at_symbol = np.zeros((n_ep, ro.N, 3), np.float32)
    at_recall = np.zeros((n_ep, ro.N, 3), np.float32)
    before = np.zeros((n_ep, ro.N, 3), np.float32)
    with torch.no_grad():
        for r in range(per):
            ep = order[r]
            before[ep] = jar.pos.numpy()
            for t in range(T):
                jar.step(torch.from_numpy(X[ep, t]))
                if t == 0:
                    at_symbol[ep] = jar.pos.numpy()
            at_recall[ep] = jar.pos.numpy()
    tr, te = slice(0, rt.TRAIN + rt.VAL), slice(rt.TRAIN + rt.VAL, None)
    # 2. each player alone: recall accuracy from its own 3 coordinates (ridge, one-hot targets)
    Y = np.eye(rt.K)[y]
    solo = np.zeros(ro.N)
    for j in range(ro.N):
        A = np.hstack([at_recall[:, j], np.ones((n_ep, 1))])
        W = np.linalg.solve(A[tr].T @ A[tr] + 1e-3 * np.eye(4), A[tr].T @ Y[tr])
        solo[j] = ((A[te] @ W).argmax(1) == y[te]).mean()
    # 3. signal (symbol step) vs drift (from symbol step to recall step), per player
    signal = np.linalg.norm(at_symbol - before, axis=2).mean(0)
    drift = np.linalg.norm(at_recall - at_symbol, axis=2).mean(0)
    # 4. interference: full readout; wrong answers vs the previous episode's symbol in the same stream
    F = at_recall.reshape(n_ep, -1)
    mu, sd = F[tr].mean(0), F[tr].std(0) + 1e-6
    Z = np.hstack([(F - mu) / sd, np.ones((n_ep, 1))])
    W = np.linalg.solve(Z[tr].T @ Z[tr] + 10 * np.eye(Z.shape[1]), Z[tr].T @ Y[tr])
    pred = (Z @ W).argmax(1)
    prev = np.full(n_ep, -1)
    prev[order[1:].ravel()] = y[order[:-1].ravel()]
    wrong = te_idx = np.arange(n_ep)[te]
    wrong = te_idx[(pred[te] != y[te]) & (prev[te] >= 0)]
    prev_rate = (pred[wrong] == prev[wrong]).mean() if len(wrong) else float("nan")
    return dict(seed=seed, recall=res["recall_100"], cells=int(cells.sum()), osc=int(osc.sum()),
                informative=int((solo > 0.3).sum()), best_solo=float(solo.max()),
                cell_solo=float(solo[cells].max()) if cells.any() else 0.0,
                cell_signal=float(signal[cells].mean()) if cells.any() else 0.0,
                cell_drift=float(drift[cells].mean()) if cells.any() else 0.0,
                cell_gain=float(g[cells].mean()) if cells.any() else 0.0,
                cell_bowl=float(b[cells].mean()) if cells.any() else 0.0,
                cell_fric=float(f[cells].mean()) if cells.any() else 0.0,
                wrong=len(wrong), prev_rate=float(prev_rate))


if __name__ == "__main__":
    torch.set_num_threads(2)
    seeds = [int(a) for a in sys.argv[1:]] or list(range(1, 11))
    rows = sorted((analyze(s) for s in seeds), key=lambda r: -r["recall"])
    print(f"{'seed':>4} {'recall':>7} {'cells':>6} {'osc':>4} {'players>30%':>12} {'best 1 player':>14} {'best cell':>10} "
          f"{'cell push':>10} {'cell drift':>11} {'cell gain':>10} {'cell bowl':>10} {'cell fric':>10} {'wrong=prev':>11}")
    for r in rows:
        print(f"{r['seed']:>4} {100 * r['recall']:6.1f}% {r['cells']:>6} {r['osc']:>4} {r['informative']:>12} "
              f"{100 * r['best_solo']:13.1f}% {100 * r['cell_solo']:9.1f}% {r['cell_signal']:10.4f} {r['cell_drift']:11.4f} "
              f"{r['cell_gain']:10.4f} {r['cell_bowl']:10.4f} {r['cell_fric']:10.3f} {100 * r['prev_rate']:10.1f}%")
    print("\n(wrong=prev: share of wrong answers that equal the previous episode's symbol; 1/7 = 14.3% if unrelated)")
