"""Scores the predictability / scaling test.  python3 analyse.py [forecast]     (rules fixed before any fresh seed)
DATA NEEDED    the degree at which the MEDIAN seed crosses 90% right (log-linear between tested degrees).
FORECAST       a power law (data needed = c * p^e) fitted on p <= 3001 only; `forecast` writes it for p = 9,973 before that size runs.
COIN FLIP      a (size, degree) cell where the same setup gives >= 90% right on one seed and < 90% on another, or a spread >= 10 points.
BLIND SPOT     what the learner itself reports without the answer key, minus the truth: jar = share it chose to answer; a net = share
               it answers (all of it), or the share its twins agree on.
CONFLICT       two copies (other data, other start) that both answer a question and contradict each other."""
import itertools
import json
import os
import sys

import numpy as np

import common as cm

R = [json.loads(l) for l in open(os.path.join(cm.RES, "runs.jsonl"))]
L = ["jar", "phase", "net", "big"]; NAME = dict(jar="jar (twins)", phase="same form, backprop", net="same size net", big="big net")
cells = {}
for r in R:
    cells.setdefault((r["learner"], r["p"], r["d"]), []).append(r)
ps = sorted({r["p"] for r in R})


def needed(l, p, q=0.9):
    ds = sorted(d for (a, b, d) in cells if a == l and b == p)
    med = [np.median([r["right"] for r in cells[l, p, d]]) for d in ds]
    for i, m in enumerate(med):
        if m >= q and all(x >= q for x in med[i:]):
            if i == 0:
                return ds[0], "<="
            t = (q - med[i - 1]) / (m - med[i - 1]); return float(np.exp(np.log(ds[i - 1]) + t * np.log(ds[i] / ds[i - 1]))), ""
    return (ds[-1] if ds else None), ">"


out = dict(needed={}, fit={}, forecast={})
print("DATA NEEDED for 90% right: degree (share of the table)")
for l in L:
    row = []
    for p in ps:
        n, flag = needed(l, p); out["needed"][f"{l}:{p}"] = [n, flag]
        row.append(f"p={p}: {'-' if n is None else f'{flag}{n:6.1f} ({100*n/3/p:.2f}%)'}")
    print(f"  {NAME[l]:22s} " + "   ".join(row))
print("SCALING LAW fitted on p <= 3001, forecast for p = 9973")
for l in L:
    pts = [(p, *needed(l, p)) for p in ps if p <= 3001]; pts = [(p, n) for p, n, fl in pts if n and not fl]
    if len(pts) >= 3:
        e, c = np.polyfit(np.log([x[0] for x in pts]), np.log([x[1] for x in pts]), 1); rms = float(np.exp(np.abs(np.polyval([e, c], np.log([x[0] for x in pts])) - np.log([x[1] for x in pts])).max()))
        fc = float(np.exp(c + e * np.log(9973))); out["fit"][l] = [float(np.exp(c)), float(e), rms]; out["forecast"][l] = fc
        act = needed(l, 9973) if 9973 in ps else (None, "")
        print(f"  {NAME[l]:22s} degree = {np.exp(c):.2f} * p^{e:.2f} (worst miss on its own points x{rms:.2f}); forecast at 9973: {fc:.0f}" + (f"; measured {act[1]}{act[0]:.0f}, off by x{max(act[0]/fc, fc/act[0]):.2f}" if act[0] else ""))
if len(sys.argv) > 1 and sys.argv[1] == "forecast":
    json.dump(out, open(os.path.join(cm.RES, "forecast_9973.json"), "w"), indent=1); sys.exit()
print("PREDICTABILITY, over every (size, data) cell with 3+ seeds")
for l in L:
    cs = {k: v for k, v in cells.items() if k[0] == l and len(v) >= 3}
    if not cs:
        continue
    sp = {k: max(r["right"] for r in v) - min(r["right"] for r in v) for k, v in cs.items()}
    flip = [k for k, v in cs.items() if sp[k] >= 0.10 or (min(r["right"] for r in v) < 0.9 <= max(r["right"] for r in v))]
    rs = [r for v in cs.values() for r in v]
    wrong = [r["wrong"] for r in rs]; tw = [r["twin_wrong"] for r in rs if "twin_wrong" in r]
    blind = [abs((r["right"] + r["wrong"]) - r["right"]) for r in rs]; blind_tw = [r["twin_wrong"] for r in rs if "twin_wrong" in r]
    ch = [r["later_changed"] for r in rs if "later_changed" in r]
    conf = []
    for (a, p, d), v in cs.items():
        A = [np.load(os.path.join(cm.RES, "answers", f"{a}_p{p}_d{d:g}_s{r['seed']}.npz"))["twin" if a == "jar" else "one"] for r in v]
        conf += [float(((x >= 0) & (y >= 0) & (x != y)).mean()) for x, y in itertools.combinations(A, 2)]
    fooled = [r for r in rs if r.get("train_loss", 1) < 0.05]
    out[l] = dict(cells=len(cs), coin_flip=len(flip), coin_flip_cells=[list(k[1:]) for k in flip], worst_spread=max(sp.values()), wrong_mean=float(np.mean(wrong)), wrong_max=float(max(wrong)),
                  twin_wrong_mean=float(np.mean(tw)) if tw else None, twin_wrong_max=float(max(tw)) if tw else None, conflict_mean=float(np.mean(conf)), conflict_max=float(max(conf)),
                  later_changed_mean=float(np.mean(ch)) if ch else None, later_changed_max=float(max(ch)) if ch else None,
                  perfect_loss_runs=len(fooled), perfect_loss_but_under_half=sum(r["right"] < 0.5 for r in fooled))
    o = out[l]
    print(f"  {NAME[l]:22s} coin-flip cells {len(flip)}/{len(cs)}, worst spread {100*o['worst_spread']:.0f} pts | wrong answers mean {100*o['wrong_mean']:.2f}% worst run {100*o['wrong_max']:.1f}%"
          + (f" (if its twins may abstain: {100*o['twin_wrong_mean']:.2f}% / {100*o['twin_wrong_max']:.1f}%)" if tw else "") + f" | two copies contradict each other {100*o['conflict_mean']:.2f}% (worst {100*o['conflict_max']:.1f}%)"
          + (f" | answers changed by training on: {100*o['later_changed_mean']:.1f}% (worst {100*o['later_changed_max']:.1f}%)" if ch else "")
          + (f" | training looked perfect in {len(fooled)} runs, {o['perfect_loss_but_under_half']} of them under half right" if l != "jar" else ""))
print("SAME SIZE, SAME DATA: data needed relative to the jar (above 1 = needs more than the jar)")
for l in L[1:]:
    print(f"  {NAME[l]:22s} " + "  ".join(f"p={p}: x{needed(l, p)[0] / needed('jar', p)[0]:.1f}{needed(l, p)[1]}" for p in ps if needed(l, p)[0] and needed("jar", p)[0]))
path = os.path.join(cm.RES, "tasks.jsonl")
if os.path.exists(path):
    T = [json.loads(l) for l in open(path)]; out["tasks"] = {}
    print("TRACK B: median right% (worst run's wrong%) by share of the table")
    for task in ("add", "times", "squares", "mixed", "s5"):
        for l in L:
            row = []
            for x in sorted({r["share"] for r in T if r["task"] == task and r["learner"] == l}):
                v = [r for r in T if r["task"] == task and r["learner"] == l and r["share"] == x]
                out["tasks"][f"{task}:{l}:{x}"] = [float(np.median([r["right"] for r in v])), max(r["wrong"] for r in v), max(r["right"] for r in v) - min(r["right"] for r in v)]
                row.append(f"{100*x:.0f}%: {100*np.median([r['right'] for r in v]):5.1f} ({100*max(r['wrong'] for r in v):.1f})")
            if row:
                print(f"  {task:8s} {NAME[l]:22s} " + "   ".join(row))
json.dump(out, open(os.path.join(cm.RES, "summary.json"), "w"), indent=1)
