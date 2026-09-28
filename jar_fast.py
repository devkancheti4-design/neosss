"""The memory jar's step as one fixed tensor program (no Python branches, no masked writes),
so torch.compile can fuse it. Same math as memory_jar.MemoryJar.step (checked by speed_retest.py:
identical outputs in eager mode). Diagnostics (act counts) are left out; they never affect state.
"""
import torch

import memory_jar as mj
import recall_optout as ro
import recall_test as rt
from recall_trained import CATCH, FEAR, FLEE, LEAD, TICKS, V_FREE, V_HUNT

SIG = [c for c in range(rt.DIM) if c != ro.NOISE]


def init(theta, G, W_in, seed):
    """State and parameters exactly as MemoryJar(settings expanded to G games) sets them up."""
    s = [v.expand(G, ro.N) for v in ro.settings(theta[None])]
    return init_from_jar(mj.MemoryJar(s, W_in, seed=seed))


def init_from_jar(jar):
    P = dict(bowl=jar.bowl, fric=jar.fric, gain=jar.gain, hunt=jar.hunt, gate=jar.gate,
             playing=jar.play > 0.5, cell=jar.cell, W_sig=jar.W_sig, W_noise=jar.W_noise,
             sig=torch.tensor(SIG), mem=mj.MEM, ar=torch.arange(ro.N))
    S = dict(pos=jar.pos, vel=jar.vel, it=jar.it, immune=jar.immune, cool=jar.cool, loaded=jar.loaded,
             holding=jar.holding, hold_at=jar.hold_at, tol=jar.tol, since_mark=jar.since_mark, buffer=jar.buffer)
    return P, S


PER_GAME = ("bowl", "fric", "gain", "hunt", "gate", "playing", "cell")


def expand(P, S, B):
    """Copy each game into B identical games (as MemoryJar.expand)."""
    rep = lambda t: t.repeat_interleave(B, 0)
    return {k: (rep(v) if k in PER_GAME else v) for k, v in P.items()}, {k: rep(v) for k, v in S.items()}


def _push(P, h):
    G = h.shape[0]
    sig = h.index_select(1, P["sig"]) @ P["W_sig"]
    noise = h[:, ro.NOISE:ro.NOISE + 1] * P["W_noise"][None]
    return P["gain"] * torch.tanh((sig + noise).view(G, -1, 3) - noise.view(G, -1, 3) * (1 - P["gate"]))


def step(P, S, h):
    pos, vel, it, immune, cool = S["pos"], S["vel"], S["it"], S["immune"], S["cool"]
    loaded, holding, hold_at, tol = S["loaded"], S["holding"], S["hold_at"], S["tol"]
    # ---- the memory law ----
    mark, ask = h[:, rt.K] > 0.5, h[:, rt.K + 1] > 0.5
    since_mark = torch.where(mark, torch.zeros_like(S["since_mark"]), S["since_mark"] + 1)
    buffer = torch.where(mark[:, None], h, S["buffer"])
    recent = since_mark < mj.K_RECENT
    drifted = holding & ((pos - hold_at).norm(dim=2) > tol)
    e = lambda b: b.long()
    bits = (e(mark)[:, None] | (e(ask)[:, None] << 1) | (e(P["cell"]) << 2) | (e(loaded) << 3)
            | (e(drifted) << 4) | (e(recent)[:, None] << 7))
    act = P["mem"][bits]
    clear, take = act == mj.CLEAR, act == mj.TAKE
    c3, t3 = clear[..., None], take[..., None]
    pos = torch.where(c3, torch.zeros_like(pos), pos)
    vel = torch.where(c3, torch.zeros_like(vel), vel)
    loaded, holding = loaded & ~clear, holding & ~clear
    push_t = TICKS * _push(P, buffer)
    pos = torch.where(t3, pos + push_t, pos)
    vel = torch.where(t3, torch.zeros_like(vel), vel)
    loaded, holding = loaded | take, holding | take
    hold_at = torch.where(t3, pos, hold_at)
    tol = torch.where(take, 0.25 * push_t.norm(dim=2), tol)
    frozen = (act == mj.HOLD) | clear | take
    kept = pos
    # ---- the jar's physics (recall_optout.OptOutJar.step) ----
    G = h.shape[0]
    push = _push(P, h)
    bowl, fric, hunt, playing = P["bowl"], P["fric"], P["hunt"], P["playing"]
    anyone = playing.any(1)
    for _ in range(TICKS):
        onehot = P["ar"][None] == it[:, None]                       # (G, N): who is free
        fp = torch.gather(pos, 1, it[:, None, None].expand(G, 1, 3))[:, 0]
        fv = torch.gather(vel, 1, it[:, None, None].expand(G, 1, 3))[:, 0]
        way = (fp + LEAD * fv)[:, None] - pos
        acc = push - bowl * pos + anyone[:, None, None] * hunt * way / (way.norm(dim=2, keepdim=True) + 1e-6)
        away = fp[:, None] - (pos + LEAD * vel)
        dist = away.norm(dim=2, keepdim=True) + 1e-6
        w = FLEE * away / dist * torch.exp(-dist / FEAR) * playing[..., None]
        w = torch.where(onehot[..., None], torch.zeros_like(w), w)
        push_f = torch.gather(push, 1, it[:, None, None].expand(G, 1, 3))[:, 0]
        bowl_f = torch.gather(bowl, 1, it[:, None, None])[:, 0]
        acc_f = push_f - bowl_f * fp + anyone[:, None] * w.sum(1)
        acc = torch.where(onehot[..., None], acc_f[:, None], acc)
        new = fric * vel + acc
        top = torch.where(onehot, torch.full_like(onehot, V_FREE, dtype=pos.dtype),
                          torch.full_like(onehot, V_HUNT, dtype=pos.dtype))[..., None]
        new = new * torch.clamp(top / (new.norm(dim=2, keepdim=True) + 1e-9), max=1.0)
        pos = pos + new
        rad = pos.norm(dim=2, keepdim=True)
        n = pos / (rad + 1e-9)
        out = rad > 1
        pos = torch.where(out, n, pos)
        new = torch.where(out, new - (new * n).sum(2, keepdim=True).clamp(min=0) * n, new)
        cool = (cool - 1).clamp(min=0)
        fpos = torch.gather(pos, 1, it[:, None, None].expand(G, 1, 3))
        d = (pos - fpos).norm(dim=2)
        inf = torch.full_like(d, float("inf"))
        d = torch.where(onehot, inf, d)
        d = torch.where(~playing, inf, d)
        blocked = cool > 0
        d = torch.where((P["ar"][None] == immune.clamp(min=0)[:, None]) & blocked[:, None], inf, d)
        near = d.argmin(1)
        caught = (torch.gather(d, 1, near[:, None])[:, 0] < CATCH) & anyone
        immune = torch.where(caught, it, immune)
        cool = torch.where(caught, torch.full_like(cool, 5), cool)
        it = torch.where(caught, near, it)
        vel = new
    pos = torch.where(frozen[..., None], kept, pos)
    vel = torch.where(frozen[..., None], torch.zeros_like(vel), vel)
    S2 = dict(pos=pos, vel=vel, it=it, immune=immune, cool=cool, loaded=loaded, holding=holding,
              hold_at=hold_at, tol=tol, since_mark=since_mark, buffer=buffer)
    return S2, torch.cat([pos.flatten(1), vel.flatten(1)], 1)
