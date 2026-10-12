"""P5: local convergence rate. Spectral gap mu = smallest positive eigenvalue of (ETA/L) D^-1 C^T C (Thm 5) vs the measured
rounds for the pure MOVE dynamics, started near an exact solution (a character + 0.05 rad), to cut the residual by 1e4."""
import os
import sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TAU = 2 * np.pi
def step(th, F, deg, eta):
    coef = np.array([1.0, 1.0, -1.0]); comp = th[F[:, 0]] + th[F[:, 1]] - th[F[:, 2]]
    C = np.zeros_like(th); Sn = np.zeros_like(th)
    for j in range(3):
        t = th[F[:, j]] - coef[j] * comp; np.add.at(C, F[:, j], np.cos(t)); np.add.at(Sn, F[:, j], np.sin(t))
    return (th + eta * ((np.arctan2(Sn, C) - th + np.pi) % TAU - np.pi) * (deg > 0)[:, None]) % TAU
p = 97
rng = np.random.default_rng(7); c = rng.permutation(p * p); a, b = c // p, c % p; Fall = np.stack([a, b, (a + b) % p], 1)
for d in (9, 15, 30, 90):
    F = Fall[:int(d * p / 3)]
    Cm = np.zeros((len(F), p))
    for j, s in enumerate((1, 1, -1)): np.add.at(Cm, (np.arange(len(F)), F[:, j]), s)
    deg = np.bincount(F.ravel(), minlength=p).astype(float)
    M = (0.5 / 3) * np.diag(1 / deg) @ Cm.T @ Cm
    ev = np.sort(np.linalg.eigvals(M).real)
    mu = ev[ev > 1e-9][0]
    th = (2 * np.pi * 5 * np.arange(p)[:, None] / p + rng.normal(0, 0.05, (p, 8))) % TAU
    r0 = None
    for r in range(3000):
        comp = th[F[:, 0]] + th[F[:, 1]] - th[F[:, 2]]; res = (1 - np.cos(comp)).mean()
        r0 = res if r0 is None else r0
        if res < r0 * 1e-4: break
        th = step(th, F, deg, 0.5 / 3)
    pred = np.log(1e4) / (-2 * np.log(1 - mu))
    print(f"mod 97 degree {d:3d}: gap mu = {mu:.4f}, largest {ev[-1]:.3f} | rounds to cut residual 1e4: measured {r}, predicted ln(1e4)/(-2 ln(1-mu)) = {pred:.0f}", flush=True)
