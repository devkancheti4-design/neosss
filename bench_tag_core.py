"""Tag core on real data (MNIST, CIFAR-10) vs backprop, same splits as bench_real.py."""
import sys
import time

import torch

import bench_real as br
from tag_core import DEV, Reader, TagCore


def stream(Xtr, ytr, read, size=256, seed=0):
    """Training data keeps flowing in, reshuffled every time it runs out. Never restarts."""
    g = torch.Generator().manual_seed(seed)
    while True:
        perm = torch.randperm(len(Xtr), generator=g).to(DEV)
        for i in range(0, len(Xtr) - size + 1, size):
            idx = perm[i:i + size]
            yield read(Xtr[idx]), torch.nn.functional.one_hot(ytr[idx], 10).float()


def run_tag(data, players, passes, seed=0, log_every=0, **kw):
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    read = Reader(Xtr.shape[1], 2048, seed=seed)
    core = TagCore(players, 10, seed=seed, **kw).start(stream(Xtr, ytr, read, seed=seed))
    Hva, Hte = read(Xva), read(Xte)
    t0 = time.time()
    for p in range(1, passes + 1):
        core.play()
        if log_every and p % log_every == 0:
            print(f"    pass {p:6d}  val {100 * br.acc(core.predict(Hva), yva):5.2f}%  "
                  f"now {100 * br.acc(core.predict(Hva, journey=False), yva):5.2f}%  ({time.time() - t0:.0f}s)", flush=True)
    return br.acc(core.predict(Hva), yva), br.acc(core.predict(Hte), yte)


def run_backprop_same(data, players, epochs, seed=0):
    """Backprop on the exact same architecture: fixed reader, then a tanh layer of `players` units, then the answer."""
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    read = Reader(Xtr.shape[1], 2048, seed=seed)
    torch.manual_seed(seed)
    net = torch.nn.Sequential(torch.nn.Linear(2048, players), torch.nn.Tanh(), torch.nn.Linear(players, 10)).to(DEV)
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    for idx in br.batches(len(Xtr), 64, epochs, seed):
        loss = torch.nn.functional.cross_entropy(net(read(Xtr[idx])), ytr[idx])
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        return br.acc(net(read(Xva)).argmax(1), yva), br.acc(net(read(Xte)).argmax(1), yte)


if __name__ == "__main__":
    name, players, passes = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    data = br.load(name)
    print(f"{name}: {players} players, {passes} passes", flush=True)
    t0 = time.time()
    br.show("tag core (your design)", run_tag(data, players, passes, log_every=passes // 10), t0)
