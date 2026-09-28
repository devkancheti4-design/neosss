import sys; sys.path.insert(0, '/Users/kanchetidevieswar/neosss')
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from experiments import DATASETS, fit_tag
from tagnet import TagNetwork

print(f"{'dataset':8s} {'follow':>6s} {'learn':>6s} {'acc':>7s} {'flow size':>10s}")
for name in ["moons", "circles", "digits"]:
    make, n = DATASETS[name]
    for follow, learn in [(0.0, 0.0), (1.0, 0.3), (3.0, 0.3), (6.0, 0.3), (3.0, 1.0)]:
        accs, sizes = [], []
        for s in (0, 1, 2):
            X, y = make(s); X = StandardScaler().fit_transform(X)
            Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=s, stratify=y)
            net = fit_tag(TagNetwork(n, len(np.unique(y)), follow=follow, learn_flow=learn, seed=s), Xtr, ytr)
            accs.append((net.predict(Xte) == yte).mean())
            sizes.append(np.linalg.norm(net.flow, axis=1).mean() / net.sigma)
        print(f"{name:8s} {follow:6.1f} {learn:6.1f} {100*np.mean(accs):6.1f}% {np.mean(sizes):10.3f}", flush=True)
