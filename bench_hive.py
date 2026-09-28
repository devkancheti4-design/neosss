"""Tag network with a hive on MNIST and CIFAR-10, same splits and budget as bench_real.py."""
import sys
import time

import bench_real as br
from core_torch import Reader
from hive_tag import HiveTag


def run_hive(data, players, reach, space, epochs, passes=1, seed=0):
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    read = Reader(Xtr.shape[1], 2048, seed=seed)
    hive = HiveTag(players, 10, reach=reach, space=space, passes=passes, seed=seed).init_from(read(Xtr[:20000]))
    for idx in br.batches(len(Xtr), 64, epochs, seed):
        hive.learn(read(Xtr[idx]), ytr[idx])
    return br.acc(hive.predict(read(Xva)), yva), br.acc(hive.predict(read(Xte)), yte)


if __name__ == "__main__":
    mnist = br.load("mnist")
    print("tuning the 3D pass reach on MNIST validation (1000 players, 2 epochs):", flush=True)
    best = None
    for space in (0.05, 0.1, 0.2, 0.4):
        t0 = time.time()
        va, _ = run_hive(mnist, 1000, 16, space, 2)
        print(f"  space={space:<5} val {100 * va:5.2f}%  ({time.time() - t0:.0f}s)", flush=True)
        best = max(best or (va, space), (va, space))
    space = best[1]
    for name in ("mnist", "cifar10"):
        data = mnist if name == "mnist" else br.load(name)
        t0 = time.time()
        br.show(f"{name}: tag network + hive (4000 players, space={space})", run_hive(data, 4000, 16, space, 5), t0)
