"""Backprop rivals, same facts, same questions, same seeds, also in twins.
   python3 run_nets.py <kind> <p> <degrees> <seeds> <lr> <wd> <steps> <batch> [runs at once]
Trains 2 x <steps>: the first half is the learner; the second half only measures whether its answers keep changing."""
import sys

import numpy as np

import common as cm
from nets import n_params, train

kind, p = sys.argv[1], int(sys.argv[2]); ds = [float(x) for x in sys.argv[3].split(",")]; seeds = [int(x) for x in sys.argv[4].split(",")]
lr, wd = float(sys.argv[5]), float(sys.argv[6]); steps, batch = int(sys.argv[7]), int(sys.argv[8]); at_once = int(sys.argv[9]) if len(sys.argv) > 9 else 10
have = cm.done(); qa, qb, qc = cm.questions(p)
jobs = [(d, s) for d in ds for s in seeds if (kind, p, d, s) not in have]
for c0 in range(0, len(jobs), at_once):
    chunk = jobs[c0:c0 + at_once]; runs = []
    for d, s in chunk:
        A, B, C = cm.facts(p, d, s)
        runs += [dict(seed=x, A=A, B=B, C=C, lr=lr, wd=wd, Qa=qa, Qb=qb, Qc=qc) for x in (s, s + 7919)]
    O, Ls, sec = train(kind, p, runs, 2 * steps, batch, every=steps // 10)
    for i, (d, s) in enumerate(chunk):
        a, b = O[9, 2 * i], O[9, 2 * i + 1]; a2 = O[19, 2 * i]          # at `steps`, and at twice that
        tw = np.where(a == b, a, -1); N = len(runs[2 * i]["A"])
        path = [(O[k, 2 * i] == qc).mean() for k in range(20)]
        rec = dict(learner=kind, p=p, d=d, seed=s, facts=N, share=N / p / p, right=float((a == qc).mean()), wrong=float((a != qc).mean()),
                   twin_right=float((tw == qc).mean()), twin_wrong=float(((tw >= 0) & (tw != qc)).mean()), other_right=float((b == qc).mean()),
                   later_right=float((a2 == qc).mean()), later_changed=float((a2 != a).mean()), train_loss=float(Ls[9, 2 * i]),
                   path=[round(float(x), 4) for x in path], params=n_params(kind, p), lr=lr, wd=wd, steps=steps, batch=batch, seconds=sec / len(chunk))
        cm.save(rec, dict(twin=tw, one=a, other=b, later=a2))
        print(f"{kind} p={p} degree {d:5.1f} ({100*rec['share']:.2f}%) seed {s}: right {100*rec['right']:5.1f}% | twins agree: right {100*rec['twin_right']:5.1f}% "
              f"wrong {100*rec['twin_wrong']:.1f}% | later {100*rec['later_right']:.1f}% ({100*rec['later_changed']:.1f}% of answers changed) | loss {rec['train_loss']:.3f}", flush=True)
