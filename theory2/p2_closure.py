"""P2: what the combination law v2 can reach, with the jar's dynamics switched off (pure derivation rounds).
Counts the flip facts Delta_i (4 symbols {2i, 2i+1, 2n, 2n+1}) found, for room 4x (the law's), 20x and 100x the originals."""
import os
import sys, time, numpy as np, scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import combination_test as ct
from combination_jar import RelJar, key_of
from combination_law import TABLE2 as CT2, DERIVE, REPLACE

def derive2(J, origs, K, top=10):
    n_orig = len(origs); facts = origs + J.derived
    keys = [key_of(r) for r in facts]; held = set(keys)
    usable = [i for i, k in enumerate(keys) if all(abs(c) == 1 for c in facts[i].values())]
    idx = {s: j for j, s in enumerate(sorted({s for i in usable for s in facts[i]}))}
    rows, cols = [], []
    for a, i in enumerate(usable):
        for s in facts[i]: rows.append(a); cols.append(idx[s])
    A = sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(len(usable), len(idx)))
    cand = np.zeros((len(usable), top), int); candn = np.zeros(len(usable), int)
    for c0 in range(0, len(usable), 1000):
        O = (A[c0:c0 + 1000] @ A.T).toarray(); O[np.arange(O.shape[0]), np.arange(c0, c0 + O.shape[0])] = -1
        t_ = np.argsort(-O, axis=1, kind="stable")[:, :top]
        cand[c0:c0 + O.shape[0]] = t_; candn[c0:c0 + O.shape[0]] = (np.take_along_axis(O, t_, 1) >= 1).sum(1)
    room = len(J.derived) < K * n_orig
    store, remove = {}, set()
    for a, i in enumerate(usable):
        f = facts[i]; best, g_i = None, None
        for t in range(candn[a]):
            gi = usable[cand[a, t]]; r = J.combine(f, facts[gi])
            if not r or key_of(r) in held: continue
            if best is None or len(r) < len(best) or (len(r) == len(best) and gi < g_i): best, g_i = r, gi
        red = sh = nov = False
        if best is not None:
            g = facts[g_i]; red = len(best) < max(len(f), len(g)); sh = len(best) <= min(len(f), len(g)); nov = True
        x = 1 | (int(i >= n_orig) << 1) | (int(red) << 2) | (int(sh) << 3) | (int(nov) << 4) | (int(room) << 6)
        act = CT2[x]
        if act == DERIVE: store[key_of(best)] = best
        elif act == REPLACE: remove.add(i - n_orig); store[key_of(best)] = best
    J.derived = ([r for j, r in enumerate(J.derived) if j not in remove] + list(store.values()))[:K * n_orig]
    return len(store)

n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
for N in (40, 1000):
    P, W, Pq, Wq, S, wh = ct.parity(n, N, 120)
    for K in ((4, 20, 100) if N == 40 else (4,)):
        J = RelJar(S, 4, 0, law_version=2); origs = J.originals(P, W); t0 = time.time(); hist = []
        for rnd in range(60):
            added = derive2(J, origs, K)
            flips = {i for i in range(n) for r in J.derived if len(r) == 4 and set(r) == {2 * i, 2 * i + 1, 2 * n, 2 * n + 1}}
            lens = sorted(len(r) for r in J.derived)
            hist.append(len(flips))
            if len(flips) == n or (added == 0 and rnd > 2) or time.time() - t0 > 240: break
        print(f"parity {n} from {N} strings, room {K}x: after {rnd + 1} derivation rounds, flip facts {len(flips)}/{n}, derived {len(J.derived)}, "
              f"shortest derived {lens[:5]}, flips by round {hist[:12]} {time.time() - t0:.0f}s", flush=True)
