"""A jar inside every dot, like electrons inside an atom.

The big jar holds dots that all hunt one free dot. Inside every dot is a small
jar of players that all hunt their own free player. The two levels are tied:
- down: when a dot gets yanked around, the jar inside it feels the jolt, the way
  a jar's contents slosh when you shake it;
- up: where the inner players bunch up tugs on the dot itself, like an electron
  cloud tugging its atom.
The input only shakes the big jar. Nothing is reset. The readout reads the
energy the movement gives off, and where things are, at both levels.
"""
import numpy as np
import torch

import jar_lm as jl

K = dict(hunt=0.04, flee=0.03, fear=0.3, lead=3.0, catch=0.05, speed=0.05, hunter_speed=0.07,
         friction=0.8, bowl=0.05)


class Level:
    """One level of jars: B jars with P players each, everyone hunting one free player."""

    def __init__(self, B, P, g):
        p = torch.randn(B, P, 3, generator=g)
        self.pos = p / p.norm(dim=2, keepdim=True) * torch.rand(B, P, 1, generator=g) ** (1 / 3)
        self.vel = torch.zeros_like(self.pos)
        self.it = torch.randint(P, (B,), generator=g)
        self.immune = torch.full((B,), -1)
        self.cool = torch.zeros(B)
        self.r = torch.arange(B)

    def tick(self, ext):
        r, pos, vel = self.r, self.pos, self.vel
        fp, fv = pos[r, self.it], vel[r, self.it]
        way = (fp + K["lead"] * fv)[:, None] - pos
        acc = ext - K["bowl"] * pos + K["hunt"] * way / (way.norm(dim=2, keepdim=True) + 1e-6)
        away = fp[:, None] - (pos + K["lead"] * vel)
        dist = away.norm(dim=2, keepdim=True) + 1e-6
        w = K["flee"] * away / dist * torch.exp(-dist / K["fear"])
        w[r, self.it] = 0
        acc[r, self.it] = ext[r, self.it] - K["bowl"] * fp + w.sum(1)
        new = K["friction"] * vel + acc
        top = torch.full(new.shape[:2] + (1,), K["hunter_speed"])
        top[r, self.it] = K["speed"] * 1.5
        new = new * torch.clamp(top / (new.norm(dim=2, keepdim=True) + 1e-9), max=1.0)
        pos = pos + new
        rad = pos.norm(dim=2, keepdim=True)
        n = pos / (rad + 1e-9)
        out = rad > 1
        pos = torch.where(out, n, pos)
        new = torch.where(out, new - (new * n).sum(2, keepdim=True).clamp(min=0) * n, new)
        # catches: the nearest hunter within reach becomes the free one
        self.cool = (self.cool - 1).clamp(min=0)
        d = (pos - pos[r, self.it][:, None]).norm(dim=2)
        d[r, self.it] = float("inf")
        blocked = self.cool > 0
        d[r[blocked], self.immune[blocked].clamp(min=0)] = float("inf")
        near = d.argmin(1)
        caught = d[r, near] < K["catch"]
        tags = torch.zeros(pos.shape[:2])
        tags[r[caught], near[caught]] = 1
        self.immune = torch.where(caught, self.it, self.immune)
        self.cool = torch.where(caught, torch.full_like(self.cool, 5), self.cool)
        self.it = torch.where(caught, near, self.it)
        speed = new.norm(dim=2)
        turn = 1 - (new * vel).sum(2) / (speed * vel.norm(dim=2) + 1e-9)
        energy = torch.stack([speed ** 2, speed, (new - vel).pow(2).sum(2), turn], 2)
        jolt = new - vel
        self.pos, self.vel = pos, new
        return energy, tags, jolt


class NestedJar:
    def __init__(self, streams, dots=128, inner=16, ticks=4, push=0.05, down=0.5, up=0.03, seed=0):
        g = torch.Generator().manual_seed(seed)
        self.G, self.N, self.n, self.T = streams, dots, inner, ticks
        self.push, self.down, self.up = push, down, up
        self.emb = torch.randn(len(jl.KEEP), 24, generator=g)
        self.W = torch.randn(24, dots * 3, generator=g) / 24 ** 0.5
        self.outer = Level(streams, dots, g)
        self.inner = Level(streams * dots, inner, g)

    def make(self, c):
        """One character in; everything the readout sees comes out."""
        shake = self.push * torch.tanh(self.emb[torch.from_numpy(c)] @ self.W).view(self.G, self.N, 3)
        e_out = torch.zeros(self.G, self.N, 4)
        t_out = torch.zeros(self.G, self.N)
        e_in = torch.zeros(self.G * self.N, 4)
        t_in = torch.zeros(self.G * self.N)
        for _ in range(self.T):
            cloud = self.inner.pos.mean(1).view(self.G, self.N, 3)          # where each dot's insides bunch up
            e, t, jolt = self.outer.tick(shake + self.up * cloud)
            e_out += e
            t_out += t
            slosh = (-self.down * jolt).reshape(self.G * self.N, 1, 3).expand(-1, self.n, -1)
            e, t, _ = self.inner.tick(slosh)
            e_in += e.mean(1)
            t_in += t.sum(1)
        cloud = self.inner.pos.mean(1).view(self.G, self.N * 3)
        parts = [e_out.flatten(1), t_out, self.outer.pos.flatten(1),
                 e_in.view(self.G, -1), t_in.view(self.G, -1), cloud]
        return np.hstack([torch.cat(parts, 1).numpy(), jl.onehot(c)])


if __name__ == "__main__":
    import sys
    import time
    torch.set_num_threads(4)
    parts = jl.load_text()
    configs = [dict(down=0.5, up=0.03)] if len(sys.argv) < 2 else [dict(down=float(a), up=float(b)) for a, b in
                                                                   (s.split(",") for s in sys.argv[1:])]
    for cfg in configs:
        t0 = time.time()
        bpc, acc = jl.run_core(NestedJar(jl.STREAMS, **cfg).make, parts)
        print(f"  jar inside every dot {str(cfg):28s} bits/char {bpc:.3f}   next-char accuracy {100 * acc:5.1f}%   ({time.time() - t0:.0f}s)", flush=True)
