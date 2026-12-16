"""Dev seed 199: settings of the nets on track B.  python3 dev_tasks.py <kinds> <tasks> <shares> <steps> <batch>"""
import sys
import numpy as np
from nets import shape_sep, train
from tasks import split
GRID = {"net": [(l, w) for l in (1e-2, 3e-2) for w in (0.1, 0.3, 1.0)], "big": [(l, w) for l in (1e-3, 3e-3, 1e-2) for w in (0.3, 1.0, 3.0)], "phase": [(1e-1, 0.0), (3e-1, 0.0), (1.0, 0.0)]}
kinds, tasks, shares = sys.argv[1].split(","), sys.argv[2].split(","), [float(x) for x in sys.argv[3].split(",")]; steps, batch = int(sys.argv[4]), int(sys.argv[5])
for kind in kinds:
    for task in tasks:
        runs, tags = [], []
        for x in shares:
            (a, b, c), (qa, qb, qc), (nA, nB, nC) = split(task, x, 199)
            for lr, wd in GRID[kind]:
                runs.append(dict(seed=199, A=a, B=b + nA, C=c, lr=lr, wd=wd, Qa=qa, Qb=qb + nA, Qc=qc)); tags.append((x, lr, wd))
        O, Ls, sec = train(kind, 0, runs, steps, batch, every=steps // 10, sep=(nA + nB, nC), cycle=steps)
        acc = (O[-1] == np.stack([r["Qc"] for r in runs])).mean(1)
        print(f"{kind} {task} ({sec:.0f}s): " + " | ".join(f"{x:g} lr{lr:g} wd{wd:g} {100*v:.0f}%" for (x, lr, wd), v in zip(tags, acc)), flush=True)
