"""Neural networks for input and output, the chase game in the middle.

The input network learns how to push the players for each input; the game runs
its chase (never reset, never trained); the output network learns to read the
answer from the game's state. The networks learn through the game by backprop;
the game itself has no learned parts.

Controls use the exact same networks: joined directly with no game in between,
and the game with the chase switched off.
"""
import sys
import time

import torch
from torch import nn

import bench_real as br
from chase_game import ChaseGame

PLAYERS, GAMES, TICKS, HIDDEN = 256, 256, 10, 512


class IOChase(nn.Module):
    def __init__(self, n_in, game_kw=None):
        super().__init__()
        self.enc = nn.Sequential(nn.Linear(n_in, HIDDEN), nn.ReLU(), nn.Linear(HIDDEN, PLAYERS * 3))
        self.game = ChaseGame(PLAYERS, GAMES, 1, ticks=TICKS, **game_kw) if game_kw is not None else None
        width = PLAYERS * 10 if self.game else PLAYERS * 3
        self.dec = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, HIDDEN), nn.ReLU(), nn.Linear(HIDDEN, 10))

    def forward(self, X):
        push = torch.tanh(self.enc(X)).view(len(X), PLAYERS, 3)
        if self.game is None:
            return self.dec(push.flatten(1))
        return self.dec(self.game.play(self.game.push * push))


def shares(n):
    """Each game plays its own share of the data, one input at a time."""
    return torch.arange(n - n % GAMES).view(GAMES, -1).T


def run(data, game_kw, epochs, seed=0):
    torch.manual_seed(seed)
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    model = IOChase(Xtr.shape[1], game_kw)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    g = torch.Generator().manual_seed(seed)
    for _ in range(epochs):
        perm = torch.randperm(len(Xtr), generator=g)
        for idx in shares(len(Xtr)):
            idx = perm[idx]
            loss = nn.functional.cross_entropy(model(Xtr[idx]), ytr[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
    model.eval()
    out = []
    with torch.no_grad():
        for X, y in ((Xva, yva), (Xte, yte)):
            order = shares(len(X))
            pred = torch.cat([model(X[idx]).argmax(1) for idx in order])
            out.append(br.acc(pred, y[order.flatten()]))
    return out


if __name__ == "__main__":
    name, epochs = sys.argv[1], int(sys.argv[2])
    torch.set_num_threads(8)
    data = tuple((X.cpu(), y.cpu()) for X, y in br.load(name))
    print(f"{name}: input network -> [middle] -> output network, {epochs} epochs", flush=True)
    for label, kw in [("no game (networks joined directly)", None),
                      ("game, chase switched off", dict(chase=False)),
                      ("chase game, one hunter", dict()),
                      ("chase game, everyone hunts one free", dict(one_free=True))]:
        t0 = time.time()
        va, te = run(data, kw, epochs)
        print(f"  {label:40s} val {100 * va:5.2f}%  test {100 * te:5.2f}%  ({time.time() - t0:.0f}s)", flush=True)
