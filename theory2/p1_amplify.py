"""P1/Thm 7 in the real jar: residual of TRAINING facts vs UNSEEN facts at the jar's final state (plain v1, one twin)."""
import os
import sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from combination_jar import RelJar
import combination_test as ct
def report(name, P, W, Pq, Wq, S, seed):
    J = RelJar(S, 16, seed); J.consolidate(P, W, max_rounds=10000, max_seconds=150)
    rt = 1 - np.cos(J.theta[P].sum(1) - J.theta[W]); ru = 1 - np.cos(J.theta[Pq].sum(1) - J.theta[Wq])
    good = np.median(rt, 0) < 0.2                              # leave out stuck coordinates
    lk = J.locked[Pq].all(1) & J.locked[Wq]
    print(f"{name:14s}: good coordinates {good.sum()}/16 | phase error (rms over good coords): train {np.sqrt(2 * rt[:, good].mean()):.3f} rad, "
          f"unseen {np.sqrt(2 * ru[:, good].mean()):.3f} rad, unseen with all cells locked {np.sqrt(2 * ru[lk][:, good].mean()) if lk.any() else float('nan'):.3f} rad "
          f"(ratio {np.sqrt(ru[:, good].mean() / rt[:, good].mean()):.1f}x)", flush=True)
P, W, Pq, Wq, S, _ = ct.modp(97, 130); report("mod 97 (30p)", P, W, Pq[:3000], Wq[:3000], S, 1)
pool = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "teacher_pool.json")))["pool"]["add"]
pm = np.random.default_rng(130).permutation(len(pool)); tr, te = [pool[i] for i in pm[:600]], [pool[i] for i in pm[600:]]
report("add (600)", np.array([i["parts"] for i in tr]), np.array([i["truth"] for i in tr]), np.array([i["parts"] for i in te]), np.array([i["truth"] for i in te]), 199, 130001)
