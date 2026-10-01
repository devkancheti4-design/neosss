"""Forward-Forward (Hinton 2022), a strong supervised version, on the jar's image tests
(predictions: PREDICTIONS_rivals2.md, part B).   python3 ff_test.py mnist|fashion|cifar10 [threads]

4 hidden layers x 2,000 ReLU units; each layer's input length-normalized; the label replaces the
first 10 inputs (one-hot scaled to the image maximum); positive = true label, negative = a HARD
wrong label (Hinton's method: sampled in proportion to the network's own current preference among the
wrong labels); goodness = mean squared activity; per-layer loss softplus(theta - g_pos) +
softplus(g_neg - theta), each layer trained by its own Adam on its own loss (no backprop between
layers); batch 100. Full data: 60 epochs (Hinton's MNIST run), learning rate constant for the first
half, then falling linearly toward 0 (as in Hinton's code), best validation epoch kept. Few-shot:
constant learning rate, the step count (300 / 1000 / 2000) picked on validation. Prediction: the label whose embedding gives the highest goodness
summed over layers 2-4.
Correction before any test run (see PREDICTIONS_rivals2.md, addendum): the committed learning rates
(<= 3e-3) left Forward-Forward below chance on validation; the grid was moved up on validation only.
"""
import json
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

import bench_real as br
import fashion_data as fd

DATA = sys.argv[1]
torch.set_num_threads(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
SIZES, BATCH = (2000, 2000, 2000, 2000), 100
SHOTS, PRACTICE, DRAWS = (1, 5, 10, 50), (100, 101, 102), range(10)
t0 = time.time()
log = lambda s: print(f"[FF {DATA}] {s}  ({time.time() - t0:.0f}s)", flush=True)

(Xtr, ytr), (Xva, yva), (Xte, yte) = [(X.cpu().float().reshape(len(X), -1), y.cpu())
                                      for X, y in (fd.load() if DATA == "fashion" else br.load(DATA))]


def embed(X, y):
    Z = X.clone()
    Z[:, :10] = 0.0
    Z[torch.arange(len(X)), y] = X.max(1).values
    return Z


class FF:
    def __init__(self, d_in, lr, theta, seed):
        torch.manual_seed(seed)
        dims = (d_in,) + SIZES
        self.layers = [torch.nn.Linear(a, b) for a, b in zip(dims[:-1], dims[1:])]
        self.opts = [torch.optim.Adam(l.parameters(), lr=lr) for l in self.layers]
        self.theta = theta

    @torch.no_grad()
    def goodness(self, X):
        good = torch.zeros(len(X), 10)
        for c in range(10):
            h = embed(X, torch.full((len(X),), c))
            for k, layer in enumerate(self.layers):
                h = F.relu(layer(h / (h.norm(dim=1, keepdim=True) + 1e-8)))
                if k >= 1:
                    good[:, c] += h.pow(2).mean(1)
        return good

    def step(self, X, y, g):
        gd = self.goodness(X)
        gd[torch.arange(len(y)), y] = float("-inf")
        wrong = torch.multinomial(torch.softmax(gd, 1), 1, generator=g).squeeze(1)
        hp, hn = embed(X, y), embed(X, wrong)
        for layer, opt in zip(self.layers, self.opts):
            hp = hp / (hp.norm(dim=1, keepdim=True) + 1e-8)
            hn = hn / (hn.norm(dim=1, keepdim=True) + 1e-8)
            ap, an = F.relu(layer(hp)), F.relu(layer(hn))
            loss = (F.softplus(self.theta - ap.pow(2).mean(1)) + F.softplus(an.pow(2).mean(1) - self.theta)).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            hp, hn = ap.detach(), an.detach()

    def predict(self, X):
        return torch.cat([self.goodness(X[i:i + 1000]).argmax(1) for i in range(0, len(X), 1000)])


def train(idx, lr, theta, epochs, seed, val=False):
    """Returns the model (and, with val=True, the best-validation epoch's test accuracy)."""
    m = FF(Xtr.shape[1], lr, theta, seed)
    g = torch.Generator().manual_seed(seed)
    idx = torch.as_tensor(idx)
    best = (-1.0, None, 0)
    for ep in range(epochs):
        for opt in m.opts:                              # constant, then linear decay in the second half
            for group in opt.param_groups:
                group["lr"] = lr * min(1.0, 2 * (epochs - ep) / epochs)
        perm = idx[torch.randperm(len(idx), generator=g)]
        for i in range(0, len(perm), BATCH):
            b = perm[i:i + BATCH]
            m.step(Xtr[b], ytr[b], g)
        if val:
            v = (m.predict(Xva) == yva).float().mean().item()
            if v > best[0]:
                best = (v, (m.predict(Xte) == yte).float().mean().item(), ep + 1)
            log(f"  epoch {ep + 1}: val {100 * v:.2f}%")
    return m, best


def train_steps(idx, lr, theta, checks, seed, X, y):
    """Few-shot: constant learning rate, accuracy on (X, y) at each step count in checks."""
    m = FF(Xtr.shape[1], lr, theta, seed)
    g = torch.Generator().manual_seed(seed)
    idx, accs = torch.as_tensor(idx), {}
    for step in range(1, max(checks) + 1):
        b = idx if len(idx) <= BATCH else idx[torch.randperm(len(idx), generator=g)[:BATCH]]
        m.step(Xtr[b], ytr[b], g)
        if step in checks:
            accs[step] = (m.predict(X) == y).float().mean().item()
    return accs


out = {"data": DATA, "sizes": SIZES}
all_idx = np.arange(len(ytr))
quick = {}
for lr in (0.03, 0.1, 0.3):
    for th in (1.0, 2.0):
        m, _ = train(all_idx, lr, th, 2, 0)
        quick[(lr, th)] = (m.predict(Xva) == yva).float().mean().item()
        log(f"full-data setting lr {lr} theta {th}: val after 2 epochs {100 * quick[(lr, th)]:.2f}%")
lr, th = max(quick, key=quick.get)
_, (va, te, ep) = train(all_idx, lr, th, 60, 0, val=True)
out["full"] = {"lr": lr, "theta": th, "best_epoch": ep, "val": va, "test": te}
log(f"FULL DATA: test {100 * te:.2f}% (best validation epoch {ep}, lr {lr}, theta {th})")
json.dump(out, open(f"ff_results_{DATA}.json", "w"), indent=1)

if DATA in ("mnist", "fashion"):
    few = {}
    yy = ytr.numpy()
    draw = lambda k, s: np.concatenate([np.random.default_rng(s).choice(np.flatnonzero(yy == c), k, replace=False) for c in range(10)])
    CHECKS = (300, 1000, 2000)
    for k in SHOTS:
        vals = {}
        for lr in (0.03, 0.1):
            for th in (1.0, 2.0):
                runs = [train_steps(draw(k, s), lr, th, CHECKS, s, Xva, yva) for s in PRACTICE]
                for c in CHECKS:
                    vals[(lr, th, c)] = float(np.mean([r[c] for r in runs]))
        lr, th, st = max(vals, key=vals.get)
        accs = np.array([train_steps(draw(k, s), lr, th, (st,), s, Xte, yte)[st] for s in DRAWS])
        few[k] = {"mean": float(accs.mean()), "spread": float(accs.std()), "lr": lr, "theta": th, "steps": st,
                  "practice_val": vals[(lr, th, st)]}
        log(f"few-shot k = {k:2d}: {100 * accs.mean():.1f}% +- {100 * accs.std():.1f} (lr {lr}, theta {th}, {st} steps)")
        out["fewshot"] = few
        json.dump(out, open(f"ff_results_{DATA}.json", "w"), indent=1)
log("done")
