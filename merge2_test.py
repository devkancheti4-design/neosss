"""Merge law v2 tests N1-N4 (targets: prompts/merge_law_v2_prompt.md; predictions: PREDICTIONS_merge2.md).
Same tests and data as merge_test.py (v1), with consolidation by the merge law v2.
"""
import gzip
import json

import numpy as np
import torch

import concept_jar as cj
import rule_jar as ru

torch.set_num_threads(4)
unit = lambda X: X / X.norm(dim=-1, keepdim=True)
M, NB, NR, PER = 64, 200, 5, 20
out = {}


# ------------------------------------------------------------------ synthetic worlds (as rule_test.py)
def world(close=False):
    g = torch.Generator().manual_seed(0)
    A = unit(torch.randn(NB, M, generator=g))
    R = unit(torch.randn(NR, M, generator=g))
    if close:                                            # M3: rule 1 at cosine 0.7 to rule 0
        u = R[1] - (R[1] @ R[0]) * R[0]
        R[1] = 0.7 * R[0] + (0.51 ** 0.5) * unit(u)
    V = torch.cat([A, (A[:, None] + R[None]).reshape(-1, M)])
    pool = cj.ConceptPool(len(V) + 10, M, rho=0.9)
    for v in V:
        pool.present(v)
    C = pool.P[: int(pool.com.sum())]
    assert len(C) == len(V)
    return A, R, C


def learn_synth(A, R, C, noise, cap=120, seed=1):
    rng = torch.Generator().manual_seed(seed)
    pool = ru.RulePool(cap, M, 0.8, 0.9, C)
    ex = [(A[j], A[j] + R[k] + noise * unit(torch.randn(M, generator=rng)), k)
          for k in range(NR) for j in range(PER * k, PER * k + PER)]
    took = [None] * len(ex)
    for i in torch.randperm(len(ex), generator=rng).tolist():
        took[i] = pool.learn(ex[i][0], ex[i][1])
    return pool, ex, took


def ask_synth(pool, A, ex, seed=2):
    rng = np.random.default_rng(seed)
    per = {k: {"right": 0, "wrong": 0, "abstain": 0} for k in range(NR)}
    for k in range(NR):
        mine = [e for e in ex if e[2] == k]
        for j in range(100, NB):
            x0, y0, _ = mine[rng.integers(len(mine))]
            a = pool.query(x0, y0, A[j])
            per[k]["abstain" if a < 0 else ("right" if a == NB + j * NR + k else "wrong")] += 1
    tot = {key: sum(p[key] for p in per.values()) / (100 * NR) for key in ("right", "wrong", "abstain")}
    return tot, {k: {key: v / 100 for key, v in p.items()} for k, p in per.items()}


def final_cell(took, merges):
    to = {}
    for a, d in merges:
        to[d] = a
    def f(c):
        while c in to:
            c = to[c]
        return c
    return [f(c) for c in took]


for mode in (__import__("os").environ.get("MERGE2_MODE", "v2"),):
    A, R, C = world()
    pool, ex, took = learn_synth(A, R, C, noise=0.75)
    before_cells = int(pool.com.sum())
    before, _ = ask_synth(pool, A, ex)
    merges = pool.consolidate_v2(singleton="robust" if mode == "v2-robust" else "cos")
    after, _ = ask_synth(pool, A, ex)
    out[f"N1_{mode}"] = {"cells_before": before_cells, "before": before, "cells_after": int(pool.com.sum()), "after": after}
    print(f"N1 [{mode}] noise 75%: cells {before_cells} -> {int(pool.com.sum())};  right {100 * before['right']:.1f}% -> "
          f"{100 * after['right']:.1f}%, wrong {100 * after['wrong']:.1f}%, abstain {100 * after['abstain']:.1f}%  "
          f"(targets <= 10 cells, >= 70% right, <= 2% wrong)", flush=True)

    # M4: protect 20 fragmented cells, consolidate, check them bit for bit
    pool, ex, took = learn_synth(A, R, C, noise=0.75)
    prot = pool.com.nonzero().flatten()[:20]
    pool.protect[prot] = True
    snap = (pool.R[prot].clone(), pool.n[prot].clone(), pool.com[prot].clone(), pool.sq[prot].clone())
    pool.consolidate_v2(singleton="robust" if mode == "v2-robust" else "cos")
    same = all(torch.equal(a, b) for a, b in zip(snap, (pool.R[prot], pool.n[prot], pool.com[prot], pool.sq[prot])))
    out[f"N4_{mode}"] = {"protected_unchanged": same}
    print(f"N4 [{mode}] 20 protected cells bit-for-bit unchanged: {same}", flush=True)

    A, R, C = world(close=True)
    pool, ex, took = learn_synth(A, R, C, noise=0.1)
    merges = pool.consolidate_v2(singleton="robust" if mode == "v2-robust" else "cos")
    fc = final_cell(took, merges)
    cell_of = {k: {fc[i] for i, e in enumerate(ex) if e[2] == k} for k in range(NR)}
    merged01 = bool(cell_of[0] & cell_of[1])
    tot, per = ask_synth(pool, A, ex)
    out[f"N2_{mode}"] = {"rules_0_1_merged": merged01, "overall": tot, "per_rule": per, "cells": int(pool.com.sum())}
    print(f"N2 [{mode}] close rules (cos 0.7) merged: {merged01};  rule 0 right {100 * per[0]['right']:.0f}% "
          f"wrong {100 * per[0]['wrong']:.0f}%, rule 1 right {100 * per[1]['right']:.0f}% wrong {100 * per[1]['wrong']:.0f}%, "
          f"all rules right {100 * tot['right']:.1f}%  (target: kept apart, each >= 95%)", flush=True)


# ------------------------------------------------------------------ M1: real analogies (as analogy_test.py)
VOC, ASK = 30_000, 3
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
V = unit(torch.tensor(np.stack(vecs)))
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
train = [(x, y, c) for c, s in split.items() for x, y in s["train"]]


def queries(part, seed):
    r = np.random.default_rng(seed)
    q = []
    for c, s in split.items():
        for a, b in s[part]:
            for k in r.choice(len(s["train"]), min(ASK, len(s["train"])), replace=False):
                x0, y0 = s["train"][k]
                q.append((c, x0, y0, a, b))
    return q


val_q, test_q = queries("val", 2), queries("test", 3)
assert (len(train), len(val_q), len(test_q)) == (231, 336, 384), "split differs from analogy_test.py"


def build(rho_r, rho_m, mode):
    pool = ru.RulePool(600, V.shape[1], rho_r, 0.0, V)
    took = []
    for i in np.random.default_rng(1).permutation(len(train)):
        x, y, c = train[i]
        took.append((pool.learn(V[x], V[y]), c))
    merges = pool.consolidate_v2(singleton="robust" if mode == "v2-robust" else "cos")
    fc = final_cell([t for t, _ in took], merges)
    cells = {}
    for cell, (_, c) in zip(fc, took):
        cells.setdefault(cell, []).append(c)
    purity = sum(max(cs.count(c) for c in set(cs)) for cs in cells.values()) / len(took)
    return pool, purity


def run(pool, qs, land):
    pool.rho_c = land
    r = {"right": 0, "wrong": 0, "abstain": 0}
    for c, x0, y0, a, b in qs:
        ans = pool.query(V[x0], V[y0], V[a], exclude=[a, x0, y0])
        r["abstain" if ans < 0 else ("right" if ans == b else "wrong")] += 1
    return {k: v / len(qs) for k, v in r.items()}


LANDS = (0.0, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9)
for mode in (__import__("os").environ.get("MERGE2_MODE", "v2"),):
    grid = []
    for rho_r in (0.2, 0.3, 0.4, 0.5, 0.6):
        for rho_m in (None,):
            pool, purity = build(rho_r, rho_m, mode)
            for land in LANDS:
                grid.append({"rho_r": rho_r, "rho_m": rho_m, "lands": land, **run(pool, val_q, land),
                             "cells": int(pool.com.sum()), "purity": purity})
        print(f"  [{mode}] validation grid done for rho_r {rho_r}", flush=True)
    ok = [g for g in grid if g["wrong"] <= 0.02]
    picks = {"best effort": max(grid, key=lambda g: g["right"]),
             "careful": max(ok, key=lambda g: g["right"]) if ok else None}
    res = {"grid_val": grid}
    for name, g in picks.items():
        if g is None:
            print(f"N3 [{mode}] {name}: no setting qualified on validation", flush=True)
            continue
        pool, purity = build(g["rho_r"], g["rho_m"], mode)
        s = run(pool, test_q, g["lands"])
        res[name] = {"setting": {k: g[k] for k in ("rho_r", "rho_m", "lands")}, "test": s,
                     "cells": int(pool.com.sum()), "confirmed": int((pool.n >= 3).sum()), "purity": purity}
        print(f"N3 [{mode}] {name:11s} (rho_r {g['rho_r']}, rho_m {g['rho_m']}, lands {g['lands']}): right "
              f"{100 * s['right']:.1f}%  wrong {100 * s['wrong']:.1f}%  abstain {100 * s['abstain']:.1f}%  | "
              f"{res[name]['cells']} rule cells ({res[name]['confirmed']} confirmed), purity {100 * purity:.0f}%", flush=True)
    out[f"N3_{mode}"] = res
print("references: no merging 65.4% / 19.8%, 48 cells, purity 92%, careful 31.0% / 1.3%; merge v1 (cos) 70.6% / 15.9%, "
      "41 cells, purity 81%, careful 30.7% / 2.3%; targets best >= 72% / <= 16%, purity >= 88%, <= 30 cells; "
      "careful >= 35% / <= 2%", flush=True)
json.dump(out, open(f"merge2_results_{mode}.json" if mode != "v2" else "merge2_results.json", "w"), indent=1)
