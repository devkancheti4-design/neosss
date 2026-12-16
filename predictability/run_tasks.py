"""Track B.   python3 run_tasks.py <learner: jar|net|phase|big> <tasks> <shares> <seeds> [lr wd steps batch]   (resumable)"""
import json
import os
import sys
import time

import numpy as np

import common as cm
from tasks import split
sys.path.insert(0, cm.HERE + "/..")
kind = sys.argv[1]; tasks = sys.argv[2].split(","); shares = [float(x) for x in sys.argv[3].split(",")]; seeds = [int(x) for x in sys.argv[4].split(",")]
path = os.path.join(cm.RES, "tasks.jsonl")
have = {(r["learner"], r["task"], r["share"], r["seed"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()


def put(rec, ans):
    np.savez_compressed(os.path.join(cm.RES, "answers", f"B_{rec['learner']}_{rec['task']}_{rec['share']:g}_s{rec['seed']}.npz"), **ans)
    with open(path, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(" ".join(f"{k}={100*v:.1f}%" if k in ("right", "wrong", "twin_right", "twin_wrong", "later_changed") else f"{k}={v}" for k, v in rec.items()
                   if k in ("learner", "task", "share", "seed", "right", "wrong", "twin_right", "twin_wrong", "later_changed", "train_loss", "locked")), flush=True)


for task in tasks:
    if kind == "jar":
        from combination_jar import RelJar
        for share in shares:
            for seed in seeds:
                if (kind, task, share, seed) in have:
                    continue
                (a, b, c), (qa, qb, qc), (nA, nB, nC) = split(task, share, seed); S = nA + nB + nC; t0 = time.time()
                P, W, Q = np.stack([a, b + nA], 1), c + nA + nB, np.stack([qa, qb + nA], 1); wh = np.arange(nA + nB, S); outs, lk = [], []
                for s in (seed, seed + 7919):
                    J = RelJar(S, 16, s, law_version=4); J.reduced_len, J.stop_when_locked, J.fast_search = "median", True, True
                    J.consolidate(P, W, max_rounds=3000); o = J.answer(Q, wh); outs.append(np.where(o >= 0, o - nA - nB, -1)); lk.append(round(float(J.locked.mean()), 3))
                tw = np.where(outs[0] == outs[1], outs[0], -1)
                put(dict(learner=kind, task=task, share=share, seed=seed, right=float((tw == qc).mean()), wrong=float(((tw >= 0) & (tw != qc)).mean()),
                         one_wrong=float(((outs[0] >= 0) & (outs[0] != qc)).mean()), locked=lk, params=32 * S, seconds=time.time() - t0), dict(twin=tw, one=outs[0], other=outs[1]))
        continue
    from nets import params_sep, train
    lr, wd, steps, batch = float(sys.argv[5]), float(sys.argv[6]), int(sys.argv[7]), int(sys.argv[8])
    todo = [(x, s) for x in shares for s in seeds if (kind, task, x, s) not in have]
    if not todo:
        continue
    runs = []
    for share, seed in todo:
        (a, b, c), (qa, qb, qc), (nA, nB, nC) = split(task, share, seed)
        runs += [dict(seed=x, A=a, B=b + nA, C=c, lr=lr, wd=wd, Qa=qa, Qb=qb + nA, Qc=qc) for x in (seed, seed + 7919)]
    O, Ls, sec = train(kind, 0, runs, 2 * steps, batch, every=steps // 10, sep=(nA + nB, nC))
    for i, (share, seed) in enumerate(todo):
        qc = runs[2 * i]["Qc"]; a, b, a2 = O[9, 2 * i], O[9, 2 * i + 1], O[19, 2 * i]; tw = np.where(a == b, a, -1)
        put(dict(learner=kind, task=task, share=share, seed=seed, right=float((a == qc).mean()), wrong=float((a != qc).mean()), twin_right=float((tw == qc).mean()),
                 twin_wrong=float(((tw >= 0) & (tw != qc)).mean()), later_changed=float((a2 != a).mean()), later_right=float((a2 == qc).mean()), train_loss=round(float(Ls[9, 2 * i]), 4),
                 params=params_sep(kind, nA + nB, nC), lr=lr, wd=wd, steps=steps, batch=batch, seconds=sec / len(todo)), dict(twin=tw, one=a, other=b, later=a2))
