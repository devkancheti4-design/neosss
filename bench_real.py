"""Real benchmarks: MNIST and CIFAR-10, reader + core vs backprop.

Settings are chosen on a validation slice carved out of the training set; the
test set is only touched for the final numbers.
"""
import pickle
import sys
import time

import numpy as np
import torch

from core_torch import DEV, Core, Reader

CACHE = "/Users/kanchetidevieswar/.cache/research_organisms/"


def load(name):
    with open(CACHE + {"mnist": "mnist_784.pkl", "cifar10": "cifar10.pkl"}[name], "rb") as fh:
        X, y = pickle.load(fh)[:2]
    n_train = {"mnist": 60000, "cifar10": 50000}[name]
    X = torch.tensor(X, dtype=torch.float32)
    mu, sd = X[:n_train].mean(), X[:n_train].std()
    X = ((X - mu) / sd).to(DEV)
    y = torch.tensor(y).to(DEV)
    perm = torch.randperm(n_train, generator=torch.Generator().manual_seed(0)).to(DEV)
    tr, va = perm[5000:], perm[:5000]
    return (X[tr], y[tr]), (X[va], y[va]), (X[n_train:], y[n_train:])


def batches(n, size, epochs, seed):
    g = torch.Generator().manual_seed(seed)
    for _ in range(epochs):
        perm = torch.randperm(n, generator=g).to(DEV)
        for i in range(0, n, size):
            yield perm[i:i + size]


def acc(pred, y):
    return (pred == y).float().mean().item()


def run_core(data, width, players, reach, passes, epochs, seed=0):
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    read = Reader(Xtr.shape[1], width, seed=seed)
    core = Core(players, 10, reach=reach, passes=passes, seed=seed).init_from(read(Xtr[:20000]))
    for idx in batches(len(Xtr), 64, epochs, seed):
        core.learn(read(Xtr[idx]), ytr[idx])
    return acc(core.predict(read(Xva)), yva), acc(core.predict(read(Xte)), yte)


def run_backprop(data, width, epochs, train_reader, seed=0, lr=1e-3):
    """train_reader=False: same fixed random reader as ours, only the last layer learns by backprop."""
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    read = Reader(Xtr.shape[1], width, seed=seed)
    torch.manual_seed(seed)
    if train_reader:
        net = torch.nn.Sequential(torch.nn.Linear(Xtr.shape[1], width), torch.nn.ReLU(), torch.nn.Linear(width, 10)).to(DEV)
        f = net
    else:
        net = torch.nn.Linear(width, 10).to(DEV)
        f = lambda X: net(read(X))
    opt = torch.optim.Adam(net.parameters(), lr=lr)
    for idx in batches(len(Xtr), 64, epochs, seed):
        loss = torch.nn.functional.cross_entropy(f(Xtr[idx]), ytr[idx])
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        return acc(f(Xva).argmax(1), yva), acc(f(Xte).argmax(1), yte)


def run_knn(data, k=3):
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    out = []
    for X, y in ((Xva, yva), (Xte, yte)):
        pred = []
        for i in range(0, len(X), 500):
            d = torch.cdist(X[i:i + 500], Xtr)
            nn = ytr[d.topk(k, largest=False).indices]
            pred.append(torch.mode(nn.cpu(), 1).values.to(DEV))
        out.append(acc(torch.cat(pred), y))
    return tuple(out)


def show(label, res, t0):
    print(f"  {label:44s} val {100 * res[0]:5.2f}%   test {100 * res[1]:5.2f}%   ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    name, mode = sys.argv[1], sys.argv[2]
    data = load(name)
    width = {"mnist": 2048, "cifar10": 2048}[name]
    print(f"{name}: train {len(data[0][0])}, val {len(data[1][0])}, test {len(data[2][0])}, reader width {width}", flush=True)
    if mode == "tune":
        for players in (1000, 4000):
            for reach in (4, 16):
                t0 = time.time()
                show(f"core players={players} reach={reach}", run_core(data, width, players, reach, 10, 2), t0)
    else:
        players, reach, epochs = int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
        for label, fn in [
            (f"reader + core ({players} players)", lambda: run_core(data, width, players, reach, 10, epochs)),
            ("reader + core, no passing", lambda: run_core(data, width, players, reach, 0, epochs)),
            ("same fixed reader + backprop last layer", lambda: run_backprop(data, width, epochs, False)),
            (f"backprop MLP, {width} hidden, end to end", lambda: run_backprop(data, width, epochs, True)),
            ("nearest neighbours (k=3, raw pixels)", lambda: run_knn(data)),
        ]:
            t0 = time.time()
            show(label, fn(), t0)
