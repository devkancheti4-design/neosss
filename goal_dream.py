"""Open-ended goal, structured hallucination (the user's design): GOAL = 'find new true facts about addition mod 97'.
v2 (v1 kept nothing: from 4% the jar abstains on everything, so it could verify no dream): dreamed facts are fed INTO the
jar with the known ones; its robust body sets aside facts that do not fit its rules; kept = dreams the jar then agrees with.
Each round: the frozen net DREAMS candidate facts (it chooses the questions and the answers, from a few known facts);
the JAR (twin RelJar, law_version 4) checks each dreamed fact against its rules/relations: kept only if the jar derives
the same answer (abstain or disagree -> dropped). Kept facts become relations for the next round.
Measured per round: dreamed facts true (net alone), kept facts true (jar), jar coverage of the whole table, wrong.
Control: the jar on its seed facts only, same rounds (no dreams).   python3 goal_dream.py"""
import json, re, time
import numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from combination_jar import RelJar

P = 97; SEED_FRAC = float(__import__("os").environ.get("SEED_FRAC", 0.04)); ROUNDS = 4; DREAMS = 300
rng = np.random.default_rng(11)
T = (np.arange(P)[:, None] + np.arange(P)[None, :]) % P
allp = np.array([(a, b) for a in range(P) for b in range(P)])
known = {(int(a), int(b)): int(T[a, b]) for a, b in allp[rng.choice(len(allp), int(SEED_FRAC * P * P), replace=False)]}
S = P; WH = np.arange(P); QALL = allp   # v3: shared symbols (a, b, answer are the same numbers), as in the jar's own mod-p tests


def jar(facts, seed=42, extra=()):
    k = [(a, b, c) for (a, b), c in facts.items()] + list(extra); k = np.array(k)
    Pp = k[:, :2]; W = k[:, 2]
    outs = []
    for s in (seed, seed + 7919):
        J = RelJar(S, 16, s, law_version=4); J.reduced_len, J.stop_when_locked = "median", True
        J.consolidate(Pp, W, max_rounds=3000, max_seconds=300); outs.append(J.answer(QALL, WH))
    a = np.where(outs[0] == outs[1], outs[0], -1).reshape(P, P)
    return a


def score(a):
    ans = a >= 0; return 100 * float((ans & (a == T)).mean()), 100 * float((ans & (a != T)).mean())


M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float32).to("mps").eval()
LINE = re.compile(r"(\d+) \+ (\d+) mod 97 = (\d+)")


def dream(facts, n, seed):
    g = torch.Generator(device="mps").manual_seed(seed); out = []
    ks = list(facts)
    while len(out) < n:
        shots = [ks[i] for i in rng.choice(len(ks), 12, replace=False)]
        prompt = "Goal: new true facts about addition mod 97.\n" + "".join(f"{a} + {b} mod 97 = {facts[(a, b)]}\n" for a, b in shots)
        ids = tok(prompt, return_tensors="pt").input_ids.to("mps")
        with torch.no_grad():
            gen = lm.generate(ids, max_new_tokens=120, do_sample=True, temperature=0.9, top_p=0.95, generator=None,
                              pad_token_id=tok.eos_token_id, num_return_sequences=4)
        for gseq in gen:
            for a, b, c in LINE.findall(tok.decode(gseq[ids.shape[1]:])):
                a, b, c = int(a), int(b), int(c)
                if a < P and b < P and c < P and (a, b) not in facts:
                    out.append((a, b, c))
    return out[:n]


log = []
ctrl = jar(known); cr, cw = score(ctrl)
print(f"control (seed facts only, {len(known)}): jar right {cr:.1f}% wrong {cw:.1f}%", flush=True)
for r in range(1, ROUNDS + 1):
    t0 = time.time()
    d = dream(known, DREAMS, r); true_d = sum(T[x, y] == c for x, y, c in d)
    a = jar(known); right, wrong = score(a)   # v3: the jar judges dreams from what it holds; nothing enters unchecked
    kept = [(x, y, c) for x, y, c in d if a[x, y] == c]; true_k = sum(T[x, y] == c for x, y, c in kept)
    for x, y, c in kept:
        known[(x, y)] = c
    row = dict(round=r, facts=len(known), jar_right=round(right, 1), jar_wrong=round(wrong, 1), dreamed=len(d), dreamed_true=int(true_d),
               kept=len(kept), kept_true=int(true_k), seconds=round(time.time() - t0))
    log.append(row); print(json.dumps(row), flush=True)
a = jar(known); right, wrong = score(a)
print(f"final: {len(known)} facts, jar right {right:.1f}% wrong {wrong:.1f}%  | control stays {cr:.1f}% / {cw:.1f}%")
json.dump(dict(control=[cr, cw], rounds=log, final=[right, wrong]), open(f"results_goal_dream_{SEED_FRAC}.json", "w"), indent=1)
