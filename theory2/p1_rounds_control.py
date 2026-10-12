"""Control for the sqrt(p) law: is the threshold an artifact of the 4,000-round cap? p = 307, degree 18 (75% exact at 4,000)."""
import os, sys, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p1_landscape_lib import run
p, d = 307, 18
rng = np.random.default_rng(7); c = rng.permutation(p * p); a, b = c // p, c % p; F = np.stack([a, b, (a + b) % p], 1)[:int(d * p / 3)]
for R in (4000, 16000):
    t0 = time.time(); th, res = run(F, p, m=32, rounds=R, seed=1)
    print(f"p={p} degree {d}: {R} rounds -> dynamics exact {100 * np.mean(res < 1e-3):.1f}% | {time.time() - t0:.0f}s", flush=True)
