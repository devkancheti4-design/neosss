import os
import sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p1_landscape_lib import run, facts_add, lin_quality
TAU = 2 * np.pi
F, S = facts_add(600, 1)
th, res = run(F, S, m=64)
stuck = np.flatnonzero(res > 0.01)
print("stuck coordinates", len(stuck), "of 64; residuals", np.round(res[stuck], 3))
deg = np.bincount(F.ravel(), minlength=S)
for c in stuck[:3]:
    comp = th[F[:, 0], c] + th[F[:, 1], c] - th[F[:, 2], c]
    r = 1 - np.cos(comp)
    bad = r > 0.01
    # fit k*phi on the good symbols, find symbols off the line
    used = deg > 0
    q, phi = lin_quality(th[:, [c]], used)
    off = (np.abs(((th[:, c] - np.arange(S) * phi[0]) - np.angle(np.exp(1j * (th[used, c] - np.arange(S)[used] * phi[0])).mean()) + np.pi) % TAU - np.pi) > 0.3) & used
    print(f" coord {c}: residual {res[c]:.3f}, bad facts {bad.sum()} of {len(F)}, best line fit {q[0]:.3f} phi {phi[0]:.3f}; "
          f"symbols off the best line: {off.sum()} -> {np.flatnonzero(off)[:40].tolist()}")
    print("   degrees of off-line symbols:", deg[off][:40].tolist())
    # winding: unwrap theta_k - k*phi along k
    dev = np.angle(np.exp(1j * (th[:, c] - np.arange(S) * phi[0])))
    print("   deviation from line, k = 0,10,..,190:", np.round(dev[::10], 2).tolist())
