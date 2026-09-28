"""The jar told the goal (recall), with players free to opt out and become memory cells.

Same as recall_trained.py, plus two settings per player that the laws can tune:
- noise gate: how much the player feels the random noise channel (0 = ignores it entirely);
- in the game: how much it takes part in the chase; below one half it neither chases nor
  can be caught (and cannot be the free player).
A player that opts out of both, with no bowl pull and low friction, simply holds wherever
the symbol pushed it: a memory cell. Everything else (laws, practice loss, final
continuous never-reset test) is unchanged.
"""
import sys
import time

import numpy as np
import torch

import finetune as ft
import jar_dir2 as j2
import recall_test as rt
from recall_trained import CATCH, FEAR, FLEE, LAM, LEAD, N, SETTLE, TICKS, V_FREE, V_HUNT

GROUPS = 6
NOISE = rt.K + 2                                   # index of the noise channel in the input


def settings(theta):
    """Raw numbers -> per-player bowl, friction, input gain, chase, noise gate, in-the-game."""
    b, f, g, h, n, p = theta.view(-1, GROUPS, N).unbind(1)
    return (0.1 * torch.sigmoid(b), torch.sigmoid(f), 0.05 * torch.exp(g.clamp(-3, 3)),
            0.04 * torch.sigmoid(h), torch.sigmoid(n), torch.sigmoid(p))


def theta0():
    """Starts as the ordinary jar: everyone feels the noise and plays (gates at 0.95)."""
    return torch.cat([torch.zeros(N), torch.full((N,), float(np.log(0.8 / 0.2))), torch.zeros(N),
                      torch.zeros(N), torch.full((N,), 3.0), torch.full((N,), 3.0)])


class OptOutJar:
    """G games of N players, each game with its own per-player settings, including the two opt-outs."""

    def __init__(self, s, W_in, seed):
        bowl, fric, gain, hunt, gate, play = s
        G = bowl.shape[0]
        gen = torch.Generator().manual_seed(seed)
        p = torch.randn(G, N, 3, generator=gen)
        self.pos = p / p.norm(dim=2, keepdim=True) * torch.rand(G, N, 1, generator=gen) ** (1 / 3)
        self.vel = torch.zeros_like(self.pos)
        self.bowl, self.fric, self.gain = bowl[..., None], fric[..., None], gain[..., None]
        self.hunt, self.gate, self.play = (hunt * play)[..., None], gate[..., None], play
        self.W_sig, self.W_noise = W_in[[c for c in range(rt.DIM) if c != NOISE]], W_in[NOISE]
        self.r = torch.arange(G)
        self.it = torch.where(self.play > 0.5, self.play, torch.zeros_like(self.play)).argmax(1)
        self.immune, self.cool = torch.full((G,), -1), torch.zeros(G)

    def expand(self, B):
        rep = lambda t: t.repeat_interleave(B, 0)
        self.pos, self.vel, self.it, self.immune, self.cool = map(rep, (self.pos, self.vel, self.it, self.immune, self.cool))
        self.bowl, self.fric, self.gain, self.hunt, self.gate, self.play = map(
            rep, (self.bowl, self.fric, self.gain, self.hunt, self.gate, self.play))
        self.r = torch.arange(len(self.pos), device=self.pos.device)

    def step(self, h):
        G = len(h)
        sig = h[:, [c for c in range(rt.DIM) if c != NOISE]] @ self.W_sig
        noise = h[:, NOISE:NOISE + 1] * self.W_noise[None]
        push = self.gain * torch.tanh((sig + noise).view(G, N, 3) - noise.view(G, N, 3) * (1 - self.gate))
        r, playing = self.r, self.play > 0.5
        anyone = playing.any(1)
        for _ in range(TICKS):
            pos, vel = self.pos, self.vel
            fp, fv = pos[r, self.it], vel[r, self.it]
            way = (fp + LEAD * fv)[:, None] - pos
            acc = push - self.bowl * pos + anyone[:, None, None] * self.hunt * way / (way.norm(dim=2, keepdim=True) + 1e-6)
            away = fp[:, None] - (pos + LEAD * vel)
            dist = away.norm(dim=2, keepdim=True) + 1e-6
            w = FLEE * away / dist * torch.exp(-dist / FEAR) * playing[..., None]   # only players flee from
            w[r, self.it] = 0
            acc[r, self.it] = push[r, self.it] - self.bowl[r, self.it] * fp + anyone[:, None] * w.sum(1)
            new = self.fric * vel + acc
            top = torch.full(new.shape[:2] + (1,), V_HUNT, device=new.device)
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
            d[~playing] = float("inf")                                            # opted out: can't be caught
            blocked = self.cool > 0
            d[r[blocked], self.immune[blocked].clamp(min=0)] = float("inf")
            near = d.argmin(1)
            caught = (d[r, near] < CATCH) & anyone
            self.immune = torch.where(caught, self.it, self.immune)
            self.cool = torch.where(caught, torch.full_like(self.cool, 5), self.cool)
            self.it = torch.where(caught, near, self.it)
            self.pos, self.vel = pos, new
        return torch.cat([self.pos.flatten(1), self.vel.flatten(1)], 1)


class RecallTask:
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
        jar = OptOutJar(settings(T), self.W_in, seed=int(seeds[0]))
        with torch.no_grad():
            for _ in range(SETTLE):
                settle[:, NOISE] = torch.randn(C, generator=noise)
                jar.step(settle)
            jar.expand(B)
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
    X, y = rt.make_episodes(rt.TRAIN + rt.VAL + rt.TEST, D, seed=D)
    s = [v.expand(rt.GAMES, N) for v in settings(theta[None])]
    jar = OptOutJar(s, RecallTask(D, seed).W_in, seed=seed)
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
    for D in [int(a) for a in sys.argv[1:]] or [20, 100]:
        t0 = time.time()
        untrained = final_test(theta0(), D, 0)
        best = None
        for speed in (0.3, 1.0, 3.0):
            th = train(D, speed, steps=60)
            res = final_test(th, D, 0)
            print(f"  delay {D}: trained with step {speed}: val {100 * res[0]:.1f}%  test {100 * res[1]:.1f}%", flush=True)
            if best is None or res[0] > best[0][0]:
                best = (res, th)
        b, f, g, h, n, p = [v[0] for v in settings(best[1][None])]
        cells = ((p < 0.5) & (n < 0.5)).sum().item()
        print(f"delay {D:4d}: opt-out jar told the goal {100 * best[0][1]:5.1f}%   untrained {100 * untrained[1]:5.1f}%   ({time.time() - t0:.0f}s)", flush=True)
        print(f"   players that opted out of the chase: {(p < 0.5).sum().item()}/{N}; ignoring the noise: {(n < 0.5).sum().item()}/{N}; "
              f"both (memory cells): {cells}/{N}; median bowl {b.median():.3f}, friction {f.median():.3f}", flush=True)
