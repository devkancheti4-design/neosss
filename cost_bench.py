"""Cost once trained: wall-clock to run one 1,000-step recall episode, per stream, on ONE thread.

Every model processes the same 200 episodes at delay 1,000 (8 symbols) in batches; time is
divided by the number of episodes. Run on an idle machine. Training cost comes from each run's
own cpu_seconds (all training runs were single-threaded).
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


if __name__ == "__main__":
    out = {"jar_64_players": jar_cost(sys.argv[1] if len(sys.argv) > 1 else "replicate_mem/jar_seed21.pt"),
           "reservoir_500": reservoir_cost()}
    for kind in ("lstm", "mamba", "transformer"):
        out[kind] = net_cost(kind)
    for k, v in out.items():
        print(f"  {k:16s} {1000 * v:8.2f} ms per 1,000-step episode per stream (1 thread)", flush=True)
    json.dump(out, open("race_models/inference_cost.json", "w"), indent=1)
