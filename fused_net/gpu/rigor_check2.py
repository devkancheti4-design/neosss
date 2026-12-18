"""Relative formula: b_jar(N) = b_jar(7B) * r(N), r from the 30 rigor chunks; jar saving j(N) checked per held-out chunk.
Tests on the 12 disjoint baseline chunks (0.5B, 14B) and per-chunk stability. python3 gpu/rigor_check2.py"""
import json, math, numpy as np
rng = np.random.default_rng(3); tot = lambda r: sum(r["bits"].values())
rd = lambda f: {r["start"]: r for r in map(json.loads, open(f))}
S = ["0.5B", "1.5B", "3B", "7B", "14B"]; N = dict(zip(S, [0.49, 1.54, 3.09, 7.62, 14.7]))
rig = {s: rd(f"results/rigor/rig_{s}.jsonl") for s in S}; base = {s: rd(f"results/gpu7b/baseline_{s}.jsonl") for s in ("0.5B", "7B", "14B")}
c30 = sorted(rig["7B"]); c12 = sorted(base["7B"])
arr = lambda D, s, cs, k: np.array([(tot(D[s][c]) if k == "jar" else D[s][c]["net_alone_bits"]) for c in cs])
by = lambda D, cs: np.array([D["7B"][c]["bytes"] for c in cs])
ok = []
print("R(N) = b(N)/b(7B), from the 30 rigor chunks (95% chunk bootstrap):")
idx = rng.integers(0, 30, (4000, 30)); R = {}
for s in S:
    for k in ("jar", "bare"):
        a, b7 = arr(rig, s, c30, k), arr(rig, "7B", c30, k); r = a.sum() / b7.sum(); bs = a[idx].sum(1) / b7[idx].sum(1); R[s, k] = (r, *np.percentile(bs, [2.5, 97.5]))
    print(f"   {s:4s} net+jar ratio {R[s,'jar'][0]:.4f} [{R[s,'jar'][1]:.4f},{R[s,'jar'][2]:.4f}]   bare ratio {R[s,'bare'][0]:.4f}")
lr = np.log([R[s, "jar"][0] for s in S]); ln = np.log([N[s] for s in S]); g, c = np.polyfit(ln, lr, 1)
print(f"   power law fit: b_jar(N) = b_jar(7B) * (N/7.6B)^{g:.4f}; largest miss {100*np.max(np.abs(np.exp(c+g*ln)/np.exp(lr)-1)):.2f}%")
print("\nH1 held-out chunks: predict 0.5B and 14B on the 12 baseline chunks from their measured 7B x R(N):")
i12 = rng.integers(0, 12, (4000, 12))
for s in ("0.5B", "14B"):
    for k in ("jar", "bare"):
        a, b7 = arr(base, s, c12, k), arr(base, "7B", c12, k); meas = a.sum() / b7.sum(); bs = a[i12].sum(1) / b7[i12].sum(1); lo, hi = np.percentile(bs, [2.5, 97.5])
        r = R[s, k]; good = not (r[2] < lo or r[1] > hi)  # intervals overlap
        print(f"   {s:4s} {k:4s}: held-out ratio {meas:.4f} [{lo:.4f},{hi:.4f}]  rigor ratio {r[0]:.4f}  diff {100*(r[0]/meas-1):+.2f}%  -> {'PASS' if good else 'MISS'}"); ok.append(good)
print("\nH2 jar saving per held-out chunk set (jar saving j = 1 - netjar/bare):")
for s in ("0.5B", "7B", "14B"):
    j30 = 1 - arr(rig, s, c30, "jar").sum() / arr(rig, s, c30, "bare").sum(); j12 = 1 - arr(base, s, c12, "jar").sum() / arr(base, s, c12, "bare").sum()
    x = 1 - arr(base, s, c12, "jar") / arr(base, s, c12, "bare"); se = x.std(ddof=1) / math.sqrt(12); good = abs(j12 - j30) < 2 * se + 0.005
    print(f"   {s:4s} 30 chunks {100*j30:.2f}%   12 held-out {100*j12:.2f}% (+/-{200*se:.2f})  -> {'PASS' if good else 'MISS'}"); ok.append(good)
print("\nH3 per-chunk stability: spread of R(0.5B), R(14B) and j across the 30 chunks (coefficient of variation):")
for s in ("0.5B", "14B"):
    x = arr(rig, s, c30, "jar") / arr(rig, "7B", c30, "jar"); print(f"   R({s}) per chunk: mean {x.mean():.4f}, sd {x.std():.4f} ({100*x.std()/x.mean():.1f}%)")
b7 = arr(rig, "7B", c30, "jar") / by(rig, c30); print(f"   compare: b_jar(7B) per chunk itself varies {100*b7.std()/b7.mean():.1f}%")
for s in ("0.5B", "7B", "14B"):
    x = 1 - arr(rig, s, c30, "jar") / arr(rig, s, c30, "bare"); print(f"   j({s}) per chunk: {100*x.mean():.2f}% sd {100*x.std():.2f}")
print("\nFull-file forecast, S(N) = 0.5555 x R(N) (full 7B measured, ratios from 30 chunks):")
for s in S:
    r = R[s, "jar"]; print(f"   {s:4s} {0.5555*r[0]:.4f} bpb [{0.5555*r[1]:.4f},{0.5555*r[2]:.4f}] -> {0.5555*r[0]*125:.1f} MB pages")
for NN in (32, 70):
    v = 0.5555 * (NN / 7.62) ** g; print(f"   {NN}B (power law, extrapolated) {v:.4f} bpb -> {v*125:.1f} MB pages")
print(f"\nchecks passed: {sum(ok)}/{len(ok)}")
