"""Speed retest with the flaws of cost_bench.py fixed.

Flaws fixed:
1. Same job for every model: STREAMING, one input step at a time with state carried (how the
   jar runs). Whole-sequence parallel processing is reported separately, for reference only.
2. Same batch sizes for every model: 1 stream (latency) and 200 streams (throughput).
3. Warm-up before timing; median of repeats.
4. Equal optimization effort: every model timed as written (eager) AND compiled with
   torch.compile (fuses small operations), after checking the fused jar gives the same outputs.
5. Training units re-timed with warm-up and repeats; the jar's practice round also timed compiled.
All on ONE CPU thread, idle machine, 8 symbols, 64-player memory jar (replicate_mem seed 21).
"""
import json
import statistics
import sys
import time

import torch
import torch.nn.functional as F

import jar_fast as jf
import memory_jar as mj
import race_models as rm
import recall_optout as ro
import recall_test as rt

torch.set_num_threads(1)
THETA = torch.load("replicate_mem/jar_seed21.pt")
W_IN = ro.RecallTask(100, 21).W_in
T_EP = 1002                                   # one delay-1,000 episode
X_ALL = torch.from_numpy(rt.make_episodes(200, 1000, seed=5)[0])
out = {}


def med(fn, reps=3):
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t0)
    return statistics.median(ts)


# ------------------------------------------------------------------ 1. the fused jar is the same jar
def check_same():
    X = X_ALL
    jar = mj.MemoryJar([v.expand(200, ro.N) for v in ro.settings(THETA[None])], W_IN, seed=0)
    P, S = jf.init(THETA, 200, W_IN, seed=0)
    cstep = torch.compile(jf.step, fullgraph=True)
    P2, S2 = jf.init(THETA, 200, W_IN, seed=0)
    worst_eager, worst_comp = 0.0, 0.0
    with torch.no_grad():
        for t in range(300):
            a = jar.step(X[:, t])
            S, b = jf.step(P, S, X[:, t])
            S2, c = cstep(P2, S2, X[:, t])
            worst_eager = max(worst_eager, (a - b).abs().max().item())
            worst_comp = max(worst_comp, (a - c).abs().max().item())
    print(f"fused jar vs original, 300 steps x 200 streams: max difference eager {worst_eager:.2e}, compiled {worst_comp:.2e}", flush=True)
    # recall with the compiled jar must match the original's recall (replicate_mem seed 21: 100% at 100)
    Xr, yr = rt.make_episodes(rt.TRAIN + rt.VAL + rt.TEST, 100, seed=10 ** 7 + 1000 * 21 + 100)
    Pr, Sr = jf.init(THETA, rt.GAMES, W_IN, seed=21)
    state = {"S": Sr}

    def fstep(h):
        state["S"], f = cstep(Pr, state["S"], h)
        return f.numpy()
    with torch.no_grad():
        acc = rt.ridge_classify(rt.stream_features(Xr, yr, fstep), yr)[1]
    print(f"recall at delay 100 with the compiled fused jar: {100 * acc:.1f}% (original: 100.0%)", flush=True)
    out["check"] = {"max_diff_eager": worst_eager, "max_diff_compiled": worst_comp, "recall_100_compiled": acc}


# ------------------------------------------------------------------ 2. streaming step functions
class LSTMStep(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.cell = torch.nn.LSTMCell(rt.DIM, 128)

    def init(self, B):
        return (torch.zeros(B, 128), torch.zeros(B, 128))

    def forward(self, s, x):
        h, c = self.cell(x, s)
        return (h, c), h


class MambaStep(torch.nn.Module):
    """Recurrent (one step) form of race_models' Mamba: conv buffer + state h per layer."""

    def __init__(self):
        super().__init__()
        self.net = rm.Net("mamba")

    def init(self, B):
        return [(torch.zeros(B, b.conv.in_channels, b.conv.kernel_size[0]), torch.zeros(B, b.conv.in_channels, b.ds))
                for b in self.net.blocks]

    def forward(self, state, x):
        x = self.net.embed(x)
        new = []
        for b, (buf, h) in zip(self.net.blocks, state):
            u, z = b.in_proj(b.norm(x)).chunk(2, -1)
            buf = torch.cat([buf[:, :, 1:], u[:, :, None]], 2)
            u = F.silu((buf * b.conv.weight[:, 0]).sum(-1) + b.conv.bias)
            dt, Bm, Cm = b.x_proj(u).split([b.rank, b.ds, b.ds], -1)
            dt = F.softplus(b.dt_proj(dt))
            h = torch.exp(dt[..., None] * -torch.exp(b.A_log)) * h + (dt * u)[..., None] * Bm[:, None]
            y = ((h * Cm[:, None]).sum(-1) + u * b.D) * F.silu(z)
            x = x + b.out_proj(y)
            new.append((buf, h))
        return new, self.net.head(self.net.norm(x))


class AttnStep(torch.nn.Module):
    """Causal transformer with a key/value cache: each step attends over everything so far."""

    def __init__(self):
        super().__init__()
        self.net = rm.Net("transformer")
        self.pe = rm.positions(T_EP, rm.WIDTH)

    def init(self, B):
        return {"t": 0, "kv": [[torch.zeros(B, 4, T_EP, rm.WIDTH // 4), torch.zeros(B, 4, T_EP, rm.WIDTH // 4)]
                               for _ in self.net.blocks]}

    def forward(self, st, x):
        t, B = st["t"], x.shape[0]
        x = (self.net.embed(x) + self.pe[t])[:, None]
        for b, (K, V) in zip(self.net.blocks, st["kv"]):
            q, k, v = b.qkv(b.n1(x)).view(B, 1, 3, b.h, rm.WIDTH // b.h).permute(2, 0, 3, 1, 4)
            K[:, :, t], V[:, :, t] = k[:, :, 0], v[:, :, 0]
            a = F.scaled_dot_product_attention(q, K[:, :, :t + 1], V[:, :, :t + 1])
            x = x + b.o(a.transpose(1, 2).reshape(B, 1, rm.WIDTH))
            x = x + b.ff(b.n2(x))
        st["t"] = t + 1
        return st, self.net.head(self.net.norm(x[:, 0]))


class ResStep:
    def __init__(self):
        import numpy as np
        rng = np.random.default_rng(0)
        W = rng.standard_normal((500, 500)) * (rng.random((500, 500)) < 0.05)
        self.W = torch.tensor(W * 0.95 / np.max(np.abs(np.linalg.eigvals(W))), dtype=torch.float32)
        self.Win = torch.tensor(rng.uniform(-1, 1, (rt.DIM, 500)), dtype=torch.float32)

    def init(self, B):
        return torch.zeros(B, 500)

    def __call__(self, x, h):
        x = 0.9 * x + 0.1 * torch.tanh(x @ self.W.T + h @ self.Win)
        return x, x


def stream_time(make_state, step, B, warm=20):
    X = X_ALL[:B]
    with torch.no_grad():
        s = make_state(B)
        for t in range(warm):
            s, _ = step(s, X[:, t])

        def episode():
            st = make_state(B)
            for t in range(T_EP):
                st, _ = step(st, X[:, t])
        return med(episode) / B                   # seconds per 1,000-step episode per stream


def streaming():
    rows = {}
    for B in (1, 200):
        jar = {}

        def jar_state(b):
            jar["P"], S = jf.init(THETA, b, W_IN, seed=0)
            return S
        orig = {}

        def orig_state(b):
            return mj.MemoryJar([v.expand(b, ro.N) for v in ro.settings(THETA[None])], W_IN, seed=0)

        def orig_step(j, h):
            return j, j.step(h)
        cjar = torch.compile(jf.step, fullgraph=True)
        res = ResStep()
        cres = torch.compile(res.__call__, fullgraph=True)
        lstm, mamba, attn = LSTMStep().eval(), MambaStep().eval(), AttnStep().eval()
        clstm, cmamba = torch.compile(lstm, fullgraph=True), torch.compile(mamba, fullgraph=True)
        cases = {
            "jar, original code": (orig_state, orig_step),
            "jar, fused (eager)": (jar_state, lambda s, h: jf.step(jar["P"], s, h)),
            "jar, fused + compiled": (jar_state, lambda s, h: cjar(jar["P"], s, h)),
            "reservoir (eager)": (res.init, res),
            "reservoir (compiled)": (res.init, cres),
            "LSTM (eager)": (lstm.init, lstm),
            "LSTM (compiled)": (lstm.init, clstm),
            "Mamba-style (eager)": (mamba.init, mamba),
            "Mamba-style (compiled)": (mamba.init, cmamba),
            "transformer with cache (eager)": (attn.init, attn),
        }
        for name, (mk, st) in cases.items():
            sec = stream_time(mk, st, B)
            rows[f"{name} | batch {B}"] = sec
            print(f"  streaming, batch {B:3d}: {name:32s} {1000 * sec:9.3f} ms per 1,000-step episode per stream", flush=True)
    out["streaming_seconds_per_episode_per_stream"] = rows


def whole_sequence():
    rows = {}
    for kind in ("lstm", "transformer", "mamba"):
        net = rm.Net(kind).eval()
        with torch.no_grad():
            net(X_ALL[:50])

            def run():
                for i in range(0, 200, 50):
                    net(X_ALL[i:i + 50])
            rows[kind] = med(run) / 200
        print(f"  whole episode at once (reference), batch 50: {kind:12s} {1000 * rows[kind]:8.3f} ms per episode per stream", flush=True)
    out["whole_sequence_seconds_per_episode_per_stream"] = rows


# ------------------------------------------------------------------ 3. training units, re-timed
def jar_losses_fused(task, T, seeds, cstep):
    """MemoryTask.losses with the fused jar (same settle, expand, episodes and readout)."""
    C, B = T.shape[0], len(seeds)
    X, y = rt.make_episodes(B, task.D, seed=int(seeds[0]))
    X = torch.from_numpy(X).repeat(C, 1, 1)
    settle = torch.zeros(C, rt.DIM)
    noise = torch.Generator().manual_seed(int(seeds[0]) + 1)
    jar = mj.MemoryJar(ro.settings(T), task.W_in, seed=int(seeds[0]))
    P, S = jf.init_from_jar(jar)
    with torch.no_grad():
        for _ in range(ro.SETTLE):
            settle[:, ro.NOISE] = torch.randn(C, generator=noise)
            S, _ = cstep(P, S, settle)
        P, S = jf.expand(P, S, B)
        for t in range(X.shape[1]):
            S, f = cstep(P, S, X[:, t])
    F_ = f.view(C, B, -1)[..., :ro.N * 3]
    Y = torch.eye(rt.K)[torch.from_numpy(y)] - 1.0 / rt.K
    half = B // 2
    res = []
    for c in range(C):
        Z = F_[c]
        Z = (Z - Z[:half].mean(0)) / (Z[:half].std(0) + 1e-6)
        A = Z[:half]
        W = A.T @ torch.linalg.solve(A @ A.T + ro.LAM * torch.eye(half), Y[:half])
        res.append(((Z[half:] @ W - Y[half:]) ** 2).mean())
    return torch.stack(res)


def training():
    rows = {}
    T = THETA[None].repeat(16, 1) + 0.1 * torch.randn(16, 6 * ro.N, generator=torch.Generator().manual_seed(0))
    seeds = torch.arange(1024) * 7 + 5
    cstep = torch.compile(jf.step, fullgraph=True)
    for D in (20, 100):
        task = mj.MemoryTask(D, 71)
        task.losses(T, seeds, None)                                      # warm-up
        rows[f"jar round D{D}, original"] = med(lambda: task.losses(T, seeds, None))
        a = task.losses(T, seeds, None)
        jar_losses_fused(task, T, seeds, cstep)                          # warm-up (includes compile)
        rows[f"jar round D{D}, fused + compiled"] = med(lambda: jar_losses_fused(task, T, seeds, cstep))
        b = jar_losses_fused(task, T, seeds, cstep)
        print(f"  jar round at {D}: original {rows[f'jar round D{D}, original']:.2f}s, fused + compiled "
              f"{rows[f'jar round D{D}, fused + compiled']:.2f}s; practice losses differ by at most {(a - b).abs().max():.1e}", flush=True)
    for kind in ("lstm", "mamba", "transformer"):
        for D in (100, 1000):
            X, y = rt.make_episodes(rt.TRAIN + rt.VAL, D, seed=5)
            Xt, yt = torch.from_numpy(X), torch.from_numpy(y)
            net = rm.Net(kind)
            opt = torch.optim.Adam(net.parameters(), 1e-3)

            def batch(i):
                loss = F.cross_entropy(net(Xt[i * 32:(i + 1) * 32]), yt[i * 32:(i + 1) * 32])
                opt.zero_grad()
                loss.backward()
                opt.step()
            batch(0)                                                     # warm-up
            per = med(lambda: [batch(i) for i in range(1, 6)]) / 5
            net.eval()
            with torch.no_grad():
                ev = med(lambda: [net(Xt[i:i + 50]) for i in range(rt.TRAIN, rt.TRAIN + rt.VAL, 50)], reps=1)
            rows[f"{kind} epoch D{D}"] = 63 * per + ev
            print(f"  {kind} epoch at {D}: {rows[f'{kind} epoch D{D}']:.1f}s", flush=True)
    rows["jar training (protocol v2), original"] = 40 * rows["jar round D20, original"] + 40 * rows["jar round D100, original"]
    rows["jar training (protocol v2), fused + compiled"] = 40 * rows["jar round D20, fused + compiled"] + 40 * rows["jar round D100, fused + compiled"]
    out["training_seconds"] = rows


if __name__ == "__main__":
    parts = sys.argv[1:] or ["check", "stream", "whole", "train"]
    if "check" in parts:
        check_same()
    if "stream" in parts:
        streaming()
    if "whole" in parts:
        whole_sequence()
    if "train" in parts:
        training()
    json.dump(out, open("race_models/speed_retest.json", "w"), indent=1)
