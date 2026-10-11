"""A big model teaches, the jar replaces it on the laptop (predictions: PREDICTIONS_distill.md).
   python3 distill.py [teacher|words|gpt2|all]      (SMOKE=1: tiny bug-check run)
Teacher: Qwen2.5-Coder-0.5B zero-shot labels 25,000 UNLABELLED IMDB reviews; students learn only those
answers (no human label for training or for choosing settings); test on 5,000 human-labelled reviews.
"""
import json
import multiprocessing as mp
import os
import re
import sys
import time
import zlib

import numpy as np
import torch

TEACHER, MAXLEN, DEV, D = "Qwen/Qwen2.5-Coder-0.5B", 256, "mps", 8192
SMOKE = os.environ.get("SMOKE") == "1"
TAG = "_smoke" if SMOKE else ""
OUT = f"distill_results{TAG}.json"
RHOS, PASSES = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8), (1, 2)
t0 = time.time()
log = lambda s: print(f"[distill] {s}  ({time.time() - t0:.0f}s)", flush=True)


def save_out(key, val):
    o = json.load(open(OUT)) if os.path.exists(OUT) else {}
    o[key] = val
    json.dump(o, open(OUT, "w"), indent=1)


def data():
    from datasets import load_dataset
    ds = load_dataset("imdb")
    un = list(ds["unsupervised"]["text"])
    tr_text, tr_y = list(ds["train"]["text"]), np.array(ds["train"]["label"])
    te_text, te_y = list(ds["test"]["text"]), np.array(ds["test"]["label"])
    corpus = np.random.default_rng(3).permutation(len(un))[:25000]
    perm = np.random.default_rng(0).permutation(len(tr_y))          # the split of lm_adapt.py
    hval, htr = perm[:2500], perm[2500:]
    r1 = np.random.default_rng(1)
    te5k = np.concatenate([r1.choice(np.flatnonzero(te_y == c), 2500, replace=False) for c in (0, 1)])
    if SMOKE:
        corpus, htr, hval, te5k = corpus[:600], htr[:300], hval[:100], te5k[::25]
    c_text = [un[i] for i in corpus]
    return {"c_tr": c_text[:int(0.9 * len(c_text))], "c_val": c_text[int(0.9 * len(c_text)):],
            "h_tr": [tr_text[i] for i in htr], "h_tr_y": tr_y[htr], "h_val": [tr_text[i] for i in hval], "h_val_y": tr_y[hval],
            "test": [te_text[i] for i in te5k], "test_y": te_y[te5k]}


# ------------------------------------------------------------------ the teacher answers once
@torch.no_grad()
def teacher():
    from transformers import AutoModelForCausalLM, AutoTokenizer
    d = data()
    tok = AutoTokenizer.from_pretrained(TEACHER)
    tok.padding_side = "left"
    m = AutoModelForCausalLM.from_pretrained(TEACHER, dtype=torch.float16).to(DEV).eval()
    mpt = sum(p.numel() for p in m.model.parameters()) - m.model.embed_tokens.weight.numel()
    pos, neg = tok(" positive")["input_ids"][0], tok(" negative")["input_ids"][0]

    def ask(texts):
        labels, margins, tokens = [], [], 0
        for i in range(0, len(texts), 32):
            reviews = [tok.decode(tok(t, truncation=True, max_length=MAXLEN - 16)["input_ids"]) for t in texts[i:i + 32]]
            x = tok([f"Review: {r}\nSentiment (positive or negative):" for r in reviews], padding=True, return_tensors="pt").to(DEV)
            tokens += int(x["attention_mask"].sum())
            logits = m.lm_head(m.model(**x).last_hidden_state[:, -1]).float()
            mg = (logits[:, pos] - logits[:, neg]).cpu()
            labels.append((mg > 0).long())
            margins.append(mg)
        return torch.cat(labels), torch.cat(margins), tokens
    out = {}
    for name in ("c_tr", "c_val", "test"):
        t = time.time()
        lab, mg, tokens = ask(d[name])
        out[name] = {"labels": lab, "margins": mg, "tokens": tokens, "wall_s": time.time() - t}
        log(f"teacher answered {name}: {len(lab)} reviews, {tokens} tokens, {time.time() - t:.0f}s, {100 * lab.float().mean():.1f}% positive")
    acc = (out["test"]["labels"].numpy() == d["test_y"]).mean()
    # one review on the CPU, as a laptop without a GPU would run it
    mc = AutoModelForCausalLM.from_pretrained(TEACHER, dtype=torch.float32).eval()
    x = tok([f"Review: {d['test'][0]}\nSentiment (positive or negative):"], truncation=True, max_length=MAXLEN, return_tensors="pt")
    lat = []
    for _ in range(4):
        t = time.time()
        mc.lm_head(mc.model(**x).last_hidden_state[:, -1])
        lat.append(time.time() - t)
    torch.save(out, f"distill_teacher{TAG}.pt")
    save_out("teacher", {"test_accuracy": float(acc), "macs_per_token": mpt, "tokens_per_review": out["test"]["tokens"] / len(d["test"]),
                         "weights_gb_fp16": 2 * sum(p.numel() for p in m.parameters()) / 1e9, "cpu_latency_one_review_s": float(np.median(lat[1:])),
                         "labelling_wall_s": sum(v["wall_s"] for v in out.values())})
    log(f"teacher test accuracy {100 * acc:.2f}%, CPU latency per review {np.median(lat[1:]):.2f}s")


# ------------------------------------------------------------------ students
WORD = re.compile(r"[a-z']+")


def words(text):
    w = WORD.findall(text.lower().replace("<br />", " "))
    return w + [a + "_" + b for a, b in zip(w, w[1:])]


def counts(texts):
    X = np.zeros((len(texts), D), dtype=np.float32)
    for i, t in enumerate(texts):
        X[i] = np.bincount([zlib.crc32(w.encode()) % D for w in words(t)], minlength=D)
    return torch.from_numpy(X)


def concept_job(args):
    path, key, rho, ps = args
    import concept_jar as cj
    torch.set_num_threads(1)
    f = torch.load(path, weights_only=False)
    Xtr, ytr = f[key + "_tr"], f[key + "_tr_y"]
    pool = cj.ConceptPool(2000, Xtr.shape[1], rho)
    g = torch.Generator().manual_seed(0)
    for _ in range(ps):
        for i in torch.randperm(len(ytr), generator=g).tolist():
            pool.present(Xtr[i].float(), int(ytr[i]))
    acc = lambda X, y: (pool.predict(X.float()) == y).float().mean().item()
    return {"rho": rho, "passes": ps, "cells": int(pool.com.sum()), "val": acc(f[key + "_val"], f[key + "_val_y"]),
            "test": acc(f["test"], f["test_y"]), "agree": acc(f["test"], f["teacher_test"])}


def ridge(Xtr, ytr, X, lam):
    mu = Xtr.mean(0)
    Z = lambda A: torch.cat([A - mu, torch.ones(len(A), 1)], 1).double()
    A = Z(Xtr)
    W = torch.linalg.solve(A.T @ A + lam * torch.eye(A.shape[1], dtype=A.dtype), A.T @ torch.nn.functional.one_hot(ytr, 2).double())
    return (Z(X) @ W).argmax(1)


def naive_bayes(Ctr, ytr, C, alpha):
    lp = torch.stack([torch.log((Ctr[ytr == c].sum(0) + alpha) / (Ctr[ytr == c].sum() + alpha * D)) for c in (0, 1)])
    prior = torch.log(torch.stack([(ytr == c).float().mean() for c in (0, 1)]))
    return (C @ lp.T + prior).argmax(1)


def students(kind, F, Ctr=None, C=None):
    """F: dict of features (c_tr, c_val, h_tr, h_val, test); students on teacher labels and on human labels."""
    T = torch.load(f"distill_teacher{TAG}.pt", weights_only=False)
    d = data()
    lab = {"c": (T["c_tr"]["labels"], T["c_val"]["labels"]), "h": (torch.as_tensor(d["h_tr_y"]), torch.as_tensor(d["h_val_y"]))}
    test_y, teach_test = torch.as_tensor(d["test_y"]), T["test"]["labels"]
    path = f"distill_feats_{kind}{TAG}.pt"
    torch.save({"c_tr": F["c_tr"].half(), "c_tr_y": lab["c"][0], "c_val": F["c_val"].half(), "c_val_y": lab["c"][1],
                "h_tr": F["h_tr"].half(), "h_tr_y": lab["h"][0], "h_val": F["h_val"].half(), "h_val_y": lab["h"][1],
                "test": F["test"].half(), "test_y": test_y, "teacher_test": teach_test}, path)
    res = {}
    for key, who in (("c", "taught by the teacher"), ("h", "human labels")):
        with mp.get_context("spawn").Pool(7) as P:
            rows = P.map(concept_job, [(path, key, r, ps) for r in RHOS for ps in PASSES])
        best = max(rows, key=lambda r: r["val"])
        res[f"jar_{key}"] = best
        log(f"{kind} jar, {who}: test {100 * best['test']:.2f}%, agrees with teacher {100 * best['agree']:.2f}% ({best['cells']} cells, rho {best['rho']})")
        Xtr, ytr, Xv, yv = F[key + "_tr"], lab[key][0], F[key + "_val"], lab[key][1]
        lam = max((1e-1, 1.0, 10.0, 100.0), key=lambda l: (ridge(Xtr, ytr, Xv, l) == yv).float().mean().item())
        pr = ridge(Xtr, ytr, F["test"], lam)
        res[f"ridge_{key}"] = {"lambda": lam, "test": (pr == test_y).float().mean().item(), "agree": (pr == teach_test).float().mean().item()}
        log(f"{kind} ridge, {who}: test {100 * res[f'ridge_{key}']['test']:.2f}%")
        if Ctr is not None:
            a = max((0.1, 1.0), key=lambda a: (naive_bayes(Ctr[key + "_tr"], ytr, Ctr[key + "_val"], a) == yv).float().mean().item())
            pn = naive_bayes(Ctr[key + "_tr"], ytr, C, a)
            res[f"nb_{key}"] = {"alpha": a, "test": (pn == test_y).float().mean().item(), "agree": (pn == teach_test).float().mean().item()}
            log(f"{kind} naive Bayes, {who}: test {100 * res[f'nb_{key}']['test']:.2f}%")
    return res


def words_phase():
    d = data()
    t = time.time()
    C = {k: counts(d[k]) for k in ("c_tr", "c_val", "h_tr", "h_val", "test")}
    df = (C["c_tr"] > 0).float().sum(0)
    idf = torch.log(len(C["c_tr"]) / (1 + df))
    tf = lambda X: torch.log1p(X) * idf
    F = {k: tf(v) for k, v in C.items()}
    F = {k: v / (v.norm(dim=1, keepdim=True) + 1e-9) for k, v in F.items()}
    mu = F["c_tr"].mean(0)                                         # label-free centring
    F = {k: v - mu for k, v in F.items()}
    feat_s = time.time() - t
    res = students("words", F, Ctr={k: C[k] for k in ("c_tr", "c_val", "h_tr", "h_val")}, C=C["test"])
    cells = res["jar_c"]["cells"]
    one = d["test"][:50]
    import concept_jar as cj  # noqa: F401
    lat = []
    for text in one:
        t = time.time()
        x = tf(counts([text]))
        x = x / (x.norm() + 1e-9) - mu
        lat.append(time.time() - t)
    res["runtime"] = {"jar_memory_mb": cells * D * 4 / 1e6, "jar_macs_per_review": cells * D, "featurize_ms": 1000 * float(np.median(lat)),
                      "feature_build_s": feat_s}
    save_out("words", res)


@torch.no_grad()
def gpt2_phase():
    from transformers import AutoModel, AutoTokenizer
    d = data()
    tok = AutoTokenizer.from_pretrained("gpt2")
    tok.pad_token = tok.eos_token
    m = AutoModel.from_pretrained("gpt2", dtype=torch.float16).to(DEV).eval()
    mpt = sum(p.numel() for p in m.parameters()) - m.wte.weight.numel() - m.wpe.weight.numel()
    LAYER = 9

    def feats(texts):
        out, tokens = [], 0
        for i in range(0, len(texts), 32):
            x = tok(texts[i:i + 32], truncation=True, max_length=MAXLEN, padding=True, return_tensors="pt").to(DEV)
            h = m(**x, output_hidden_states=True).hidden_states[LAYER].float()
            mask = x["attention_mask"].unsqueeze(-1).float()
            out.append(((h * mask).sum(1) / mask.sum(1)).cpu())
            tokens += int(mask.sum())
        return torch.cat(out), tokens
    t = time.time()
    F, toks = {}, {}
    for k in ("c_tr", "c_val", "h_tr", "h_val", "test"):
        F[k], toks[k] = feats(d[k])
        log(f"GPT-2 features {k}: {len(d[k])} reviews ({time.time() - t:.0f}s)")
    mu, sd = F["c_tr"].mean(0), F["c_tr"].std(0) + 1e-6           # label-free standardization
    F = {k: (v - mu) / sd for k, v in F.items()}
    res = students("gpt2", F)
    res["runtime"] = {"gpt2_weights_gb_fp16": 2 * sum(p.numel() for p in m.parameters()) / 1e9, "gpt2_macs_per_token": mpt,
                      "tokens_per_review": toks["test"] / len(d["test"]), "layer": LAYER, "feature_wall_s": time.time() - t,
                      "jar_cells_macs_per_review": res["jar_c"]["cells"] * 768}
    save_out("gpt2", res)


if __name__ == "__main__":
    phase = sys.argv[1] if len(sys.argv) > 1 else "all"
    for p in (("teacher", "words", "gpt2") if phase == "all" else (phase,)):
        log(f"phase {p}")
        {"teacher": teacher, "words": words_phase, "gpt2": gpt2_phase}[p]()
    log("done")
