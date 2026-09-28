"""The opt-out jar with the memory law (dotlaw/memory.c) running inside it.

Every step, every dot measures eight facts and the memory law picks its act:
  FOLLOW   normal jar physics (every dot that is not a memory cell)
  HOLD     freeze: position kept, velocity zero, no noise, no chase
  CLEAR    return to its rest point (the bowl's centre) and drop what it holds
  TAKE     accept the symbol's push fully, then hold from the next step
  RELEASE  leave memory duty: normal physics
How the body measures each bit, as the law specifies:
  MARK     the "remember this" flag;  ASK the "recall now" flag
  CELL     fixed per dot by its tuned settings: out of the chase and deaf to noise (both < 1/2)
  LOADED   a latch: set by TAKE, cleared by CLEAR
  DRIFTED  moved more than a quarter of the push it took, since it began to hold
  NEARFREE, NOISY  measured by the law's definition, and ignored by it (proved inert)
  RECENT   a MARK within the last k = 4 steps (this step included)
The law's precondition: the symbol's push must be available for the whole RECENT window,
so the body keeps the input seen at the last MARK for 4 steps and a TAKE uses it.
"""
import numpy as np
import torch

import recall_optout as ro
import recall_test as rt

FOLLOW, HOLD, CLEAR, TAKE, RELEASE = range(5)
K_RECENT = 4


def memory_act(x):
    """Exact port of memory_act() in dotlaw/memory.c (checked against the compiled C on all 256 bytes)."""
    x &= 0xFF
    mark, ask, cell, loaded, drift, nf, noisy, recent = [(x >> i) & 1 for i in range(8)]
    hold = cell & loaded
    release = cell & (1 - loaded)
    take = release & (mark | recent)
    clear = cell & ((loaded & mark) | (drift & (1 - loaded) & (1 - recent))) & (1 - ask)
    mask = clear | (hold << 1) | (take << 2) | (release << 3) | 32
    p = (mask & -mask).bit_length() - 1
    return (p + ((8 - p) >> 2)) - (p & (1 - (p >> 1)))


MEM = torch.tensor([memory_act(x) for x in range(256)])


class MemoryJar(ro.OptOutJar):
    def __init__(self, s, W_in, seed):
        super().__init__(s, W_in, seed)
        G, N = self.pos.shape[:2]
        dev = self.pos.device
        self.cell = (self.play < 0.5) & (self.gate[..., 0] < 0.5)
        self.loaded = torch.zeros(G, N, dtype=torch.bool, device=dev)
        self.holding = torch.zeros(G, N, dtype=torch.bool, device=dev)
        self.hold_at = torch.zeros_like(self.pos)
        self.tol = torch.zeros(G, N, device=dev)
        self.since_mark = torch.full((G,), 10 ** 6, device=dev)
        self.buffer = torch.zeros(G, rt.DIM, device=dev)
        self.acts = torch.zeros(5, dtype=torch.long)

    def expand(self, B):
        super().expand(B)
        rep = lambda t: t.repeat_interleave(B, 0)
        for k in ("cell", "loaded", "holding", "hold_at", "tol", "since_mark", "buffer"):
            setattr(self, k, rep(getattr(self, k)))

    def _push(self, h):
        G = len(h)
        sig = h[:, [c for c in range(rt.DIM) if c != ro.NOISE]] @ self.W_sig
        noise = h[:, ro.NOISE:ro.NOISE + 1] * self.W_noise[None]
        return self.gain * torch.tanh((sig + noise).view(G, -1, 3) - noise.view(G, -1, 3) * (1 - self.gate))

    def step(self, h):
        mark, ask = h[:, rt.K] > 0.5, h[:, rt.K + 1] > 0.5
        self.since_mark = torch.where(mark, torch.zeros_like(self.since_mark), self.since_mark + 1)
        self.buffer = torch.where(mark[:, None], h, self.buffer)
        recent = self.since_mark < K_RECENT
        drifted = self.holding & ((self.pos - self.hold_at).norm(dim=2) > self.tol)
        e = lambda b: b.long()
        bits = (e(mark)[:, None] | (e(ask)[:, None] << 1) | (e(self.cell) << 2) | (e(self.loaded) << 3)
                | (e(drifted) << 4) | (e(recent)[:, None] << 7))
        act = MEM[bits]
        self.acts += torch.bincount(act[self.cell], minlength=5)
        clear, take = act == CLEAR, act == TAKE
        if clear.any():
            self.pos[clear] = 0.0
            self.vel[clear] = 0.0
            self.loaded[clear] = False
            self.holding[clear] = False
        if take.any():
            push = ro.TICKS * self._push(self.buffer)
            self.pos[take] = self.pos[take] + push[take]
            self.vel[take] = 0.0
            self.loaded[take] = True
            self.holding[take] = True
            self.hold_at[take] = self.pos[take]
            self.tol[take] = 0.25 * push[take].norm(dim=1)
        frozen = (act == HOLD) | clear | take
        kept = self.pos.clone()
        super().step(h)
        self.pos = torch.where(frozen[..., None], kept, self.pos)
        self.vel = torch.where(frozen[..., None], torch.zeros_like(self.vel), self.vel)
        return torch.cat([self.pos.flatten(1), self.vel.flatten(1)], 1)


class MemoryTask(ro.RecallTask):
    """The same practice loss as recall_optout.RecallTask, with the memory law running in the jar."""

    def losses(self, T, seeds, _):
        C, B = T.shape[0], len(seeds)
        X, y = rt.make_episodes(B, self.D, seed=int(seeds[0]))
        X = torch.from_numpy(X).repeat(C, 1, 1)
        settle = torch.zeros(C, rt.DIM)
        noise = torch.Generator().manual_seed(int(seeds[0]) + 1)
        jar = MemoryJar(ro.settings(T), self.W_in, seed=int(seeds[0]))
        with torch.no_grad():
            for _ in range(ro.SETTLE):
                settle[:, ro.NOISE] = torch.randn(C, generator=noise)
                jar.step(settle)
            jar.expand(B)
            for t in range(X.shape[1]):
                f = jar.step(X[:, t])
        F = f.view(C, B, -1)[..., :ro.N * 3]
        Y = torch.eye(rt.K)[torch.from_numpy(y)] - 1.0 / rt.K
        half = B // 2
        out = []
        for c in range(C):
            Z = F[c]
            Z = (Z - Z[:half].mean(0)) / (Z[:half].std(0) + 1e-6)
            A = Z[:half]
            W = A.T @ torch.linalg.solve(A @ A.T + ro.LAM * torch.eye(half), Y[:half])
            out.append(((Z[half:] @ W - Y[half:]) ** 2).mean())
        return torch.stack(out)
