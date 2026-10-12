"""BACKPROP on the identical mixed stream (allaws_test.make_skills: the same 12 skills, training facts and unseen questions).
   python3 stream_backprop.py [seeds...]
Encoding: a question is the multi-hot of its part symbols; the answer is a class over the symbols; at evaluation the network
answers with the most likely of that skill's possible answers (the jar also chooses among its own answer symbols).
Backprop never abstains. Three rivals:
  SEQUENTIAL  one network (all symbols -> 512 -> 512 -> all symbols) learns the stream as the jar does: batch after batch in
              order, 500 full-batch AdamW steps per batch (lr 1e-3, weight decay 1.0, as per skill), no replay. (A dev run on
              seed 109 with 100 steps and weight decay 0.01 did not even learn a skill right after its own data; the budget
              was raised before the test.) Each skill is scored right
              after its own data ended, and at the end of the stream (forgetting).
  PER SKILL   a separate network per skill (its symbols -> 256 -> 256 -> its symbols), told which skill a question belongs
              to, trained on all of that skill's data at once: AdamW lr 1e-3, weight decay 1.0 (the setting that lets
              modular arithmetic generalize), up to 5,000 full-batch steps, the step picked on a 10% validation split.
  JOINT       one network trained on every skill's data at once (not a stream): AdamW lr 1e-3, weight decay 1.0, batch
              1,024, 20,000 steps (dev seed 109: 5,000 were not enough), the step picked on a 10% validation split.
Writes stream_backprop_results.json."""
import json
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

import allaws_test as aw

torch.set_num_threads(4)


def multihot(P, n):
    X = torch.zeros(len(P), n)
    X.scatter_(1, torch.as_tensor(P, dtype=torch.long), 1.0)
    return X


def mlp(n_in, n_out, h):
    return torch.nn.Sequential(torch.nn.Linear(n_in, h), torch.nn.ReLU(), torch.nn.Linear(h, h), torch.nn.ReLU(), torch.nn.Linear(h, n_out))


def answer(net, X, wholes):
    with torch.no_grad():
        logits = net(X)[:, torch.as_tensor(wholes)]
    return np.asarray(wholes)[logits.argmax(1).numpy()]


def train_best(net, X, y, Xv, yv, wholes, steps, wd, bs=None, seed=0):
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=wd)
    g = torch.Generator().manual_seed(seed)
    best, state = -1.0, None
    for s in range(1, steps + 1):
        if bs is None:
            idx = slice(None)
        else:
            idx = torch.randint(len(X), (bs,), generator=g)
        loss = F.cross_entropy(net(X[idx]), y[idx])
        opt.zero_grad(); loss.backward(); opt.step()
        if s % 100 == 0 or s == steps:
            v = float((answer(net, Xv, wholes) == yv.numpy()).mean())
            if v > best:
                best, state = v, {k: t.clone() for k, t in net.state_dict().items()}
    net.load_state_dict(state)
    return best


def run(seed):
    torch.manual_seed(seed)
    sk, n_sym = aw.make_skills(seed)
    res = {"seed": seed}
    # SEQUENTIAL
    t0 = time.time()
    net = mlp(n_sym, n_sym, 512)
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1.0)
    stream = [(i, sk_i["P"][j], int(sk_i["W"][j])) for i, sk_i in enumerate(sk) for j in range(sk_i["n_tr"])]
    just = {}
    for b in range(0, len(stream), aw.BATCH):
        chunk = stream[b:b + aw.BATCH]
        # facts of one batch may have different widths: one multi-hot handles them all
        X = torch.zeros(len(chunk), n_sym)
        for r, (_, parts, _) in enumerate(chunk):
            X[r, torch.as_tensor(parts, dtype=torch.long)] = 1.0
        y = torch.tensor([w for _, _, w in chunk])
        for _ in range(500):
            loss = F.cross_entropy(net(X), y); opt.zero_grad(); loss.backward(); opt.step()
        ended = {i for i, _, _ in chunk if b + aw.BATCH >= sum(s["n_tr"] for s in sk[:i + 1])}
        for i in ended:
            if i not in just:
                s = sk[i]
                just[i] = float((answer(net, multihot(s["P"][s["n_tr"]:], n_sym), s["wholes"]) == s["W"][s["n_tr"]:]).mean())
    end = [float((answer(net, multihot(s["P"][s["n_tr"]:], n_sym), s["wholes"]) == s["W"][s["n_tr"]:]).mean()) for s in sk]
    res["sequential"] = {"just_learned": [just.get(i) for i in range(len(sk))], "end": end, "seconds": time.time() - t0}
    # PER SKILL
    t0 = time.time()
    per = []
    for i, s in enumerate(sk):
        lo, hi = s["off"], (sk[i + 1]["off"] if i + 1 < len(sk) else n_sym)
        n = hi - lo
        P, W = s["P"] - lo, s["W"] - lo
        ntr = s["n_tr"]; nv = max(1, ntr // 10)
        perm = np.random.default_rng(seed).permutation(ntr)
        tr, va = perm[nv:], perm[:nv]
        net = mlp(n, n, 256)
        wh = s["wholes"] - lo
        train_best(net, multihot(P[tr], n), torch.tensor(W[tr]), multihot(P[va], n), torch.tensor(W[va]), wh, 5000, 1.0, seed=seed)
        per.append(float((answer(net, multihot(P[ntr:], n), wh) == W[ntr:]).mean()))
    res["per_skill"] = {"end": per, "seconds": time.time() - t0}
    # JOINT
    t0 = time.time()
    Xs, ys, Xv, yv, wh_all = [], [], [], [], set()
    for s in sk:
        ntr = s["n_tr"]; nv = max(1, ntr // 10)
        perm = np.random.default_rng(seed).permutation(ntr)
        Xs.append(multihot(s["P"][perm[nv:]], n_sym)); ys.append(torch.tensor(s["W"][perm[nv:]]))
        Xv.append(multihot(s["P"][perm[:nv]], n_sym)); yv.append(torch.tensor(s["W"][perm[:nv]]))
        wh_all |= set(s["wholes"].tolist())
    net = mlp(n_sym, n_sym, 512)
    wh_all = np.array(sorted(wh_all))
    train_best(net, torch.cat(Xs), torch.cat(ys), torch.cat(Xv), torch.cat(yv), wh_all, 20000, 1.0, bs=1024, seed=seed)
    joint = [float((answer(net, multihot(s["P"][s["n_tr"]:], n_sym), s["wholes"]) == s["W"][s["n_tr"]:]).mean()) for s in sk]
    res["joint"] = {"end": joint, "seconds": time.time() - t0}
    res["skills"] = [f"{s['kind']} {s['n']}" for s in sk]
    return res


if __name__ == "__main__":
    seeds = [int(a) for a in sys.argv[1:]] or [120, 121, 122]
    out = []
    for seed in seeds:
        r = run(seed)
        out.append(r)
        json.dump(out, open("stream_backprop_results.json", "w"), indent=1)
        names = r["skills"]
        for arm in ("sequential", "per_skill", "joint"):
            vals = r[arm]["end"]
            real = [v for v, nme in zip(vals, names) if not nme.startswith("noise")]
            print(f"seed {seed} backprop {arm:10s}: skills >= 90%: {sum(v >= 0.9 for v in real)} of 11 | "
                  + " ".join(f"{nme}:{round(100 * v)}" for nme, v in zip(names, vals)) + f" | {r[arm]['seconds']:.0f}s", flush=True)
        jl = r["sequential"]["just_learned"]
        print(f"seed {seed} backprop sequential, each skill right after its own data: " + " ".join(f"{nme}:{round(100 * v) if v is not None else '-'}" for nme, v in zip(names, jl)), flush=True)
