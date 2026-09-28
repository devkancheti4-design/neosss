"""Pool replication results from saved per-seed files into one summary with a 95% interval."""
import glob
import json
import sys

import numpy as np

from replicate import SUCCESS, wilson

if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "replicate_mem"
    lo_seed, hi_seed = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (21, 50)
    rows = [json.load(open(f)) for f in sorted(glob.glob(f"{folder}/seed*.json"))]
    rows = [r for r in rows if lo_seed <= r["seed"] <= hi_seed]
    n = len(rows)
    ok = sum(r["recall_100"] >= SUCCESS for r in rows)
    lo, hi = wilson(ok, n)
    print(f"{n} independent seeds ({lo_seed}-{hi_seed}), identical settings")
    print(f"success (recall >= {100 * SUCCESS:.0f}% at delay 100): {ok}/{n}  (95% CI {100 * lo:.0f}%-{100 * hi:.0f}%)")
    for k in ("recall_100", "recall_500", "recall_1000", "control_shuffled", "control_hidden", "control_untrained", "memory_cells"):
        v = np.array([r[k] for r in rows], float)
        scale = 1 if k == "memory_cells" else 100
        unit = "" if k == "memory_cells" else "%"
        print(f"  {k:18s} mean {scale * v.mean():6.1f}{unit}  sd {scale * v.std():5.1f}  min {scale * v.min():6.1f}{unit}  max {scale * v.max():6.1f}{unit}")
    worst = sorted(rows, key=lambda r: r["recall_100"])[:3]
    print("  lowest seeds at delay 100: " + ", ".join(f"seed {r['seed']} {100 * r['recall_100']:.1f}%" for r in worst))
