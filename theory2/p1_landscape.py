import os
import json, sys, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import combination_test as ct
TAU = 2 * np.pi

def facts_modp(p, n, seed):
    rng = np.random.default_rng(seed); c = rng.choice(p * p, n, replace=False); a, b = c // p, c % p
    return np.stack([a, b, (a + b) % p], 1), p
def facts_add(n, seed):
    rng = np.random.default_rng(seed); c = rng.choice(10000, n, replace=False); a, b = c // 100, c % 100
    return np.stack([a, b, a + b], 1), 199

def run(F, S, m=64, rounds=3000, seed=0, eta=0.5 / 3):
    rng = np.random.default_rng(seed)
    th = rng.uniform(0, TAU, (S, m))
    coef = np.array([1.0, 1.0, -1.0])
    deg = np.zeros(S); [np.add.at(deg, F[:, j], 1) for j in range(3)]
    for r in range(rounds):
        comp = th[F[:, 0]] + th[F[:, 1]] - th[F[:, 2]]
        C = np.zeros_like(th); Sn = np.zeros_like(th)
        for j in range(3):
            t = th[F[:, j]] - coef[j] * comp
            np.add.at(C, F[:, j], np.cos(t)); np.add.at(Sn, F[:, j], np.sin(t))
        d = (np.arctan2(Sn, C) - th + np.pi) % TAU - np.pi
        th = (th + eta * d * (deg > 0)[:, None]) % TAU
    comp = th[F[:, 0]] + th[F[:, 1]] - th[F[:, 2]]
    res = (1 - np.cos(comp)).mean(0)                     # per coordinate mean residual
    return th, res

def char_quality(th, p):
    z = np.exp(1j * th)                                   # (p, m)
    zh = np.fft.fft(z, axis=0) / p                        # correlation with each character
    return np.abs(zh).max(0), np.abs(zh).argmax(0)

def lin_quality(th, used):
    ks = np.flatnonzero(used); phis = np.linspace(0, TAU, 20000, endpoint=False)
    best = np.zeros(th.shape[1]); bphi = np.zeros(th.shape[1])
    for c in range(th.shape[1]):
        v = np.abs(np.exp(1j * (th[ks, c][None, :] - phis[:, None] * ks[None, :])).mean(1))
        best[c], bphi[c] = v.max(), phis[v.argmax()]
    return best, bphi

t0 = time.time()
for name, (F, S) in [("mod 97, 30p facts", facts_modp(97, 2910, 1)), ("mod 97, full table", facts_modp(97, 97 * 97, 1)),
                     ("mod 17, 145 facts", facts_modp(17, 145, 1))]:
    th, res = run(F, S)
    q, xi = char_quality(th, S)
    print(f"{name:22s}: residual per coordinate median {np.median(res):.2e}, max {res.max():.2e} | best-character correlation: "
          f"median {np.median(q):.3f}, min {q.min():.3f}, coords at a character (>0.99) {np.mean(q > 0.99):.2f}, trivial character {np.mean((xi == 0) & (q > 0.99)):.2f} | {time.time() - t0:.0f}s", flush=True)
for name, (F, S) in [("add 0..99, 600 facts", facts_add(600, 1)), ("add 0..99, 2000 facts", facts_add(2000, 1)), ("add 0..99, full table", facts_add(10000, 1))]:
    th, res = run(F, S)
    used = np.zeros(S, bool); used[F.ravel()] = True
    q, phi = lin_quality(th, used)
    print(f"{name:22s}: residual per coordinate median {np.median(res):.2e}, max {res.max():.2e} | best linear fit k*phi: "
          f"median {np.median(q):.3f}, min {q.min():.3f}, coords linear (>0.99) {np.mean(q > 0.99):.2f}; |phi| of linear coords median "
          f"{np.median(np.minimum(phi, TAU - phi)[q > 0.99]) if (q > 0.99).any() else float('nan'):.4f} | {time.time() - t0:.0f}s", flush=True)
