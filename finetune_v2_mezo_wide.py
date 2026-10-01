"""Follow-up to finetune_v2.py (not in the predictions): MeZO's best learning rate (1e-3) was the top
edge of its grid, so MeZO is rerun with a wider grid (1e-5 ... 3e-2), picked on validation, to make
sure the jar's win is not from an under-tuned MeZO. Same tasks, seeds, budget and code as finetune.py.
"""
import json
import time

import numpy as np
import torch

import finetune as ft

torch.set_num_threads(2)
GRID = (1e-5, 1e-4, 1e-3, 3e-3, 1e-2, 3e-2)
t0 = time.time()
A, B = ft.tasks()
(Xtr, ytr), (Xva, yva), (Xte, yte) = B
out = {}
for which in ("answer layer", "last two layers"):
    runs = []
    for seed in ft.SEEDS:
        tu = ft.Tunable(ft.pretrain(A, seed), which, seed)
        with torch.no_grad():
            Htr, Hva, Hte = tu.front(Xtr), tu.front(Xva), tu.front(Xte)
        per = {}
        for lr in GRID:
            final = {}

            def check(runs_used, theta):
                if "val" not in final and runs_used >= ft.BUDGET:
                    final["val"] = tu.accuracy(theta, Hva, yva)
                    final["test"] = tu.accuracy(theta, Hte, yte)
            ft.run_mezo(tu, Htr, ytr, check, lr, seed)
            per[lr] = final
        best = max(GRID, key=lambda lr: per[lr]["val"] if np.isfinite(per[lr]["val"]) else -1)
        runs.append({"best_lr": best, "test": per[best]["test"], "per_lr": {str(k): v for k, v in per.items()}})
        print(f"[{which}] seed {seed}: MeZO wide grid best lr {best}: test {100 * per[best]['test']:.1f}%  "
              + " ".join(f"{lr}:{100 * per[lr]['val']:.1f}" for lr in GRID) + f"  ({time.time() - t0:.0f}s)", flush=True)
    out[which] = {"test_mean": float(np.mean([r["test"] for r in runs])), "runs": runs}
    print(f"[{which}] MeZO wide grid, TEST mean of 3 seeds: {100 * out[which]['test_mean']:.1f}%", flush=True)
json.dump(out, open("finetune_v2_mezo_wide_results.json", "w"), indent=1)
