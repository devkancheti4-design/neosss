"""Test 4, fragmented input (predictions: PREDICTIONS_jar_tests.md).   python3 fragment_test.py
Fashion-MNIST objects shown ONLY as quarters (14x14: top-left, top-right, bottom-left, bottom-right),
never whole, no labels. The stream: windows of 2 objects whose quarters arrive shuffled together, each
quarter missing with probability 1/4 (gaps). The jar: concept cells (concept law, unsupervised) on the
quarters; the relate law links concepts active in the same window; macro-concepts = groups of strongly
linked concepts. Labels are used ONLY to score.
"""
import json
import os
import time

import numpy as np
import torch
from sklearn.cluster import SpectralClustering
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

import concept_jar as cj
import fashion_data as fd
import relate_jar as rj

SMOKE = os.environ.get("SMOKE") == "1"
N_OBJ, CAP, RHO = (2000 if SMOKE else 20000), 1500, 0.6
torch.set_num_threads(2)
t0 = time.time()
log = lambda s: print(f"[fragment] {s}  ({time.time() - t0:.0f}s)", flush=True)
(Xtr, ytr), _, (Xte, yte) = [(X.cpu().float().reshape(len(X), 28, 28), y.cpu()) for X, y in fd.load()]
if SMOKE:
    Xte, yte = Xte[:1000], yte[:1000]


def quarters(X):
    q = [X[:, :14, :14], X[:, :14, 14:], X[:, 14:, :14], X[:, 14:, 14:]]
    return torch.stack([v.reshape(len(X), -1) for v in q], 1)          # (N, 4, 196)


Qtr, Qte = quarters(Xtr), quarters(Xte)
mu = Qtr[:5000].reshape(-1, 196).mean(0)                                # label-free centring
Qtr, Qte = Qtr - mu, Qte - mu

rng = np.random.default_rng(0)
objs = rng.permutation(len(Xtr))[:N_OBJ]
pool = cj.ConceptPool(CAP, 196, RHO)
links = rj.Links(CAP, L=8, fade=50, fade_mode="own")
co = np.zeros((CAP, CAP))
frag_class = np.zeros((CAP, 10))
for w in range(0, N_OBJ, 2):
    events = [(o, q) for o in objs[w:w + 2] for q in range(4) if rng.random() >= 0.25]
    rng.shuffle(events)
    seq = []
    for o, q in events:
        x = Qtr[o, q]
        pool.present(x)                                                 # unsupervised: no label
        idx = pool.com.nonzero().flatten()
        c = int(idx[torch.argmax(pool.U[idx] @ (x / (x.norm() + 1e-12)))])
        seq.append(c)
        frag_class[c, int(ytr[o])] += 1                                 # for scoring only
    if len(seq) > 1:
        links.window(seq)
        for a in set(seq):
            for b in set(seq):
                if a != b:
                    co[a, b] += 1
    if (w // 2) % 2000 == 0:
        log(f"window {w // 2}: {int(pool.com.sum())} concepts, links {int((links.tgt >= 0).sum())}")
n_con = int(pool.com.sum())
log(f"stream done: {n_con} quarter concepts, {int((links.tgt >= 0).sum())} links, {int((links.w >= 0.8).sum())} strong")

# macro-concepts: groups of concepts joined by strong links (union-find)
parent = list(range(CAP))


def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


for i in range(CAP):
    for k in range(links.tgt.shape[1]):
        j = int(links.tgt[i, k])
        if j >= 0 and float(links.w[i, k]) >= 0.8:
            parent[find(i)] = find(j)
macro = np.array([find(i) for i in range(CAP)])


def winners(Q):
    idx = pool.com.nonzero().flatten()
    Qn = Q / (Q.norm(dim=-1, keepdim=True) + 1e-12)
    return idx[(Qn.reshape(-1, 196) @ pool.U[idx].T).argmax(1)].reshape(len(Q), 4).numpy()


Wte = winners(Qte)
y = yte.numpy()


def vote(groups):
    out = []
    for row in groups:
        vals, cnt = np.unique(row, return_counts=True)
        out.append(vals[np.argmax(cnt)])
    return np.array(out)


def score(assign):
    purity = sum(np.bincount(y[assign == a]).max() for a in np.unique(assign)) / len(y)
    return {"groups": int(len(np.unique(assign))), "purity": float(purity),
            "nmi": float(normalized_mutual_info_score(y, assign)), "ari": float(adjusted_rand_score(y, assign))}


res = {"quarter_concepts": n_con, "links": int((links.tgt >= 0).sum()), "strong_links": int((links.w >= 0.8).sum())}
res["jar_macro"] = score(vote(macro[Wte]))
log(f"jar macro-concepts on whole unseen images: {res['jar_macro']}")
res["no_links_top_left_concept"] = score(Wte[:, 0])
log(f"no links (each image = its top-left quarter's concept): {res['no_links_top_left_concept']}")
used = np.flatnonzero(co.sum(1) > 0)
k = max(2, min(res["jar_macro"]["groups"], 50))
A = co[np.ix_(used, used)] + co[np.ix_(used, used)].T
sc = SpectralClustering(n_clusters=k, affinity="precomputed", random_state=0).fit(A + 1e-6)
lab = np.full(CAP, -1)
lab[used] = sc.labels_
res["spectral_cooccurrence"] = score(vote(lab[Wte]))
res["spectral_k"] = int(k)
log(f"spectral clustering of co-occurrence counts (k = {k}): {res['spectral_cooccurrence']}")
# completion: from a test image's top-left quarter, follow its strongest link
cls = frag_class.argmax(1)
ok, n = 0, 0
for i in range(len(y)):
    j = links.follow(int(Wte[i, 0]))
    if j >= 0 and frag_class[j].sum() > 0:
        n += 1
        ok += int(cls[j] == y[i])
res["completion"] = {"followed": n, "same_class": ok / max(n, 1)}
log(f"completion from one quarter: {res['completion']}")
if not SMOKE:
    json.dump(res, open("fragment_results.json", "w"), indent=1)
log("done")
