"""Race on the real clock: live tag vs backprop, same real-time budget, MNIST and CIFAR-10.

The clock is paused while accuracy is measured, so measuring costs nobody learning time.
Settings for live tag were picked on the MNIST validation slice and reused unchanged for CIFAR-10.
"""
import json
import sys
import time

import torch

import bench_real as br
import live_tag as lt

BUDGET, CHECK = 120.0, 15.0
LIVE = dict(reach_time=30.0, tag_rate=20000.0, pile=2.0, players=256)


def to(dev, data):
    return tuple((X.to(dev), y.to(dev)) for X, y in data)


def run_live(data, seed=0, cls=lt.LiveTag):
    br.DEV = lt.DEV = "cpu"
    torch.set_num_threads(8)
    (Xtr, ytr), (Xva, yva), (Xte, yte) = to("cpu", data)

    def stream(size=512):
        g = torch.Generator().manual_seed(seed)
        while True:
            perm = torch.randperm(len(Xtr), generator=g)
            for i in range(0, len(Xtr) - size + 1, size):
                idx = perm[i:i + size]
                yield Xtr[idx], torch.nn.functional.one_hot(ytr[idx], 10).float()

    core = cls(lt.GrowingReader(Xtr.shape[1], 2048, seed=seed), 10, seed=seed, **LIVE).start(stream())
    curve, spent, nxt = [], 0.0, CHECK
    while spent < BUDGET:
        core.instant()
        spent = core.now
        if spent >= nxt:
            nxt += CHECK
            t = time.monotonic()
            curve.append((round(spent, 1), br.acc(core.predict(Xva), yva)))
            core.t0 += time.monotonic() - t                     # pause the clock while measuring
    info = f"{core.players} players, reader {core.read.width}, {core.instants} instants"
    return curve, br.acc(core.predict(Xte), yte), info


def run_backprop(data, kind, seed=0):
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    (Xtr, ytr), (Xva, yva), (Xte, yte) = to(dev, data)
    torch.manual_seed(seed)
    d = Xtr.shape[1]
    read = lt.GrowingReader(d, 2048, seed=seed)
    read.W, read.b = read.W.to(dev), read.b.to(dev)
    if kind == "end to end":
        net = torch.nn.Sequential(torch.nn.Linear(d, 2048), torch.nn.ReLU(), torch.nn.Linear(2048, 10)).to(dev)
        f = net
    elif kind == "same architecture":
        net = torch.nn.Sequential(torch.nn.Linear(2048, 1024), torch.nn.Tanh(), torch.nn.Linear(1024, 10)).to(dev)
        f = lambda X: net(read(X))
    else:
        net = torch.nn.Linear(2048, 10).to(dev)
        f = lambda X: net(read(X))
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    g = torch.Generator().manual_seed(seed)
    curve, spent, nxt = [], 0.0, CHECK
    start = time.monotonic()
    while spent < BUDGET:
        perm = torch.randperm(len(Xtr), generator=g).to(dev)
        for i in range(0, len(Xtr), 64):
            idx = perm[i:i + 64]
            loss = torch.nn.functional.cross_entropy(f(Xtr[idx]), ytr[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
            if i % 6400 == 0:
                torch.mps.synchronize() if dev == "mps" else None
                spent = time.monotonic() - start
                if spent >= nxt:
                    nxt += CHECK
                    t = time.monotonic()
                    with torch.no_grad():
                        curve.append((round(spent, 1), br.acc(f(Xva).argmax(1), yva)))
                    start += time.monotonic() - t              # pause the clock while measuring
                if spent >= BUDGET:
                    break
    with torch.no_grad():
        return curve, br.acc(f(Xte).argmax(1), yte), ""


if __name__ == "__main__":
    out = {}
    for name in sys.argv[1:] or ["mnist", "cifar10"]:
        data = to("cpu", br.load(name))
        out[name] = {}
        for label, fn in [("live tag (your design)", lambda: run_live(data)),
                          ("backprop, same architecture", lambda: run_backprop(data, "same architecture")),
                          ("backprop, fixed reader + last layer", lambda: run_backprop(data, "last layer")),
                          ("backprop MLP, end to end", lambda: run_backprop(data, "end to end"))]:
            curve, test, info = fn()
            out[name][label] = {"curve": curve, "test": test}
            path = "  ".join(f"{int(t)}s {100 * a:.1f}" for t, a in curve)
            print(f"{name:8s} {label:38s} test {100 * test:5.2f}%   val over time: {path}   {info}", flush=True)
    json.dump(out, open("race.json", "w"))
