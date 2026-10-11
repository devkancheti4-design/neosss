"""Adapting a language model: the jar vs LoRA, the method Soup uses (predictions: PREDICTIONS_lm_adapt.md).
   python3 lm_adapt.py [features|zeroshot|frozen|lora_few|lora_full|all]      (SMOKE=1: tiny bug-check run)
Model Qwen2.5-Coder-0.5B (frozen except LoRA's adapters), IMDB sentiment, first 256 tokens per review.
"""
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

MODEL, MAXLEN, LAYERS, DEV = "Qwen/Qwen2.5-Coder-0.5B", 256, (12, 16, 20, 24), "mps"
SMOKE = os.environ.get("SMOKE") == "1"
TAG = "_smoke" if SMOKE else ""
OUT, FEATS = f"lm_adapt_results{TAG}.json", f"lm_feats{TAG}.pt"
RHOS_FULL, PASSES_FULL = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95), (1, 2)
RHOS_FEW, PASSES_FEW = (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01), (1, 3)
PRACTICE, DRAWS, SHOTS = (100, 101, 102), range(10), 16
t0 = time.time()
log = lambda s: print(f"[lm] {s}  ({time.time() - t0:.0f}s)", flush=True)


def load_out():
    return json.load(open(OUT)) if os.path.exists(OUT) else {}


def save_out(key, val):
    o = load_out()
    o[key] = val
    json.dump(o, open(OUT, "w"), indent=1)


def data():
    from datasets import load_dataset
    ds = load_dataset("imdb")
    tr_text, tr_y = list(ds["train"]["text"]), np.array(ds["train"]["label"])
    te_text, te_y = list(ds["test"]["text"]), np.array(ds["test"]["label"])
    perm = np.random.default_rng(0).permutation(len(tr_y))
    val, tr = perm[:2500], perm[2500:]
    r1 = np.random.default_rng(1)
    te5k = np.concatenate([r1.choice(np.flatnonzero(te_y == c), 2500, replace=False) for c in (0, 1)])
    te_all = np.arange(len(te_y))
    if SMOKE:
        tr, val = tr[:300], val[:100]
        te_all = np.concatenate([np.flatnonzero(te_y == c)[:100] for c in (0, 1)])
        te5k = te_all
    return tr_text, tr_y, te_text, te_y, tr, val, te_all, te5k


def draw(y, idx, k, seed):
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.choice(idx[y[idx] == c], k, replace=False) for c in (0, 1)])


def model_and_tok(dtype):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL)
    tok.padding_side = "right"
    m = AutoModelForCausalLM.from_pretrained(MODEL, dtype=dtype).to(DEV).eval()
    for p in m.parameters():
        p.requires_grad_(False)
    return m, tok


def macs_per_token(m):
    emb = m.model.embed_tokens.weight.numel()
    return sum(p.numel() for p in m.model.parameters()) - emb


# ------------------------------------------------------------------ frozen features (one forward pass per review)
@torch.no_grad()
def features():
    tr_text, tr_y, te_text, te_y, tr, val, te_all, te5k = data()
    m, tok = model_and_tok(torch.float16)
    mpt = macs_per_token(m)

    def run(texts):
        out = {L: [] for L in LAYERS}
        tokens = 0
        for i in range(0, len(texts), 32):
            x = tok(texts[i:i + 32], truncation=True, max_length=MAXLEN, padding=True, return_tensors="pt").to(DEV)
            hs = m.model(**x, output_hidden_states=True).hidden_states
            mask = x["attention_mask"].unsqueeze(-1).float()
            tokens += int(mask.sum())
            for L in LAYERS:
                out[L].append(((hs[L].float() * mask).sum(1) / mask.sum(1)).cpu())
        return {L: torch.cat(v) for L, v in out.items()}, tokens
    res = {}
    with_t = time.time()
    for name, texts, idx in (("train", tr_text, tr), ("val", tr_text, val), ("test", te_text, te_all)):
        t = time.time()
        f, tokens = run([texts[i] for i in idx])
        res[name] = {"feats": f, "y": torch.tensor((tr_y if name != "test" else te_y)[idx]), "idx": idx, "tokens": tokens,
                     "wall_s": time.time() - t}
        log(f"features {name}: {len(idx)} reviews, {tokens} tokens, {time.time() - t:.0f}s")
    res["macs_per_token"] = mpt
    torch.save(res, FEATS)
    save_out("features", {k: {"reviews": len(v["idx"]), "tokens": v["tokens"], "wall_s": v["wall_s"]} for k, v in res.items() if k != "macs_per_token"}
             | {"macs_per_token": mpt, "total_wall_s": time.time() - with_t})


# ------------------------------------------------------------------ zero-shot prompting (5,000 test reviews)
@torch.no_grad()
def zeroshot():
    tr_text, tr_y, te_text, te_y, tr, val, te_all, te5k = data()
    m, tok = model_and_tok(torch.float16)
    pos, neg = tok(" positive")["input_ids"][0], tok(" negative")["input_ids"][0]
    tok.padding_side = "left"
    right = 0
    t = time.time()
    for i in range(0, len(te5k), 32):
        idx = te5k[i:i + 32]
        reviews = [tok.decode(tok(te_text[j], truncation=True, max_length=MAXLEN - 16)["input_ids"]) for j in idx]
        prompts = [f"Review: {r}\nSentiment (positive or negative):" for r in reviews]
        x = tok(prompts, padding=True, return_tensors="pt").to(DEV)
        h = m.model(**x).last_hidden_state[:, -1]
        logits = m.lm_head(h)
        right += int(((logits[:, pos] > logits[:, neg]).long().cpu().numpy() == te_y[idx]).sum())
    acc = right / len(te5k)
    log(f"zero-shot on {len(te5k)} test reviews: {100 * acc:.2f}%")
    save_out("zeroshot", {"test5k_accuracy": acc, "wall_s": time.time() - t})


# ------------------------------------------------------------------ jar (concept cells) and linear probe, on frozen features
def pool_job(args):
    path, L, rho, ps, idx, ev = args
    import concept_jar as cj
    torch.set_num_threads(1)
    d = torch.load(path, weights_only=False)
    mu = d["train"]["feats"][L].mean(0)
    Ftr = d["train"]["feats"][L] - mu
    ytr = d["train"]["y"]
    idx = np.arange(len(ytr)) if idx is None else idx
    pool = cj.ConceptPool(2000, Ftr.shape[1], rho)
    g = torch.Generator().manual_seed(0)
    macs = 0
    for _ in range(ps):
        for i in torch.as_tensor(idx)[torch.randperm(len(idx), generator=g)].tolist():
            macs += int(pool.com.sum()) * Ftr.shape[1]
            pool.present(Ftr[i], int(ytr[i]))
    out = {}
    for name in ev:
        if name == "test5k":
            sel = np.isin(d["test"]["idx"], np.load("lm_te5k.npy"))
            F_, y_ = d["test"]["feats"][L][sel] - mu, d["test"]["y"][sel]
        else:
            F_, y_ = d[name]["feats"][L] - mu, d[name]["y"]
        out[name] = (pool.predict(F_) == y_).float().mean().item()
    return {"layer": L, "rho": rho, "passes": ps, "cells": int(pool.com.sum()), "train_macs": macs, **out}


def ridge_eval(Ftr, ytr, F_, y_, lam):
    mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6
    Z = lambda X: torch.cat([(X - mu) / sd, torch.ones(len(X), 1)], 1).double()
    A = Z(Ftr)
    W = torch.linalg.solve(A.T @ A + lam * torch.eye(A.shape[1], dtype=A.dtype), A.T @ F.one_hot(ytr, 2).double())
    return ((Z(F_) @ W).argmax(1) == y_).float().mean().item()


def frozen():
    tr_text, tr_y, te_text, te_y, tr, val, te_all, te5k = data()
    np.save("lm_te5k.npy", te5k)
    d = torch.load(FEATS, weights_only=False)
    mpt = d["macs_per_token"]
    tok_per_review = d["train"]["tokens"] / len(d["train"]["idx"])
    ytr = d["train"]["y"]
    res = {}
    # jar, full data
    t = time.time()
    with mp.get_context("spawn").Pool(6) as P:
        rows = P.map(pool_job, [(FEATS, L, r, ps, None, ("val",)) for L in LAYERS for r in RHOS_FULL for ps in PASSES_FULL])
    best = max(rows, key=lambda r: r["val"])
    final = pool_job((FEATS, best["layer"], best["rho"], best["passes"], None, ("val", "test")))
    lm_macs = d["train"]["tokens"] * mpt + d["val"]["tokens"] * mpt
    res["jar_full"] = {**final, "grid_wall_s": time.time() - t, "adapt_lm_macs": lm_macs,
                       "adapt_total_macs": lm_macs + sum(r["train_macs"] for r in rows) + final["train_macs"]}
    log(f"jar full data: test {100 * final['test']:.2f}% (layer {best['layer']}, rho {best['rho']}, {best['passes']} passes, {final['cells']} cells)")
    # linear probe, full data
    grid = [(L, lam) for L in LAYERS for lam in (1e-2, 1.0, 1e2, 1e4)]
    vals = {c: ridge_eval(d["train"]["feats"][c[0]], ytr, d["val"]["feats"][c[0]], d["val"]["y"], c[1]) for c in grid}
    L, lam = max(grid, key=vals.get)
    te = ridge_eval(d["train"]["feats"][L], ytr, d["test"]["feats"][L], d["test"]["y"], lam)
    res["probe_full"] = {"layer": L, "lambda": lam, "val": vals[(L, lam)], "test": te, "adapt_lm_macs": lm_macs}
    log(f"linear probe full data: test {100 * te:.2f}% (layer {L}, lambda {lam})")
    # 16 per class: jar and probe, settings on the practice draws (validation), then 10 test draws on test5k
    pool_idx = np.arange(len(ytr))
    yn = ytr.numpy()
    jobs = [(FEATS, L, r, ps, draw(yn, pool_idx, SHOTS, s), ("val",)) for L in LAYERS for r in RHOS_FEW for ps in PASSES_FEW for s in PRACTICE]
    with mp.get_context("spawn").Pool(6) as P:
        rows = P.map(pool_job, jobs)
    score = {}
    for r in rows:
        score.setdefault((r["layer"], r["rho"], r["passes"]), []).append(r["val"])
    L, rho, ps = max(score, key=lambda c: np.mean(score[c]))
    with mp.get_context("spawn").Pool(6) as P:
        tests = P.map(pool_job, [(FEATS, L, rho, ps, draw(yn, pool_idx, SHOTS, s), ("test5k",)) for s in DRAWS])
    accs = [r["test5k"] for r in tests]
    res["jar_16"] = {"layer": L, "rho": rho, "passes": ps, "test5k_mean": float(np.mean(accs)), "test5k_spread": float(np.std(accs)),
                     "adapt_lm_macs_per_draw": 2 * SHOTS * tok_per_review * mpt}
    log(f"jar 16 per class: test {100 * np.mean(accs):.2f}% +- {100 * np.std(accs):.2f} (layer {L}, rho {rho}, {ps} passes)")
    sel = np.isin(d["test"]["idx"], te5k)
    pv = {}
    for L_ in LAYERS:
        for lam_ in (1e-2, 1.0, 1e2, 1e4):
            pv[(L_, lam_)] = np.mean([ridge_eval(d["train"]["feats"][L_][i], ytr[i], d["val"]["feats"][L_], d["val"]["y"], lam_)
                                      for i in (draw(yn, pool_idx, SHOTS, s) for s in PRACTICE)])
    L_, lam_ = max(pv, key=pv.get)
    accs = [ridge_eval(d["train"]["feats"][L_][i], ytr[i], d["test"]["feats"][L_][sel], d["test"]["y"][sel], lam_)
            for i in (draw(yn, pool_idx, SHOTS, s) for s in DRAWS)]
    res["probe_16"] = {"layer": L_, "lambda": lam_, "test5k_mean": float(np.mean(accs)), "test5k_spread": float(np.std(accs))}
    log(f"linear probe 16 per class: test {100 * np.mean(accs):.2f}%")
    save_out("frozen", res)


# ------------------------------------------------------------------ LoRA (gradients), the method Soup uses
class LoRA(torch.nn.Module):
    def __init__(self, base, r=8, alpha=16):
        super().__init__()
        self.base = base
        self.A = torch.nn.Parameter(torch.randn(r, base.in_features, device=base.weight.device) / r ** 0.5 * 0.1)
        self.B = torch.nn.Parameter(torch.zeros(base.out_features, r, device=base.weight.device))
        self.scale = alpha / r

    def forward(self, x):
        return self.base(x) + ((x.float() @ self.A.T) @ self.B.T * self.scale).to(x.dtype)


def lora_model(m, seed):
    torch.manual_seed(seed)
    for layer in m.model.layers:
        att = layer.self_attn
        for name in ("q_proj", "v_proj"):
            cur = getattr(att, name)
            setattr(att, name, LoRA(cur.base if isinstance(cur, LoRA) else cur))
    head = torch.nn.Linear(m.config.hidden_size, 2).to(DEV)
    params = [p for mod in m.modules() if isinstance(mod, LoRA) for p in (mod.A, mod.B)] + list(head.parameters())
    return head, params


def lora_forward(m, head, tok, texts):
    x = tok(texts, truncation=True, max_length=MAXLEN, padding=True, return_tensors="pt").to(DEV)
    h = m.model(**x).last_hidden_state.float()
    mask = x["attention_mask"].unsqueeze(-1).float()
    return head((h * mask).sum(1) / mask.sum(1)), int(mask.sum())


def lora_train(m, tok, texts, y, lr, steps, seed, bs=8):
    head, params = lora_model(m, seed)
    opt = torch.optim.AdamW(params, lr=lr)
    g = np.random.default_rng(seed)
    tokens = 0
    m.train()
    for s in range(steps):
        b = g.choice(len(texts), min(bs, len(texts)), replace=False) if len(texts) <= bs or steps * bs > len(texts) else \
            np.arange(s * bs, (s + 1) * bs) % len(texts)
        logits, n = lora_forward(m, head, tok, [texts[i] for i in b])
        loss = F.cross_entropy(logits, torch.as_tensor(y[b], device=DEV))
        opt.zero_grad()
        loss.backward()
        opt.step()
        tokens += n
    m.eval()
    return head, tokens


@torch.no_grad()
def lora_eval(m, head, tok, texts, y):
    right, tokens = 0, 0
    for i in range(0, len(texts), 32):
        logits, n = lora_forward(m, head, tok, texts[i:i + 32])
        right += int((logits.argmax(1).cpu().numpy() == y[i:i + 32]).sum())
        tokens += n
    return right / len(texts), tokens


def lora_few():
    tr_text, tr_y, te_text, te_y, tr, val, te_all, te5k = data()
    m, tok = model_and_tok(torch.bfloat16)
    mpt = macs_per_token(m)
    val_t, val_y = [tr_text[i] for i in val], tr_y[val]
    te_t, te_yy = [te_text[i] for i in te5k], te_y[te5k]
    steps = 5 if SMOKE else 100
    vals, macs = {}, 0
    for lr in (1e-4, 1e-3):
        v = []
        for s in PRACTICE:
            idx = draw(tr_y, tr, SHOTS, s)
            head, tk = lora_train(m, tok, [tr_text[i] for i in idx], tr_y[idx], lr, steps, s)
            a, tk2 = lora_eval(m, head, tok, val_t, val_y)
            macs += 2 * tk * mpt + tk2 * mpt
            v.append(a)
        vals[lr] = float(np.mean(v))
        log(f"LoRA 16 per class, lr {lr}: practice validation {100 * vals[lr]:.2f}%")
    lr = max(vals, key=vals.get)
    accs, t = [], time.time()
    for s in DRAWS:
        idx = draw(tr_y, tr, SHOTS, s)
        head, tk = lora_train(m, tok, [tr_text[i] for i in idx], tr_y[idx], lr, steps, s)
        accs.append(lora_eval(m, head, tok, te_t, te_yy)[0])
        log(f"LoRA 16 per class draw {s}: {100 * accs[-1]:.2f}%")
    save_out("lora_16", {"lr": lr, "practice_val": vals, "test5k_mean": float(np.mean(accs)), "test5k_spread": float(np.std(accs)),
                         "adapt_lm_macs_per_draw": 2 * tk * mpt, "selection_lm_macs": macs})
    log(f"LoRA 16 per class: test {100 * np.mean(accs):.2f}% +- {100 * np.std(accs):.2f} (lr {lr})")


def lora_full():
    tr_text, tr_y, te_text, te_y, tr, val, te_all, te5k = data()
    m, tok = model_and_tok(torch.bfloat16)
    mpt = macs_per_token(m)
    tr_t, tr_yy = [tr_text[i] for i in tr], tr_y[tr]
    val_t, val_y = [tr_text[i] for i in val], tr_y[val]
    n_pick = 50 if SMOKE else 2000
    vals, macs, t = {}, 0, time.time()
    for lr in (1e-4, 3e-4):
        head, tk = lora_train(m, tok, tr_t[:n_pick], tr_yy[:n_pick], lr, n_pick // 8, 0)
        vals[lr], tk2 = lora_eval(m, head, tok, val_t, val_y)
        macs += 2 * tk * mpt + tk2 * mpt
        log(f"LoRA full, lr {lr} after {n_pick} reviews: validation {100 * vals[lr]:.2f}%")
    lr = max(vals, key=vals.get)
    t1 = time.time()
    head, tk = lora_train(m, tok, tr_t, tr_yy, lr, len(tr_t) // 8, 0)
    train_wall = time.time() - t1
    acc, _ = lora_eval(m, head, tok, [te_text[i] for i in te_all], te_y[te_all])
    save_out("lora_full", {"lr": lr, "pick_val": vals, "test": acc, "train_wall_s": train_wall, "train_lm_macs": 2 * tk * mpt,
                           "selection_lm_macs": macs, "total_wall_s": time.time() - t})
    log(f"LoRA full data: test {100 * acc:.2f}% (lr {lr}, training {train_wall:.0f}s)")


if __name__ == "__main__":
    phase = sys.argv[1] if len(sys.argv) > 1 else "all"
    order = ("features", "zeroshot", "frozen", "lora_few", "lora_full")
    for p in (order if phase == "all" else (phase,)):
        log(f"phase {p}")
        globals()[p]()
    log("done")
