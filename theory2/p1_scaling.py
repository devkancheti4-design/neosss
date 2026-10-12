"""P1 scaling: for mod p, p = 31, 97, 307, 997, the facts-per-symbol at which (a) the facts decide the unseen questions and
(b) the pure MOVE dynamics reaches an exact solution, as the mean degree d = 3N/p grows. If both grow like log p, the jar's
dynamics needs a constant factor more facts than information alone."""
import os
import sys, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lattice_tools import Lattice, fact
from p1_landscape_lib import run
for p in (31, 97, 307, 997):
    rng = np.random.default_rng(7); c = rng.permutation(p * p); a, b = c // p, c % p
    F = np.stack([a, b, (a + b) % p], 1)
    for d in (3, 4.5, 6, 9, 12, 15, 18, 24):
        N = int(round(d * p / 3))
        if N + 500 > p * p: continue
        tr, te = F[:N], F[N:N + 500]
        if p <= 307:
            L = Lattice(p)
            for f in tr: L.add(fact(f[:2], f[2], p))
            dec = np.mean([L.contains(fact(f[:2], f[2], p)) for f in te])
        else:
            dec = float("nan")
        t0 = time.time()
        th, res = run(tr, p, m=32, rounds=4000, seed=1)
        print(f"p={p:4d} ln p={np.log(p):4.1f} degree {d:4.1f} (N={N:6d}) | facts decide {100 * dec:5.1f}% | dynamics exact {100 * np.mean(res < 1e-3):5.1f}% | {time.time() - t0:.0f}s", flush=True)
