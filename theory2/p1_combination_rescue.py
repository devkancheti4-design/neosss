"""Theory prediction: below the move-dynamics threshold (degree ~ 1.6 sqrt p) but above the information limit, the
combination law (elimination) should still learn mod p, while the structure law alone should not.
mod 97 at degree 9, mod 307 at degree 12; single jars, unseen questions."""
import os, sys, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from combination_jar import RelJar
for p, d in ((97, 9), (307, 12)):
    rng = np.random.default_rng(7); c = rng.permutation(p * p); a, b = c // p, c % p
    N = int(d * p / 3); P = np.stack([a[:N], b[:N]], 1); W = (a[:N] + b[:N]) % p
    Pq = np.stack([a[N:N + 2000], b[N:N + 2000]], 1); Wq = (a[N:N + 2000] + b[N:N + 2000]) % p
    for name, kw in (("structure law only", dict(use_combination=False)), ("+ combination v1", dict(law_version=1)), ("+ combination v2", dict(law_version=2))):
        t0 = time.time(); J = RelJar(p, 16, 5, **kw); R = J.consolidate(P, W, max_rounds=3000, max_seconds=300)
        o = J.answer(Pq, np.arange(p))
        print(f"mod {p} degree {d} ({N} facts, {100 * N / p / p:.1f}% of the table) {name:20s}: right {100 * np.mean(o == Wq):5.1f}% wrong {100 * np.mean((o >= 0) & (o != Wq)):4.1f}% | "
              f"locked {int(J.locked.sum())}/{p} derived {len(J.derived)} rounds {R} {time.time() - t0:.0f}s", flush=True)
