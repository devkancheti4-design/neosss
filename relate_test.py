"""Relate law tests T1-T4 (targets: prompts/relate_law_prompt.md; predictions: PREDICTIONS_relate.md).
Each test runs with STALE counted over all windows ("global", as specified) and over the cell's
own active windows ("own"). The law is the same in both.
"""
import json
import sys
import time

import numpy as np
import torch

import concept_jar as cj
import concept_test as ct
import relate_jar as rj

torch.set_num_threads(8)
FADE = 50
out = {}


def words(n, seed, dim=64):
    W = torch.randn(n, dim, generator=torch.Generator().manual_seed(seed))
    return W / W.norm(dim=1, keepdim=True)


def word_concepts(W):
    """Each word gets its own concept cell (concept law, unlabelled, rho 0.9)."""
    pool = cj.ConceptPool(len(W) + 100, W.shape[1], rho=0.9)
    for x in W:
        pool.present(x)
    cell = (W @ pool.U[: int(pool.com.sum())].T).argmax(1)
    assert len(set(cell.tolist())) == len(W), "two words share a concept cell"
    return cell, len(pool.P)


def run_pairs(links, cell, pairs, reps, seed):
    order = [p for p in pairs for _ in range(reps)]
    rng = np.random.default_rng(seed)
    for i in rng.permutation(len(order)):
        k, v = order[i]
        links.window([int(cell[k]), int(cell[v])])


def pair_acc(links, cell, pairs):
    return float(np.mean([links.follow(int(cell[k])) == int(cell[v]) for k, v in pairs]))


def t1(mode):
    W = words(2000, 0)
    cell, cap = word_concepts(W)
    perm = np.random.default_rng(0).permutation(1000) + 1000
    pairs = [(k, int(perm[k])) for k in range(1000)]
    links = rj.Links(cap, fade=FADE, fade_mode=mode)
    run_pairs(links, cell, pairs, 3, seed=1)
    acc = pair_acc(links, cell, pairs)
    print(f"T1 [{mode:6s}] key -> value, 1,000 pairs: {100 * acc:5.1f}%  (target >= 90%; chance 0.1%)", flush=True)
    return {"accuracy": acc, "acts": links.acts.tolist()}


def t3(mode):
    W = words(800, 1)
    cell, cap = word_concepts(W)
    chains = [list(range(4 * c, 4 * c + 4)) for c in range(200)]
    pairs = [(ch[a], ch[a + 1]) for ch in chains for a in range(3)]
    links = rj.Links(cap, fade=FADE, fade_mode=mode)
    run_pairs(links, cell, pairs, 3, seed=2)
    hop2 = hop3 = 0
    for ch in chains:
        b = links.follow(int(cell[ch[0]]))
        c = links.follow(b) if b >= 0 else -1
        d = links.follow(c) if c >= 0 else -1
        hop2 += c == int(cell[ch[2]])
        hop3 += d == int(cell[ch[3]])
    print(f"T3 [{mode:6s}] chains from A: 2 hops {100 * hop2 / 200:5.1f}%  3 hops {100 * hop3 / 200:5.1f}%  "
          f"(targets 90% / 80%)", flush=True)
    return {"hop2": hop2 / 200, "hop3": hop3 / 200}


def t4(mode):
    W = words(2000, 2)
    cell, cap = word_concepts(W)
    perm = np.random.default_rng(3).permutation(1000) + 1000
    pairs = [(k, int(perm[k])) for k in range(1000)]
    old, new = pairs[:500], pairs[500:]
    links = rj.Links(cap, fade=FADE, fade_mode=mode)
    run_pairs(links, cell, old, 3, seed=4)
    before = pair_acc(links, cell, old)
    for k, _ in old:
        links.protect[int(cell[k])] = links.tgt[int(cell[k])] >= 0
    run_pairs(links, cell, new, 3, seed=5)
    after, new_acc = pair_acc(links, cell, old), pair_acc(links, cell, new)
    print(f"T4 [{mode:6s}] old 500 pairs {100 * before:5.1f}% -> {100 * after:5.1f}% after 500 new pairs "
          f"(new pairs {100 * new_acc:5.1f}%)", flush=True)
    return {"old_before": before, "old_after": after, "new": new_acc}


def nn_labels(Xa, ya, Xb):
    out_ = []
    a2 = (Xa ** 2).sum(1)
    for i in range(0, len(Xb), 1000):
        d = a2[None] - 2 * Xb[i:i + 1000] @ Xa.T
        out_.append(ya[d.argmin(1)])
    return torch.cat(out_)


def t2(modes):
    d = ct.data()
    Xtr, ytr, Xte, yte = d["Xtr"], d["ytr"], d["Xte"], d["yte"]
    H = 392                                              # rows 0-13 = top half, rows 14-27 = bottom half
    t0 = time.time()
    pools = {}
    for half, sl in (("top", slice(0, H)), ("bottom", slice(H, None))):
        pool = cj.ConceptPool(2000, H, rho=0.6)
        g = torch.Generator().manual_seed(0)
        for _ in range(3):
            for i in torch.randperm(len(ytr), generator=g).tolist():
                pool.present(Xtr[i, sl], int(ytr[i]))
        pools[half] = pool
        print(f"   {half} concept cells: {int(pool.com.sum())} ({time.time() - t0:.0f}s)", flush=True)
    Ut, Ub = pools["top"].U, pools["bottom"].U
    unit = lambda X: X / (X.norm(dim=1, keepdim=True) + 1e-12)
    top_tr = (unit(Xtr[:, :H]) @ Ut.T).argmax(1)
    bot_tr = (unit(Xtr[:, H:]) @ Ub.T).argmax(1) + 2000          # bottom cells live at ids 2000..3999
    top_te = (unit(Xte[:, :H]) @ Ut.T).argmax(1)
    true_full = (nn_labels(Xtr, ytr, Xte) == yte).float().mean().item()
    mean_fill = torch.cat([Xte[:, :H], torch.zeros(len(Xte), H)], 1)
    mean_acc = (nn_labels(Xtr, ytr, mean_fill) == yte).float().mean().item()
    mse_mean = (Xte[:, H:] ** 2).mean().item()
    nn_top = nn_labels(Xtr[:, :H], torch.arange(len(Xtr)), Xte[:, :H])          # classic baseline
    nn_fill = torch.cat([Xte[:, :H], Xtr[nn_top, H:]], 1)
    nn_acc = (nn_labels(Xtr, ytr, nn_fill) == yte).float().mean().item()
    mse_nn = ((Xtr[nn_top, H:] - Xte[:, H:]) ** 2).mean().item()
    print(f"   fixed classifier (1-NN on full training images): true test images {100 * true_full:.1f}%, "
          f"average-bottom fill {100 * mean_acc:.1f}% (pixel error {mse_mean:.3f}), nearest-neighbour fill "
          f"{100 * nn_acc:.1f}% (error {mse_nn:.3f})", flush=True)
    res = {"true_full": true_full, "mean_fill_acc": mean_acc, "mean_fill_mse": mse_mean,
           "nn_fill_acc": nn_acc, "nn_fill_mse": mse_nn}
    for mode in modes:
        links = rj.Links(4000, fade=FADE, fade_mode=mode)
        for i in np.random.default_rng(6).permutation(len(ytr)):
            links.window([int(top_tr[i]), int(bot_tr[i])])
        tgt = torch.tensor([links.follow(int(c)) for c in range(2000)])
        j = tgt[top_te]
        has = j >= 2000
        bottom = torch.where(has[:, None], pools["bottom"].P[(j - 2000).clamp(min=0)], torch.zeros(len(Xte), H))
        comp = torch.cat([Xte[:, :H], bottom], 1)
        acc = (nn_labels(Xtr, ytr, comp) == yte).float().mean().item()
        mse = ((bottom - Xte[:, H:]) ** 2).mean().item()
        print(f"T2 [{mode:6s}] completion recognized {100 * acc:5.1f}% (target >= 85%), bottom pixel error {mse:.3f} "
              f"vs average fill {mse_mean:.3f}; test tops with a link {100 * has.float().mean():.1f}%", flush=True)
        res[mode] = {"recognized": acc, "mse": mse, "has_link": has.float().mean().item(), "acts": links.acts.tolist()}
    return res


if __name__ == "__main__":
    import os
    out = json.load(open("relate_results.json")) if os.path.exists("relate_results.json") else {}
    parts = sys.argv[1:] or ["t1", "t3", "t4", "t2"]
    for mode in ("global", "own"):
        if "t1" in parts:
            out[f"T1_{mode}"] = t1(mode)
        if "t3" in parts:
            out[f"T3_{mode}"] = t3(mode)
        if "t4" in parts:
            out[f"T4_{mode}"] = t4(mode)
    if "t2" in parts:
        out["T2"] = t2(("global", "own"))
    json.dump(out, open("relate_results.json", "w"), indent=1)
