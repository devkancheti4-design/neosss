"""P4: twins on UNDECIDED questions. mod p with too few facts (the facts decide only part of the unseen questions).
Many independent jars (pure MOVE, m = 16) from random starts; each answers by the landing rule (argmax whole, score >= 0.9).
Measured separately on decided and undecided questions: single-jar right / wrong, and twin pairs (agree on the same whole)."""
import os
import sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lattice_tools import Lattice, fact
from p1_landscape_lib import run
TAU = 2 * np.pi
for p, d in ((31, 4.0), (31, 6.0), (97, 9.0), (97, 12.0)):
    rng = np.random.default_rng(3); c = rng.permutation(p * p); a, b = c // p, c % p; F = np.stack([a, b, (a + b) % p], 1)
    N = int(d * p / 3); tr, te = F[:N], F[N:N + 400]
    L = Lattice(p); [L.add(fact(f[:2], f[2], p)) for f in tr]
    dec = np.array([L.contains(fact(f[:2], f[2], p)) for f in te])
    answers = []
    for s in range(40):
        th, res = run(tr, p, m=16, rounds=3000, seed=100 + s)
        comp = th[te[:, 0]] + th[te[:, 1]]
        cos = (np.cos(comp)[:, None, :] * np.cos(th)[None] + np.sin(comp)[:, None, :] * np.sin(th)[None]).mean(2)   # (Q, p)
        best = cos.argmax(1); land = cos.max(1) >= 0.9
        answers.append(np.where(land, best, -1))
    A = np.array(answers); T = te[:, 2]
    def rates(mask):
        one_r = ((A == T) & mask).sum() / (mask.sum() * len(A)); one_w = ((A >= 0) & (A != T) & mask).sum() / (mask.sum() * len(A))
        pr = [(i, j) for i in range(len(A)) for j in range(i + 1, len(A))]
        tw_w = np.mean([((A[i] == A[j]) & (A[i] >= 0) & (A[i] != T) & mask).sum() / mask.sum() for i, j in pr])
        tw_r = np.mean([((A[i] == A[j]) & (A[i] == T) & mask).sum() / mask.sum() for i, j in pr])
        return one_r, one_w, tw_r, tw_w
    for name, mask in (("decided", dec), ("undecided", ~dec)):
        if mask.sum() == 0: continue
        r1, w1, r2, w2 = rates(mask)
        print(f"mod {p} degree {d}: {name:9s} questions {int(mask.sum()):3d} | one jar: right {100 * r1:5.1f}% wrong {100 * w1:5.1f}% | "
              f"twins agreeing: right {100 * r2:5.1f}% wrong {100 * w2:6.2f}% (one-jar wrong squared {100 * w1 ** 2:.2f}%)", flush=True)
