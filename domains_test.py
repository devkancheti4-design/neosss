"""Many domains in sequence around one LLM oracle, few examples each (predictions: PREDICTIONS_domains.md).
   python3 domains_test.py [features|prompt|frozen|lora|all]      (SMOKE=1: tiny bug-check run)
Domains in order: IMDB sentiment, AG News topic, emotion, TREC question type; 8 examples per class.
"""
import json
import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

import concept_jar as cj
import lm_adapt as la

K, PRACTICE, DRAWS, LORA_DRAWS, LAYERS = 8, (100, 101, 102), range(5), range(3), la.LAYERS
RHOS, PASSES, LAMS = (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01), (1, 3), (1e-2, 1.0, 1e2, 1e4)
SMOKE = os.environ.get("SMOKE") == "1"
TAG = "_smoke" if SMOKE else ""
OUT, FEATS = f"domains_results{TAG}.json", f"domains_feats{TAG}.pt"
STEPS = 3 if SMOKE else 100
t0 = time.time()
log = lambda s: print(f"[domains] {s}  ({time.time() - t0:.0f}s)", flush=True)


def save_out(key, val):
    o = json.load(open(OUT)) if os.path.exists(OUT) else {}
    o[key] = val
    json.dump(o, open(OUT, "w"), indent=1)


def strat(y, idx, n_per, seed):
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.choice(idx[y[idx] == c], min(n_per, int((y[idx] == c).sum())), replace=False) for c in np.unique(y[idx])])


def domains():
    from datasets import load_dataset
    D = []
    ds = load_dataset("imdb")
    tr_y, te_y = np.array(ds["train"]["label"]), np.array(ds["test"]["label"])
    perm = np.random.default_rng(0).permutation(len(tr_y))                   # lm_adapt.py's split
    r1 = np.random.default_rng(1)
    te5k = np.concatenate([r1.choice(np.flatnonzero(te_y == c), 2500, replace=False) for c in (0, 1)])
    test = np.sort(te5k[np.random.default_rng(2).permutation(5000)[:2000]])
    D.append({"name": "IMDB", "pool_t": None, "pool_y": tr_y[perm[2500:]], "val_y": tr_y[perm[:2500]],
              "test_t": [ds["test"]["text"][i] for i in test], "test_y": te_y[test], "test_idx": test,
              "prompt": "Review: {x}\nSentiment (positive or negative):", "words": [" negative", " positive"]})
    ag = load_dataset("fancyzhx/ag_news")
    y = np.array(ag["train"]["label"])
    p = np.random.default_rng(4).permutation(len(y))
    pool, val = p[:5000], p[5000:6000]
    yt = np.array(ag["test"]["label"])
    test = strat(yt, np.arange(len(yt)), 500, 5)
    D.append({"name": "AG News", "pool_t": [ag["train"]["text"][i] for i in pool], "pool_y": y[pool],
              "val_t": [ag["train"]["text"][i] for i in val], "val_y": y[val],
              "test_t": [ag["test"]["text"][i] for i in test], "test_y": yt[test],
              "prompt": "Article: {x}\nTopic (world, sports, business, or technology):",
              "words": [" world", " sports", " business", " technology"]})
    em = load_dataset("dair-ai/emotion")
    y = np.array(em["train"]["label"])
    pool = np.random.default_rng(6).permutation(len(y))[:5000]
    D.append({"name": "emotion", "pool_t": [em["train"]["text"][i] for i in pool], "pool_y": y[pool],
              "val_t": list(em["validation"]["text"][:1000]), "val_y": np.array(em["validation"]["label"][:1000]),
              "test_t": list(em["test"]["text"]), "test_y": np.array(em["test"]["label"]),
              "prompt": "Text: {x}\nEmotion (sadness, joy, love, anger, fear, or surprise):",
              "words": [" sadness", " joy", " love", " anger", " fear", " surprise"]})
    tr = load_dataset("CogComp/trec", revision="refs/convert/parquet")
    y = np.array(tr["train"]["coarse_label"])
    p = np.random.default_rng(7).permutation(len(y))
    val, pool = p[:500], p[500:]
    D.append({"name": "TREC", "pool_t": [tr["train"]["text"][i] for i in pool], "pool_y": y[pool],
              "val_t": [tr["train"]["text"][i] for i in val], "val_y": y[val],
              "test_t": list(tr["test"]["text"]), "test_y": np.array(tr["test"]["coarse_label"]),
              "prompt": "Question: {x}\nAnswer type (abbreviation, entity, description, person, location, or number):",
              "words": [" abbreviation", " entity", " description", " person", " location", " number"]})
    if SMOKE:
        for d in D:
            for k in ("pool", "val", "test"):
                n = {"pool": 400, "val": 100, "test": 100}[k]
                if d.get(k + "_t") is not None:
                    d[k + "_t"] = d[k + "_t"][:n]
                d[k + "_y"] = d[k + "_y"][:n]
            d["test_idx"] = d.get("test_idx", np.arange(0))[:100]
    return D


def draw(y, k, seed):
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.choice(np.flatnonzero(y == c), k, replace=False) for c in np.unique(y)])


# ------------------------------------------------------------------ the oracle's features
@torch.no_grad()
def features():
    D = domains()
    m, tok = la.model_and_tok(torch.float16)
    mpt = la.macs_per_token(m)

    def run(texts):
        out, tokens = {L: [] for L in LAYERS}, 0
        for i in range(0, len(texts), 32):
            x = tok(texts[i:i + 32], truncation=True, max_length=la.MAXLEN, padding=True, return_tensors="pt").to(la.DEV)
            hs = m.model(**x, output_hidden_states=True).hidden_states
            mask = x["attention_mask"].unsqueeze(-1).float()
            tokens += int(mask.sum())
            for L in LAYERS:
                out[L].append(((hs[L].float() * mask).sum(1) / mask.sum(1)).cpu())
        return {L: torch.cat(v) for L, v in out.items()}, tokens
    res = {"macs_per_token": mpt}
    imdb = torch.load(la.FEATS.replace("_smoke", ""), weights_only=False)                  # reused from lm_adapt.py
    d0 = D[0]
    sel = torch.as_tensor(np.searchsorted(imdb["test"]["idx"], d0["test_idx"]))
    n = len(d0["pool_y"])
    res["IMDB"] = {"pool": {L: imdb["train"]["feats"][L][:n] for L in LAYERS}, "val": {L: imdb["val"]["feats"][L][:len(d0["val_y"])] for L in LAYERS},
                   "test": {L: imdb["test"]["feats"][L][sel] for L in LAYERS},
                   "tokens_per_example": imdb["train"]["tokens"] / len(imdb["train"]["idx"])}
    for d in D[1:]:
        t = time.time()
        r = {}
        for k in ("pool", "val", "test"):
            r[k], tokens = run(d[k + "_t"])
            if k == "pool":
                r["tokens_per_example"] = tokens / len(d[k + "_t"])
        res[d["name"]] = r
        log(f"oracle features {d['name']}: {time.time() - t:.0f}s")
    torch.save(res, FEATS)


# ------------------------------------------------------------------ the oracle alone (prompting)
@torch.no_grad()
def prompt():
    D = domains()
    m, tok = la.model_and_tok(torch.float16)
    tok.padding_side = "left"
    res = {}
    for d in D:
        ids = [tok(w)["input_ids"][0] for w in d["words"]]
        right = 0
        for i in range(0, len(d["test_t"]), 32):
            xs = [tok.decode(tok(x, truncation=True, max_length=la.MAXLEN - 32)["input_ids"]) for x in d["test_t"][i:i + 32]]
            x = tok([d["prompt"].format(x=s) for s in xs], padding=True, return_tensors="pt").to(la.DEV)
            logits = m.lm_head(m.model(**x).last_hidden_state[:, -1])[:, ids]
            right += int((logits.argmax(1).cpu().numpy() == d["test_y"][i:i + 32]).sum())
        res[d["name"]] = right / len(d["test_t"])
        log(f"prompt {d['name']}: {100 * res[d['name']]:.2f}%")
    save_out("prompt", res)


# ------------------------------------------------------------------ jar and probe on the frozen oracle
def jar_fit(X, y, rho, ps, seed=0):
    pool = cj.ConceptPool(2000, X.shape[1], rho)
    g = torch.Generator().manual_seed(seed)
    for _ in range(ps):
        for i in torch.randperm(len(y), generator=g).tolist():
            pool.present(X[i], int(y[i]))
    return pool


def ridge_fit(X, y, lam, C):
    mu = X.mean(0)
    Z = lambda A: torch.cat([A - mu, torch.ones(len(A), 1)], 1).double()
    A = Z(X)
    W = torch.linalg.solve(A.T @ A + lam * torch.eye(A.shape[1], dtype=A.dtype), A.T @ F.one_hot(torch.as_tensor(y), C).double())
    return lambda B: (Z(B) @ W).argmax(1)


def frozen():
    D = domains()
    f = torch.load(FEATS, weights_only=False)
    mpt = f["macs_per_token"]
    res, kept = {}, {}
    for d in D:
        r = f[d["name"]]
        C = len(d["words"])
        S = {}
        for L in LAYERS:
            mu, sd = r["pool"][L][:5000].mean(0), r["pool"][L][:5000].std(0) + 1e-6      # label-free
            S[L] = {k: (r[k][L] - mu) / sd for k in ("pool", "val", "test")}
        py, vy, ty = d["pool_y"], torch.as_tensor(d["val_y"]), torch.as_tensor(d["test_y"])
        score = {}
        for s in PRACTICE:
            idx = draw(py, K, s)
            for L in LAYERS:
                for rho in RHOS:
                    for ps in PASSES:
                        p = jar_fit(S[L]["pool"][idx], py[idx], rho, ps)
                        score.setdefault(("jar", L, rho, ps), []).append((p.predict(S[L]["val"]) == vy).float().mean().item())
                for lam in LAMS:
                    pr = ridge_fit(S[L]["pool"][idx], py[idx], lam, C)
                    score.setdefault(("probe", L, lam), []).append((pr(S[L]["val"]) == vy).float().mean().item())
        out = {}
        for kind in ("jar", "probe"):
            best = max((c for c in score if c[0] == kind), key=lambda c: np.mean(score[c]))
            L = best[1]
            accs = []
            for s in DRAWS:
                idx = draw(py, K, s)
                if kind == "jar":
                    p = jar_fit(S[L]["pool"][idx], py[idx], best[2], best[3])
                    pred = p.predict(S[L]["test"])
                    if s == 0:
                        kept[d["name"]] = (p, L, pred.clone())
                else:
                    pred = ridge_fit(S[L]["pool"][idx], py[idx], best[2], C)(S[L]["test"])
                accs.append((pred == ty).float().mean().item())
            out[kind] = {"setting": [str(v) for v in best[1:]], "test_mean": float(np.mean(accs)), "test_spread": float(np.std(accs))}
            log(f"{d['name']} {kind}: {100 * np.mean(accs):.2f}% +- {100 * np.std(accs):.2f}  (setting {best[1:]})")
        out["oracle_macs_to_add_domain"] = K * C * r["tokens_per_example"] * mpt
        res[d["name"]] = out
    # forgetting check: every earlier domain's jar pool, re-asked after all four domains were learned
    same = {n: bool(torch.equal(p.predict(f_L), pred)) for n, (p, L, pred) in kept.items()
            for f_L in [((f[n]["test"][L] - f[n]["pool"][L][:5000].mean(0)) / (f[n]["pool"][L][:5000].std(0) + 1e-6))]}
    res["jar_forgetting_check_identical_predictions"] = same
    save_out("frozen", res)


# ------------------------------------------------------------------ LoRA: one adapter per domain, and one adapter in sequence
def fresh_adapters(m, seed):
    torch.manual_seed(seed)
    params = []
    for layer in m.model.layers:
        for name in ("q_proj", "v_proj"):
            cur = getattr(layer.self_attn, name)
            new = la.LoRA(cur.base if isinstance(cur, la.LoRA) else cur)
            setattr(layer.self_attn, name, new)
            params += [new.A, new.B]
    return params


def train(m, tok, head, params, texts, y, seed):
    opt = torch.optim.AdamW(params + list(head.parameters()), lr=1e-3)
    g = np.random.default_rng(seed)
    tokens = 0
    m.train()
    for _ in range(STEPS):
        b = g.choice(len(texts), min(8, len(texts)), replace=False)
        logits, n = la.lora_forward(m, head, tok, [texts[i] for i in b])
        loss = F.cross_entropy(logits, torch.as_tensor(y[b], device=la.DEV))
        opt.zero_grad()
        loss.backward()
        opt.step()
        tokens += n
    m.eval()
    return tokens


def lora():
    D = domains()
    if D[0]["pool_t"] is None:
        from datasets import load_dataset
        ds = load_dataset("imdb")
        perm = np.random.default_rng(0).permutation(len(ds["train"]))
        D[0]["pool_t"] = [ds["train"]["text"][i] for i in perm[2500:2500 + len(D[0]["pool_y"])]]
    m, tok = la.model_and_tok(torch.bfloat16)
    mpt = la.macs_per_token(m)
    res = {"per_domain": {}, "sequence": []}
    for d in D:
        C, accs = len(d["words"]), []
        for s in LORA_DRAWS:
            idx = draw(d["pool_y"], K, s)
            params = fresh_adapters(m, s)
            head = torch.nn.Linear(m.config.hidden_size, C).to(la.DEV)
            tk = train(m, tok, head, params, [d["pool_t"][i] for i in idx], d["pool_y"][idx], s)
            accs.append(la.lora_eval(m, head, tok, d["test_t"], d["test_y"])[0])
        res["per_domain"][d["name"]] = {"test_mean": float(np.mean(accs)), "test_spread": float(np.std(accs)), "macs_to_add_domain": 2 * tk * mpt}
        log(f"{d['name']} LoRA per domain: {100 * np.mean(accs):.2f}%")
    for s in LORA_DRAWS:
        params, heads, after = fresh_adapters(m, s), {}, {}
        for d in D:
            idx = draw(d["pool_y"], K, s)
            heads[d["name"]] = torch.nn.Linear(m.config.hidden_size, len(d["words"])).to(la.DEV)
            train(m, tok, heads[d["name"]], params, [d["pool_t"][i] for i in idx], d["pool_y"][idx], s)
            after[d["name"]] = la.lora_eval(m, heads[d["name"]], tok, d["test_t"], d["test_y"])[0]
        end = {d["name"]: la.lora_eval(m, heads[d["name"]], tok, d["test_t"], d["test_y"])[0] for d in D}
        res["sequence"].append({"right_after": after, "at_end": end})
        log(f"LoRA in sequence {s}: right after " + ", ".join(f"{k} {100 * v:.1f}" for k, v in after.items())
            + " | at end " + ", ".join(f"{k} {100 * v:.1f}" for k, v in end.items()))
    save_out("lora", res)


if __name__ == "__main__":
    phase = sys.argv[1] if len(sys.argv) > 1 else "all"
    for p in (("features", "prompt", "frozen", "lora") if phase == "all" else (phase,)):
        log(f"phase {p}")
        globals()[p]()
    log("done")
