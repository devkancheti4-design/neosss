"""The jar as a fine-tuner, vs backprop and a standard forward-only fine-tuner (MeZO-style).

A network (784 -> 256 -> 128 -> answer) is pretrained with backprop on MNIST digits
0-4, then fine-tuned to digits 5-9 with a fresh answer layer. Two settings: tune only
the answer layer (645 weights), or the last two layers (33,541 weights). The first
layer stays frozen.

The jar as optimizer: its players are candidate weight settings. The free player
holds the weights we keep. Hunters chase it, reading where it's heading; it evades
them; the data batch shakes everyone. When a hunter lands somewhere that does better
on the current batch, it catches the free player and becomes free: its weights are
kept. No gradients.

Budget: counted in network runs on a batch of 256. Backprop's backward pass is
counted as two extra runs. Settings picked on validation; 3 seeds.
"""
import sys
import time

import numpy as np
import torch
import torch.nn.functional as Fn

import bench_real as br

BATCH, BUDGET, CHECKS, SEEDS = 256, 30000, (500, 2000, 8000, 30000), (0, 1, 2)


def tasks():
    (Xtr, ytr), (Xva, yva), (Xte, yte) = [(X.cpu(), y.cpu()) for X, y in br.load("mnist")]
    part = lambda X, y, lo: (X[(y >= lo) & (y < lo + 5)], y[(y >= lo) & (y < lo + 5)] - lo)
    A = part(Xtr, ytr, 0)
    B = [part(X, y, 5) for X, y in ((Xtr, ytr), (Xva, yva), (Xte, yte))]
    return A, B


def pretrain(A, seed):
    torch.manual_seed(seed)
    net = torch.nn.Sequential(torch.nn.Linear(784, 256), torch.nn.ReLU(), torch.nn.Linear(256, 128), torch.nn.ReLU(),
                              torch.nn.Linear(128, 5))
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    X, y = A
    g = torch.Generator().manual_seed(seed)
    for _ in range(3):
        perm = torch.randperm(len(X), generator=g)
        for i in range(0, len(X), 128):
            idx = perm[i:i + 128]
            loss = Fn.cross_entropy(net(X[idx]), y[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
    return net


class Tunable:
    """The part being fine-tuned, as flat weight vectors, evaluated for many settings at once."""

    def __init__(self, net, which, seed):
        self.which = which
        W1, b1, W2, b2 = net[0].weight.data, net[0].bias.data, net[2].weight.data, net[2].bias.data
        self.first = lambda X: torch.relu(X @ W1.T + b1)
        g = torch.Generator().manual_seed(seed)
        head = torch.randn(5, 128, generator=g) * 0.01
        if which == "answer layer":
            self.front = lambda X: torch.relu(self.first(X) @ W2.T + b2)
            self.theta0 = torch.cat([head.flatten(), torch.zeros(5)])
        else:
            self.front = self.first
            self.theta0 = torch.cat([W2.T.flatten(), b2, head.T.flatten(), torch.zeros(5)])

    def logits(self, T, H):
        """T: settings x weights, H: batch x features (already through the frozen part)."""
        P = T.shape[0]
        if self.which == "answer layer":
            W, b = T[:, :640].view(P, 5, 128), T[:, 640:]
            return torch.einsum("bf,pkf->pbk", H, W) + b[:, None]
        W2, b2 = T[:, :256 * 128].view(P, 256, 128), T[:, 256 * 128:256 * 128 + 128]
        W3, b3 = T[:, 256 * 128 + 128:256 * 128 + 768].view(P, 128, 5), T[:, -5:]
        h = torch.relu(torch.einsum("bf,pfk->pbk", H, W2) + b2[:, None])
        return torch.einsum("pbf,pfk->pbk", h, W3) + b3[:, None]

    def losses(self, T, H, y):
        L = self.logits(T, H)
        return Fn.cross_entropy(L.reshape(-1, 5), y.repeat(T.shape[0]), reduction="none").view(T.shape[0], -1).mean(1)

    def accuracy(self, theta, H, y):
        with torch.no_grad():
            return (self.logits(theta[None], H)[0].argmax(1) == y).float().mean().item()


def batches(n, seed):
    g = torch.Generator().manual_seed(seed)
    while True:
        perm = torch.randperm(n, generator=g)
        for i in range(0, n - BATCH + 1, BATCH):
            yield perm[i:i + BATCH]


def run_jar(tu, H, y, check, speed, seed, players=16, lead=3.0, friction=0.8):
    g = torch.Generator().manual_seed(seed)
    d = tu.theta0.numel()
    unit = lambda v: v / (v.norm(dim=-1, keepdim=True) + 1e-12)
    x = tu.theta0[None].repeat(players, 1) + speed * unit(torch.randn(players, d, generator=g)) * torch.rand(players, 1, generator=g)
    v = torch.zeros_like(x)
    free, immune, cool, runs = 0, -1, 0, 0
    feed = batches(len(H), seed)
    while runs < BUDGET:
        idx = next(feed)
        shake = unit(torch.randn(players, d, generator=g))
        heading = x[free] + lead * v[free]
        acc = 0.6 * speed * unit(heading[None] - x) + 0.4 * speed * shake
        away = x[free][None] - (x + lead * v)
        dist = away.norm(dim=1, keepdim=True) + 1e-12
        w = away / dist * torch.exp(-dist / (5 * speed))
        w[free] = 0
        acc[free] = 0.6 * speed * unit(w.sum(0)) + 0.4 * speed * shake[free]
        v = friction * v + acc
        top = torch.full((players, 1), speed)
        top[free] = 1.5 * speed
        v = v * torch.clamp(top / (v.norm(dim=1, keepdim=True) + 1e-12), max=1.0)
        x = x + v
        with torch.no_grad():
            L = tu.losses(x, H[idx], y[idx])
        runs += players
        cool = max(0, cool - 1)
        hunters = L.clone()
        hunters[free] = float("inf")
        if cool:
            hunters[immune] = float("inf")
        best = int(hunters.argmin())
        if hunters[best] < L[free]:                       # a hunter doing better catches the free one
            immune, cool, free = free, 5, best
        check(runs, x[free])


def run_mezo(tu, H, y, check, lr, seed, eps=1e-3):
    g = torch.Generator().manual_seed(seed)
    theta, runs = tu.theta0.clone(), 0
    feed = batches(len(H), seed)
    while runs < BUDGET:
        idx = next(feed)
        z = torch.randn(theta.numel(), generator=g)
        with torch.no_grad():
            L = tu.losses(torch.stack([theta + eps * z, theta - eps * z]), H[idx], y[idx])
        theta = theta - lr * (L[0] - L[1]) / (2 * eps) * z
        runs += 2
        check(runs, theta)


def run_backprop(tu, H, y, check, lr, seed):
    torch.manual_seed(seed)
    theta = tu.theta0.clone().requires_grad_(True)
    opt = torch.optim.Adam([theta], lr=lr)
    runs, feed = 0, batches(len(H), seed)
    while runs < BUDGET:
        idx = next(feed)
        loss = tu.losses(theta[None], H[idx], y[idx])[0]
        opt.zero_grad()
        loss.backward()
        opt.step()
        runs += 3                                          # one forward, backward counted as two
        check(runs, theta.detach())


def closed_form(tu, Htr, ytr, Hva, yva, Hte, yte):
    """Reference: the answer layer fitted in closed form (ridge) on frozen features."""
    Z = lambda H: torch.cat([H, torch.ones(len(H), 1)], 1)
    best = None
    for lam in (1e-2, 1, 100):
        A = Z(Htr)
        W = torch.linalg.solve(A.T @ A + lam * torch.eye(A.shape[1]), A.T @ torch.eye(5)[ytr])
        va = ((Z(Hva) @ W).argmax(1) == yva).float().mean().item()
        te = ((Z(Hte) @ W).argmax(1) == yte).float().mean().item()
        best = max(best or (va, te), (va, te))
    return best


if __name__ == "__main__":
    torch.set_num_threads(8)
    t0 = time.time()
    A, B = tasks()
    grids = {"jar as optimizer (your idea)": (run_jar, (0.03, 0.1, 0.3, 1.0)),
             "MeZO-style forward-only": (run_mezo, (1e-5, 1e-4, 1e-3)),
             "backprop fine-tuning": (run_backprop, (1e-3, 3e-3))}
    which_list = sys.argv[1:] or ["answer layer", "last two layers"]
    for which in which_list:
        print(f"\nfine-tuning the {which}: validation accuracy on digits 5-9 by network runs used "
              f"(settings picked on validation, mean of {len(SEEDS)} seeds)", flush=True)
        print(f"{'method':32s}" + "".join(f"{f'{c:,} runs':>13s}" for c in CHECKS) + f"{'test':>9s}", flush=True)
        rows = {}
        for seed in SEEDS:
            net = pretrain(A, seed)
            tu = Tunable(net, which, seed)
            (Xtr, ytr), (Xva, yva), (Xte, yte) = B
            with torch.no_grad():
                Htr, Hva, Hte = tu.front(Xtr), tu.front(Xva), tu.front(Xte)
            if which == "answer layer":
                rows.setdefault("closed-form answer layer (reference)", []).append(closed_form(tu, Htr, ytr, Hva, yva, Hte, yte))
            for name, (fn, grid) in grids.items():
                best = None
                for setting in grid:
                    curve, final = {}, {}

                    def check(runs, theta):
                        for c in CHECKS:
                            if c not in curve and runs >= c:
                                curve[c] = tu.accuracy(theta, Hva, yva)
                                if c == CHECKS[-1]:
                                    final["test"] = tu.accuracy(theta, Hte, yte)
                    fn(tu, Htr, ytr, check, setting, seed)
                    if best is None or curve[CHECKS[-1]] > best[0][CHECKS[-1]]:
                        best = (curve, final["test"])
                rows.setdefault(name, []).append(best)
        for name, runs in rows.items():
            if name.startswith("closed"):
                te = np.mean([r[1] for r in runs])
                print(f"{name:32s}" + "".join(f"{'':>13s}" for _ in CHECKS) + f"{100 * te:8.1f}%", flush=True)
                continue
            cells = [np.mean([r[0][c] for r in runs]) for c in CHECKS]
            te = np.mean([r[1] for r in runs])
            print(f"{name:32s}" + "".join(f"{100 * v:12.1f}%" for v in cells) + f"{100 * te:8.1f}%", flush=True)
    print(f"\n({time.time() - t0:.0f}s)")
