"""P1: in the REAL jar (plain v1 twins, section 68 addition, seed 130), how many of the 16 coordinates are stuck, and do the
stuck coordinates explain the unlocked cells?"""
import os
import sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from combination_jar import RelJar
pool = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "teacher_pool.json")))["pool"]["add"]
for seed in (130, 131):
    pm = np.random.default_rng(seed).permutation(len(pool)); tr = [pool[i] for i in pm[:600]]
    P = np.array([it["parts"] for it in tr]); W = np.array([it["teacher"] for it in tr])
    J = RelJar(199, 16, seed * 1000 + 1); J.consolidate(P, W, max_rounds=10000, max_seconds=150)
    comp = J.theta[P].sum(1) - J.theta[W]                      # (F, 16)
    rc = 1 - np.cos(comp)
    per_coord = rc.mean(0)
    used = np.unique(np.concatenate([P.ravel(), W]))
    print(f"seed {seed}: per-coordinate mean residual {np.round(per_coord, 3).tolist()}")
    print(f"   coordinates exact (<1e-3): {(per_coord < 1e-3).sum()} of 16 | locked symbols {int(J.locked[used].sum())} of {len(used)} | "
          f"facts fitting in EVERY coordinate {100 * np.mean((rc < 1e-2).all(1)):.0f}%", flush=True)
