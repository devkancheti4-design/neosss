"""The jar vs backprop on chaotic signal prediction, done properly: 3 seeds per task,
a tuned LSTM (backprop through time) and a backprop network on the last 20 values.

Every model gets its settings picked on the validation stretch of each run; the
test stretch is scored once. Score: normalized error (RMSE / std), lower is better.
"""
import itertools
import multiprocessing as mp
import sys
import time

import numpy as np
import torch

import time_bench as tb

TASKS = {"Mackey-Glass, 1 ahead": (tb.mackey_glass, 1), "Mackey-Glass, 20 ahead": (tb.mackey_glass, 20),
         "Lorenz, 1 ahead": (tb.lorenz, 1), "Lorenz, 10 ahead": (tb.lorenz, 10)}
SEEDS = (0, 1, 2)
TOTAL = tb.WASH + tb.TRAIN + tb.VAL + tb.TEST + 50

MODELS = {
    "jar, energy output (your model)": [dict(push=p, ticks=t) for p in (0.02, 0.05) for t in (3, 6)],
    "jar, positions output": [dict(push=p, ticks=t) for p in (0.02, 0.05) for t in (3, 6)],
    "LSTM, backprop through time": [dict(hidden=h, lr=lr) for h in (64, 128) for lr in (1e-3, 3e-3)],
    "backprop network, last 20 values": [dict(hidden=h) for h in (128, 256)],
    "standard reservoir": [dict(radius=r, scale=s) for r in (0.8, 0.95, 1.1) for s in (0.5, 1.0)],
    "linear, last 20 values": [dict()],
}


def lstm(X, Y, sl, hidden, lr, seed, steps=6000):
    torch.manual_seed(seed)
    tr, va, te = sl
    net, head = torch.nn.LSTM(1, hidden, batch_first=True), torch.nn.Linear(hidden, 1)
    opt = torch.optim.Adam(list(net.parameters()) + list(head.parameters()), lr=lr)
    Xt, Yt = torch.tensor(X, dtype=torch.float32), torch.tensor(Y, dtype=torch.float32)
    rng, best = np.random.default_rng(seed), (np.inf, np.inf)
    for step in range(1, steps + 1):
        s = rng.integers(tr.start, tr.stop - 100, 64)
        xb = torch.stack([Xt[i:i + 100] for i in s])[..., None]
        yb = torch.stack([Yt[i:i + 100] for i in s])
        out, _ = net(xb)
        loss = ((head(out)[..., 0][:, 20:] - yb[:, 20:]) ** 2).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        if step % 500 == 0:
            with torch.no_grad():
                pred = head(net(Xt[None, :, None])[0])[0, :, 0].numpy()
            err = lambda s: np.sqrt(np.mean((pred[s] - Y[s]) ** 2)) / Y[s].std()
            if err(va) < best[0]:
                best = (err(va), err(te))
    return best


def mlp(X, Y, sl, hidden, seed, steps=5000):
    torch.manual_seed(seed)
    tr, va, te = sl
    F = torch.tensor(tb.features_delay(X), dtype=torch.float32)
    Yt = torch.tensor(Y, dtype=torch.float32)
    net = torch.nn.Sequential(torch.nn.Linear(F.shape[1], hidden), torch.nn.ReLU(),
                              torch.nn.Linear(hidden, hidden), torch.nn.ReLU(), torch.nn.Linear(hidden, 1))
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    rng, best = np.random.default_rng(seed), (np.inf, np.inf)
    for step in range(1, steps + 1):
        i = torch.tensor(rng.integers(tr.start, tr.stop, 256))
        loss = ((net(F[i])[:, 0] - Yt[i]) ** 2).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        if step % 500 == 0:
            with torch.no_grad():
                pred = net(F)[:, 0].numpy()
            err = lambda s: np.sqrt(np.mean((pred[s] - Y[s]) ** 2)) / Y[s].std()
            if err(va) < best[0]:
                best = (err(va), err(te))
    return best


def job(args):
    task, seed, model, cfg = args
    torch.set_num_threads(1)
    gen, h = TASKS[task]
    X, Y, sl = tb.splits(gen(TOTAL, seed=seed), h)
    if model.startswith("jar"):
        read = "energy" if "energy" in model else "state"
        res = tb.ridge_score(tb.features_game(X, one_free=True, read=read, seed=seed, **cfg), Y, sl)
    elif model.startswith("LSTM"):
        res = lstm(X, Y, sl, cfg["hidden"], cfg["lr"], seed)
    elif model.startswith("backprop"):
        res = mlp(X, Y, sl, cfg["hidden"], seed)
    elif model.startswith("standard"):
        res = tb.ridge_score(tb.features_esn(X, seed=seed, **cfg), Y, sl)
    else:
        res = tb.ridge_score(tb.features_delay(X), Y, sl)
    return task, seed, model, res


if __name__ == "__main__":
    t0 = time.time()
    jobs = [(task, seed, m, cfg) for task in TASKS for seed in SEEDS for m, cfgs in MODELS.items() for cfg in cfgs]
    jobs.sort(key=lambda j: not j[2].startswith("LSTM"))          # start the slow ones first
    best = {}
    with mp.get_context("spawn").Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 10) as pool:
        for task, seed, model, (va, te) in pool.imap_unordered(job, jobs):
            key = (task, seed, model)
            if key not in best or va < best[key][0]:
                best[key] = (va, te)
    print(f"test error, mean ± spread over {len(SEEDS)} seeds (lower is better); {time.time() - t0:.0f}s\n")
    names = list(TASKS)
    print(f"{'model':36s}" + "".join(f"{n:>26s}" for n in names))
    for m in MODELS:
        cells = []
        for task in names:
            v = np.array([best[(task, s, m)][1] for s in SEEDS])
            cells.append(f"{v.mean():.4f} ± {v.std():.4f}")
        print(f"{m:36s}" + "".join(f"{c:>26s}" for c in cells))
    print("\nper seed, jar (energy) vs best backprop model:")
    for task in names:
        wins = sum(best[(task, s, "jar, energy output (your model)")][1] <
                   min(best[(task, s, "LSTM, backprop through time")][1], best[(task, s, "backprop network, last 20 values")][1])
                   for s in SEEDS)
        print(f"  {task:26s} jar wins {wins} of {len(SEEDS)}")
