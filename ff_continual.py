"""Forward-Forward vs the jar on learning new data without forgetting (predictions:
PREDICTIONS_ff_continual.md).   python3 ff_continual.py A|B [threads]      (SEED=0|1)
Sequential, no replay, exactly as the jar's online tests (online_test.py):
A: digits 0-4, then digits 5-9 (10 label slots).
B: MNIST, then Fashion-MNIST (20 label slots: Fashion classes are labels 10-19, so labels never collide).
Forward-Forward as in ff_test.py (4 x 2,000 ReLU units, hard negatives, batch 100, goodness = mean
squared activity, its own Adam per layer, prediction from layers 2-4) with the full-data settings
picked on validation there (lr 0.1, theta 2). 20 epochs per phase (the jar used 20 passes), Hinton's
schedule (constant, then linear decay) restarted for each phase; the same network and optimizers go on
into phase 2. Reported after each phase: old test accuracy (choosing among old labels only, like the
jar's old concepts), new test accuracy (new labels only), and everything together (all labels).
"""
import json
import os
import sys
import time

import torch
import torch.nn.functional as F

import bench_real as br
import fashion_data as fd

MODE = sys.argv[1]
torch.set_num_threads(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
SEED = int(os.environ.get("SEED", 0))
SIZES, BATCH, LR, THETA, EPOCHS = (2000, 2000, 2000, 2000), 100, 0.1, 2.0, 20
NLAB = 10 if MODE == "A" else 20
t0 = time.time()
log = lambda s: print(f"[FF continual {MODE} s{SEED}] {s}  ({time.time() - t0:.0f}s)", flush=True)


def embed(X, y):
    Z = X.clone()
    Z[:, :NLAB] = 0.0
    Z[torch.arange(len(X)), y] = X.max(1).values
    return Z


class FF:
    def __init__(self, d_in, seed):
        torch.manual_seed(seed)
        dims = (d_in,) + SIZES
        self.layers = [torch.nn.Linear(a, b) for a, b in zip(dims[:-1], dims[1:])]
        self.opts = [torch.optim.Adam(l.parameters(), lr=LR) for l in self.layers]

    @torch.no_grad()
    def goodness(self, X, labels):
        good = torch.zeros(len(X), len(labels))
        for j, c in enumerate(labels):
            h = embed(X, torch.full((len(X),), c))
            for k, layer in enumerate(self.layers):
                h = F.relu(layer(h / (h.norm(dim=1, keepdim=True) + 1e-8)))
                if k >= 1:
                    good[:, j] += h.pow(2).mean(1)
        return good

    def step(self, X, y, g, cand=None):
        cand = list(range(NLAB)) if cand is None else cand      # NEG=task: only the current task's labels
        lab = torch.tensor(cand)
        gd = self.goodness(X, cand)
        gd[y[:, None] == lab[None, :]] = float("-inf")
        wrong = lab[torch.multinomial(torch.softmax(gd, 1), 1, generator=g).squeeze(1)]
        hp, hn = embed(X, y), embed(X, wrong)
        for layer, opt in zip(self.layers, self.opts):
            hp = hp / (hp.norm(dim=1, keepdim=True) + 1e-8)
            hn = hn / (hn.norm(dim=1, keepdim=True) + 1e-8)
            ap, an = F.relu(layer(hp)), F.relu(layer(hn))
            loss = (F.softplus(THETA - ap.pow(2).mean(1)) + F.softplus(an.pow(2).mean(1) - THETA)).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            hp, hn = ap.detach(), an.detach()

    def predict(self, X, labels):
        lab = torch.tensor(labels)
        return torch.cat([lab[self.goodness(X[i:i + 1000], labels).argmax(1)] for i in range(0, len(X), 1000)])


def phase(m, X, y, g, lr=None):
    lr = LR if lr is None else lr
    cand = sorted(set(y.tolist())) if os.environ.get("NEG") == "task" else None
    for ep in range(EPOCHS):
        for opt in m.opts:
            for group in opt.param_groups:
                group["lr"] = lr * min(1.0, 2 * (EPOCHS - ep) / EPOCHS)
        perm = torch.randperm(len(X), generator=g)
        for i in range(0, len(X), BATCH):
            b = perm[i:i + BATCH]
            m.step(X[b], y[b], g, cand)


acc = lambda m, X, y, labels: (m.predict(X, labels) == y).float().mean().item()
mn = [(X.cpu().float().reshape(len(X), -1), y.cpu()) for X, y in br.load("mnist")]
if os.environ.get("SMOKE"):                     # tiny run to catch bugs, not a result
    EPOCHS = 1
    mn = [(X[:3000], y[:3000]) for X, y in mn]
if MODE == "A":
    (Xtr, ytr), (Xte, yte) = mn[0], mn[2]
    Xo, yo, Xn, yn = Xtr[ytr < 5], ytr[ytr < 5], Xtr[ytr >= 5], ytr[ytr >= 5]
    Xo_te, yo_te, Xn_te, yn_te = Xte[yte < 5], yte[yte < 5], Xte[yte >= 5], yte[yte >= 5]
    old_lab, new_lab = list(range(5)), list(range(5, 10))
else:
    fa = [(X.cpu().float().reshape(len(X), -1), y.cpu() + 10) for X, y in fd.load()]
    if os.environ.get("SMOKE"):
        fa = [(X[:3000], y[:3000]) for X, y in fa]
    (Xo, yo), (Xn, yn) = mn[0], fa[0]
    (Xo_te, yo_te), (Xn_te, yn_te) = mn[2], fa[2]
    old_lab, new_lab = list(range(10)), list(range(10, 20))
X_all, y_all = torch.cat([Xo_te, Xn_te]), torch.cat([yo_te, yn_te])
all_lab = old_lab + new_lab

m = FF(Xo.shape[1], SEED)
g = torch.Generator().manual_seed(SEED)
out = {"mode": MODE, "seed": SEED, "epochs_per_phase": EPOCHS, "lr": LR, "theta": THETA}
phase(m, Xo, yo, g)
out["after_old"] = {"old": acc(m, Xo_te, yo_te, old_lab)}
log(f"after the old data: old test {100 * out['after_old']['old']:.2f}% (old labels only)")
LR2 = [float(v) for v in os.environ.get("LR2", "").split(",") if v]
if not LR2:
    phase(m, Xn, yn, g)
    out["after_new"] = {"old": acc(m, Xo_te, yo_te, old_lab), "new": acc(m, Xn_te, yn_te, new_lab),
                        "all": acc(m, X_all, y_all, all_lab), "old_all_labels": acc(m, Xo_te, yo_te, all_lab)}
else:
    # follow-up: the phase-2 learning rate picked on NEW-data validation only (the old data is never consulted)
    import copy
    Xn_va, yn_va = (mn[1][0][mn[1][1] >= 5], mn[1][1][mn[1][1] >= 5]) if MODE == "A" else (fa[1][0], fa[1][1])
    runs = {}
    for lr2 in LR2:
        m2, g2 = copy.deepcopy(m), torch.Generator().manual_seed(SEED * 100 + 7)
        phase(m2, Xn, yn, g2, lr2)
        runs[lr2] = {"new_val": acc(m2, Xn_va, yn_va, new_lab), "old": acc(m2, Xo_te, yo_te, old_lab),
                     "new": acc(m2, Xn_te, yn_te, new_lab), "all": acc(m2, X_all, y_all, all_lab),
                     "old_all_labels": acc(m2, Xo_te, yo_te, all_lab)}
        log(f"phase-2 lr {lr2}: new validation {100 * runs[lr2]['new_val']:.2f}%")
    best = max(LR2, key=lambda v: runs[v]["new_val"])
    out["phase2_lr_grid"] = {str(k): v for k, v in runs.items()}
    out["phase2_lr"] = best
    out["after_new"] = runs[best]
a = out["after_new"]
log(f"after the new data: old test {100 * a['old']:.2f}% (old labels only; was {100 * out['after_old']['old']:.2f}%), "
    f"new test {100 * a['new']:.2f}%, everything together {100 * a['all']:.2f}% "
    f"(old test with all labels {100 * a['old_all_labels']:.2f}%)" + (f"  [phase-2 lr {out['phase2_lr']}]" if LR2 else ""))
if not os.environ.get("SMOKE"):
    out["negatives"] = os.environ.get("NEG", "all")
    json.dump(out, open(f"ff_continual_{MODE}_s{SEED}{'_lr2' if LR2 else ''}{'_task' if os.environ.get('NEG') == 'task' else ''}.json", "w"), indent=1)
