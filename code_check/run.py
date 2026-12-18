"""The small net hallucinates Python, the jar judges it.  python3 run.py   (resumable; live state in dashboard/state.json)
Per task: (1) the jar is shown 25% of the correct input->answer examples and learns the rule; (2) a small coder net
(Qwen2.5-Coder-0.5B, local) writes 10 candidate functions at temperature 1.0; (3) every candidate runs on all inputs; the jar
accepts it only if it matches the jar on every input the jar answers, which is mostly inputs the jar was never shown.
If the jar answers under 90% of inputs it says 'cannot judge'. Control: an ordinary unit test on the same 25% examples."""
import json
import os
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/..")
from tasks_code import TASKS

SHARE, K, SEED, ROUNDS = 0.25, 10, 300, 1500
RES = os.path.join(HERE, "results", "runs.jsonl"); STATE = os.path.join(HERE, "dashboard", "state.json")
done = {json.loads(l)["task"]: json.loads(l) for l in open(RES)} if os.path.exists(RES) else {}
state = dict(started=time.strftime("%H:%M:%S"), model="Qwen2.5-Coder-0.5B (494M, local)", share=SHARE, k=K, step="", tasks=[done.get(t[0], dict(task=t[0], doc=t[1], in_form=t[4], status="waiting")) for t in TASKS])


def push(step=None):
    if step:
        state["step"] = step
    state["updated"] = time.strftime("%H:%M:%S")
    tmp = STATE + ".tmp"; json.dump(state, open(tmp, "w")); os.replace(tmp, STATE)


push("loading the small net")
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from combination_jar import RelJar
MP = "Qwen/Qwen2.5-Coder-0.5B"
tok = AutoTokenizer.from_pretrained(MP, local_files_only=True); lm = AutoModelForCausalLM.from_pretrained(MP, local_files_only=True, torch_dtype=torch.float32).eval()
torch.manual_seed(SEED)

for i, (name, doc, lo, truth, in_form) in enumerate(TASKS):
    if name in done:
        continue
    T = state["tasks"][i]; T.update(status="teaching the jar"); n = 97 - lo
    tab = np.array([[truth(a, b) for b in range(lo, 97)] for a in range(lo, 97)]).ravel()
    order = np.random.default_rng(SEED + i).permutation(n * n); seen = np.sort(order[:int(SHARE * n * n)])
    T["jar"] = dict(examples=len(seen), inputs=n * n); push(f"{name}: showing the jar {len(seen)} of {n*n} examples ({100*SHARE:.0f}%)")
    a_, b_ = seen // n, seen % n; S = 2 * n + 97; P = np.stack([a_, b_ + n], 1); W = tab[seen] + 2 * n
    allq = np.stack([np.arange(n * n) // n, np.arange(n * n) % n + n], 1); outs = []; t0 = time.time()
    for s in (SEED, SEED + 7919):
        J = RelJar(S, 16, s, law_version=4); J.reduced_len, J.stop_when_locked, J.fast_search = "median", True, True
        J.consolidate(P, W, max_rounds=ROUNDS); o = J.answer(allq, np.arange(2 * n, S)); outs.append(np.where(o >= 0, o - 2 * n, -1))
    jar = np.where(outs[0] == outs[1], outs[0], -1); unseen = np.ones(n * n, bool); unseen[seen] = False
    cov = float((jar >= 0).mean()); judge = cov >= 0.9
    T["jar"].update(seconds=round(time.time() - t0, 1), answers=round(cov, 4), unseen_answered=round(float((jar[unseen] >= 0).mean()), 4),
                    unseen_right=round(float((jar[unseen] == tab[unseen]).mean()), 4), wrong=round(float(((jar >= 0) & (jar != tab)).mean()), 4), can_judge=judge)
    T.update(status="asking the small net", candidates=[]); push(f"{name}: asking the small net to write it, {K} tries")
    prompt = f'def f(a, b):\n    """{doc}\n    a and b are whole numbers from {lo} to 96."""\n'
    ids = tok(prompt, return_tensors="pt")
    with torch.no_grad():
        g = lm.generate(**ids, do_sample=True, temperature=1.0, top_p=0.95, max_new_tokens=80, num_return_sequences=K, pad_token_id=tok.eos_token_id)
    for j, seq in enumerate(g):
        body = tok.decode(seq[ids["input_ids"].shape[1]:], skip_special_tokens=True); keep = []
        for line in body.split("\n"):
            if line.strip() and not line.startswith((" ", "\t")):
                break
            keep.append(line)
        code = prompt + "\n".join(keep).rstrip() + "\n"
        T["status"] = f"checking try {j+1}"; push(f"{name}: running try {j+1} on all {n*n} inputs and checking it")
        with tempfile.TemporaryDirectory() as d:
            fp = os.path.join(d, "cand.py"); open(fp, "w").write(code)
            try:
                r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "sandbox_eval.py"), fp, str(lo)], cwd=d, capture_output=True, text=True, timeout=20)
                v = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None
            except Exception:
                v = None
        y = np.array([-2 if x is None else x for x in v]) if v else np.full(n * n, -2)
        ok = bool((y == tab).all()); unit = bool((y[seen] == tab[seen]).all())
        if not judge:
            verdict = "cannot judge"
        else:
            m = jar >= 0; verdict = "accept" if (y[m] == jar[m]).all() else "reject"
        T["candidates"].append(dict(code="\n".join(code.split("\n")[3:]).rstrip() or "(empty)", truth=ok, jar=verdict, unit="accept" if unit else "reject",
                                    right_share=round(float((y == tab).mean()), 4), right_unseen=round(float((y[unseen] == tab[unseen]).mean()), 4)))
        push()
    C = T["candidates"]
    T.update(status="done", any_right=any(c["truth"] for c in C), first_right=C[0]["truth"],
             jar_pick_right=(any(c["jar"] == "accept" for c in C) and all(c["truth"] for c in C if c["jar"] == "accept")) if judge else None)
    with open(RES, "a") as fh:
        fh.write(json.dumps(T) + "\n")
    push(f"{name}: done")
push("finished")
