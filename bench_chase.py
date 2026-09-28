"""Does the chase add computing power? Same readout (closed-form ridge, no backprop) on:
the hive's reading alone, random features the same size as the game's output, the
game with the chase switched off, and the full chase. Backprop numbers come from
bench_real.py / the earlier runs on the same splits.
"""
import sys
import time

import torch

import bench_real as br
from chase_game import ChaseGame
from core_torch import Reader

GAMES = 500


def ridge_readout(Ftr, ytr, Fva, yva, Fte, yte):
    """The hive's reading: a linear readout in closed form, strength picked on validation."""
    mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6
    Ftr, Fva, Fte = [(F - mu) / sd for F in (Ftr, Fva, Fte)]
    Ftr, Fva, Fte = [torch.cat([F, torch.ones(len(F), 1)], 1) for F in (Ftr, Fva, Fte)]
    Y = torch.nn.functional.one_hot(ytr, 10).float()
    G = (Ftr.T @ Ftr).double()
    XY = (Ftr.T @ Y).double()
    best = None
    for lam in (1e-1, 1, 10, 100, 1000, 10000):
        W = torch.linalg.solve(G + lam * torch.eye(len(G), dtype=torch.float64), XY).float()
        va = br.acc((Fva @ W).argmax(1), yva)
        if best is None or va > best[0]:
            best = (va, br.acc((Fte @ W).argmax(1), yte), lam)
    return best


def game_features(data, reader, **kw):
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    game = ChaseGame(kw.pop("players", 500), GAMES, reader.W.shape[1], **kw)
    out = []
    for X in (Xtr, Xva, Xte):                  # one continuous run: train, then validation, then test
        order = torch.arange(len(X)).view(GAMES, -1).T            # each game plays its own share, in turn
        F = torch.empty(len(X), 0)
        chunks = [game.present(reader(X[idx])) for idx in order]
        F = torch.empty(len(X), chunks[0].shape[1])
        for idx, f in zip(order, chunks):
            F[idx] = f
        out.append(F)
    return out, game.tags_total


if __name__ == "__main__":
    name = sys.argv[1]
    data = br.load(name)
    data = tuple((X.cpu(), y.cpu()) for X, y in data)
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    labels = (ytr, yva, yte)
    torch.set_num_threads(8)
    read = Reader(Xtr.shape[1], 2048, seed=0)
    read.W, read.b = read.W.cpu(), read.b.cpu()
    print(f"{name}: ridge readout on each (strength picked on validation)", flush=True)

    t0 = time.time()
    F = [read(X) for X in (Xtr, Xva, Xte)]
    va, te, lam = ridge_readout(F[0], ytr, F[1], yva, F[2], yte)
    print(f"  {'hive reading only (2048 features)':46s} val {100 * va:5.2f}%  test {100 * te:5.2f}%  ({time.time() - t0:.0f}s)", flush=True)

    t0 = time.time()
    big = Reader(Xtr.shape[1], 5000, seed=1)
    big.W, big.b = big.W.cpu(), big.b.cpu()
    F = [big(X) for X in (Xtr, Xva, Xte)]
    va, te, lam = ridge_readout(F[0], ytr, F[1], yva, F[2], yte)
    print(f"  {'random features, same size as game (5000)':46s} val {100 * va:5.2f}%  test {100 * te:5.2f}%  ({time.time() - t0:.0f}s)", flush=True)

    games = [("game, chase switched off", dict(chase=False, bowl=0.05)),
             ("chase game (bowl 0.05)", dict(bowl=0.05)),
             ("chase game (bowl 0.1)", dict(bowl=0.1)),
             ("everyone hunts, one free (bowl 0.05)", dict(bowl=0.05, one_free=True)),
             ("everyone hunts, one free (bowl 0.1)", dict(bowl=0.1, one_free=True)),
             ("energy: chase switched off", dict(chase=False, bowl=0.05, read="energy")),
             ("energy: one hunter", dict(bowl=0.05, read="energy")),
             ("energy: everyone hunts one free", dict(bowl=0.05, one_free=True, read="energy"))]
    if len(sys.argv) > 2:
        games = [g for g in games if sys.argv[2] in g[0]]
    for label, kw in games:
        t0 = time.time()
        F, tags = game_features(data, read, **kw)
        va, te, lam = ridge_readout(F[0], ytr, F[1], yva, F[2], yte)
        print(f"  {label:46s} val {100 * va:5.2f}%  test {100 * te:5.2f}%  ({time.time() - t0:.0f}s, {tags} tags)", flush=True)
