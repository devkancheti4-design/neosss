"""P1 scaling, continued: dynamics only for p = 307 and 997 (the facts already decide 100% at degree 6 for p = 307, and
deciding is monotone in the facts: more facts only grow the lattice)."""
import os, sys, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p1_landscape_lib import run
for p, ds in ((307, (12, 15, 18, 24, 30, 40)), (997, (9, 15, 24, 30, 40))):
    rng = np.random.default_rng(7); c = rng.permutation(p * p); a, b = c // p, c % p
    F = np.stack([a, b, (a + b) % p], 1)
    for d in ds:
        N = int(round(d * p / 3)); t0 = time.time()
        th, res = run(F[:N], p, m=32, rounds=4000, seed=1)
        print(f"p={p:4d} ln p={np.log(p):4.1f} degree {d:4.1f} (N={N:6d}) | dynamics exact {100 * np.mean(res < 1e-3):5.1f}% | {time.time() - t0:.0f}s", flush=True)
