"""Can the jar be the memory part of a text-writing system?  Predictions: PREDICTIONS_memory_module.md

Uses the trained 128-player, 32-symbol memory jar (scale/K32_N128, seed 71). A writing system
would give the jar a word embedding (dense unit vector in R^32) instead of a one-hot symbol.
  Test 1  keep:    store 1,000 words, hold 1,000 noisy steps, compare with the stored templates
  Test 2  store:   decode each held word among K = 32 ... 50,000 words by nearest template
  Test 3  noise:   same, with read noise r (in units of each coordinate's spread)
  Test 4  lookup:  n = 4 (key, value) pairs; answer the value for a query key, with the jar's
                   linear readout vs a host that compares the query with each stored key
"""
import json
import math
import os

os.environ.setdefault("SYMBOLS", "32")
os.environ.setdefault("PLAYERS", "128")

import numpy as np
import torch

import memory_jar as mj
import recall_optout as ro
import recall_test as rt

torch.set_num_threads(4)
SEED, D, WORDS = 71, 1000, 50_000
THETA = torch.load(f"scale/K{rt.K}_N{ro.N}/jar_seed{SEED}.pt")
W_IN = ro.RecallTask(100, SEED).W_in
out = {}


def make_jar(G):
    return mj.MemoryJar([v.expand(G, ro.N) for v in ro.settings(THETA[None])], W_IN, seed=SEED)


def remember_input(E):
    h = torch.zeros(len(E), rt.DIM)
    h[:, :rt.K] = E
    h[:, rt.K] = 1.0                                   # the "remember" flag
    return h


gen = torch.Generator().manual_seed(0)
EMB = torch.randn(WORDS, rt.K, generator=gen)
EMB = EMB / EMB.norm(dim=1, keepdim=True)              # unit vectors, same size as a one-hot input
cell = make_jar(1).cell[0]
c = int(cell.sum())

# templates: what a memory cell holds after storing each word (3 * push of the remembered input)
with torch.no_grad():
    T = torch.cat([3 * make_jar(len(e))._push(remember_input(e))[:, cell].flatten(1)
                   for e in EMB.split(5000)])
print(f"{c} memory cells, {T.shape[1]} numbers per stored word, {WORDS} word templates", flush=True)

# ---- Test 1: store 1,000 words through the real jar, hold 1,000 noisy steps
n_test = 1000
idx = torch.randperm(WORDS, generator=gen)[:n_test]
jar = make_jar(n_test)
noise = torch.Generator().manual_seed(1)
with torch.no_grad():
    warm = remember_input(EMB[torch.randint(WORDS, (n_test,), generator=gen)])
    jar.step(warm)                                     # an earlier word, so cells are loaded
    for _ in range(20):
        h = torch.zeros(n_test, rt.DIM)
        h[:, ro.NOISE] = torch.randn(n_test, generator=noise)
        jar.step(h)
    jar.step(remember_input(EMB[idx]))                 # the word to keep
    for _ in range(D):
        h = torch.zeros(n_test, rt.DIM)
        h[:, ro.NOISE] = torch.randn(n_test, generator=noise)
        jar.step(h)
    held = jar.pos[:, cell].flatten(1).clone()
diff = (held - T[idx]).abs().max().item()
print(f"Test 1  held after {D} noisy steps vs stored template: max difference {diff:.2e}", flush=True)
out["test1_max_difference"] = diff

# ---- Tests 2 and 3: decode among K words, exact and noisy reads
mu, sd = T.mean(0), T.std(0) + 1e-12
Tz = (T - mu) / sd
Hz = (held - mu) / sd
rank = torch.linalg.matrix_rank(Tz[:5000]).item()
print(f"effective dimension of the stored words: {rank} (of {T.shape[1]})", flush=True)
out["effective_dimension"] = rank
rng = torch.Generator().manual_seed(2)
Q = lambda x: 0.5 * math.erfc(x / math.sqrt(2))
res = {}
for K in (32, 1000, 10_000, 50_000):
    for r in (0.0, 0.25, 0.5, 1.0, 1.5, 2.0):
        # candidates: the true word plus K - 1 others
        others = torch.randperm(WORDS, generator=rng)[:K - 1]
        To = Tz[others]
        To2 = (To ** 2).sum(1)
        ok = 0
        for i in range(0, n_test, 250):
            true = idx[i:i + 250]
            z = Hz[i:i + 250] + r * torch.randn(Hz[i:i + 250].shape, generator=rng)
            d_true = ((Tz[true] - z) ** 2).sum(1)
            d_oth = (z ** 2).sum(1, keepdim=True) - 2 * z @ To.T + To2[None]
            d_oth[others[None] == true[:, None]] = float("inf")          # the true word is not its own rival
            ok += (d_true < d_oth.min(1).values).sum().item()
        acc = ok / n_test
        bound = min(1.0, (K - 1) * Q(math.sqrt(rank / 2) / r)) if r > 0 else 0.0
        res[f"K{K}_r{r}"] = {"accuracy": acc, "predicted_error_bound": bound}
        print(f"Test {'2' if r == 0 else '3'}  words {K:6d}  read noise r={r:4.2f}: accuracy {100 * acc:6.2f}%   "
              f"(predicted error <= {100 * bound:.2g}%)", flush=True)
out["decode"] = res

# ---- Test 4: look up a value by its key (n pairs)
n, S = 4, 6000
V = 32                                                 # keys and values from the first 32 words
Tv = Tz[:V]
keys = torch.stack([torch.randperm(V, generator=rng)[:n] for _ in range(S)])
vals = torch.randint(V, (S, n), generator=rng)
q = torch.randint(n, (S,), generator=rng)
qk, target = keys[torch.arange(S), q], vals[torch.arange(S), q]
X = torch.cat([Tv[keys].flatten(1), Tv[vals].flatten(1), EMB[qk]], 1).double()
tr, te = slice(0, 5000), slice(5000, None)
Xb = torch.cat([X, torch.ones(S, 1, dtype=X.dtype)], 1)
Y = torch.eye(V, dtype=X.dtype)[target]
best = 0.0
for lam in (1e-3, 1e-1, 10.0, 1e3):
    W = torch.linalg.solve(Xb[tr].T @ Xb[tr] + lam * torch.eye(Xb.shape[1], dtype=X.dtype), Xb[tr].T @ Y[tr])
    best = max(best, ((Xb[te] @ W).argmax(1) == target[te]).double().mean().item())
# host lookup: compare the query's template with each stored key slot, read the matching value slot
qt = Tv[qk]
slot = ((Tv[keys] - qt[:, None]) ** 2).sum(-1).argmin(1)
read = Tv[vals][torch.arange(S), slot]
host = (((Tv[None] - read[:, None]) ** 2).sum(-1).argmin(1) == target)[te].double().mean().item()
print(f"Test 4  key -> value lookup, {n} pairs: jar + linear readout {100 * best:.1f}% "
      f"(chance {100 / V:.1f}%, one fixed slot {100 / n:.0f}%); host compares keys: {100 * host:.1f}%", flush=True)
out["lookup"] = {"pairs": n, "linear_readout": best, "host_lookup": host}
out["numbers_per_word"] = T.shape[1]
json.dump(out, open("memory_module_results.json", "w"), indent=1)
