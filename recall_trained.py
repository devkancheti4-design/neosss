"""The jar told what success is: recall.

The jar's own settings are tuned by the jar optimizer with both laws (jar_dir2.run_jar_dir2),
with success defined as recalling the symbol at the recall flag. What gets tuned, for each
of 64 players: how hard the bowl pulls it back, its friction, how strongly the input pushes
it, and how much it joins the chase. Everyone still hunts one free player.

While training, each candidate jar first settles into its steady crowd, then plays a batch
of practice episodes, each starting from that same settled state (as in a continuous stream
at a quiet moment); a quick closed-form readout on the players' positions is fit on half
and scored on the other half. That held-out error is the loss
the laws see. No gradients anywhere.

The final test is the same as recall_test.py: episodes back to back in continuous
streams, never reset; readout fit on 2,000 episodes, settings picked on 500, scored on 500.
"""
import os
import sys
import time

import numpy as np
import torch

import finetune as ft
import jar_dir2 as j2
import recall_test as rt

N = int(os.environ.get("PLAYERS", 64))       # players per jar (default 64)
TICKS, SETTLE, LAM = 3, 60, 30.0
LEAD = float(os.environ.get("LEAD", "3.0"))           # lookahead: chasers aim where the free player WILL be
FLEE, FEAR, CATCH, V_HUNT, V_FREE = 0.03, 0.3, 0.05, 0.07, 0.075


def settings(theta):
    """Raw numbers -> per-player bowl, friction, input gain, chase strength (candidates x players)."""
    b, f, g, h = theta.view(-1, 4, N).unbind(1)
    return 0.1 * torch.sigmoid(b), torch.sigmoid(f), 0.05 * torch.exp(g.clamp(-3, 3)), 0.04 * torch.sigmoid(h)


def theta0():
    return torch.cat([torch.zeros(N), torch.full((N,), float(np.log(0.8 / 0.2))), torch.zeros(N), torch.zeros(N)])


class ParamJar:
    """G games of N players; every game has its own per-player settings."""

    def __init__(self, bowl, fric, gain, hunt, W_in, seed):
        G = bowl.shape[0]
        gen = torch.Generator().manual_seed(seed)
        p = torch.randn(G, N, 3, generator=gen)
        self.pos = p / p.norm(dim=2, keepdim=True) * torch.rand(G, N, 1, generator=gen) ** (1 / 3)
        self.vel = torch.zeros_like(self.pos)
        self.it = torch.randint(N, (G,), generator=gen)
        self.immune, self.cool = torch.full((G,), -1), torch.zeros(G)
        self.r = torch.arange(G)
        self.bowl, self.fric, self.gain, self.hunt = bowl[..., None], fric[..., None], gain[..., None], hunt[..., None]
        self.W_in = W_in

    def expand(self, B):
        """Copy each game's current state into B identical games."""
        rep = lambda t: t.repeat_interleave(B, 0)
        self.pos, self.vel, self.it, self.immune, self.cool = map(rep, (self.pos, self.vel, self.it, self.immune, self.cool))
        self.bowl, self.fric, self.gain, self.hunt = map(rep, (self.bowl, self.fric, self.gain, self.hunt))
        self.r = torch.arange(len(self.pos))

    def step(self, h):
        push = self.gain * torch.tanh(h @ self.W_in).view(len(h), N, 3)
        r = self.r
        for _ in range(TICKS):
            pos, vel = self.pos, self.vel
            fp, fv = pos[r, self.it], vel[r, self.it]
            way = (fp + LEAD * fv)[:, None] - pos
            acc = push - self.bowl * pos + self.hunt * way / (way.norm(dim=2, keepdim=True) + 1e-6)
            away = fp[:, None] - (pos + LEAD * vel)
            dist = away.norm(dim=2, keepdim=True) + 1e-6
            w = FLEE * away / dist * torch.exp(-dist / FEAR)
            w[r, self.it] = 0
            acc[r, self.it] = push[r, self.it] - self.bowl[r, self.it] * fp + w.sum(1)
            new = self.fric * vel + acc
            top = torch.full(new.shape[:2] + (1,), V_HUNT)
            top[r, self.it] = V_FREE
            new = new * torch.clamp(top / (new.norm(dim=2, keepdim=True) + 1e-9), max=1.0)
            pos = pos + new
            rad = pos.norm(dim=2, keepdim=True)
            n = pos / (rad + 1e-9)
            out = rad > 1
            pos = torch.where(out, n, pos)
            new = torch.where(out, new - (new * n).sum(2, keepdim=True).clamp(min=0) * n, new)
            self.cool = (self.cool - 1).clamp(min=0)
            d = (pos - pos[r, self.it][:, None]).norm(dim=2)
            d[r, self.it] = float("inf")
            blocked = self.cool > 0
            d[r[blocked], self.immune[blocked].clamp(min=0)] = float("inf")
            near = d.argmin(1)
            caught = d[r, near] < CATCH
            self.immune = torch.where(caught, self.it, self.immune)
            self.cool = torch.where(caught, torch.full_like(self.cool, 5), self.cool)
            self.it = torch.where(caught, near, self.it)
            self.pos, self.vel = pos, new
        return torch.cat([self.pos.flatten(1), self.vel.flatten(1)], 1)


class RecallTask:
    """What the jar optimizer sees: a loss for each candidate setting, on a batch of practice episodes."""

    def __init__(self, D, seed):
        self.D = D
        self.W_in = torch.randn(rt.DIM, N * 3, generator=torch.Generator().manual_seed(seed)) / rt.DIM ** 0.5
        self.theta0 = theta0()

    def losses(self, T, seeds, _):
        C, B = T.shape[0], len(seeds)
        X, y = rt.make_episodes(B, self.D, seed=int(seeds[0]))
        X = torch.from_numpy(X).repeat(C, 1, 1)
        settle = torch.zeros(C, rt.DIM)
        noise = torch.Generator().manual_seed(int(seeds[0]) + 1)
        bowl, fric, gain, hunt = settings(T)
        jar = ParamJar(bowl, fric, gain, hunt, self.W_in, seed=int(seeds[0]))
        with torch.no_grad():
            for _ in range(SETTLE):                          # each candidate jar settles into its steady crowd
                settle[:, rt.K + 2] = torch.randn(C, generator=noise)
                jar.step(settle)
            jar.expand(B)                                    # every practice episode starts from that same state
            for t in range(X.shape[1]):
                f = jar.step(X[:, t])
        F = f.view(C, B, -1)[..., :N * 3]
        Y = torch.eye(rt.K)[torch.from_numpy(y)] - 1.0 / rt.K
        half = B // 2
        out = []
        for c in range(C):
            Z = F[c]
            Z = (Z - Z[:half].mean(0)) / (Z[:half].std(0) + 1e-6)
            A = Z[:half]
            W = A.T @ torch.linalg.solve(A @ A.T + LAM * torch.eye(half), Y[:half])
            out.append(((Z[half:] @ W - Y[half:]) ** 2).mean())
        return torch.stack(out)


def final_test(theta, D, seed):
    """Continuous streams, never reset; same protocol as recall_test.py."""
    X, y = rt.make_episodes(rt.TRAIN + rt.VAL + rt.TEST, D, seed=D)
    bowl, fric, gain, hunt = [s.expand(rt.GAMES, N) for s in settings(theta[None])]
    task = RecallTask(D, seed)
    jar = ParamJar(bowl, fric, gain, hunt, task.W_in, seed=seed)
    return rt.ridge_classify(rt.stream_features(X, y, lambda h: jar.step(h).numpy()), y)


def train(D, speed, steps, seed=0):
    task = RecallTask(D, seed)
    ft.BUDGET, ft.BATCH = 16 * steps, 1024
    kept = {}
    seeds = torch.arange(10 ** 6) * 7 + 12345
    j2.run_jar_dir2(task, seeds, seeds, lambda runs, th: kept.update(theta=th.clone()), speed, seed)
    return kept["theta"]


if __name__ == "__main__":
    torch.set_num_threads(8)
    delays = [int(a) for a in sys.argv[1:]] or [5, 20, 100]
    for D in delays:
        t0 = time.time()
        untrained = final_test(theta0(), D, 0)
        best = None
        for speed in (0.3, 1.0):
            th = train(D, speed, steps=60)
            res = final_test(th, D, 0)
            print(f"  delay {D}: trained with step {speed}: val {100 * res[0]:.1f}%  test {100 * res[1]:.1f}%", flush=True)
            if best is None or res[0] > best[0][0]:
                best = (res, th)
        b, f, g, h = [s[0] for s in settings(best[1][None])]
        print(f"delay {D:4d}: jar told the goal {100 * best[0][1]:5.1f}%   same jar, not told {100 * untrained[1]:5.1f}%   "
              f"({time.time() - t0:.0f}s)", flush=True)
        print(f"   what the laws chose per player (median / min-max): bowl {b.median():.3f} ({b.min():.3f}-{b.max():.3f}), "
              f"friction {f.median():.3f} ({f.min():.3f}-{f.max():.3f}), input {g.median():.3f}, chase {h.median():.4f}", flush=True)
