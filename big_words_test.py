"""Big word-relation tests B1 (BATS 3.0) and B2 (MSR) for the complete jar (predictions:
PREDICTIONS_big.md).   python3 big_words_test.py bats|msr
Words are concept cells (one each); relations are learned by the rule law, then replay and merge v2.
"""
import csv
import glob
import gzip
import json
import os
import sys
import time

import numpy as np
import torch

import rule_jar as ru

torch.set_num_threads(3)
DATA = sys.argv[1]
VOC, ASK = 100_000, 3
LANDS = (0.0, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9)
RHOS = (0.2, 0.3, 0.4, 0.5, 0.6)
t0 = time.time()
log = lambda s: print(f"[{DATA}] {s}  ({time.time() - t0:.0f}s)", flush=True)

words, vecs = [], []
with gzip.open("data/glove-wiki-gigaword-100.gz", "rt", encoding="utf8") as f:
    f.readline()
    for i, line in enumerate(f):
        if i >= VOC:
            break
        p = line.rstrip().split(" ")
        words.append(p[0])
        vecs.append(np.asarray(p[1:], np.float32))
V = torch.tensor(np.stack(vecs))
V = V / V.norm(dim=1, keepdim=True)
ix = {w: i for i, w in enumerate(words)}

cats, group = {}, {}
if DATA == "bats":
    for path in sorted(glob.glob("data/BATS_3.0/*/*.txt")):
        name = os.path.basename(path).split(" ")[0]
        group[name] = os.path.basename(os.path.dirname(path)).split("_", 1)[1]
        prs = []
        for line in open(path, encoding="utf8"):
            if "\t" not in line:
                continue
            a, bs = line.strip().lower().split("\t")
            ok = tuple(b for b in bs.split("/") if b in ix and b != a)
            if a in ix and ok:
                prs.append((ix[a], tuple(ix[b] for b in ok)))
        cats[name] = prs
else:
    seen = set()
    for row in csv.DictReader(open("data/msr.csv")):
        t = row["type"]
        group[t] = "msr"
        for a, b in ((row["word1"], row["word2"]), (row["word3"], row["target"])):
            a, b = a.lower(), b.lower()
            if a in ix and b in ix and a != b and (t, a, b) not in seen:
                seen.add((t, a, b))
                cats.setdefault(t, []).append((ix[a], (ix[b],)))
cats = {c: p for c, p in cats.items() if len(p) >= 8}
log(f"{len(cats)} categories, {sum(len(p) for p in cats.values())} pairs in vocabulary")

rng = np.random.default_rng(1)                                   # fresh split
split = {}
for c, prs in cats.items():
    prs = [prs[i] for i in rng.permutation(len(prs))]
    n = len(prs)
    split[c] = {"train": prs[: n // 2], "val": prs[n // 2: n // 2 + n // 4], "test": prs[n // 2 + n // 4:]}
train = [(a, bs[0], c) for c, s in split.items() for a, bs in s["train"]]


def queries(part, qseed):
    r = np.random.default_rng(qseed)
    q = []
    for c, s in split.items():
        for a, bs in s[part]:
            for k in r.choice(len(s["train"]), min(ASK, len(s["train"])), replace=False):
                x0, ys = s["train"][k]
                q.append((c, x0, ys[0], a, set(bs)))
    return q


val_q, test_q = queries("val", 2), queries("test", 3)
log(f"{len(train)} training pairs, {len(val_q)} validation and {len(test_q)} test queries")


def build(rho, full):
    pool = ru.RulePool(2000, V.shape[1], rho, 0.0, V)
    owner = [None] * len(train)
    for i in np.random.default_rng(1).permutation(len(train)):
        x, y, c = train[i]
        owner[i] = pool.learn(V[x], V[y])
    info = {"cells_learned": int(pool.com.sum())}
    if full:
        D = torch.stack([V[y] - V[x] for x, y, _ in train])
        info["sweeps"], info["converged"], _ = pool.replay(D, owner)
        info["cells_replayed"] = int(pool.com.sum())
        to = {d: a for a, d in pool.consolidate_v2()}
        def f(o):
            while o in to:
                o = to[o]
            return o
        owner = [f(o) for o in owner]
    cells = {}
    for o, (_, _, c) in zip(owner, train):
        cells.setdefault(o, []).append(c)
    info["cells"] = int(pool.com.sum())
    info["purity"] = sum(max(cs.count(c) for c in set(cs)) for cs in cells.values()) / len(train)
    return pool, info


def score(pool, qs):
    res = np.zeros((len(LANDS), 3))
    per = {}
    for c, x0, y0, a, ok in qs:
        ans = pool.query_multi(V[x0], V[y0], V[a], [a, x0, y0], LANDS)
        for t, an in enumerate(ans):
            k = 2 if an < 0 else (0 if an in ok else 1)
            res[t, k] += 1
            per.setdefault((group[c], t), np.zeros(3))[k] += 1
    return res / len(qs), per


def baselines(qs):
    mean = {c: torch.stack([V[bs[0]] - V[a] for a, bs in s["train"]]).mean(0) for c, s in split.items()}
    add, avg, per_add = 0, 0, {}
    for c, x0, y0, a, ok in qs:
        for name, t, excl in (("add", V[a] + V[y0] - V[x0], [a, x0, y0]), ("avg", V[a] + mean[c], [a])):
            s = V @ (t / t.norm())
            s[excl] = float("-inf")
            hit = int(s.argmax()) in ok
            if name == "add":
                add += hit
                per_add.setdefault(group[c], [0, 0])
                per_add[group[c]][0] += hit
                per_add[group[c]][1] += 1
            else:
                avg += hit
    return add / len(qs), avg / len(qs), {g: v[0] / v[1] for g, v in per_add.items()}


out = {"data": DATA, "categories": len(cats), "train_pairs": len(train), "val_queries": len(val_q), "test_queries": len(test_q)}
for method, full in (("jar: learn + replay + merge", True), ("jar: learn only", False)):
    grid = []
    for rho in RHOS:
        pool, info = build(rho, full)
        res, _ = score(pool, val_q)
        for t, land in enumerate(LANDS):
            grid.append({"rho_r": rho, "lands": land, "right": res[t, 0], "wrong": res[t, 1], "abstain": res[t, 2], **info})
        log(f"{method}: rho_r {rho} validated ({info['cells']} cells)")
    ok = [g for g in grid if g["wrong"] <= 0.02]
    picks = {"best effort": max(grid, key=lambda g: g["right"]), "careful": max(ok, key=lambda g: g["right"]) if ok else None}
    for name, g in picks.items():
        if g is None:
            log(f"{method} {name}: no setting qualified on validation")
            continue
        pool, info = build(g["rho_r"], full)
        res, per = score(pool, test_q)
        t = LANDS.index(g["lands"])
        by = {grp: {"right": v[0] / v.sum(), "wrong": v[1] / v.sum()} for (grp, tt), v in per.items() if tt == t}
        out[f"{method} | {name}"] = {"setting": {"rho_r": g["rho_r"], "lands": g["lands"]}, "right": res[t, 0],
                                      "wrong": res[t, 1], "abstain": res[t, 2], "by_group": by, **info}
        log(f"TEST {method} {name} (rho_r {g['rho_r']}, lands {g['lands']}): right {100 * res[t, 0]:.1f}%  wrong "
            f"{100 * res[t, 1]:.1f}%  abstain {100 * res[t, 2]:.1f}%  | {info['cells']} cells, purity {100 * info['purity']:.0f}%  | "
            + ", ".join(f"{k} {100 * v['right']:.0f}%" for k, v in sorted(by.items())))
add, avg, per_add = baselines(test_q)
out["3CosAdd"], out["3CosAvg_oracle"], out["3CosAdd_by_group"] = add, avg, per_add
log(f"TEST 3CosAdd: right {100 * add:.1f}%  | " + ", ".join(f"{k} {100 * v:.0f}%" for k, v in sorted(per_add.items())))
log(f"TEST 3CosAvg (category given, oracle): right {100 * avg:.1f}%")
json.dump(out, open(f"big_{DATA}_results.json", "w"), indent=1, default=str)
