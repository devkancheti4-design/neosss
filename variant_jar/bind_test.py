"""Test 4 again, with THE BIND LAW (variant_jar/prompts/bind_law_prompt.md; predictions variant_jar/predictions/PREDICTIONS_relabel_bind.md).
   SEED=0 python3 variant_jar/bind_test.py [control]      (SMOKE=1: tiny bug-check run)
Same stream as fragment_test.py (Fashion-MNIST quarters, 2 objects per window, a quarter missing with
probability 1/4, no labels). Before the relate law, the bind law runs for every link slot; macro-
concepts are built from BOUND links only. "control": every window's quarters come from 8 different
random objects (no real object), for K4.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # the main jar's modules
os.chdir(sys.path[0])                                                             # and its data

import json
import math
import time

import numpy as np
import torch
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

import concept_jar as cj
import fashion_data as fd
import variant_laws as le
import relate_jar as rj

SMOKE = os.environ.get("SMOKE") == "1"
SEED = int(os.environ.get("SEED", 0))
CONTROL = len(sys.argv) > 1 and sys.argv[1] == "control"
N_OBJ, CAP, RHO = (2000 if SMOKE else 20000), 1500, 0.6
torch.set_num_threads(2)
t0 = time.time()
log = lambda s: print(f"[bind s{SEED}{' control' if CONTROL else ''}] {s}  ({time.time() - t0:.0f}s)", flush=True)
(Xtr, ytr), _, (Xte, yte) = [(X.cpu().float().reshape(len(X), 28, 28), y.cpu()) for X, y in fd.load()]
if SMOKE:
    Xte, yte = Xte[:1000], yte[:1000]
q4 = lambda X: torch.stack([v.reshape(len(X), -1) for v in (X[:, :14, :14], X[:, :14, 14:], X[:, 14:, :14], X[:, 14:, 14:])], 1)
Qtr, Qte = q4(Xtr), q4(Xte)
mu = Qtr[:5000].reshape(-1, 196).mean(0)
Qtr, Qte = Qtr - mu, Qte - mu

rng = np.random.default_rng(SEED)
objs = rng.permutation(len(Xtr))[:N_OBJ]
pool = cj.ConceptPool(CAP, 196, RHO)
links = rj.Links(CAP, L=8, fade=50, fade_mode="own")
Ls = links.tgt.shape[1]
n_act = np.zeros(CAP)                         # windows in which each concept was active
N = 0
nij = np.zeros((CAP, Ls))                      # per slot: windows both ends active since the slot formed
base_i = np.zeros((CAP, Ls)); base_j = np.zeros((CAP, Ls)); base_N = np.zeros((CAP, Ls))
bound = np.zeros((CAP, Ls), dtype=bool)
frag_class = np.zeros((CAP, 10))
acts = np.zeros(4, dtype=int)


def reset_slot(i, k):
    j = int(links.tgt[i, k])
    nij[i, k] = 0
    base_i[i, k], base_j[i, k] = n_act[i], (n_act[j] if j >= 0 else 0)
    base_N[i, k] = N
    bound[i, k] = False


for w in range(0, N_OBJ, 2):
    if CONTROL:
        events = [(int(o), q) for o in rng.choice(len(Xtr), 8) for q in [int(rng.integers(4))] if rng.random() >= 0.25]
    else:
        events = [(int(o), q) for o in objs[w:w + 2] for q in range(4) if rng.random() >= 0.25]
    rng.shuffle(events)
    seq = []
    for o, q in events:
        x = Qtr[o, q]
        pool.present(x)
        idx = pool.com.nonzero().flatten()
        c = int(idx[torch.argmax(pool.U[idx] @ (x / (x.norm() + 1e-12)))])
        seq.append(c)
        frag_class[c, int(ytr[o])] += 1
    if len(seq) < 2:
        continue
    active = set(seq)
    N += 1
    for c in active:
        n_act[c] += 1
    # ---- THE BIND LAW, every slot, before the relate law
    tgt = links.tgt.numpy()
    for i in range(CAP):
        for k in range(Ls):
            j = int(tgt[i, k])
            if j < 0:
                continue
            if i in active and j in active:
                nij[i, k] += 1
            ni, nj, Ns = n_act[i] - base_i[i, k], n_act[j] - base_j[i, k], N - base_N[i, k]
            E = ni * nj / Ns if Ns > 0 else 0.0
            mature = ni >= 20
            beyond = nij[i, k] >= E + 3 * math.sqrt(E)
            below = mature and nij[i, k] <= E + math.sqrt(E) and not beyond
            bits = 1 | ((i in active) << 1) | ((j in active) << 2) | (int(nij[i, k] >= 3) << 3) | (int(beyond) << 4) \
                | (int(mature) << 5) | (int(bound[i, k]) << 6) | (int(below) << 7)
            a = int(le.BND[bits])
            acts[a] += 1
            if a == le.BIND:
                bound[i, k] = True
            elif a == le.DROP:
                links.tgt[i, k], links.w[i, k] = -1, 0.0
                bound[i, k] = False
                nij[i, k] = 0
    links.protect = torch.from_numpy(bound.copy())             # bound slots: the relate law HOLDs them
    before = links.tgt.clone()
    links.window(seq)
    for i, k in (links.tgt != before).nonzero().tolist():     # slots the relate law formed or replaced
        reset_slot(i, k)
    if (w // 2) % 2000 == 0:
        log(f"window {w // 2}: {int(pool.com.sum())} concepts, links {int((links.tgt >= 0).sum())}, bound {int(bound.sum())}")

n_links = int((links.tgt >= 0).sum())
res = {"seed": SEED, "control": CONTROL, "quarter_concepts": int(pool.com.sum()), "links": n_links, "bound_links": int(bound.sum()),
       "bound_share": float(bound.sum() / max(n_links, 1)), "acts_PASS_BIND_DROP_HOLD": acts.tolist()}
log(f"stream done: {res}")
if not CONTROL:
    parent = list(range(CAP))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for i, k in zip(*np.nonzero(bound)):
        parent[find(i)] = find(int(links.tgt[i, k]))
    macro = np.array([find(i) for i in range(CAP)])
    idx = pool.com.nonzero().flatten()
    Qn = Qte / (Qte.norm(dim=-1, keepdim=True) + 1e-12)
    Wte = idx[(Qn.reshape(-1, 196) @ pool.U[idx].T).argmax(1)].reshape(len(Qte), 4).numpy()
    y = yte.numpy()

    def vote(G):
        return np.array([np.unique(r, return_counts=True)[0][np.argmax(np.unique(r, return_counts=True)[1])] for r in G])

    def score(assign):
        return {"groups": int(len(np.unique(assign))),
                "purity": float(sum(np.bincount(y[assign == a]).max() for a in np.unique(assign)) / len(y)),
                "nmi": float(normalized_mutual_info_score(y, assign)), "ari": float(adjusted_rand_score(y, assign))}
    res["jar_bound_macro"] = score(vote(macro[Wte]))
    res["no_links_top_left"] = score(Wte[:, 0])
    cls = frag_class.argmax(1)
    cross = [int(cls[i] != cls[int(links.tgt[i, k])]) for i, k in zip(*np.nonzero(bound))]
    res["bound_links_joining_two_classes"] = float(np.mean(cross)) if cross else None
    ok = n = 0
    for i in range(len(y)):
        c = int(Wte[i, 0])
        ks = np.nonzero(bound[c])[0]
        if len(ks):
            j = int(links.tgt[c, ks[int(np.argmax(links.w[c, ks].numpy()))]])
            n += 1
            ok += int(cls[j] == y[i])
    res["completion_bound"] = {"followed": n, "same_class": ok / max(n, 1)}
    for k in ("jar_bound_macro", "no_links_top_left", "bound_links_joining_two_classes", "completion_bound"):
        log(f"{k}: {res[k]}")
if not SMOKE:
    json.dump(res, open(f"variant_jar/results/bind_results_s{SEED}{'_control' if CONTROL else ''}.json", "w"), indent=1)
log("done")
