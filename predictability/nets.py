"""Backprop rivals for the predictability / scaling test, many runs trained side by side (one batched set of weights per run,
so runs never interact). a + b = c (mod p); every net answers every question with its most likely c.
  net    same size as the jar twins (32p numbers): shared embedding -> ReLU layer -> p answers
  phase  same size AND same form: 32 phases per symbol, answer = the c whose phases best equal phase(a) + phase(b);
         trained by Adam on cross-entropy (the jar's representation, trained by backprop instead of by the laws)
  big    128-wide embedding, 512 hidden units: 10x or more the jar's size
AdamW with a learning rate and weight decay per run; minibatches drawn from each run's own facts."""
import math
import time

import numpy as np
import torch

DEV = "mps" if torch.backends.mps.is_available() else "cpu"


def shape_for(kind, p):
    """(k, w): embedding width and hidden width; 'net' is solved so that 2pk + 2kw + w is as close as possible to 32p."""
    if kind == "big":
        return 128, 512
    best = None
    for k in range(4, 17):
        for w in (16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024):
            n = 2 * p * k + 2 * k * w + w
            if n <= 32 * p * 1.02 and w >= 2 * k:
                s = (n, k)
                if best is None or s > best[0]:
                    best = (s, k, w)
    return best[1], best[2]


def n_params(kind, p):
    if kind == "phase":
        return 32 * p + 1
    k, w = shape_for(kind, p)
    return 2 * p * k + 2 * k * w + w


def init(kind, p, seeds):
    P = []
    for s in seeds:
        g = torch.Generator().manual_seed(int(s))
        if kind == "phase":
            P.append([torch.rand(p, 32, generator=g) * 2 * math.pi, torch.tensor([2.0])])
        else:
            k, w = shape_for(kind, p)
            P.append([torch.randn(p, k, generator=g) / math.sqrt(k), torch.randn(k, w, generator=g) / math.sqrt(k), torch.zeros(w),
                      torch.randn(w, k, generator=g) / math.sqrt(w), torch.randn(p, k, generator=g) / math.sqrt(k)])
    return [torch.stack(t).to(DEV).requires_grad_(True) for t in zip(*P)]


def logits(kind, P, r, a, b):
    if kind == "phase":
        th, sc = P
        s = th[r, a] + th[r, b]
        return (torch.cos(s) @ torch.cos(th).transpose(1, 2) + torch.sin(s) @ torch.sin(th).transpose(1, 2)) / 32 * torch.exp(sc)[:, :, None]
    E, W1, b1, W2, U = P
    h = torch.relu((E[r, a] + E[r, b]) @ W1 + b1[:, None])
    return h @ W2 @ U.transpose(1, 2)


def train(kind, p, runs, steps, batch, every=1000, log=None, warm=100):
    """runs: list of dicts(seed, A, B, C = training facts, lr, wd, Qa, Qb, Qc = questions). Returns per run the answers at every
    evaluation (steps / every, questions) and training loss; nothing is picked here."""
    R = len(runs)
    P = init(kind, p, [r["seed"] for r in runs])
    n = torch.tensor([len(r["A"]) for r in runs], device=DEV)
    mx = int(n.max())
    pad = lambda key: torch.tensor(np.stack([np.pad(r[key], (0, mx - len(r[key]))) for r in runs]), device=DEV)
    A, B, C = pad("A"), pad("B"), pad("C")
    Qa, Qb = (torch.tensor(np.stack([r[q] for r in runs]), device=DEV) for q in ("Qa", "Qb"))
    lr = torch.tensor([r["lr"] for r in runs], device=DEV, dtype=torch.float32)
    wd = torch.tensor([r["wd"] for r in runs], device=DEV, dtype=torch.float32)
    ri = torch.arange(R, device=DEV)[:, None]
    m1 = [torch.zeros_like(x) for x in P]; m2 = [torch.zeros_like(x) for x in P]
    gen = torch.Generator(device="cpu").manual_seed(12345)
    outs, losses, t0 = [], [], time.time()
    for t in range(1, steps + 1):
        idx = (torch.rand(R, batch, generator=gen).to(DEV) * n[:, None]).long().clamp(max=mx - 1)
        a, b, c = A[ri, idx], B[ri, idx], C[ri, idx]
        L = logits(kind, P, ri, a, b)
        ce = (torch.logsumexp(L, 2) - L.gather(2, c[:, :, None])[:, :, 0]).mean(1)
        G = torch.autograd.grad(ce.sum(), P)
        with torch.no_grad():
            s = min(1.0, t / warm)
            for x, g, u, v in zip(P, G, m1, m2):
                sh = (R,) + (1,) * (x.dim() - 1)
                u.mul_(0.9).add_(g, alpha=0.1); v.mul_(0.98).addcmul_(g, g, value=0.02)
                x.mul_(1 - (lr * wd * s).view(sh))
                x.sub_((lr * s).view(sh) * (u / (1 - 0.9 ** t)) / ((v / (1 - 0.98 ** t)).sqrt() + 1e-8))
        if t % every == 0:
            with torch.no_grad():
                o = torch.cat([logits(kind, P, ri, Qa[:, i:i + 500], Qb[:, i:i + 500]).argmax(2) for i in range(0, Qa.shape[1], 500)], 1)
            outs.append(o.cpu().numpy().astype(np.int32)); losses.append(ce.detach().cpu().numpy())
            if log:
                acc = [(outs[-1][i] == runs[i]["Qc"]).mean() for i in range(R)]
                log(t, acc, losses[-1], time.time() - t0)
    return np.stack(outs), np.stack(losses), time.time() - t0
