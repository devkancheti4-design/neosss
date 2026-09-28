"""Long-delay recall: the memory jar's rivals, trained with backprop (plus the reservoir).

Same task and data as the jar (recall_test.make_episodes; SYMBOLS sets the number of symbols),
same splits (2,000 train, 500 validation, 500 test), and for seed s at delay D exactly the
test episodes the jar was scored on (replicate.recall uses seed 10**7 + 1000*s + D).

Rivals:
  transformer  2 layers, width 64, 4 heads, full attention over the whole episode
  mamba        2 selective state-space layers (Mamba design: input-dependent step, B and C,
               causal conv, SiLU gate), width 64, state 16; plain PyTorch, sequential scan
  lstm         1 layer, 128 hidden
  reservoir    standard echo state network, 500 units, continuous stream like the jar
Backprop models see each episode on its own (state reset per episode); the jar and the
reservoir run all episodes back to back, never reset. Learning rate picked on the FIRST seed's
validation from {3e-4, 1e-3, 3e-3}, then used unchanged for the other seeds; up to MAX_EPOCHS
epochs, stop early at 99.8% validation or after PATIENCE epochs without improvement; test
scored at the best validation epoch.
"""
import json
import math
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

import recall_test as rt

OUT = os.environ.get("OUT", "race_models")
MAX_EPOCHS, PATIENCE, BATCH, WIDTH = int(os.environ.get("MAX_EPOCHS", 30)), 8, 32, 64
LRS = (3e-4, 1e-3, 3e-3)


def data(D, seed):
    return rt.make_episodes(rt.TRAIN + rt.VAL + rt.TEST, D, seed=10 ** 7 + 1000 * seed + D)


class RMSNorm(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.w = nn.Parameter(torch.ones(d))

    def forward(self, x):
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + 1e-5) * self.w


class MambaBlock(nn.Module):
    """One Mamba layer (Gu & Dao 2023): selective scan with input-dependent step, B and C."""

    def __init__(self, d, d_state=16, expand=2, d_conv=4):
        super().__init__()
        di, self.ds, self.rank = expand * d, d_state, max(1, math.ceil(d / 16))
        self.norm = RMSNorm(d)
        self.in_proj = nn.Linear(d, 2 * di, bias=False)
        self.conv = nn.Conv1d(di, di, d_conv, groups=di, padding=d_conv - 1)
        self.x_proj = nn.Linear(di, self.rank + 2 * d_state, bias=False)
        self.dt_proj = nn.Linear(self.rank, di)
        dt = torch.exp(torch.rand(di) * (math.log(0.1) - math.log(1e-3)) + math.log(1e-3))
        with torch.no_grad():
            self.dt_proj.bias.copy_(dt + torch.log(-torch.expm1(-dt)))      # softplus(bias) = dt
        self.A_log = nn.Parameter(torch.log(torch.arange(1, d_state + 1, dtype=torch.float32)).repeat(di, 1))
        self.D = nn.Parameter(torch.ones(di))
        self.out_proj = nn.Linear(di, d, bias=False)

    def forward(self, x):
        B, T, _ = x.shape
        u, z = self.in_proj(self.norm(x)).chunk(2, -1)
        u = F.silu(self.conv(u.transpose(1, 2))[..., :T].transpose(1, 2))
        dt, Bm, Cm = self.x_proj(u).split([self.rank, self.ds, self.ds], -1)
        dt = F.softplus(self.dt_proj(dt))                                     # B, T, di
        dA = torch.exp(dt[..., None] * -torch.exp(self.A_log))                 # B, T, di, ds
        dBu = (dt * u)[..., None] * Bm[:, :, None, :]
        h = x.new_zeros(B, u.shape[-1], self.ds)
        hs = []
        for a, b in zip(dA.unbind(1), dBu.unbind(1)):      # unbind once: one gradient buffer, not one per step
            h = a * h + b
            hs.append(h)
        y = (torch.einsum("btds,bts->btd", torch.stack(hs, 1), Cm) + u * self.D) * F.silu(z)
        return x + self.out_proj(y)


class AttnBlock(nn.Module):
    def __init__(self, d, heads=4, ff=4):
        super().__init__()
        self.h = heads
        self.n1, self.n2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.qkv, self.o = nn.Linear(d, 3 * d), nn.Linear(d, d)
        self.ff = nn.Sequential(nn.Linear(d, ff * d), nn.GELU(), nn.Linear(ff * d, d))

    def forward(self, x):
        B, T, d = x.shape
        q, k, v = self.qkv(self.n1(x)).view(B, T, 3, self.h, d // self.h).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v)
        x = x + self.o(a.transpose(1, 2).reshape(B, T, d))
        return x + self.ff(self.n2(x))


def positions(T, d):
    pos = torch.arange(T, dtype=torch.float32)[:, None]
    div = torch.exp(torch.arange(0, d, 2, dtype=torch.float32) * (-math.log(10000.0) / d))
    pe = torch.zeros(T, d)
    pe[:, 0::2], pe[:, 1::2] = torch.sin(pos * div), torch.cos(pos * div)
    return pe


class Net(nn.Module):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        if kind == "lstm":
            self.body = nn.LSTM(rt.DIM, 128, batch_first=True)
            self.head = nn.Linear(128, rt.K)
            return
        self.embed = nn.Linear(rt.DIM, WIDTH)
        make = AttnBlock if kind == "transformer" else MambaBlock
        self.blocks = nn.ModuleList([make(WIDTH) for _ in range(2)])
        self.norm = nn.LayerNorm(WIDTH) if kind == "transformer" else RMSNorm(WIDTH)
        self.head = nn.Linear(WIDTH, rt.K)

    def forward(self, x):
        if self.kind == "lstm":
            return self.head(self.body(x)[0][:, -1])
        h = self.embed(x)
        if self.kind == "transformer":
            h = h + positions(x.shape[1], WIDTH)
        for b in self.blocks:
            h = b(h)
        return self.head(self.norm(h[:, -1]))


def train(kind, D, seed, lr):
    torch.manual_seed(seed)
    X, y = data(D, seed)
    Xt, yt = torch.from_numpy(X), torch.from_numpy(y)
    net = Net(kind)
    opt = torch.optim.Adam(net.parameters(), lr=lr)
    tr, va, te = slice(0, rt.TRAIN), slice(rt.TRAIN, rt.TRAIN + rt.VAL), slice(rt.TRAIN + rt.VAL, None)
    g = torch.Generator().manual_seed(seed)

    def acc(s):
        net.eval()
        with torch.no_grad():
            idx = torch.arange(len(yt))[s]
            ok = sum((net(Xt[idx[i:i + 50]]).argmax(1) == yt[idx[i:i + 50]]).sum().item() for i in range(0, len(idx), 50))
        net.train()
        return ok / len(idx)

    best, since, epochs = (-1.0, -1.0, 0), 0, 0
    for ep in range(MAX_EPOCHS):
        perm = torch.randperm(rt.TRAIN, generator=g)
        for i in range(0, rt.TRAIN, BATCH):
            b = perm[i:i + BATCH]
            loss = F.cross_entropy(net(Xt[b]), yt[b])
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        epochs = ep + 1
        v = acc(va)
        if v > best[0]:
            best, since = (v, acc(te), epochs), 0
            best_state = {k: t.clone() for k, t in net.state_dict().items()}
        else:
            since += 1
        if best[0] >= 0.998 or since >= PATIENCE:
            break
    res = {"val": best[0], "test": best[1], "best_epoch": best[2], "epochs": epochs,
           "params": sum(p.numel() for p in net.parameters())}
    if D == 100:                        # like the jar: trained at 100, tested at 1,000 with no more training
        net.load_state_dict(best_state)
        X2, y2 = data(1000, seed)
        Xt, yt = torch.from_numpy(X2), torch.from_numpy(y2)
        res["test_at_1000"] = acc(te)
    return res


def reservoir(D, seed):
    X, y = data(D, seed)
    best = None
    for radius in (0.95, 0.99):
        for leak in (0.1, 0.5):
            va, te = rt.run_esn(X, y, radius, leak, seed)
            if best is None or va > best["val"]:
                best = {"val": va, "test": te, "radius": radius, "leak": leak, "params": 500 * rt.K}
    return best


def job(args):
    kind, D, seed, lr = args
    torch.set_num_threads(int(os.environ.get("THREADS", 1)))
    t0, c0 = time.time(), time.process_time()
    res = reservoir(D, seed) if kind == "reservoir" else train(kind, D, seed, lr)
    res.update(kind=kind, symbols=rt.K, delay=D, seed=seed, lr=lr,
               seconds=round(time.time() - t0, 1), cpu_seconds=round(time.process_time() - c0, 1))
    json.dump(res, open(f"{OUT}/{kind}_K{rt.K}_D{D}_s{seed}_lr{lr}.json", "w"))
    return res


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    workers, delays, seeds = int(sys.argv[1]), [int(a) for a in sys.argv[2].split(",")], [int(a) for a in sys.argv[3].split(",")]
    kinds = sys.argv[4].split(",") if len(sys.argv) > 4 else ["reservoir", "lstm", "mamba", "transformer"]
    lrs = [float(a) for a in os.environ["LRS"].split(",")] if "LRS" in os.environ else LRS
    path = lambda j: f"{OUT}/{j[0]}_K{rt.K}_D{j[1]}_s{j[2]}_lr{j[3]}.json"
    todo = lambda js: [j for j in js if not os.path.exists(path(j))]

    def run(js, workers):
        print(f"{len(js)} jobs, symbols {rt.K}", flush=True)
        with mp.get_context("spawn").Pool(workers) as pool:
            for r in pool.imap_unordered(job, js):
                print("  " + json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}), flush=True)

    bp = [k for k in kinds if k != "reservoir"]
    # phase 1: reservoir on every seed, and every learning rate on the first seed
    run(todo([(k, D, s, None) for k in kinds if k == "reservoir" for D in delays for s in seeds]
             + [(k, D, seeds[0], lr) for D in delays for k in bp for lr in lrs]), workers)
    # phase 2: the other seeds at the learning rate the first seed's validation picked
    score = lambda r: (r["val"], -r["best_epoch"])       # ties go to the rate that got there sooner
    pick = {(k, D): max(lrs, key=lambda lr: score(json.load(open(path((k, D, seeds[0], lr)))))) for k in bp for D in delays}
    print("picked learning rates:", {f"{k} D{D}": lr for (k, D), lr in pick.items()}, flush=True)
    run(todo([(k, D, s, pick[(k, D)]) for D in delays for k in bp for s in seeds[1:]]), workers)
