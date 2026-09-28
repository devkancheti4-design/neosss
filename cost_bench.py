"""Clean cost on ONE thread, idle machine, 8 symbols.

Running cost: wall-clock to run one 1,000-step recall episode per stream (200 episodes, batched).
Training cost per unit: one jar optimizer round (16 candidate jars, 1,024 practice episodes) at
delay 20 and 100, and one epoch (63 batches of 32 plus validation) of each backprop model at
delay 100 and 1,000. Totals = units actually used by each run (rounds or epochs from its file).
"""
import json
import sys
import time

import numpy as np
import torch

import memory_jar as mj
import race_models as rm
import recall_optout as ro
import recall_test as rt

torch.set_num_threads(1)
D, EPISODES, REPEAT = 1000, 200, 3


def timed(fn):
    best = float("inf")
    for _ in range(REPEAT):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best / EPISODES


def jar_cost(theta_path):
    theta = torch.load(theta_path)
    X, _ = rt.make_episodes(EPISODES, D, seed=5)
    Xt = torch.from_numpy(X)

    def run():
        s = [v.expand(EPISODES, ro.N) for v in ro.settings(theta[None])]
        jar = mj.MemoryJar(s, ro.RecallTask(D, 0).W_in, seed=0)
        with torch.no_grad():
            for t in range(Xt.shape[1]):
                jar.step(Xt[:, t])
    return timed(run)


def reservoir_cost():
    X, _ = rt.make_episodes(EPISODES, D, seed=5)
    Xt = torch.from_numpy(X)
    rng = np.random.default_rng(0)
    n = 500
    W = rng.standard_normal((n, n)) * (rng.random((n, n)) < 0.05)
    W = torch.tensor(W * 0.95 / np.max(np.abs(np.linalg.eigvals(W))), dtype=torch.float32)
    Win = torch.tensor(rng.uniform(-1, 1, (rt.DIM, n)), dtype=torch.float32)

    def run():
        x = torch.zeros(EPISODES, n)
        for t in range(Xt.shape[1]):
            x = 0.9 * x + 0.1 * torch.tanh(x @ W.T + Xt[:, t] @ Win)
    return timed(run)


def net_cost(kind, batch=50):
    X, _ = rt.make_episodes(EPISODES, D, seed=5)
    Xt = torch.from_numpy(X)
    net = rm.Net(kind).eval()

    def run():
        with torch.no_grad():
            for i in range(0, EPISODES, batch):
                net(Xt[i:i + batch])
    return timed(run)


def jar_round(Dr, theta_path):
    task = mj.MemoryTask(Dr, 71)
    T = torch.load(theta_path)[None].repeat(16, 1) + 0.1 * torch.randn(16, 6 * ro.N)
    seeds = torch.arange(1024) * 7 + 5
    t0 = time.perf_counter()
    task.losses(T, seeds, None)
    return time.perf_counter() - t0


def net_epoch(kind, Dr):
    X, y = rt.make_episodes(rt.TRAIN + rt.VAL, Dr, seed=5)
    Xt, yt = torch.from_numpy(X), torch.from_numpy(y)
    net = rm.Net(kind)
    opt = torch.optim.Adam(net.parameters(), 1e-3)
    t0 = time.perf_counter()
    for i in range(3):
        loss = torch.nn.functional.cross_entropy(net(Xt[i * 32:(i + 1) * 32]), yt[i * 32:(i + 1) * 32])
        opt.zero_grad()
        loss.backward()
        opt.step()
    batch = (time.perf_counter() - t0) / 3
    net.eval()
    t0 = time.perf_counter()
    with torch.no_grad():
        for i in range(rt.TRAIN, rt.TRAIN + rt.VAL, 50):
            net(Xt[i:i + 50])
    return 63 * batch + (time.perf_counter() - t0)


if __name__ == "__main__":
    jar_path = sys.argv[1] if len(sys.argv) > 1 else "replicate_mem/jar_seed21.pt"
    unit = {"jar_round_D20": jar_round(20, jar_path), "jar_round_D100": jar_round(100, jar_path)}
    for kind in ("lstm", "mamba", "transformer"):
        for Dr in (100, 1000):
            unit[f"{kind}_epoch_D{Dr}"] = net_epoch(kind, Dr)
            print(f"  {kind} epoch at {Dr}: {unit[f'{kind}_epoch_D{Dr}']:.1f}s", flush=True)
    unit["jar_training_protocol_v2"] = 40 * unit["jar_round_D20"] + 40 * unit["jar_round_D100"]
    for k, v in unit.items():
        print(f"  {k:26s} {v:8.1f} s (1 thread)", flush=True)
    json.dump(unit, open("race_models/training_unit_cost.json", "w"), indent=1)

    out = {"jar_64_players": jar_cost(jar_path),
           "reservoir_500": reservoir_cost()}
    for kind in ("lstm", "mamba", "transformer"):
        out[kind] = net_cost(kind)
    for k, v in out.items():
        print(f"  {k:16s} {1000 * v:8.2f} ms per 1,000-step episode per stream (1 thread)", flush=True)
    json.dump(out, open("race_models/inference_cost.json", "w"), indent=1)
