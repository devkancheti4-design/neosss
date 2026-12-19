# fair control: seed 141 facts + 24 RANDOM true facts (same count the dreams added) -> jar coverage
import sys, numpy as np
sys.path.insert(0, "/Users/kanchetidevieswar/neosss")
from combination_jar import RelJar
P = 97; T = (np.arange(P)[:, None] + np.arange(P)[None, :]) % P
allp = np.array([(a, b) for a in range(P) for b in range(P)])
rng = np.random.default_rng(11); seed_idx = rng.choice(len(allp), int(0.015 * P * P), replace=False)
for rs in (1, 2, 3):
    r2 = np.random.default_rng(100 + rs); rest = np.setdiff1d(np.arange(len(allp)), seed_idx)
    k = allp[np.concatenate([seed_idx, r2.choice(rest, 24, replace=False)])]; W = T[k[:, 0], k[:, 1]]; outs = []
    for s in (42, 42 + 7919):
        J = RelJar(P, 16, s, law_version=4); J.reduced_len, J.stop_when_locked = "median", True
        J.consolidate(k, W, max_rounds=3000, max_seconds=300); outs.append(J.answer(allp, np.arange(P)))
    a = np.where(outs[0] == outs[1], outs[0], -1).reshape(P, P)
    print(f"random +24 (draw {rs}): right {100*((a>=0)&(a==T)).mean():.1f}% wrong {100*((a>=0)&(a!=T)).mean():.1f}%", flush=True)
