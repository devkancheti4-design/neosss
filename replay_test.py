"""Replay law tests P1-P6 (targets: prompts/replay_law_prompt.md; protocol and predictions:
PREDICTIONS_replay.md). Pipeline: learn (rule law) -> replay (replay law) -> merge (merge law v2)."""
import gzip
import json

import numpy as np
import torch

import concept_jar as cj
import rule_jar as ru

torch.set_num_threads(4)
unit = lambda X: X / X.norm(dim=-1, keepdim=True)
M, NB, NR, PER = 64, 200, 5, 20
DEV, FRESH = (100, 101, 102), (200, 201, 202, 203, 204)
RHOS = (0.6, 0.65, 0.7, 0.75, 0.8)
TASKS = (("noise 50%", 0.5, False), ("noise 75%", 0.75, False), ("close rules", 0.1, True))
out = {}


def world(seed, close=False):
    g = torch.Generator().manual_seed(seed)
    A = unit(torch.randn(NB, M, generator=g))
    R = unit(torch.randn(NR, M, generator=g))
    if close:
        u = R[1] - (R[1] @ R[0]) * R[0]
        R[1] = 0.7 * R[0] + (0.51 ** 0.5) * unit(u)
    V = torch.cat([A, (A[:, None] + R[None]).reshape(-1, M)])
    cp = cj.ConceptPool(len(V) + 10, M, rho=0.9)
    for v in V:
        cp.present(v)
    C = cp.P[: int(cp.com.sum())]
    assert len(C) == len(V)
    return A, R, C


def ask(pool, A, ex, seed):
    rng = np.random.default_rng(seed)
    per = {k: [0, 0, 0] for k in range(NR)}                      # right, wrong, abstain
    for k in range(NR):
        mine = [e for e in ex if e[2] == k]
        for j in range(100, NB):
            x0, y0, _ = mine[rng.integers(len(mine))]
            a = pool.query(x0, y0, A[j])
            per[k][2 if a < 0 else (0 if a == NB + j * NR + k else 1)] += 1
    tot = [sum(p[i] for p in per.values()) / (100 * NR) for i in range(3)]
    return {"right": tot[0], "wrong": tot[1], "abstain": tot[2], "rule0_right": per[0][0] / 100, "rule1_right": per[1][0] / 100}


def apply_merges(owner, merges):
    to = {d: a for a, d in merges}
    def f(c):
        while c in to:
            c = to[c]
        return c
    return [f(c) for c in owner]


def pipeline(seed, noise, close, rho_r, protect=0):
    A, R, C = world(seed, close)
    rng = torch.Generator().manual_seed(seed + 1)
    pool = ru.RulePool(120, M, rho_r, 0.9, C)
    ex = [(A[j], A[j] + R[k] + noise * unit(torch.randn(M, generator=rng)), k)
          for k in range(NR) for j in range(PER * k, PER * k + PER)]
    owner = [None] * len(ex)
    for i in torch.randperm(len(ex), generator=rng).tolist():
        owner[i] = pool.learn(ex[i][0], ex[i][1])
    st = {"learn": {"cells": int(pool.com.sum()), **ask(pool, A, ex, seed + 2)}}
    snap = None
    if protect:
        prot = pool.com.nonzero().flatten()[:protect]
        pool.protect[prot] = True
        snap = (prot, pool.R[prot].clone(), pool.n[prot].clone(), pool.sq[prot].clone(),
                [i for i, o in enumerate(owner) if o in set(prot.tolist())])
    D = torch.stack([y - x for x, y, _ in ex])
    sweeps, conv, log = pool.replay(D, owner)
    st["replay"] = {"cells": int(pool.com.sum()), "sweeps": sweeps, "converged": conv, **ask(pool, A, ex, seed + 2)}
    merges = pool.consolidate_v2()
    final = apply_merges(owner, merges)
    st["merge"] = {"cells": int(pool.com.sum()), **ask(pool, A, ex, seed + 2)}
    st["close_rules_kept_apart"] = not ({final[i] for i, e in enumerate(ex) if e[2] == 0} &
                                        {final[i] for i, e in enumerate(ex) if e[2] == 1})
    if snap:
        prot, R0, n0, sq0, mine = snap
        st["protected_unchanged"] = (torch.equal(R0, pool.R[prot]) and torch.equal(n0, pool.n[prot])
                                     and torch.equal(sq0, pool.sq[prot]) and bool(pool.com[prot].all())
                                     and all(final[i] == owner[i] and owner[i] in set(prot.tolist()) for i in mine))
    return st


# ---------------------------------------------------------------- pick rho_r on development worlds
dev = {}
for rho in RHOS:
    rows = {name: [pipeline(s, nz, cl, rho)["merge"] for s in DEV] for name, nz, cl in TASKS}
    right = float(np.mean([r["right"] for rs in rows.values() for r in rs]))
    worst = max(float(np.mean([r["wrong"] for r in rs])) for rs in rows.values())
    dev[rho] = {"mean_right": right, "worst_wrong": worst}
    print(f"  dev rho_r {rho}: mean right {100 * right:.1f}%, worst task wrong {100 * worst:.1f}%", flush=True)
ok = [r for r in RHOS if dev[r]["worst_wrong"] <= 0.02]
rho_r = max(ok, key=lambda r: dev[r]["mean_right"]) if ok else max(RHOS, key=lambda r: dev[r]["mean_right"])
print(f"picked on development worlds: rho_r = {rho_r}", flush=True)
out["dev"] = {str(k): v for k, v in dev.items()}
out["rho_r"] = rho_r

# ---------------------------------------------------------------- fresh worlds, run once
for name, nz, cl in TASKS:
    runs = [pipeline(s, nz, cl, rho_r) for s in FRESH]
    mean = lambda stage, key: float(np.mean([r[stage][key] for r in runs]))
    res = {stage: {k: mean(stage, k) for k in ("cells", "right", "wrong", "abstain", "rule0_right", "rule1_right")}
           for stage in ("learn", "replay", "merge")}
    res["sweeps_max"] = max(r["replay"]["sweeps"] for r in runs)
    res["all_converged"] = all(r["replay"]["converged"] for r in runs)
    res["kept_apart_worlds"] = sum(r["close_rules_kept_apart"] for r in runs)
    out[f"fresh_{name}"] = res
    print(f"P1/P2 fresh {name:11s}: cells {res['learn']['cells']:.0f} -> {res['replay']['cells']:.0f} (replay) -> "
          f"{res['merge']['cells']:.0f} (merge);  right {100 * res['learn']['right']:.1f}% -> {100 * res['replay']['right']:.1f}% "
          f"-> {100 * res['merge']['right']:.1f}%, wrong {100 * res['merge']['wrong']:.1f}%, abstain {100 * res['merge']['abstain']:.1f}%"
          f";  sweeps <= {res['sweeps_max']}, converged {res['all_converged']}"
          + (f";  kept apart in {res['kept_apart_worlds']}/5 worlds, rule0 {100 * res['merge']['rule0_right']:.0f}% "
             f"rule1 {100 * res['merge']['rule1_right']:.0f}%" if cl else ""), flush=True)

p6 = pipeline(FRESH[0], 0.75, False, rho_r, protect=20)
out["P6_protected_unchanged"] = p6["protected_unchanged"]
print(f"P6 protected cells and their examples unchanged: {p6['protected_unchanged']}", flush=True)

# ---------------------------------------------------------------- real analogies: fresh split and old split
VOC, ASK = 30_000, 3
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


def make_split(seed):
    rng = np.random.default_rng(seed)
    split = {}
    for c, prs in cats.items():
        prs = [prs[i] for i in rng.permutation(len(prs))]
        n = len(prs)
        split[c] = {"train": prs[: n // 2], "val": prs[n // 2: n // 2 + n // 4], "test": prs[n // 2 + n // 4:]}
    train = [(x, y, c) for c, s in split.items() for x, y in s["train"]]

    def queries(part, qseed):
        r = np.random.default_rng(qseed)
        q = []
        for c, s in split.items():
            for a, b in s[part]:
                for k in r.choice(len(s["train"]), min(ASK, len(s["train"])), replace=False):
                    x0, y0 = s["train"][k]
                    q.append((c, x0, y0, a, b))
        return q
    return train, queries("val", 2), queries("test", 3)


def build(train, rho_r, stages):
    pool = ru.RulePool(600, V.shape[1], rho_r, 0.0, V)
    owner = [None] * len(train)
    for i in np.random.default_rng(1).permutation(len(train)):
        x, y, c = train[i]
        owner[i] = pool.learn(V[x], V[y])
    info = {"sweeps": 0, "converged": True}
    if "replay" in stages:
        D = torch.stack([V[y] - V[x] for x, y, _ in train])
        info["sweeps"], info["converged"], _ = pool.replay(D, owner)
    if "merge" in stages:
        owner = apply_merges(owner, pool.consolidate_v2())
    cells = {}
    for o, (_, _, c) in zip(owner, train):
        cells.setdefault(o, []).append(c)
    info["purity"] = sum(max(cs.count(c) for c in set(cs)) for cs in cells.values()) / len(train)
    return pool, info


def run(pool, qs, land):
    pool.rho_c = land
    r = [0, 0, 0]
    for c, x0, y0, a, b in qs:
        ans = pool.query(V[x0], V[y0], V[a], exclude=[a, x0, y0])
        r[2 if ans < 0 else (0 if ans == b else 1)] += 1
    return {"right": r[0] / len(qs), "wrong": r[1] / len(qs), "abstain": r[2] / len(qs)}


def cosadd(qs):
    ok = 0
    for c, x0, y0, a, b in qs:
        t = V[a] + V[y0] - V[x0]
        s = V @ (t / t.norm())
        s[[a, x0, y0]] = float("-inf")
        ok += int(s.argmax()) == b
    return ok / len(qs)


LANDS = (0.0, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9)
for split_name, seed in (("fresh split", 1), ("old split", 0)):
    train, val_q, test_q = make_split(seed)
    for method, stages in (("learn+replay+merge", ("replay", "merge")), ("learn only", ())):
        if split_name == "old split" and method == "learn only":
            continue
        grid = []
        for rho in (0.2, 0.3, 0.4, 0.5, 0.6):
            pool, info = build(train, rho, stages)
            for land in LANDS:
                grid.append({"rho_r": rho, "lands": land, **run(pool, val_q, land)})
        okg = [g for g in grid if g["wrong"] <= 0.02]
        picks = {"best effort": max(grid, key=lambda g: g["right"]), "careful": max(okg, key=lambda g: g["right"]) if okg else None}
        for name, g in picks.items():
            if g is None:
                print(f"P3 {split_name} {method} {name}: no setting qualified", flush=True)
                continue
            pool, info = build(train, g["rho_r"], stages)
            s = run(pool, test_q, g["lands"])
            out[f"P3_{split_name}_{method}_{name}"] = {"setting": g, "test": s, "cells": int(pool.com.sum()),
                                                        "confirmed": int((pool.n >= 3).sum()), **info}
            print(f"P3 {split_name:11s} {method:18s} {name:11s} (rho_r {g['rho_r']}, lands {g['lands']}): right "
                  f"{100 * s['right']:5.1f}%  wrong {100 * s['wrong']:5.1f}%  abstain {100 * s['abstain']:5.1f}%  | "
                  f"{int(pool.com.sum())} cells ({int((pool.n >= 3).sum())} confirmed), purity {100 * info['purity']:.0f}%, "
                  f"sweeps {info['sweeps']}, converged {info['converged']}", flush=True)
    out[f"P3_{split_name}_3CosAdd"] = cosadd(test_q)
    print(f"P3 {split_name:11s} 3CosAdd: right {100 * out[f'P3_{split_name}_3CosAdd']:.1f}%  "
          f"({len(train)} train pairs, {len(val_q)} val, {len(test_q)} test queries)", flush=True)
json.dump(out, open("replay_results.json", "w"), indent=1, default=str)
