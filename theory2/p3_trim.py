"""P3: does the robust set-aside rule freeze wrong states on CLEAN data? Pure MOVE, 12 jars x 16 coordinates, add 0..99 (600
facts) and mod 97 (30p). Trimming as the robust body: a fact (residual = mean over the 16 coordinates) is set aside when its
residual > max(0.05, 2 x median fact); a cell with every fact set aside uses all."""
import os
import sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from p1_landscape_lib import facts_add, facts_modp
TAU = 2 * np.pi
def run(F, S, m, seed, trim, rounds=4000):
    rng = np.random.default_rng(seed); th = rng.uniform(0, TAU, (S, m)); coef = np.array([1.0, 1.0, -1.0])
    deg = np.bincount(F.ravel(), minlength=S)
    for _ in range(rounds):
        comp = th[F[:, 0]] + th[F[:, 1]] - th[F[:, 2]]
        r = (1 - np.cos(comp)).mean(1)
        keep = (r <= max(0.05, 2 * np.median(r))) if trim else np.ones(len(F), bool)
        C = np.zeros_like(th); Sn = np.zeros_like(th); Ca = np.zeros_like(th); Sa = np.zeros_like(th); kc = np.zeros(S)
        for j in range(3):
            t = th[F[:, j]] - coef[j] * comp
            np.add.at(Ca, F[:, j], np.cos(t)); np.add.at(Sa, F[:, j], np.sin(t))
            np.add.at(C, F[keep, j], np.cos(t[keep])); np.add.at(Sn, F[keep, j], np.sin(t[keep])); np.add.at(kc, F[keep, j], 1)
        none = kc == 0; C[none], Sn[none] = Ca[none], Sa[none]
        d = (np.arctan2(Sn, C) - th + np.pi) % TAU - np.pi
        th = (th + (0.5 / 3) * d * (deg > 0)[:, None]) % TAU
    comp = th[F[:, 0]] + th[F[:, 1]] - th[F[:, 2]]
    return (1 - np.cos(comp)).mean(0)
for name, (F, S) in (("add 600", facts_add(600, 1)), ("mod 97 30p", facts_modp(97, 2910, 1))):
    for trim in (False, True):
        res = np.array([run(F, S, 16, s, trim) for s in range(12)])
        print(f"{name:10s} trim={trim!s:5s}: coordinates exact {100 * np.mean(res < 1e-3):5.1f}% | jars with ALL 16 coordinates exact {int(np.sum((res < 1e-3).all(1)))} of 12", flush=True)
