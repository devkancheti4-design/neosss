"""Analyse the rigorous test: jar scaling formula + memory index, with 95% bootstrap intervals.
python3 gpu/rigor_analyse.py <dir with rig_<size>.jsonl and mem.jsonl>"""
import json, sys, math
import numpy as np
from scipy.optimize import curve_fit

D = sys.argv[1]; rng = np.random.default_rng(0); NB = 4000
SIZES = [("0.5B", 0.49e9), ("1.5B", 1.54e9), ("3B", 3.09e9), ("7B", 7.62e9), ("14B", 14.7e9)]
FULL7 = 0.5555  # measured full-file 7B net + jar
J = {}
for s, N in SIZES:
    R = {r["start"]: r for r in map(json.loads, open(f"{D}/rig_{s}.jsonl"))}
    J[s] = R
starts = sorted(set.intersection(*[set(J[s]) for s, _ in SIZES]))
print(f"chunks common to all 5 nets: {len(starts)}")
arr = {s: np.array([[J[s][c]["bytes"], J[s][c]["net_alone_bits"], sum(J[s][c]["bits"].values())] for c in starts]) for s, _ in SIZES}
idx = rng.integers(0, len(starts), (NB, len(starts)))


def ci(x):
    return np.percentile(x, [2.5, 97.5])


print("\nJar scaling (bits per byte; 95% interval):")
res = {}
for s, N in SIZES:
    a = arr[s]; by, al, jr = a[idx, 0].sum(1), a[idx, 1].sum(1), a[idx, 2].sum(1)
    b_net, b_jar, j = a[:, 1].sum() / a[:, 0].sum(), a[:, 2].sum() / a[:, 0].sum(), 1 - a[:, 2].sum() / a[:, 1].sum()
    res[s] = dict(N=N, b_net=b_net, b_jar=b_jar, j=j, j_ci=ci(1 - jr / al), bnet_ci=ci(al / by), bjar_ci=ci(jr / by))
    print(f"  {s:5s} bare net {b_net:.4f} [{res[s]['bnet_ci'][0]:.4f},{res[s]['bnet_ci'][1]:.4f}]  net+jar {b_jar:.4f}  jar saves {100*j:.2f}% [{100*res[s]['j_ci'][0]:.2f},{100*res[s]['j_ci'][1]:.2f}]")

# R1 calibration: full-file estimate for 7B = sample ratio vs the 12-chunk/full-file link is not available, so use the
# direct estimate: the sample's 7B net+jar bpb interval must contain 0.5555
print(f"\nR1 calibration: sample 7B net+jar {res['7B']['b_jar']:.4f}, 95% [{res['7B']['bjar_ci'][0]:.4f},{res['7B']['bjar_ci'][1]:.4f}] vs full file {FULL7}"
      f" -> {'PASS' if res['7B']['bjar_ci'][0] <= FULL7 <= res['7B']['bjar_ci'][1] else 'MISS'}")

Ns = np.array([res[s]["N"] for s, _ in SIZES]) / 1e9
jj = np.array([res[s]["j"] for s, _ in SIZES]); bn = np.array([res[s]["b_net"] for s, _ in SIZES])
beta, lnj0 = np.polyfit(np.log(Ns), np.log(jj), 1); beta = -beta
print(f"R2 jar saving fit j(N) = {math.exp(lnj0)*100:.2f}% * N^-{beta:.3f} (N in billions); all j in 5-11%: {all(0.05 <= x <= 0.11 for x in jj)}")
f = lambda N, E0, A, al: E0 + A * N ** (-al)
p, _ = curve_fit(f, Ns, bn, p0=[0.3, 0.5, 0.3], maxfev=50000); miss = np.max(np.abs(f(Ns, *p) / bn - 1)) * 100
print(f"R3 bare net fit b(N) = {p[0]:.3f} + {p[1]:.3f}/N^{p[2]:.3f}; largest miss {miss:.2f}%; falls every step: {all(np.diff(bn) < 0)}")
for NN in (7.62, 14.7, 32, 70):
    bj = f(NN, *p) * (1 - math.exp(lnj0) * NN ** (-beta))
    print(f"   formula at {NN:5.1f}B: net+jar {bj:.4f} bpb -> pages {bj*1e9/8/1e6:.1f} MB + 7.3 maps = {bj*1e9/8/1e6+7.3:.1f} MB")

# memory
M = [json.loads(l) for l in open(f"{D}/mem.jsonl")]
print("\nMemory (same era): B = today's text of old articles (seen), C = new in the last 30 days (unseen)")
nets = [n for n in ["Qwen/Qwen2.5-0.5B", "Qwen/Qwen2.5-1.5B", "Qwen/Qwen2.5-3B", "Qwen/Qwen2.5-7B", "Qwen/Qwen2.5-14B"] if any(r["net"] == n for r in M)]
X = {}
for s in "BC":
    n_art = max(r["i"] for r in M if r["set"] == s) + 1
    by = np.zeros(n_art); bits = np.zeros((len(nets), n_art))
    for r in M:
        if r["set"] == s and r["net"] in nets:
            by[r["i"]] = r["bytes"]; bits[nets.index(r["net"]), r["i"]] = r["bits"]
    X[s] = (by, bits)
iB = rng.integers(0, len(X["B"][0]), (NB, len(X["B"][0]))); iC = rng.integers(0, len(X["C"][0]), (NB, len(X["C"][0])))
bB = X["B"][1][:, iB].sum(2) / X["B"][0][iB].sum(1); bC = X["C"][1][:, iC].sum(2) / X["C"][0][iC].sum(1)
pB = X["B"][1].sum(1) / X["B"][0].sum(); pC = X["C"][1].sum(1) / X["C"][0].sum()
lnN = np.log([dict(SIZES)[n.split("-")[-1]] for n in nets])
for k, n in enumerate(nets):
    mu = 1 - (bB[k] / bB[0]) / (bC[k] / bC[0]); mu0 = 1 - (pB[k] / pB[0]) / (pC[k] / pC[0])
    print(f"  {n.split('-')[-1]:5s} seen {pB[k]:.4f} unseen {pC[k]:.4f}  memory index mu {100*mu0:+.2f}% [{100*ci(mu)[0]:+.2f},{100*ci(mu)[1]:+.2f}]")
if len(nets) >= 4:
    k7 = nets.index("Qwen/Qwen2.5-7B")
    sB = np.log(bB[k7] / bB[0]) / (lnN[k7] - lnN[0]); sC = np.log(bC[k7] / bC[0]) / (lnN[k7] - lnN[0])
    print(f"R5 slope 0.5B->7B: seen {np.log(pB[k7]/pB[0])/(lnN[k7]-lnN[0]):.4f} [{ci(sB)[0]:.4f},{ci(sB)[1]:.4f}]  unseen {np.log(pC[k7]/pC[0])/(lnN[k7]-lnN[0]):.4f} [{ci(sC)[0]:.4f},{ci(sC)[1]:.4f}]"
          f"  difference [{ci(sB-sC)[0]:+.4f},{ci(sB-sC)[1]:+.4f}]")
