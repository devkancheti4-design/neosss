import sys; sys.path.insert(0, '/Users/kanchetidevieswar/neosss')
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from experiments import DATASETS, fit_tag
from tagnet import TagNetwork

out = []
for name in ["moons", "circles", "spirals", "digits"]:
    make, n = DATASETS[name]
    for carry in [0.0, 1.0, 3.0, 10.0]:
        accs, ok = [], True
        for s in (0, 1, 2):
            X, y = make(s); X = StandardScaler().fit_transform(X)
            Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=s, stratify=y)
            net = fit_tag(TagNetwork(n, len(np.unique(y)), carry=carry, seed=s), Xtr, ytr)
            ok &= bool(np.isfinite(net.pos).all())
            accs.append((net.predict(Xte) == yte).mean())
        out.append(f"{name:8s} carry={carry:5.1f}  {100*np.mean(accs):5.1f}% ± {100*np.std(accs):3.1f}  stable={ok}")
print("\n".join(out))
