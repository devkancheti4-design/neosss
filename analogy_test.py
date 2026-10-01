"""The rule law on real data: word analogies (predictions: PREDICTIONS_analogy.md).

GloVe 100-d vectors (30,000 most frequent words, unit length), Google analogy set (14 categories).
Every word is its own concept cell. Each category's distinct pairs are split 50% train / 25%
validation / 25% test; the jar learns rules from all training pairs mixed together, never told
the category. Each val/test pair (a, b) is asked 3 times with different training pairs of its
category as context. Cue and context words are excluded from answers (standard). Settings are
picked on validation ("careful": most right with <= 2% wrong; "best effort": most right), then
the test is run once. Baselines: 3CosAdd (one context pair) and 3CosAvg (mean offset of the
category's training pairs, given the category: an oracle).
"""
import gzip
import json

import numpy as np
import torch

import rule_jar as ru

torch.set_num_threads(4)
VOC, ASK = 30_000, 3
RHO_R, LANDS = (0.2, 0.3, 0.4, 0.5, 0.6), (0.0, 0.5, 0.6, 0.7)
SEMANTIC = {"capital-common-countries", "capital-world", "currency", "city-in-state", "family"}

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

cats, cur, seen = {}, None, set()
for line in open("data/questions-words.txt"):
    if line.startswith(":"):
        cur = line[1:].strip()
        cats[cur] = []
        continue
    a, b, c, d = line.lower().split()
    for pr in ((a, b), (c, d)):
        if pr[0] in ix and pr[1] in ix and pr not in seen:
            seen.add(pr)
            cats[cur].append((ix[pr[0]], ix[pr[1]]))
split = {}
rng = np.random.default_rng(0)
for c, prs in cats.items():
    prs = [prs[i] for i in rng.permutation(len(prs))]
    n = len(prs)
    split[c] = {"train": prs[: n // 2], "val": prs[n // 2: n // 2 + n // 4], "test": prs[n // 2 + n // 4:]}
print("pairs per category (train/val/test): " + ", ".join(
    f"{c} {len(s['train'])}/{len(s['val'])}/{len(s['test'])}" for c, s in split.items()), flush=True)

train = [(x, y, c) for c, s in split.items() for x, y in s["train"]]


def queries(part, seed):
    r = np.random.default_rng(seed)
    out = []
    for c, s in split.items():
        for a, b in s[part]:
            for k in r.choice(len(s["train"]), min(ASK, len(s["train"])), replace=False):
                x0, y0 = s["train"][k]
                out.append((c, x0, y0, a, b))
    return out


def build(rho_r, land):
    pool = ru.RulePool(600, V.shape[1], rho_r, land, V)
    took = []
    for i in np.random.default_rng(1).permutation(len(train)):
        x, y, c = train[i]
        took.append((pool.learn(V[x], V[y]), c))
    return pool, took


def run_jar(pool, qs):
    res = {"right": 0, "wrong": 0, "abstain": 0}
    by = {}
    for c, x0, y0, a, b in qs:
        ans = pool.query(V[x0], V[y0], V[a], exclude=[a, x0, y0])
        k = "abstain" if ans < 0 else ("right" if ans == b else "wrong")
        res[k] += 1
        t = by.setdefault("semantic" if c in SEMANTIC else "syntactic", {"right": 0, "wrong": 0, "abstain": 0})
        t[k] += 1
    n = len(qs)
    return {k: v / n for k, v in res.items()}, {g: {k: v / sum(t.values()) for k, v in t.items()} for g, t in by.items()}


def baselines(qs):
    mean = {c: torch.stack([V[y] - V[x] for x, y in s["train"]]).mean(0) for c, s in split.items()}
    add = avg = 0
    for c, x0, y0, a, b in qs:
        for name, t, excl in (("add", V[a] + V[y0] - V[x0], [a, x0, y0]), ("avg", V[a] + mean[c], [a])):
            s = V @ (t / t.norm())
            s[excl] = float("-inf")
            ok = int(s.argmax()) == b
            add, avg = (add + ok, avg) if name == "add" else (add, avg + ok)
    return add / len(qs), avg / len(qs)


val_q, test_q = queries("val", 2), queries("test", 3)
print(f"{len(train)} training pairs, {len(val_q)} validation queries, {len(test_q)} test queries", flush=True)
grid = []
for rho_r in RHO_R:
    for land in LANDS:
        pool, took = build(rho_r, land)
        s, _ = run_jar(pool, val_q)
        grid.append({"rho_r": rho_r, "lands": land, **s, "rule_cells": int(pool.com.sum()),
                     "confirmed": int((pool.n >= 3).sum())})
        print(f"  val rho_r {rho_r} lands {land}: right {100 * s['right']:5.1f}%  wrong {100 * s['wrong']:5.1f}%  "
              f"abstain {100 * s['abstain']:5.1f}%  (rule cells {grid[-1]['rule_cells']}, confirmed {grid[-1]['confirmed']})", flush=True)
ok = [g for g in grid if g["wrong"] <= 0.02]
best = max(grid, key=lambda g: g["right"])
out = {"grid_val": grid}
if ok:
    careful = max(ok, key=lambda g: g["right"])
else:
    print("pre-registered grid: NO setting reaches <= 2% wrong on validation "
          f"(lowest {100 * min(g['wrong'] for g in grid):.1f}%)", flush=True)
    # follow-up, decided after the pre-registered grid failed: stricter landing, validation only
    ext = []
    for rho_r in (0.4, 0.5, 0.6, 0.7):
        for land in (0.75, 0.8, 0.85, 0.9):
            pool, took = build(rho_r, land)
            s, _ = run_jar(pool, val_q)
            ext.append({"rho_r": rho_r, "lands": land, **s, "rule_cells": int(pool.com.sum()),
                        "confirmed": int((pool.n >= 3).sum())})
            print(f"  follow-up val rho_r {rho_r} lands {land}: right {100 * s['right']:5.1f}%  wrong "
                  f"{100 * s['wrong']:5.1f}%  abstain {100 * s['abstain']:5.1f}%", flush=True)
    out["grid_val_followup"] = ext
    ok = [g for g in ext if g["wrong"] <= 0.02]
    careful = max(ok, key=lambda g: g["right"]) if ok else None
out["picked"] = {"careful": careful, "best_effort": best}
add_v, avg_v = baselines(val_q)
add_t, avg_t = baselines(test_q)
print(f"validation baselines: 3CosAdd {100 * add_v:.1f}%  3CosAvg (oracle category) {100 * avg_v:.1f}%", flush=True)
print(f"\nTEST ({len(test_q)} queries), settings picked on validation:", flush=True)
for name, g in (("careful", careful), ("best effort", best)):
    if g is None:
        print(f"  jar {name}: no setting qualified on validation", flush=True)
        continue
    pool, took = build(g["rho_r"], g["lands"])
    s, by = run_jar(pool, test_q)
    cells = {}
    for cell, c in took:
        cells.setdefault(cell, []).append(c)
    pure = sum(max(cs.count(c) for c in set(cs)) for cs in cells.values()) / len(took)
    out[name] = {"overall": s, "by_type": by, "rule_cells": int(pool.com.sum()),
                 "confirmed": int((pool.n >= 3).sum()), "category_purity": pure}
    print(f"  jar {name:11s} (rho_r {g['rho_r']}, lands {g['lands']}): right {100 * s['right']:5.1f}%  wrong "
          f"{100 * s['wrong']:5.1f}%  abstain {100 * s['abstain']:5.1f}%   | semantic right {100 * by['semantic']['right']:.1f}% "
          f"wrong {100 * by['semantic']['wrong']:.1f}%, syntactic right {100 * by['syntactic']['right']:.1f}% wrong "
          f"{100 * by['syntactic']['wrong']:.1f}% | {out[name]['rule_cells']} rule cells ({out[name]['confirmed']} confirmed), "
          f"category purity {100 * pure:.0f}%", flush=True)
out["baselines_test"] = {"3CosAdd": add_t, "3CosAvg_oracle": avg_t}
print(f"  3CosAdd (one pair):          right {100 * add_t:5.1f}%  (always answers)", flush=True)
print(f"  3CosAvg (oracle category):   right {100 * avg_t:5.1f}%  (always answers)", flush=True)
json.dump(out, open("analogy_results.json", "w"), indent=1)
