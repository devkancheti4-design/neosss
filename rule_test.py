"""Rule law tests U1-U5 and a noise sweep (targets: prompts/rule_law_prompt.md;
predictions: PREDICTIONS_rule.md). Synthetic concept space, as the targets specify."""
import json
import itertools

import numpy as np
import torch

import concept_jar as cj
import relate_jar as rj
import rule_jar as ru

torch.set_num_threads(4)
M, NB, NR, PER = 64, 200, 5, 20
RHO_R, RHO_C = 0.8, 0.9
g = torch.Generator().manual_seed(0)
unit = lambda X: X / X.norm(dim=-1, keepdim=True)
A = unit(torch.randn(NB, M, generator=g))
R = unit(torch.randn(NR, M, generator=g))
PAIRS2 = list(itertools.combinations(range(NR), 2))
one = lambda j, k: NB + j * NR + k                                 # vocabulary index of a + r_k
two = lambda j, k, l: NB + NB * NR + j * len(PAIRS2) + PAIRS2.index(tuple(sorted((k, l))))
V = torch.cat([A, (A[:, None] + R[None]).reshape(-1, M),
               torch.stack([A + R[k] + R[l] for k, l in PAIRS2], 1).reshape(-1, M)])

# every vocabulary vector gets its own concept cell (concept law, unlabelled)
cpool = cj.ConceptPool(len(V) + 100, M, rho=RHO_C)
for v in V:
    cpool.present(v)
ncell = int(cpool.com.sum())
C = cpool.P[:ncell]
assert ncell == len(V) and bool(((unit(V) @ unit(C).T).argmax(1) == torch.arange(len(V))).all())
print(f"{len(V)} concepts, each its own concept cell", flush=True)

TRAIN = {k: list(range(PER * k, PER * k + PER)) for k in range(NR)}     # bases 0-99 in pairs
TEST = list(range(100, NB))                                             # bases 100-199, never in a pair


def train_pool(noise, seed=1, extra=()):
    rng = torch.Generator().manual_seed(seed)
    pool = ru.RulePool(100, M, RHO_R, RHO_C, C)
    ex = []
    for k, js in TRAIN.items():
        for j in js:
            y = A[j] + R[k] + noise * unit(torch.randn(M, generator=rng))
            ex.append((A[j], y, k))
    ex += list(extra)
    for i in torch.randperm(len(ex), generator=rng).tolist():
        pool.learn(ex[i][0], ex[i][1])
    ctx = {k: [(x, y) for x, y, kk in ex if kk == k] for k in range(NR)}
    return pool, ctx


def score(answers, targets):
    a, t = np.array(answers), np.array(targets)
    right, abst = (a == t).mean(), (a == -1).mean()
    return {"right": float(right), "wrong": float(1 - right - abst), "abstain": float(abst)}


def u1(noise=0.0, seed=1):
    pool, ctx = train_pool(noise, seed)
    rng = np.random.default_rng(seed)
    ans, tgt = [], []
    for k in range(NR):
        for j in TEST:
            x0, y0 = ctx[k][rng.integers(len(ctx[k]))]
            ans.append(pool.query(x0, y0, A[j]))
            tgt.append(one(j, k))
    s = score(ans, tgt)
    s.update(rule_cells=int(pool.com.sum()), support=sorted(pool.n[pool.com].int().tolist(), reverse=True)[:NR])
    return s, pool, ctx


out = {}
s, pool, ctx = u1(0.0)
out["U1"] = s
print(f"U1 unseen cues, 500 queries: right {100 * s['right']:.1f}%  wrong {100 * s['wrong']:.1f}%  abstain "
      f"{100 * s['abstain']:.1f}%   (rule cells {s['rule_cells']}, support {s['support']})", flush=True)

rng = np.random.default_rng(7)
ans = []
for _ in range(500):
    j0 = int(rng.integers(NB))
    other = int(rng.integers(NB, len(V)))
    while other in [one(j0, k) for k in range(NR)]:
        other = int(rng.integers(NB, len(V)))
    ans.append(pool.query(A[j0], V[other], A[TEST[int(rng.integers(len(TEST)))]]))
out["U2"] = {"abstain": float(np.mean(np.array(ans) == -1))}
print(f"U2 unlearned context, 500 queries: abstain {100 * out['U2']['abstain']:.1f}%", flush=True)

s, _, _ = u1(0.1)
out["U3"] = s
print(f"U3 noise 10%: right {100 * s['right']:.1f}%  wrong {100 * s['wrong']:.1f}%  abstain {100 * s['abstain']:.1f}%", flush=True)

# U4: 50 cues with an irregular partner under one rule, learned as direct pairs (relate law) and
# also shown to the rule law; specific memory is asked first, for the context it was taught in
exc = {}
rng = np.random.default_rng(11)
for j in TEST[:50]:
    k = j % NR
    partner = int(rng.integers(NB, len(V)))
    while partner == one(j, k):
        partner = int(rng.integers(NB, len(V)))
    exc[j] = (k, partner)
links = rj.Links(len(V), fade=50, fade_mode="own")
for _ in range(3):
    for j, (k, p) in exc.items():
        links.window([j, p])
extra = [(A[j], V[p], -1) for j, (k, p) in exc.items()]
pool4, ctx4 = train_pool(0.0, seed=1, extra=extra)
taught = {j: ctx4[k][0][1] - ctx4[k][0][0] for j, (k, p) in exc.items()}


def ask(j, k, x0, y0):
    if j in exc:
        d0, dt = y0 - x0, taught[j]
        if float(unit(d0) @ unit(dt)) >= RHO_R and links.follow(j) >= 0:
            return links.follow(j)                                    # specific beats general
    return pool4.query(x0, y0, A[j])


rng = np.random.default_rng(12)
own = [ask(j, k, *ctx4[k][int(rng.integers(PER))]) == p for j, (k, p) in exc.items()]
reg_ans, reg_tgt = [], []
for j in TEST:
    for k in range(NR):
        if j in exc and exc[j][0] == k:
            continue
        reg_ans.append(ask(j, k, *ctx4[k][int(rng.integers(PER))]))
        reg_tgt.append(one(j, k))
s = score(reg_ans, reg_tgt)
junk = int(pool4.com.sum()) - NR
out["U4"] = {"exceptions_own_partner": float(np.mean(own)), "regular": s, "one_example_rule_cells": junk,
             "max_support_of_extra_cells": int(pool4.n[pool4.com].sort(descending=True).values[NR:].max()) if junk else 0}
print(f"U4 exceptions answered with their own partner: {100 * np.mean(own):.1f}%; regular cues: right "
      f"{100 * s['right']:.1f}% wrong {100 * s['wrong']:.1f}%; extra one-example rule cells {junk} "
      f"(none confirmed: {out['U4']['max_support_of_extra_cells'] < 3})", flush=True)

rng = np.random.default_rng(13)
ans, tgt = [], []
orders = [(a, b) for a in range(NR) for b in range(NR) if a != b]
for _ in range(500):
    j = TEST[int(rng.integers(len(TEST)))]
    a, b = orders[int(rng.integers(len(orders)))]
    y1 = pool.query(*ctx[a][int(rng.integers(PER))], A[j])
    y2 = pool.query(*ctx[b][int(rng.integers(PER))], C[y1]) if y1 >= 0 else -1
    ans.append(y2)
    tgt.append(two(j, a, b))
out["U5"] = score(ans, tgt)
print(f"U5 two rules in a row, 500 queries: right {100 * out['U5']['right']:.1f}%  wrong "
      f"{100 * out['U5']['wrong']:.1f}%  abstain {100 * out['U5']['abstain']:.1f}%", flush=True)

out["sweep"] = {}
for f in (0.3, 0.5, 0.75, 1.0, 1.5):
    s, _, _ = u1(f)
    out["sweep"][str(f)] = s
    print(f"   sweep noise {int(100 * f):3d}%: right {100 * s['right']:5.1f}%  wrong {100 * s['wrong']:4.1f}%  "
          f"abstain {100 * s['abstain']:5.1f}%  (rule cells {s['rule_cells']})", flush=True)
json.dump(out, open("rule_results.json", "w"), indent=1)
