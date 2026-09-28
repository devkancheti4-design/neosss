"""Chaotic signal prediction: the chase game vs a standard reservoir, an LSTM trained
by backprop through time, and linear prediction from recent values.

The signal streams in one step at a time. Every model runs continuously through
train, validation and test without resetting. Score: normalized error
(RMSE / std of the target) on the test stretch; lower is better, 0 is perfect.
Settings for every model are picked on the validation stretch.
"""
import sys
import time

import numpy as np
import torch

from chase_game import ChaseGame

TRAIN, VAL, TEST, WASH = 6000, 1000, 2000, 500


def mackey_glass(n, tau=17, dt=0.1, sub=10, seed=0):
    rng = np.random.default_rng(seed)
    hist = int(tau / dt)
    x = list(1.2 + 0.1 * rng.standard_normal(hist + 1))
    out = []
    for i in range((n + 200) * sub):
        xt, xd = x[-1], x[-1 - hist]
        x.append(xt + dt * (0.2 * xd / (1 + xd ** 10) - 0.1 * xt))
        if i % sub == 0:
            out.append(x[-1])
    return np.array(out[200:200 + n])


def lorenz(n, dt=0.01, sub=2, seed=0):
    rng = np.random.default_rng(seed)
    s = np.array([1.0, 1.0, 1.0]) + 0.01 * rng.standard_normal(3)
    out = []
    f = lambda s: np.array([10 * (s[1] - s[0]), s[0] * (28 - s[2]) - s[1], s[0] * s[1] - 8 / 3 * s[2]])
    for i in range((n + 500) * sub):
        k1 = f(s); k2 = f(s + dt / 2 * k1); k3 = f(s + dt / 2 * k2); k4 = f(s + dt * k3)
        s = s + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        if i % sub == 0:
            out.append(s[0])
    return np.array(out[500:500 + n])


def splits(u, h):
    """Inputs u[t], targets u[t+h]; washout first, then train / val / test in time order."""
    u = (u - u.mean()) / u.std()
    X, Y = u[:-h], u[h:]
    a, b, c = WASH + TRAIN, WASH + TRAIN + VAL, WASH + TRAIN + VAL + TEST
    return X[:c], Y[:c], (slice(WASH, a), slice(a, b), slice(b, c))


def ridge_score(F, Y, sl):
    """Linear readout in closed form; strength picked on validation. Returns (val, test) error."""
    tr, va, te = sl
    F = np.hstack([F, np.ones((len(F), 1))])
    mu, sd = F[tr].mean(0), F[tr].std(0) + 1e-8
    sd[-1], mu[-1] = 1, 0
    F = (F - mu) / sd
    G, b = F[tr].T @ F[tr], F[tr].T @ Y[tr]
    best = None
    for lam in (1e-6, 1e-4, 1e-2, 1, 1e2):
        w = np.linalg.solve(G + lam * np.eye(len(G)), b)
        err = lambda s: np.sqrt(np.mean((F[s] @ w - Y[s]) ** 2)) / Y[s].std()
        if best is None or err(va) < best[0]:
            best = (err(va), err(te))
    return best


def features_game(X, players=500, ticks=3, push=0.02, **kw):
    game = ChaseGame(players, 1, 2, ticks=ticks, push=push, **kw)
    out = []
    for u in X:
        f = game.present(torch.tensor([[u, 1.0]], dtype=torch.float32))
        out.append(np.concatenate([f[0].numpy(), [u]]))
    return np.array(out)


def features_esn(X, n=500, radius=0.9, scale=1.0, leak=0.5, seed=0):
    rng = np.random.default_rng(seed)
    W = rng.standard_normal((n, n)) * (rng.random((n, n)) < 0.05)
    W *= radius / np.max(np.abs(np.linalg.eigvals(W)))
    Win = scale * rng.uniform(-1, 1, (n, 2))
    x, out = np.zeros(n), []
    for u in X:
        x = (1 - leak) * x + leak * np.tanh(W @ x + Win @ np.array([u, 1.0]))
        out.append(np.concatenate([x, [u]]))
    return np.array(out)


def features_delay(X, d=20):
    return np.array([np.concatenate([X[max(0, t - d + 1):t + 1][::-1], np.zeros(max(0, d - t - 1))]) for t in range(len(X))])


def lstm_score(X, Y, sl, hidden=128, steps=3000, seed=0):
    """An LSTM trained with backprop through time on windows of the training stretch, run continuously."""
    torch.manual_seed(seed)
    tr, va, te = sl
    net = torch.nn.LSTM(1, hidden, batch_first=True)
    head = torch.nn.Linear(hidden, 1)
    opt = torch.optim.Adam(list(net.parameters()) + list(head.parameters()), lr=3e-3)
    Xt, Yt = torch.tensor(X, dtype=torch.float32), torch.tensor(Y, dtype=torch.float32)
    rng = np.random.default_rng(seed)
    best = (np.inf, np.inf)
    for step in range(1, steps + 1):
        starts = rng.integers(tr.start, tr.stop - 100, 64)
        xb = torch.stack([Xt[s:s + 100] for s in starts])[..., None]
        yb = torch.stack([Yt[s:s + 100] for s in starts])
        out, _ = net(xb)
        loss = ((head(out)[..., 0][:, 20:] - yb[:, 20:]) ** 2).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        if step % 500 == 0:
            with torch.no_grad():
                out, _ = net(Xt[None, :, None])
                pred = head(out)[0, :, 0].numpy()
            err = lambda s: np.sqrt(np.mean((pred[s] - Y[s]) ** 2)) / Y[s].std()
            if err(va) < best[0]:
                best = (err(va), err(te))
    return best


if __name__ == "__main__":
    tasks = {"mackey-glass, 1 ahead": (mackey_glass, 1), "mackey-glass, 20 ahead": (mackey_glass, 20),
             "lorenz, 1 ahead": (lorenz, 1), "lorenz, 10 ahead": (lorenz, 10)}
    pick = sys.argv[1:] or list(tasks)
    for name in pick:
        gen, h = tasks[name]
        X, Y, sl = splits(gen(WASH + TRAIN + VAL + TEST + 50), h)
        print(f"{name}: test error (RMSE / std, lower is better)", flush=True)

        def show(label, res, t0):
            print(f"  {label:48s} val {res[0]:.4f}  test {res[1]:.4f}   ({time.time() - t0:.0f}s)", flush=True)

        t0 = time.time()
        show("linear, last 20 values", ridge_score(features_delay(X), Y, sl), t0)
        t0 = time.time()
        show("standard reservoir (echo state network)",
             min((ridge_score(features_esn(X, radius=r, scale=s), Y, sl) for r in (0.8, 0.95, 1.1) for s in (0.5, 1.0)),
                 key=lambda v: v[0]), t0)
        t0 = time.time()
        show("LSTM, backprop through time", lstm_score(X, Y, sl), t0)
        for label, kw in [("game, chase switched off (energy)", dict(chase=False, read="energy")),
                          ("chase: one hunter (energy)", dict(read="energy")),
                          ("chase: everyone hunts one free (energy)", dict(one_free=True, read="energy")),
                          ("chase: everyone hunts one free (positions)", dict(one_free=True))]:
            t0 = time.time()
            res = min((ridge_score(features_game(X, push=p, ticks=t, **kw), Y, sl) for p in (0.02, 0.05) for t in (3, 6)),
                      key=lambda v: v[0])
            show(label, res, t0)
