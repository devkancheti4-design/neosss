"""Tables for the scale, rival-model and cost tests, built from the saved per-run files.

  python3 summarize_scale.py            # prints markdown tables
Reads scale/K*_N*/seed*.json (memory jar) and race_models/*.json (rivals).
"""
import glob
import json
import os
from collections import defaultdict

import numpy as np

from replicate import wilson

pct = lambda v: f"{100 * v:.1f}%"


def jar_table():
    print("## Memory jar at larger scale (protocol v2, seeds 71-73)\n")
    print("| symbols | players | success | recall 100 / 500 / 1,000 (mean) | min at 100 | controls shuffled / hidden / untrained (chance) | memory cells | training CPU-min per seed |")
    print("|---|---|---|---|---|---|---|---|")
    for d in sorted(glob.glob("scale/K*_N*"), key=lambda p: tuple(int(x[1:]) for x in os.path.basename(p).split("_"))):
        rows = [json.load(open(f)) for f in sorted(glob.glob(f"{d}/seed*.json"))]
        if not rows:
            continue
        col = lambda k: np.array([r[k] for r in rows])
        ok = int((col("recall_100") >= 0.9).sum())
        lo, hi = wilson(ok, len(rows))
        K = rows[0]["symbols"]
        print(f"| {K} | {rows[0]['players']} | {ok}/{len(rows)} (CI {100 * lo:.0f}-{100 * hi:.0f}%) "
              f"| {pct(col('recall_100').mean())} / {pct(col('recall_500').mean())} / {pct(col('recall_1000').mean())} "
              f"| {pct(col('recall_100').min())} "
              f"| {pct(col('control_shuffled').mean())} / {pct(col('control_hidden').mean())} / {pct(col('control_untrained').mean())} ({pct(1 / K)}) "
              f"| {col('memory_cells').min()}-{col('memory_cells').max()} | {col('cpu_seconds').mean() / 60:.0f} |")
    print()


def race_tables():
    rows = [json.load(open(f)) for f in glob.glob("race_models/*_K*_D*_s*_lr*.json")]
    first = min(r["seed"] for r in rows)
    # the learning rate each (kind, K, D) used: the first seed's validation pick (ties -> fewer epochs)
    pick = {}
    for r in sorted(rows, key=lambda r: r["lr"] or 0):     # same order as race_models.LRS: first best wins
        if r["kind"] != "reservoir" and r["seed"] == first:
            key = (r["kind"], r["symbols"], r["delay"])
            if key not in pick or (r["val"], -r["best_epoch"]) > (pick[key]["val"], -pick[key]["best_epoch"]):
                pick[key] = r
    used = defaultdict(list)
    for r in rows:
        key = (r["kind"], r["symbols"], r["delay"])
        if r["kind"] == "reservoir" or r["lr"] == pick[key]["lr"]:
            used[key].append(r)
    names = {"transformer": "transformer (backprop)", "mamba": "Mamba-style SSM (backprop)",
             "lstm": "LSTM, tuned (backprop)", "reservoir": "reservoir"}
    print("## Rivals on the same recall task (test accuracy, mean over seeds; n = seeds finished)\n")
    print("| model | symbols | trained and tested at 100 | trained at 100, tested at 1,000 | trained and tested at 1,000 | chosen learning rate (100 / 1,000) |")
    print("|---|---|---|---|---|---|")
    for kind in ("transformer", "mamba", "lstm", "reservoir"):
        for K in (8, 32):
            a, b = used.get((kind, K, 100), []), used.get((kind, K, 1000), [])
            if not a and not b:
                continue
            m = lambda rs, k: (f"{pct(np.mean([r[k] for r in rs]))} (n={len(rs)})" if rs and all(k in r for r in rs) else "-")
            lr = lambda key: str(pick[key]["lr"]) if key in pick else "-"
            print(f"| {names[kind]} | {K} | {m(a, 'test')} | {m(a, 'test_at_1000')} | {m(b, 'test')} "
                  f"| {lr((kind, K, 100))} / {lr((kind, K, 1000))} |")
    print("\nEvery run, including the learning-rate search on the first seed:\n")
    print("| model | symbols | delay | seed | lr | val | test | test at 1,000 | epochs | CPU-s |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in sorted(rows, key=lambda r: (r["kind"], r["symbols"], r["delay"], r["seed"], r["lr"] or 0)):
        print(f"| {r['kind']} | {r['symbols']} | {r['delay']} | {r['seed']} | {r['lr']} | {pct(r['val'])} | {pct(r['test'])} "
              f"| {pct(r['test_at_1000']) if 'test_at_1000' in r else '-'} | {r.get('epochs', '-')} | {r['cpu_seconds']:.0f} |")
    print()


if __name__ == "__main__":
    jar_table()
    race_tables()
    if os.path.exists("race_models/inference_cost.json"):
        print("## Running cost once trained (1 thread, one 1,000-step episode per stream)\n")
        for k, v in json.load(open("race_models/inference_cost.json")).items():
            print(f"- {k}: {1000 * v:.2f} ms")
