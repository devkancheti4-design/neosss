"""Record MNIST training progress for the animation: validation accuracy over time
for the new method and for backprop, plus predictions on a fixed set of test digits."""
import json

import torch

import bench_real as br
from core_torch import Core, Reader

EVERY, EPOCHS, SHOW = 40, 2, 32


def main(players=4000, reach=16):
    data = br.load("mnist")
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    Xva, yva = Xva[:2000], yva[:2000]
    shown = torch.arange(SHOW, device=Xte.device) * 97 % len(Xte)
    out = {"every": EVERY * 64, "digits": ((Xte[shown] * 0.3081 + 0.1307).clamp(0, 1) * 255).round().int().tolist(),
           "labels": yte[shown].tolist()}

    read = Reader(784, 2048, seed=0)
    core = Core(players, 10, reach=reach, passes=10, seed=0).init_from(read(Xtr[:20000]))
    curve, preds = [], []
    for step, idx in enumerate(br.batches(len(Xtr), 64, EPOCHS, 0)):
        if step % EVERY == 0:
            curve.append(br.acc(core.predict(read(Xva)), yva))
            preds.append(core.predict(read(Xte[shown])).tolist())
        core.learn(read(Xtr[idx]), ytr[idx])
    out["ours"], out["ours_preds"] = curve, preds

    torch.manual_seed(0)
    net = torch.nn.Sequential(torch.nn.Linear(784, 2048), torch.nn.ReLU(), torch.nn.Linear(2048, 10)).to(Xtr.device)
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    curve = []
    for step, idx in enumerate(br.batches(len(Xtr), 64, EPOCHS, 0)):
        if step % EVERY == 0:
            with torch.no_grad():
                curve.append(br.acc(net(Xva).argmax(1), yva))
        loss = torch.nn.functional.cross_entropy(net(Xtr[idx]), ytr[idx])
        opt.zero_grad()
        loss.backward()
        opt.step()
    out["backprop"] = curve
    with open("curves_mnist.json", "w") as fh:
        json.dump(out, fh)
    print("points", len(out["ours"]), "ours final", out["ours"][-1], "backprop final", out["backprop"][-1])


if __name__ == "__main__":
    main()
