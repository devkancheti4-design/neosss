"""Backprop rivals, same facts, same questions, same seeds.
   python3 run_nets.py <kind> <p> <degrees> <seeds> <lr> <wd> <steps> <batch> <mode> [seeds at once]
mode full: two copies (twins), and a second identical training cycle to see whether the answers keep changing;
     twins: two copies, one cycle;   one: one copy, one cycle (the largest sizes)."""
import sys

import numpy as np

import common as cm
from nets import n_params, train

kind, p = sys.argv[1], int(sys.argv[2]); ds = [float(x) for x in sys.argv[3].split(",")]; seeds = [int(x) for x in sys.argv[4].split(",")]
lr, wd = float(sys.argv[5]), float(sys.argv[6]); steps, batch, mode = int(sys.argv[7]), int(sys.argv[8]), sys.argv[9]
at_once = int(sys.argv[10]) if len(sys.argv) > 10 else 10
have = cm.done(); qa, qb, qc = cm.questions(p); copies = 1 if mode == "one" else 2; cycles = 2 if mode == "full" else 1
jobs = [(d, s) for d in ds for s in seeds if (kind, p, d, s) not in have]
for c0 in range(0, len(jobs), at_once):
    chunk = jobs[c0:c0 + at_once]; runs = []
    for d, s in chunk:
        A, B, C = cm.facts(p, d, s)
        runs += [dict(seed=x, A=A, B=B, C=C, lr=lr, wd=wd, Qa=qa, Qb=qb, Qc=qc) for x in (s, s + 7919)[:copies]]
    O, Ls, sec = train(kind, p, runs, cycles * steps, batch, every=steps // 10, cycle=steps)
    for i, (d, s) in enumerate(chunk):
        i *= copies; a = O[9, i]; N = len(runs[i]["A"]); ans = dict(one=a)
        rec = dict(learner=kind, p=p, d=d, seed=s, facts=N, share=N / p / p, right=float((a == qc).mean()), wrong=float((a != qc).mean()),
                   train_loss=float(Ls[9, i]), path=[round(float((O[k, i] == qc).mean()), 4) for k in range(len(O))], params=n_params(kind, p),
                   lr=lr, wd=wd, steps=steps, batch=batch, mode=mode, seconds=sec / len(chunk))
        if copies == 2:
            b = O[9, i + 1]; tw = np.where(a == b, a, -1); ans.update(other=b, twin=tw)
            rec.update(twin_right=float((tw == qc).mean()), twin_wrong=float(((tw >= 0) & (tw != qc)).mean()), other_right=float((b == qc).mean()))
        if cycles == 2:
            a2 = O[19, i]; ans["later"] = a2; rec.update(later_right=float((a2 == qc).mean()), later_changed=float((a2 != a).mean()))
        cm.save(rec, ans)
        print(f"{kind} p={p} degree {d:5.1f} ({100*rec['share']:.2f}%) seed {s}: right {100*rec['right']:5.1f}% "
              + (f"| twins agree: right {100*rec['twin_right']:5.1f}% wrong {100*rec['twin_wrong']:.1f}% " if copies == 2 else "")
              + (f"| trained again: {100*rec['later_changed']:.1f}% of answers changed " if cycles == 2 else "") + f"| loss {rec['train_loss']:.3f}", flush=True)
