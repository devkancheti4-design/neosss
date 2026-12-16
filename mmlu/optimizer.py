"""THE JAR AS AN AUTONOMOUS OPTIMIZER for frontier models (predictions: PREDICTIONS_optimizer.md).
   python3 mmlu/optimizer.py [all | split | cells | haiku | learn | apply | baselines | score]

The jar decides from agreement between model answers only; the MMLU key is read once, in `score`.
Tiers (all through the user's Claude Code account, claude -p, no tools):
  cheap Sonnet  reads A / B of section 79 (40 per call)      cheap Haiku  reads H1 / H2 (40 per call, H2 shuffled)
  S  careful Sonnet (--effort high, 5 per call)              O  careful Opus (--effort high, 5 per call)
LEARN half: the jar audits agreed questions with S and learns a trust per concept cell. FRESH half: everything is scored.
Reads are pooled (S1, S2, O per question, each made at most once) and every arm is charged for the reads it uses."""
import json
import os
import random
import subprocess
import sys
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mmlu_jar as m  # noqa: E402

LIMIT = int(os.environ.get("OPT_LIMIT", "0"))
OUT = os.environ.get("OPT_OUT", os.path.join(m.ROOT, "mmlu", "results", "optimizer"))
os.makedirs(OUT, exist_ok=True)
WORKERS, BUDGET, K_SMOOTH, ESC_FRAC, AUDITS = 5, 60.0, 4.0, 0.20, 2500
SYS_CAREFUL = ("You are taking a multiple-choice exam. Think carefully about each question before answering. After "
               "thinking, output only lines of the form '<number> <letter>', one line per question, and nothing else.")
TIERS = {"H": ("haiku", None, m.SYS, 40), "S": ("sonnet", "high", SYS_CAREFUL, 5), "O": ("opus", "high", SYS_CAREFUL, 5)}
lock = threading.Lock()
spent = [0.0]
LOG = os.path.join(OUT, "calls.jsonl")
if os.path.exists(LOG):
    spent[0] = sum(json.loads(l)["cost"] for l in open(LOG))


class Budget(Exception):
    pass


def call(tier, prompt, tag):
    model, effort, sysp, _ = TIERS[tier]
    delay = 20
    for attempt in range(12):
        with lock:
            if spent[0] >= BUDGET:
                raise Budget(f"budget ${BUDGET} reached")
        cmd = ["claude", "-p", "--model", model, "--output-format", "json", "--max-turns", "1", "--system-prompt", sysp,
               "--tools", "", "--strict-mcp-config", "--setting-sources", ""]
        if effort:
            cmd[3:3] = ["--effort", effort]
        t0 = time.time()
        p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=m.WORK, timeout=900)
        try:
            d = json.loads(p.stdout)
            if d.get("is_error") or not isinstance(d.get("result"), str):
                raise ValueError(str(d.get("result") or d.get("subtype"))[:300])
            u = d.get("usage", {})
            with lock:
                spent[0] += d.get("total_cost_usd", 0)
                with open(LOG, "a") as fh:
                    fh.write(json.dumps({"tag": tag, "tier": tier, "model": list(d.get("modelUsage", {})),
                                         "s": round(time.time() - t0, 1), "out": u.get("output_tokens", 0),
                                         "thinking": (u.get("output_tokens_details") or {}).get("thinking_tokens", 0),
                                         "cost": d.get("total_cost_usd", 0)}) + "\n")
            return d["result"]
        except Exception as e:
            msg = (str(e) + " " + p.stderr[-200:]).strip()
            print(f"  [{tag}] attempt {attempt + 1} failed: {msg[:200]} - retry in {delay}s", flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 1800)
    raise RuntimeError(f"{tag}: gave up")


def ask(tier, Q, ids, tag, shuffle_seed=None):
    """Answers (original letters) for the questions ids, in one prompt; optional shuffle of order and choices."""
    order = list(ids)
    perms = {i: list(range(len(Q[i]["c"]))) for i in ids}
    if shuffle_seed is not None:
        rng = random.Random(shuffle_seed)
        rng.shuffle(order)
        for i in ids:
            rng.shuffle(perms[i])
    got, todo = {}, order
    for rnd in range(3):
        if not todo:
            break
        body = "\n\n".join(m.fmt_q(n + 1, Q[i]["q"], [Q[i]["c"][j] for j in perms[i]]) for n, i in enumerate(todo))
        prompt = f"Answer all {len(todo)} questions.\n\n{body}\n\nOutput exactly {len(todo)} lines, each '<number> <letter>'."
        ans = m.parse(call(tier, prompt, f"{tag}.r{rnd}"), len(todo))
        for n, i in enumerate(todo):
            if n + 1 in ans:
                got[i] = m.L[perms[i][m.L.index(ans[n + 1])]]
        todo = [i for i in todo if i not in got]
    return got


def pool(name, tier, Q, ids, shuffle=False):
    """Read every question in ids once with this tier (checkpointed in OUT/<name>.json; resumable)."""
    path = os.path.join(OUT, name + ".json")
    have = {int(k): v for k, v in json.load(open(path)).items()} if os.path.exists(path) else {}
    need = sorted(set(ids) - set(have))
    size = TIERS[tier][3]
    batches = [need[s:s + size] for s in range(0, len(need), size)]
    print(f"{name}: have {len(have)}, reading {len(need)} in {len(batches)} calls ({tier})", flush=True)

    def work(b):
        seed = (zlib.crc32(name.encode()) % 10000) * 100000 + b[0] if shuffle else None
        got = ask(tier, Q, b, f"{name}{b[0]}", seed)
        with lock:
            have.update(got)
            tmp = path + ".tmp"
            json.dump({str(k): v for k, v in have.items()}, open(tmp, "w"))
            os.replace(tmp, path)

    try:
        with ThreadPoolExecutor(WORKERS) as ex:
            list(ex.map(work, batches))
    except Budget as e:
        print(f"  {name}: STOPPED, {e}", flush=True)
    return have


def load_json(name, default=None):
    p = os.path.join(OUT, name + ".json")
    return json.load(open(p)) if os.path.exists(p) else default


def phase_split(Q):
    by = {}
    for it in Q:
        by.setdefault(it["s"], []).append(it["i"])
    learn, fresh = [], []
    rng = random.Random(0)
    for s in sorted(by):
        ids = by[s][:]
        rng.shuffle(ids)
        learn += ids[:len(ids) // 2]
        fresh += ids[len(ids) // 2:]
    json.dump({"learn": sorted(learn), "fresh": sorted(fresh)}, open(os.path.join(OUT, "split.json"), "w"))
    print(f"split: learn {len(learn)}, fresh {len(fresh)}")


def phase_cells(Q):
    import torch
    sys.path.insert(0, m.ROOT)
    import concept_jar as cj
    E = torch.tensor(np.load(os.path.join(m.ROOT, "mmlu", "results", "embeddings.npy")))[:len(Q)]
    best = None
    for rho in (0.70, 0.73, 0.76, 0.79, 0.82):
        poolc = cj.ConceptPool(len(Q), E.shape[1], rho=rho)
        for x in E:
            poolc.present(x)
        ncom = int(poolc.com.sum())
        cell = (E @ poolc.U[:ncom].T).argmax(1).numpy()
        mean = len(Q) / max(1, len(set(cell.tolist())))
        print(f"  rho {rho}: {ncom} cells, mean {mean:.1f} questions per cell", flush=True)
        if best is None or abs(mean - 20) < abs(best[1] - 20):
            best = (rho, mean, cell)
    json.dump({"rho": best[0], "mean": best[1], "cell_of": best[2].tolist()}, open(os.path.join(OUT, "cells.json"), "w"))
    print(f"cells: rho {best[0]} (mean {best[1]:.1f} per cell), chosen from the embeddings alone")


def bases(Q):
    A, B = m.flat(m.ckpt("readA")), m.flat(m.ckpt("readB"))
    H1, H2 = load_json("H1", {}), load_json("H2", {})
    return {"sonnet": (A, B), "haiku": ({int(k): v for k, v in H1.items()}, {int(k): v for k, v in H2.items()})}


def trust_table(base, audit, learn, cell):
    a, b = base
    agreed = [i for i in learn if i in a and a[i] == b.get(i) and i in audit]
    g = float(np.mean([audit[i] == a[i] for i in agreed])) if agreed else 0.9
    cnt = {}
    for i in agreed:
        c = cell[i]
        n, k = cnt.get(c, (0, 0))
        cnt[c] = (n + 1, k + (audit[i] == a[i]))
    return {c: (k + K_SMOOTH * g) / (n + K_SMOOTH) for c, (n, k) in cnt.items()}, g, len(agreed)


def plan(Q, split, cell, bs, audit):
    """The jar's decisions on FRESH for each base: which agreed questions to escalate (lowest-trust cells first)."""
    fresh = split["fresh"]
    out = {}
    for name, (a, b) in bs.items():
        trust, g, n = trust_table((a, b), audit, split["learn"], cell)
        agreed = [i for i in fresh if i in a and a[i] == b.get(i)]
        ranked = sorted(agreed, key=lambda i: (trust.get(cell[i], g), i))
        esc = sorted(ranked[:int(ESC_FRAC * len(agreed))])
        dis = [i for i in fresh if not (i in a and a[i] == b.get(i))]
        out[name] = {"escalate": esc, "disagreed": dis, "global_trust": g, "audited": n, "cells_with_trust": len(trust)}
    return out


def phase_learn(Q, split, bs):
    rng = random.Random(1)
    want = set()
    for name, (a, b) in bs.items():
        agreed = [i for i in split["learn"] if i in a and a[i] == b.get(i)]
        want |= set(rng.sample(agreed, min(AUDITS, len(agreed))))
    return pool("S_audit", "S", Q, sorted(want))


def phase_apply(Q, split, cell, bs, audit):
    pl = plan(Q, split, cell, bs, audit)
    json.dump(pl, open(os.path.join(OUT, "plan.json"), "w"))
    first = set()
    for name, p in pl.items():
        first |= set(p["disagreed"]) | set(p["escalate"])
    S1 = pool("S1", "S", Q, sorted(first))
    need2 = set()
    for name, (a, b) in bs.items():
        p = pl[name]
        need2 |= {i for i in p["disagreed"] if i in S1}
        need2 |= {i for i in p["escalate"] if i in S1 and S1[i] != a[i]}
    S2 = pool("S2", "S", Q, sorted(need2), shuffle=True)
    needO = {i for i in need2 if i in S2 and S2[i] != S1.get(i)}
    pool("O3", "O", Q, sorted(needO))


def phase_score(Q):
    key = {it["i"]: m.L[it["a"]] for it in Q}
    split = load_json("split")
    fresh = split["fresh"]
    cell = load_json("cells")["cell_of"]
    bs = bases(Q)
    audit = {int(k): v for k, v in load_json("S_audit", {}).items()}
    pl = load_json("plan") or plan(Q, split, cell, bs, audit)
    S1, S2, O3 = ({int(k): v for k, v in load_json(n, {}).items()} for n in ("S1", "S2", "O3"))
    Sall, Oall = ({int(k): v for k, v in load_json(n, {}).items()} for n in ("S_all", "O_all"))
    calls = [json.loads(l) for l in open(LOG)] if os.path.exists(LOG) else []
    per_q = {}
    for t in ("H", "S", "O"):
        c = [x for x in calls if x["tier"] == t]
        n_ans = {"H": len(load_json("H1", {})) + len(load_json("H2", {})),
                 "S": len(audit) + len(S1) + len(S2) + len(Sall), "O": len(O3) + len(Oall)}[t]
        per_q[t] = sum(x["cost"] for x in c) / max(1, n_ans)
    old = [json.loads(l) for l in open(os.path.join(m.RES, "calls.jsonl"))]
    per_q["cheapS"] = sum(x["cost"] for x in old if x["tag"][0] in "AB") / (2 * len(Q))
    acc = lambda ans: float(np.mean([ans.get(i) == key[i] for i in fresh]))

    def ladder(i, base_answer=None):
        """Escalation: S1 (if it confirms the base answer, keep it); S1 == S2 -> S1; otherwise Opus."""
        used = ["S"]
        s1 = S1.get(i)
        if base_answer is not None and s1 == base_answer:
            return base_answer, used
        used.append("S")
        if S2.get(i) is not None and S2.get(i) == s1:
            return s1, used
        used.append("O")
        return O3.get(i, s1), used

    res = {"fresh_questions": len(fresh), "cost_per_question": per_q, "arms": {}}
    A, B = bs["sonnet"]
    H1, H2 = bs["haiku"]
    res["arms"]["cheap Sonnet (one read, 40 per call)"] = {"acc": acc(A), "cost": per_q["cheapS"]}
    res["arms"]["cheap Haiku (one read, 40 per call)"] = {"acc": acc(H1), "cost": per_q["H"]}
    if Sall:
        res["arms"]["careful Sonnet on everything"] = {"acc": acc(Sall), "cost": per_q["S"], "answered": len(Sall)}
    if Oall:
        res["arms"]["careful Opus on everything"] = {"acc": acc(Oall), "cost": per_q["O"], "answered": len(Oall)}
    rng = np.random.default_rng(0)
    for name, (a, b) in bs.items():
        base_cost = 2 * (per_q["cheapS"] if name == "sonnet" else per_q["H"])
        esc = set(pl[name]["escalate"])
        for arm in ("cascade", "jar"):
            ans, cost, n_o, n_esc = {}, 0.0, 0, 0
            for i in fresh:
                cost += base_cost
                if i in a and a[i] == b.get(i):
                    if arm == "jar" and i in esc:
                        x, used = ladder(i, a[i])
                        n_esc += 1
                    else:
                        x, used = a[i], []
                else:
                    x, used = ladder(i)
                ans[i] = x
                cost += sum(per_q[t] for t in used)
                n_o += used.count("O")
            res["arms"][f"{arm} on the cheap {name.title()} base"] = {"acc": acc(ans), "cost": cost / len(fresh),
                                                                       "opus_reads": n_o, "agreed_escalated": n_esc}
            res[f"_{name}_{arm}"] = ans
        dj = np.array([(res[f"_{name}_jar"][i] == key[i]) - (res[f"_{name}_cascade"][i] == key[i]) for i in fresh], float)
        boots = [rng.choice(dj, len(dj)).mean() for _ in range(2000)]
        res["arms"][f"jar on the cheap {name.title()} base"]["minus_cascade"] = [float(dj.mean()), float(np.percentile(boots, 2.5)),
                                                                                float(np.percentile(boots, 97.5))]
        res["arms"][f"jar on the cheap {name.title()} base"]["learn_cost_total"] = pl[name]["audited"] * per_q["S"]
        res["arms"][f"jar on the cheap {name.title()} base"]["plan"] = {k: v for k, v in pl[name].items()
                                                                        if k not in ("escalate", "disagreed")}
    for k in [k for k in res if k.startswith("_")]:
        res.pop(k)
    res["spent_usd"] = round(sum(x["cost"] for x in calls), 2)
    json.dump(res, open(os.path.join(OUT, "optimizer_results.json"), "w"), indent=1)
    for nm, r in res["arms"].items():
        extra = f"  jar-cascade {100 * r['minus_cascade'][0]:+.2f} pts [{100 * r['minus_cascade'][1]:+.2f}, {100 * r['minus_cascade'][2]:+.2f}]" if "minus_cascade" in r else ""
        print(f"  {nm:44s} {100 * r['acc']:6.2f}%   ${1000 * r['cost']:.3f} per 1,000 questions{extra}")
    print(f"spent this test: ${res['spent_usd']}")
    return res


def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else "all"
    Q = m.load()
    if LIMIT:
        Q = Q[:LIMIT]
    if phase in ("split", "all") and not os.path.exists(os.path.join(OUT, "split.json")):
        phase_split(Q)
    if phase in ("cells", "all") and not os.path.exists(os.path.join(OUT, "cells.json")):
        phase_cells(Q)
    split = load_json("split")
    cell = load_json("cells")["cell_of"] if load_json("cells") else None
    if phase in ("haiku", "all"):
        ids = [it["i"] for it in Q]
        pool("H1", "H", Q, ids)
        pool("H2", "H", Q, ids, shuffle=True)
    bs = bases(Q)
    if phase in ("learn", "all"):
        phase_learn(Q, split, bs)
    audit = {int(k): v for k, v in load_json("S_audit", {}).items()}
    if phase in ("apply", "all"):
        phase_apply(Q, split, cell, bs, audit)
    if phase in ("baselines", "all"):
        pool("O_all", "O", Q, split["fresh"])
        pool("S_all", "S", Q, split["fresh"])
    if phase in ("score", "all"):
        phase_score(Q)


if __name__ == "__main__":
    main()
