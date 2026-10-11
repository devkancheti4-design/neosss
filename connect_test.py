"""How the jar's cells connect: who catches whom, with and without lookahead (predictions: PREDICTIONS_nolead.md).
   LEAD=3 python3 connect_test.py replicate_mem          (original jars, run with their lookahead)
   LEAD=0 python3 connect_test.py replicate_mem_nolead   (jars trained and run without lookahead)
For each trained jar (seeds 21-30): 100 games of a delay-100 recall episode; every catch (the free
player changes) is a connection catcher -> caught. Reported per jar: catches per 1,000 steps per game,
distinct catcher -> caught pairs, players ever in a catch, longest time one player stayed free.
"""
import json
import os
import sys

import numpy as np
import torch

os.environ.setdefault("JAR", "memory")
import memory_jar as mj  # noqa: E402
import recall_optout as ro  # noqa: E402
import recall_test as rt  # noqa: E402

FOLDER = sys.argv[1]
SEEDS, GAMES, D = range(21, 31), 100, 100
torch.set_num_threads(2)
rows = []
for seed in SEEDS:
    theta = torch.load(f"{FOLDER}/jar_seed{seed}.pt")
    X, y = rt.make_episodes(GAMES, D, seed=10 ** 7 + 1000 * seed + D + 1)
    s = [v.expand(GAMES, ro.N) for v in ro.settings(theta[None])]
    jar = mj.MemoryJar(s, ro.RecallTask(D, seed).W_in, seed=seed)
    X = torch.from_numpy(X)
    pairs, catches, involved = set(), 0, set()
    since = torch.zeros(GAMES)
    longest = 0.0
    with torch.no_grad():
        for t in range(X.shape[1]):
            before = jar.it.clone()
            jar.step(X[:, t])
            changed = jar.it != before
            catches += int(changed.sum())
            for g in changed.nonzero().flatten().tolist():
                a, b = int(jar.it[g]), int(before[g])                  # a caught b
                pairs.add((a, b))
                involved.update((a, b))
            since = torch.where(changed, torch.zeros_like(since), since + 1)
            longest = max(longest, float(since.max()))
    steps = GAMES * X.shape[1]
    rows.append({"seed": seed, "catches_per_1000_steps": 1000 * catches / steps, "distinct_pairs": len(pairs),
                 "players_in_a_catch": len(involved), "longest_free_steps": longest})
    print(f"seed {seed}: catches per 1,000 steps {rows[-1]['catches_per_1000_steps']:.1f}, distinct pairs {len(pairs)}, "
          f"players in a catch {len(involved)} of {ro.N}, longest free {longest:.0f} steps", flush=True)
summary = {k: float(np.mean([r[k] for r in rows])) for k in rows[0] if k != "seed"}
print("mean:", {k: round(v, 2) for k, v in summary.items()})
json.dump({"folder": FOLDER, "lead": float(os.environ.get("LEAD", "3.0")), "rows": rows, "mean": summary},
          open(f"connect_{os.path.basename(FOLDER.rstrip('/'))}_lead{os.environ.get('LEAD', '3')}.json", "w"), indent=1)
