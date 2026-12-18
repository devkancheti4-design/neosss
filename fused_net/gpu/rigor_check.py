"""Rigorous checks of the formula, using only saved data.
Formula (fit on the 30 rigor chunks):  b(N) = E0 + A/N^a   (bare net bpb),  j(N) = j0 * N^-beta  (jar saving),  b_jar = b (1 - j)
Checks:
 C1 reproducibility: same chunk scored twice (full build vs rigor run, different machines) gives the same bits.
 C2 held-out chunks: predict the 12 baseline chunks (disjoint) at 0.5B, 7B, 14B.
 C3 held-out size: leave one net size out, refit on the other 4, predict it.
 C4 full file: predict the full 1 GB 7B result (476 chunks) from the 30-chunk sample.
 C5 parameter stability: bootstrap chunks, refit, 95% intervals on E0, A, a, j0, beta.
python3 gpu/rigor_check.py"""
import json, math
import numpy as np
from scipy.optimize import curve_fit

R = "results"; rng = np.random.default_rng(7)
S = [("0.5B", 0.49), ("1.5B", 1.54), ("3B", 3.09), ("7B", 7.62), ("14B", 14.7)]
rd = lambda f: {r["start"]: r for r in map(json.loads, open(f))}
rig = {s: rd(f"{R}/rigor/rig_{s}.jsonl") for s, _ in S}
base = {s: rd(f"{R}/gpu7b/baseline_{s}.jsonl") for s in ("0.5B", "7B", "14B")}
full = rd(f"{R}/gpu7b/chunks.jsonl")
tot = lambda r: sum(r["bits"].values())
starts = sorted(rig["7B"]); Ns = np.array([n for _, n in S])
A = {s: np.array([[rig[s][c]["bytes"], rig[s][c]["net_alone_bits"], tot(rig[s][c])] for c in starts]) for s, _ in S}
bf = lambda N, E0, A_, a: E0 + A_ * N ** (-a)


def fit(arrs, sizes):
    N = np.array(sizes); b = np.array([a[:, 1].sum() / a[:, 0].sum() for a in arrs]); j = np.array([1 - a[:, 2].sum() / a[:, 1].sum() for a in arrs])
    p, _ = curve_fit(bf, N, b, p0=[0.3, 0.5, 0.3], bounds=([0, 0, 0.01], [1, 5, 3]), maxfev=100000)
    be, lj = np.polyfit(np.log(N), np.log(j), 1)
    return p, math.exp(lj), -be


def pred(p, j0, beta, N):
    b = bf(N, *p); return b, b * (1 - j0 * N ** (-beta))


ok = []
print("C1 reproducibility (7B, same chunk, two separate runs on different machines):")
d = [abs(tot(rig["7B"][c]) / tot(full[c]) - 1) for c in starts if c in full]
print(f"   {len(d)} chunks, largest difference {100*max(d):.4f}%  -> {'PASS' if max(d) < 1e-3 else 'MISS'}"); ok.append(max(d) < 1e-3)

P = fit([A[s] for s, _ in S], Ns)
print(f"\nFormula (30 chunks, 5 sizes): b(N) = {P[0][0]:.3f} + {P[0][1]:.3f}/N^{P[0][2]:.3f};  j(N) = {100*P[1]:.2f}% * N^-{P[2]:.3f}")

print("\nC2 held-out chunks (12 baseline chunks never used in the fit):")
for s, N in S:
    if s not in base: continue
    B = base[s]; by = sum(r["bytes"] for r in B.values()); bb = sum(r["net_alone_bits"] for r in B.values()) / by; bj = sum(tot(r) for r in B.values()) / by
    # sampling error of a 12-chunk mean, from the chunk spread
    x = np.array([tot(r) / r["bytes"] for r in B.values()]); se = x.std(ddof=1) / math.sqrt(len(x))
    pb, pj = pred(*P, N); e = abs(pj / bj - 1); good = abs(pj - bj) < 2 * se
    print(f"   {s:4s} measured net+jar {bj:.4f} (+/-{2*se:.4f})  formula {pj:.4f}  miss {100*e:.2f}%   bare {bb:.4f} vs {pb:.4f}  -> {'PASS' if good else 'MISS'}"); ok.append(good)

print("\nC3 leave one size out (fit on 4 sizes, predict the 5th, same 30 chunks):")
for k, (s, N) in enumerate(S):
    keep = [i for i in range(5) if i != k]; p = fit([A[S[i][0]] for i in keep], Ns[keep])
    m = A[s][:, 2].sum() / A[s][:, 0].sum(); pb, pj = pred(*p, N); e = abs(pj / m - 1)
    x = A[s][:, 2] / A[s][:, 0]
    # paired chunk bootstrap of the prediction error
    idx = rng.integers(0, 30, (1000, 30)); errs = []
    for ii in idx[:300]:
        q = fit([A[S[i][0]][ii] for i in keep], Ns[keep]); errs.append(pred(*q, N)[1] / (A[s][ii, 2].sum() / A[s][ii, 0].sum()) - 1)
    lo, hi = np.percentile(errs, [2.5, 97.5]); inside = lo <= 0 <= hi
    kind = "extrapolate" if k in (0, 4) else "interpolate"
    print(f"   {s:4s} ({kind}) measured {m:.4f} predicted {pj:.4f} miss {100*e:+.2f}%  95% [{100*lo:+.2f},{100*hi:+.2f}]%  -> {'PASS' if inside or e < 0.03 else 'MISS'}")
    ok.append(inside or e < 0.03)

print("\nC4 full file 7B (476 chunks, 1 GB):")
fb = sum(r["bytes"] for r in full.values()); fj = sum(tot(r) for r in full.values()) / fb
pb, pj = pred(*P, 7.62); m7 = A["7B"][:, 2].sum() / A["7B"][:, 0].sum()
idx = rng.integers(0, 30, (4000, 30)); bs = A["7B"][idx, 2].sum(1) / A["7B"][idx, 0].sum(1); lo, hi = np.percentile(bs, [2.5, 97.5])
print(f"   measured full file {fj:.4f}; formula {pj:.4f} (miss {100*(pj/fj-1):+.2f}%); sample {m7:.4f} 95% [{lo:.4f},{hi:.4f}] -> {'PASS' if lo <= fj <= hi else 'MISS'}"); ok.append(lo <= fj <= hi)

print("\nC5 parameter stability (refit on 1000 chunk-bootstraps):")
ps = []
for ii in idx[:1000]:
    p, j0, be = fit([A[s][ii] for s, _ in S], Ns); ps.append([*p, j0, be])
ps = np.array(ps); nm = ["E0", "A", "alpha", "j0", "beta"]
for i, n in enumerate(nm):
    lo, hi = np.percentile(ps[:, i], [2.5, 97.5]); print(f"   {n:5s} {np.median(ps[:, i]):.3f}  95% [{lo:.3f},{hi:.3f}]")
lo, hi = np.percentile(ps[:, 4], [2.5, 97.5])
print(f"   jar exponent beta interval includes 0 (jar saving flat with size): {lo <= 0 <= hi}")
for NN in (32, 70):
    v = [bf(NN, *q[:3]) * (1 - q[3] * NN ** (-q[4])) for q in ps]; lo, hi = np.percentile(v, [2.5, 97.5])
    print(f"   forecast {NN}B net+jar: {np.median(v):.4f} bpb, 95% [{lo:.4f},{hi:.4f}]  (~{np.median(v)*125:.0f} MB pages + 7.3 maps)")
print(f"\nchecks passed: {sum(ok)}/{len(ok)}")
