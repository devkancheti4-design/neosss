"""MMLU with the flagship jar + a frontier model (predictions: PREDICTIONS_mmlu.md).
   python3 mmlu/mmlu_jar.py <phase> [limit]      phases: reads | jar | third | score | all

Frontier: Claude Sonnet 5.5 through the user's Claude Code account (claude -p, no tools, minimal system prompt).
  reads  two independent reads of every question (A: as given; B: question order and choice order shuffled)
  jar    the jar as a brain: questions embedded (local bge-base) and presented to the concept law's cells (no labels);
         the jar holds the twin-agreed answers inside each concept cell
  third  on the questions where the twins disagree: JAR = Sonnet re-taught with up to 5 agreed questions from the same
         concept cell; CONTROL = asked again with no examples
  score  accuracy of every arm against the MMLU key; results/mmlu_results.json
Everything is checkpointed in mmlu/results/ (resumable); every call's usage is appended to results/calls.jsonl."""
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.environ.get("MMLU_RES", os.path.join(ROOT, "mmlu", "results"))
DATA = os.path.join(ROOT, "data", "mmlu", "test.parquet")
WORK = "/private/tmp/claude-501/-Users-kanchetidevieswar-neosss/mmlu_cc"      # neutral cwd for the CLI calls
os.makedirs(RES, exist_ok=True)
os.makedirs(WORK, exist_ok=True)
L = "ABCD"
BATCH, BATCH_J, WORKERS = 40, 10, 3
SYS = ("You are taking a multiple-choice exam. For each numbered question choose the single best answer. "
       "Output only lines of the form '<number> <letter>', one line per question, and nothing else.")
lock = threading.Lock()


def load():
    d = pd.read_parquet(DATA)
    return [dict(i=i, q=r["question"], c=[str(x) for x in r["choices"]], a=int(r["answer"]), s=r["subject"])
            for i, r in enumerate(d.to_dict("records"))]


def ckpt(name):
    p = os.path.join(RES, name + ".json")
    return json.load(open(p)) if os.path.exists(p) else {}


def save(name, obj):
    p = os.path.join(RES, name + ".json")
    tmp = p + ".tmp"
    json.dump(obj, open(tmp, "w"))
    os.replace(tmp, p)


def fmt_q(n, q, choices):
    return f"{n}. {q}\n" + "\n".join(f"{L[k]}) {choices[k]}" for k in range(len(choices)))


def call(prompt, tag):
    """One Claude Code call; returns the text result. Retries with backoff on errors and limits."""
    delay = 20
    for attempt in range(12):
        t0 = time.time()
        p = subprocess.run(["claude", "-p", "--model", "sonnet", "--output-format", "json", "--max-turns", "1",
                            "--system-prompt", SYS, "--tools", "", "--strict-mcp-config", "--setting-sources", ""],
                           input=prompt, capture_output=True, text=True, cwd=WORK, timeout=900)
        try:
            d = json.loads(p.stdout)
            if d.get("is_error") or not isinstance(d.get("result"), str):
                raise ValueError(str(d.get("result") or d.get("subtype"))[:300])
            u = d.get("usage", {})
            with lock, open(os.path.join(RES, "calls.jsonl"), "a") as fh:
                fh.write(json.dumps({"tag": tag, "s": round(time.time() - t0, 1), "in": u.get("input_tokens", 0),
                                     "cache_create": u.get("cache_creation_input_tokens", 0),
                                     "cache_read": u.get("cache_read_input_tokens", 0), "out": u.get("output_tokens", 0),
                                     "thinking": (u.get("output_tokens_details") or {}).get("thinking_tokens", 0),
                                     "cost": d.get("total_cost_usd", 0)}) + "\n")
            return d["result"]
        except Exception as e:
            msg = (str(e) + " " + p.stderr[-300:] + " " + p.stdout[-300:]).strip()
            print(f"  [{tag}] attempt {attempt + 1} failed: {msg[:200]} - retrying in {delay}s", flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 1800)
    raise RuntimeError(f"{tag}: gave up")


def parse(text, n):
    out = {}
    for line in text.splitlines():
        m = re.match(r"^\s*\**\s*(\d+)\s*[\.\):\-]?\s*\**\s*\(?([ABCD])\)?\b", line.strip())
        if m and 1 <= int(m.group(1)) <= n:
            out.setdefault(int(m.group(1)), m.group(2))
    return out


def ask(items, tag, header=""):
    """items: list of (key, prompt_block_builder(n)) -> {key: letter} (re-asks missing ones up to twice)."""
    got = {}
    todo = list(items)
    for rnd in range(3):
        if not todo:
            break
        body = "\n\n".join(b(n + 1) for n, (_, b) in enumerate(todo))
        prompt = (header + f"Answer all {len(todo)} questions.\n\n" + body +
                  f"\n\nOutput exactly {len(todo)} lines, each '<number> <letter>'.")
        ans = parse(call(prompt, f"{tag}.r{rnd}"), len(todo))
        for n, (k, _) in enumerate(todo):
            if n + 1 in ans:
                got[k] = ans[n + 1]
        todo = [(k, b) for k, b in todo if k not in got]
    return got


def run_batches(name, batches, fn):
    done = ckpt(name)
    jobs = [b for b in batches if str(b[0]) not in done]
    print(f"{name}: {len(batches) - len(jobs)} batches done, {len(jobs)} to go", flush=True)

    def work(b):
        res = fn(b)
        with lock:
            done[str(b[0])] = res
            save(name, done)
            if len(done) % 10 == 0:
                print(f"  {name}: {len(done)}/{len(batches)} batches", flush=True)

    with ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(work, jobs))
    return done


def phase_reads(Q):
    batches = [(k, Q[s:s + BATCH]) for k, s in enumerate(range(0, len(Q), BATCH))]

    def read_a(b):
        k, items = b
        return ask([(it["i"], lambda n, it=it: fmt_q(n, it["q"], it["c"])) for it in items], f"A{k}")

    def read_b(b):
        k, items = b
        rng = random.Random(1000 + k)
        order = items[:]
        rng.shuffle(order)
        perms = {}
        blocks = []
        for it in order:
            p = list(range(len(it["c"])))
            rng.shuffle(p)
            perms[it["i"]] = p
            blocks.append((it["i"], lambda n, it=it, p=p: fmt_q(n, it["q"], [it["c"][j] for j in p])))
        got = ask(blocks, f"B{k}")
        return {str(i): L[perms[int(i)][L.index(x)]] for i, x in got.items()}

    A = run_batches("readA", batches, read_a)
    B = run_batches("readB", batches, read_b)
    return A, B


def flat(d):
    out = {}
    for v in d.values():
        out.update({int(k): x for k, x in v.items()})
    return out


def phase_jar(Q, A, B):
    import torch
    from transformers import AutoModel, AutoTokenizer
    sys.path.insert(0, ROOT)
    import concept_jar as cj
    path = os.path.expanduser("~/.cache/huggingface/hub/models--BAAI--bge-base-en-v1.5/snapshots")
    path = os.path.join(path, os.listdir(path)[0])
    emb_p = os.path.join(RES, "embeddings.npy")
    if not os.path.exists(emb_p):
        tok, model = AutoTokenizer.from_pretrained(path), AutoModel.from_pretrained(path).eval()
        texts = [it["q"] + " " + " | ".join(it["c"]) for it in Q]
        E = []
        with torch.no_grad():
            for s in range(0, len(texts), 64):
                t = tok(texts[s:s + 64], padding=True, truncation=True, max_length=256, return_tensors="pt")
                e = model(**t).last_hidden_state[:, 0]
                E.append(torch.nn.functional.normalize(e, dim=1).numpy())
                if s % 2560 == 0:
                    print(f"  embedded {s}/{len(texts)}", flush=True)
        np.save(emb_p, np.concatenate(E).astype(np.float32))
    E = torch.tensor(np.load(emb_p))
    # the concept law forms concept cells from the questions alone (no labels)
    pool = cj.ConceptPool(len(Q), E.shape[1], rho=0.86)
    for x in E:
        pool.present(x)
    ncom = int(pool.com.sum())
    U = pool.U[:ncom]
    cell = (E @ U.T).argmax(1).numpy()
    agree = {i: A[i] for i in A if i in B and A[i] == B[i]}
    members = {}
    for i, c in enumerate(cell):
        if i in agree:
            members.setdefault(int(c), []).append(i)
    teach = {}
    for i in range(len(Q)):
        if i in A and i in B and A[i] != B[i]:
            pool_i = members.get(int(cell[i]), [])
            if pool_i:
                sims = (E[pool_i] @ E[i]).numpy()
                best = [pool_i[j] for j in np.argsort(-sims)[:5]]
                teach[i] = best
            else:
                teach[i] = []
    save("jar", {"cells": ncom, "cell_of": cell.tolist(), "teach": {str(k): v for k, v in teach.items()},
                 "agreed": len(agree)})
    print(f"jar: {ncom} concept cells; agreed {len(agree)}; disagreed {len(teach)}; taught "
          f"{sum(1 for v in teach.values() if v)} (abstained on {sum(1 for v in teach.values() if not v)})", flush=True)
    return teach, agree


def phase_third(Q, A, B, teach, agree):
    D = sorted(teach)
    cbatches = [(k, D[s:s + BATCH]) for k, s in enumerate(range(0, len(D), BATCH))]
    jbatches = [(k, D[s:s + BATCH_J]) for k, s in enumerate(range(0, len(D), BATCH_J))]

    def ctrl(b):
        k, ids = b
        return ask([(i, lambda n, i=i: fmt_q(n, Q[i]["q"], Q[i]["c"])) for i in ids], f"C{k}")

    def jar_arm(b):
        k, ids = b

        def block(n, i):
            ex = teach[i]
            if not ex:
                return fmt_q(n, Q[i]["q"], Q[i]["c"])
            lines = [f"{n}. Worked examples from the same topic, each answered consistently before:"]
            for e in ex:
                lines.append("   Example: " + Q[e]["q"].replace("\n", " ") + "  " +
                             "  ".join(f"{L[j]}) {Q[e]['c'][j]}" for j in range(len(Q[e]["c"]))) +
                             f"  -> Answer: {agree[e]}")
            lines.append("   Now answer this question:")
            return "\n".join(lines) + "\n" + fmt_q(n, Q[i]["q"], Q[i]["c"]).split(". ", 1)[1]
        return ask([(i, lambda n, i=i: block(n, i)) for i in ids], f"J{k}",
                   header="Some questions come with worked examples; use them only if they help.\n\n")

    C = run_batches("thirdC", cbatches, ctrl)
    J = run_batches("thirdJ", jbatches, jar_arm)
    return flat(C), flat(J)


def phase_fair(Q, teach):
    """Fair control (added after the first score, see RESEARCH): the JAR arm's exact prompt (same header, batches of
    10) with no worked examples, so JAR vs FAIR isolates the jar's teaching from the batch size."""
    D = sorted(teach)
    batches = [(k, D[s:s + BATCH_J]) for k, s in enumerate(range(0, len(D), BATCH_J))]

    def fair(b):
        k, ids = b
        return ask([(i, lambda n, i=i: fmt_q(n, Q[i]["q"], Q[i]["c"])) for i in ids], f"F{k}",
                   header="Some questions come with worked examples; use them only if they help.\n\n")
    return flat(run_batches("thirdF", batches, fair))


def phase_score(Q, A, B, C, J, teach):
    key = {it["i"]: L[it["a"]] for it in Q}
    N = len(Q)
    rng0 = np.random.default_rng(1)
    acc = lambda ans, ids: float(np.mean([ans.get(i) == key[i] for i in ids])) if ids else float("nan")
    allids = list(range(N))
    G = [i for i in allids if A.get(i) is not None and A.get(i) == B.get(i)]
    D = sorted(teach)
    taught = [i for i in D if teach[i]]
    F = flat(ckpt("thirdF"))
    abst = [i for i in D if not teach[i]]
    finalF = {i: (A[i] if i in G else F.get(i)) for i in allids}
    dF = np.array([(J.get(i) == key[i]) - (F.get(i) == key[i]) for i in taught], float)
    bF = [rng0.choice(dF, len(dF)).mean() for _ in range(2000)] if len(dF) else [0]
    finalC = {i: (A[i] if i in G else C.get(i)) for i in allids}
    finalJ = {i: (A[i] if i in G else J.get(i)) for i in allids}
    rng = np.random.default_rng(0)
    diff = np.array([(J.get(i) == key[i]) - (C.get(i) == key[i]) for i in D], float)
    boots = [rng.choice(diff, len(diff)).mean() for _ in range(2000)] if len(diff) else [0]
    res = {"questions": N, "subjects": len({it["s"] for it in Q}),
           "readA": acc(A, allids), "readB": acc(B, allids),
           "agree_coverage": len(G) / N, "agree_precision": acc(A, G),
           "disagreed": len(D), "taught_by_jar": len(taught), "jar_abstained": len(D) - len(taught),
           "on_disagreed": {"readA": acc(A, D), "readB": acc(B, D), "control": acc(C, D), "jar": acc(J, D),
                            "jar_minus_control": float(diff.mean()) if len(diff) else 0.0,
                            "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]},
           "on_taught": {"control": acc(C, taught), "jar": acc(J, taught), "fair_control": acc(F, taught)},
           "final_control": acc(finalC, allids), "final_jar": acc(finalJ, allids),
           "fair": {"on_disagreed": acc(F, D) if F else None, "on_abstained": {"jar": acc(J, abst), "fair": acc(F, abst)},
                    "on_taught_jar_minus_fair": float(dF.mean()) if len(dF) else None,
                    "ci95": [float(np.percentile(bF, 2.5)), float(np.percentile(bF, 97.5))],
                    "final_fair": acc(finalF, allids) if F else None},
           "missing": {"A": N - len(A), "B": N - len(B)}}
    calls = [json.loads(l) for l in open(os.path.join(RES, "calls.jsonl"))] if os.path.exists(
        os.path.join(RES, "calls.jsonl")) else []
    res["usage"] = {"calls": len(calls), "input_tokens": sum(c["in"] + c["cache_create"] + c["cache_read"] for c in calls),
                    "output_tokens": sum(c["out"] for c in calls), "thinking_tokens": sum(c["thinking"] for c in calls),
                    "list_cost_usd": round(sum(c["cost"] for c in calls), 2)}
    json.dump(res, open(os.path.join(RES, "mmlu_results.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))
    return res


def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else "all"
    Q = load()
    if len(sys.argv) > 2:
        Q = Q[:int(sys.argv[2])]
    if phase in ("reads", "all"):
        phase_reads(Q)
    A, B = flat(ckpt("readA")), flat(ckpt("readB"))
    if phase in ("jar", "all"):
        teach, agree = phase_jar(Q, A, B)
    if phase in ("third", "score", "all", "fair"):
        j = ckpt("jar")
        teach = {int(k): v for k, v in j.get("teach", {}).items()}
        agree = {i: A[i] for i in A if i in B and A[i] == B[i]}
    if phase in ("third", "all"):
        C, J = phase_third(Q, A, B, teach, agree)
    if phase == "fair":
        phase_fair(Q, teach)
    if phase in ("score", "all", "fair"):
        phase_score(Q, A, B, flat(ckpt("thirdC")), flat(ckpt("thirdJ")), teach)


if __name__ == "__main__":
    main()
