"""Dev seed 199 only: pick each net's learning rate and weight decay.  python3 dev_nets.py <p> <steps> <batch> <degrees> <kinds>"""
import sys
import numpy as np
from nets import train, n_params, shape_for
p, steps, batch = (int(x) for x in sys.argv[1:4]); degs = [float(x) for x in sys.argv[4].split(",")]; kinds = sys.argv[5].split(",")
rng = np.random.default_rng(199); c = rng.permutation(p * p); a, b = c // p, c % p
GRID = {"net": [(l, w) for l in (1e-2, 3e-2) for w in (0.1, 0.3)], "big": [(l, w) for l in (3e-3, 1e-2) for w in (0.1, 0.3, 1.0)],
        "phase": [(l, w) for l in (1e-1, 3e-1, 1.0) for w in (0.0,)]}
for kind in kinds:
    print(f"{kind} p={p}: {n_params(kind, p)} parameters (jar twins {32 * p}) {'' if kind == 'phase' else shape_for(kind, p)}", flush=True)
    runs, tags = [], []
    for d in degs:
        N = int(round(d * p / 3))
        for lr, wd in GRID[kind.split(":")[0]]:
            runs.append(dict(seed=199, A=a[:N], B=b[:N], C=(a[:N] + b[:N]) % p, lr=lr, wd=wd, Qa=a[-2000:], Qb=b[-2000:], Qc=(a[-2000:] + b[-2000:]) % p)); tags.append((d, lr, wd))
    O, Ls, sec = train(kind, p, runs, steps, batch, every=max(1, steps // 10), cycle=steps)
    acc = (O == np.stack([r["Qc"] for r in runs])[None]).mean(2)
    for i, (d, lr, wd) in enumerate(tags):
        print(f"  degree {d:5.0f} ({100*d/3/p:4.1f}%) lr {lr:g} wd {wd:g}: final {100*acc[-1,i]:5.1f}% best {100*acc[:,i].max():5.1f}%  path " + " ".join(f"{100*x:.0f}" for x in acc[:, i]) + f"  loss {Ls[-1,i]:.3f}", flush=True)
    print(f"  {sec:.0f}s, {1000*sec/steps:.1f} ms/step for {len(runs)} runs", flush=True)
