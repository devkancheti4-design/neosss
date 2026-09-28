"""Replication study for the opt-out jar's long-delay recall.

Protocol, fixed before any result is seen:
- every run has its own seed, and that seed sets EVERYTHING random: the jar's starting layout,
  the input network, the optimizer, the practice episodes and the test episodes;
- identical settings for every run, both laws unchanged, no per-seed tuning. Protocol v1:
  train at delay 100 for 60 optimizer rounds. Protocol v2 (grow the delay): 40 rounds at
  delay 20, then 40 rounds at delay 100. Step size 3.0, practice batch 1024 in both;
- success = test recall >= 90% at delay 100, on fresh test episodes never used in training;
- also reported for every run: recall at 500 and 1,000 with no further training, and three
  controls at delay 100 (answers shuffled, symbol never shown, same jar untrained).
Results are saved per seed in replicate/ and summarized with a 95% confidence interval.
"""
import json
import math
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch

import finetune as ft
import jar_dir2 as j2
import recall_optout as ro
import recall_test as rt

if os.environ.get("JAR") == "memory":                 # the memory law running inside the jar
    import memory_jar as mj
    Task, Jar = mj.MemoryTask, mj.MemoryJar
else:
    Task, Jar = ro.RecallTask, ro.OptOutJar

OUT = os.environ.get("OUT", "replicate")
SPEED, SUCCESS = 3.0, 0.90
# v1 protocol: [(100, 60)].  v2 protocol (grow the delay): [(20, 40), (100, 40)]
PROTOCOL = [(20, 40), (100, 40)] if os.environ.get("PROTOCOL") == "v2" else [(100, 60)]


def recall(theta, D, seed, shuffle=False, hide=False):
    X, y = rt.make_episodes(rt.TRAIN + rt.VAL + rt.TEST, D, seed=10 ** 7 + 1000 * seed + D)
    if hide:
        X = X.copy()
        X[:, 0, :rt.K] = 0.0
    if shuffle:
        y = np.random.default_rng(seed + 99).permutation(y)
    s = [v.expand(rt.GAMES, ro.N) for v in ro.settings(theta[None])]
    jar = Jar(s, ro.RecallTask(D, seed).W_in, seed=seed)
    return float(rt.ridge_classify(rt.stream_features(X, y, lambda h: jar.step(h).numpy()), y)[1])


def train_stage(theta_start, D, rounds, seed):
    task = Task(D, seed)
    task.theta0 = theta_start.clone()
    ft.BUDGET, ft.BATCH = 16 * rounds, 1024
    kept = {}
    practice = torch.arange(10 ** 6) * 7 + 1_000_003 * seed + 17 + D
    j2.run_jar_dir2(task, practice, practice, lambda runs, th: kept.update(theta=th.clone()), SPEED, seed)
    return kept["theta"]


def one_run(seed):
    torch.set_num_threads(1)
    t0, c0 = time.time(), time.process_time()
    theta = ro.theta0()
    for D, rounds in PROTOCOL:                       # grow the delay: easy first, then the target
        theta = train_stage(theta, D, rounds, seed)
    torch.save(theta, f"{OUT}/jar_seed{seed}.pt")
    b, f, g, h, n, p = [v[0] for v in ro.settings(theta[None])]
    res = {
        "seed": seed,
        "recall_100": recall(theta, 100, seed),
        "recall_500": recall(theta, 500, seed),
        "recall_1000": recall(theta, 1000, seed),
        "control_shuffled": recall(theta, 100, seed, shuffle=True),
        "control_hidden": recall(theta, 100, seed, hide=True),
        "control_untrained": recall(ro.theta0(), 100, seed),
        "memory_cells": int(((p < 0.5) & (n < 0.5)).sum()),
        "left_chase": int((p < 0.5).sum()),
        "ignore_noise": int((n < 0.5).sum()),
        "seconds": round(time.time() - t0),
        "cpu_seconds": round(time.process_time() - c0),
        "symbols": rt.K, "players": ro.N,
    }
    json.dump(res, open(f"{OUT}/seed{seed}.json", "w"))
    return res


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    seeds = [int(a) for a in sys.argv[2:]] or list(range(1, 11))
    t0 = time.time()
    rows = []
    with mp.get_context("spawn").Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 3) as pool:
        for r in pool.imap_unordered(one_run, seeds):
            rows.append(r)
            print(f"  seed {r['seed']:2d}: recall 100 {100 * r['recall_100']:5.1f}%  500 {100 * r['recall_500']:5.1f}%  "
                  f"1000 {100 * r['recall_1000']:5.1f}% | controls: shuffled {100 * r['control_shuffled']:4.1f}%  "
                  f"hidden {100 * r['control_hidden']:4.1f}%  untrained {100 * r['control_untrained']:4.1f}% | "
                  f"memory cells {r['memory_cells']}  ({r['seconds']}s)", flush=True)
    n = len(rows)
    ok = sum(r["recall_100"] >= SUCCESS for r in rows)
    lo, hi = wilson(ok, n)
    col = lambda k: np.array([r[k] for r in rows])
    print(f"\n{n} independent runs, identical settings; {time.time() - t0:.0f}s")
    print(f"success (recall >= {100 * SUCCESS:.0f}% at delay 100): {ok}/{n}  (95% CI {100 * lo:.0f}%-{100 * hi:.0f}%)")
    for k in ("recall_100", "recall_500", "recall_1000", "control_shuffled", "control_hidden", "control_untrained"):
        v = col(k)
        print(f"  {k:18s} mean {100 * v.mean():5.1f}%  sd {100 * v.std():4.1f}  min {100 * v.min():5.1f}%  max {100 * v.max():5.1f}%")
