"""P2: is combination with coefficients kept in {-1, 0, +1} complete? Exhaustive closure from the original parity facts of
small instances (n bits, N strings, the facts decide everything), under three rules: FULL (any +-1 combination), V2 (result
shorter than the longer parent, or no longer than the shorter), V1 (shorter than the shorter parent).
Question: are all n flip facts Delta_i reached?"""
import os
import sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lattice_tools import Lattice
def flips_of(n):
    out = []
    for i in range(n):
        d = np.zeros(2 * n + 2, np.int8); d[2 * i + 1], d[2 * i], d[2 * n + 1], d[2 * n] = 1, -1, -1, 1; out.append(d)
    return out
def closure(start, rule, cap=200000):
    V = np.array(start, np.int8); seen = {v.tobytes() for v in V}; q = list(range(len(V)))
    lens = list((V != 0).sum(1))
    while q:
        i = q.pop()
        v = V[i]; lv = lens[i]
        for sgn in (-1, 1):
            R = V + sgn * v
            ok = (np.abs(R) <= 1).all(1) & (R != 0).any(1)
            lr = (R != 0).sum(1); lo = np.array(lens)
            if rule == "V2": ok &= (lr < np.maximum(lo, lv)) | (lr <= np.minimum(lo, lv))
            elif rule == "V1": ok &= lr < np.minimum(lo, lv)
            for j in np.flatnonzero(ok):
                r = R[j]; r = r if r[np.flatnonzero(r)[0]] > 0 else -r
                k = r.tobytes()
                if k not in seen:
                    seen.add(k); V = np.vstack([V, r]); lens.append(int((r != 0).sum())); q.append(len(V) - 1)
                    if len(V) > cap: return V, False
    return V, True
rng = np.random.default_rng(0)
for n in tuple(int(a) for a in sys.argv[1:]) or (5, 6, 7):
    stats = {"FULL": [], "V2": [], "V1": []}
    for inst in range(int(os.environ.get("INST", 30))):
        while True:
            N = n + 3
            X = rng.integers(0, 2, (N, n))
            F = np.zeros((N, 2 * n + 2), np.int8)
            F[np.arange(N)[:, None], 2 * np.arange(n)[None, :] + X] = 1; F[np.arange(N), 2 * n + X.sum(1) % 2] = -1
            L = Lattice(2 * n + 2); [L.add(f) for f in F]
            if all(L.contains(d) for d in flips_of(n)): break
        for rule in stats:
            V, done = closure(F, rule)
            keys = {v.tobytes() for v in V} | {(-v).tobytes() for v in V}
            stats[rule].append((sum(d.tobytes() in keys for d in flips_of(n)), len(V), done))
    for rule, s in stats.items():
        got = [a for a, _, _ in s]
        print(f"n={n} N={n + 3} (facts decide all), rule {rule}: instances reaching ALL {n} flip facts: {sum(g == n for g in got)}/{len(got)} | "
              f"mean flips {np.mean(got):.1f} | closure size median {int(np.median([b for _, b, _ in s]))} (capped: {sum(not c for _, _, c in s)})", flush=True)
