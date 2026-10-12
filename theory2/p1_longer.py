import numpy as np
from p1_landscape_lib import facts_add, facts_modp
TAU = 2 * np.pi
def step(th, F, deg, eta):
    coef = np.array([1.0, 1.0, -1.0])
    comp = th[F[:, 0]] + th[F[:, 1]] - th[F[:, 2]]
    C = np.zeros_like(th); Sn = np.zeros_like(th)
    for j in range(3):
        t = th[F[:, j]] - coef[j] * comp
        np.add.at(C, F[:, j], np.cos(t)); np.add.at(Sn, F[:, j], np.sin(t))
    d = (np.arctan2(Sn, C) - th + np.pi) % TAU - np.pi
    return (th + eta * d * (deg > 0)[:, None]) % TAU, np.abs(d).max(0)
for n in (300, 600, 1000):
    F, S = facts_add(n, 1)
    deg = np.bincount(F.ravel(), minlength=S)
    rng = np.random.default_rng(0); th = rng.uniform(0, TAU, (S, 256))
    for r in range(20000):
        th, mv = step(th, F, deg, 0.5 / 3)
        if r in (2999, 19999):
            comp = th[F[:, 0]] + th[F[:, 1]] - th[F[:, 2]]
            res = (1 - np.cos(comp)).mean(0)
            st = res > 0.01
            print(f"add {n} facts, round {r + 1}: stuck coordinates {st.mean():.3f} (of 256); their residual median {np.median(res[st]) if st.any() else 0:.3f}; "
                  f"largest move among stuck {mv[st].max() if st.any() else 0:.2e}", flush=True)
