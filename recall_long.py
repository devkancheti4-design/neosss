"""Long delays for the opt-out jar, growing the delay step by step so the laws always
have a signal to climb: train at 100, test at 500 and 1,000 as is, then keep training
at 500 (starting from the 100-step jar) and at 1,000 (starting from the 500-step jar).
Every trained jar is saved in recall_long/.
"""
import os
import time

import torch

import finetune as ft
import jar_dir2 as j2
import recall_optout as ro

OUT = "recall_long"


def train_from(theta_start, D, speed, steps, seed=0):
    task = ro.RecallTask(D, seed)
    task.theta0 = theta_start.clone()
    ft.BUDGET, ft.BATCH = 16 * steps, 1024
    kept = {}
    seeds = torch.arange(10 ** 6) * 7 + 12345 + D
    j2.run_jar_dir2(task, seeds, seeds, lambda runs, th: kept.update(theta=th.clone()), speed, seed)
    return kept["theta"]


def describe(theta):
    b, f, g, h, n, p = [v[0] for v in ro.settings(theta[None])]
    return (f"left the chase {(p < 0.5).sum().item()}/64, ignore noise {(n < 0.5).sum().item()}/64, "
            f"memory cells {((p < 0.5) & (n < 0.5)).sum().item()}/64, median bowl {b.median():.3f}, friction {f.median():.3f}")


def report(label, theta, D):
    t0 = time.time()
    va, te = ro.final_test(theta, D, 0)
    print(f"  {label:44s} delay {D:5d}: recall val {100 * va:5.1f}%  test {100 * te:5.1f}%   ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    torch.set_num_threads(8)
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    th100 = train_from(ro.theta0(), 100, 3.0, 60)
    torch.save(th100, f"{OUT}/jar_100.pt")
    print(f"trained at 100 ({time.time() - t0:.0f}s): {describe(th100)}", flush=True)
    for D in (100, 500, 1000):
        report("jar trained at 100, as is", th100, D)
    th500 = train_from(th100, 500, 3.0, 30)
    torch.save(th500, f"{OUT}/jar_500.pt")
    print(f"kept training at 500 ({time.time() - t0:.0f}s): {describe(th500)}", flush=True)
    for D in (500, 1000):
        report("jar trained at 100, then 500", th500, D)
    th1000 = train_from(th500, 1000, 3.0, 30)
    torch.save(th1000, f"{OUT}/jar_1000.pt")
    print(f"kept training at 1000 ({time.time() - t0:.0f}s): {describe(th1000)}", flush=True)
    report("jar trained at 100, then 500, then 1000", th1000, 1000)
    print(f"({time.time() - t0:.0f}s)")
