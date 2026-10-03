import sys, time, torch, numpy as np
import torch.nn.functional as F
sys.argv = ["ff_test.py", "mnist", "10"]
src = open("ff_test.py").read().split("out = {\"data\"")[0]
exec(src)

def goodness_all(m, X):
    good = torch.zeros(len(X), 10)
    with torch.no_grad():
        for c in range(10):
            h = embed(X, torch.full((len(X),), c))
            for k, layer in enumerate(m.layers):
                h = F.relu(layer(h / (h.norm(dim=1, keepdim=True) + 1e-8)))
                if k >= 1: good[:, c] += h.pow(2).mean(1)
    return good

def step_hard(m, X, y, g):
    gd = goodness_all(m, X)
    gd[torch.arange(len(y)), y] = -1e9
    wrong = torch.multinomial(torch.softmax(gd, 1), 1, generator=g).squeeze(1)
    hp, hn = embed(X, y), embed(X, wrong)
    for layer, opt in zip(m.layers, m.opts):
        hp = hp / (hp.norm(dim=1, keepdim=True) + 1e-8); hn = hn / (hn.norm(dim=1, keepdim=True) + 1e-8)
        ap, an = F.relu(layer(hp)), F.relu(layer(hn))
        loss = (F.softplus(m.theta - ap.pow(2).mean(1)) + F.softplus(an.pow(2).mean(1) - m.theta)).mean()
        opt.zero_grad(); loss.backward(); opt.step()
        hp, hn = ap.detach(), an.detach()

def run(lr, th, batch, hard, epochs, n=20000):
    m = FF(784, lr, th, 0); g = torch.Generator().manual_seed(0); t = time.time()
    for ep in range(epochs):
        perm = torch.randperm(n, generator=g)
        for i in range(0, n, batch):
            b = perm[i:i+batch]
            (step_hard if hard else m.step)(*((m,) if hard else ()), Xtr[b], ytr[b], g)
        v = (m.predict(Xva[:2000]) == yva[:2000]).float().mean().item()
        print(f"lr {lr} th {th} batch {batch} hard {hard} ep {ep+1}: val {100*v:.1f}%  ({time.time()-t:.0f}s)", flush=True)

for cfg in [(0.03, 2.0, 100, False), (0.01, 2.0, 100, False), (0.03, 2.0, 100, True), (0.01, 2.0, 100, True)]:
    run(*cfg, epochs=3)
