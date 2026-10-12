"""Information limit vs dynamics limit: for mod 97 and for addition 0..99, as the number of facts N grows:
(a) the share of unseen questions the facts DECIDE (exact lattice), (b) the share of coordinates the pure MOVE dynamics brings
to an exact solution (m = 64 independent coordinates, 4,000 rounds, step 0.5/3)."""
import os
import sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lattice_tools import Lattice, fact
from p1_landscape_lib import run
TAU = 2 * np.pi
def instance(kind, N, seed):
    rng = np.random.default_rng(seed)
    if kind == "mod":
        c = rng.choice(97 * 97, 97 * 97, replace=False); a, b = c // 97, c % 97; w = (a + b) % 97; S = 97
    else:
        c = rng.choice(10000, 10000, replace=False); a, b = c // 100, c % 100; w = a + b; S = 199
    F = np.stack([a, b, w], 1)
    return F[:N], F[N:N + 1000], S
for kind, Ns in (("mod", (97, 146, 194, 291, 485, 970, 2910)), ("add", (150, 200, 300, 450, 600, 1000, 2000))):
    for N in Ns:
        tr, te, S = instance(kind, N, 7)
        L = Lattice(S)
        for f in tr: L.add(fact(f[:2], f[2], S))
        dec = np.mean([L.contains(fact(f[:2], f[2], S)) for f in te])
        deg = np.bincount(tr.ravel(), minlength=S)
        th, res = run(tr, S, m=64, rounds=4000, seed=1)
        print(f"{kind} N={N:5d} ({N / (97 if kind == 'mod' else 100):5.1f} per symbol-ish), mean degree {deg[deg > 0].mean():5.1f}, unseen symbols {int((deg == 0).sum()):3d} | "
              f"facts decide {100 * dec:5.1f}% of unseen | dynamics exact (residual < 1e-3) in {100 * np.mean(res < 1e-3):5.1f}% of coordinates", flush=True)
