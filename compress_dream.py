"""THE CONJECTURE LAW v2 in the goal-dreaming loop (body for conjecture_v2/conjecture2_law.py; v1 body = conjecture_dream.py).
v2 bits: CORROB = re-dreamed this round OR the shadow WITHOUT d (4 leave-out folds over the conjectures) answers d's question with c
in both twins; ENDURED = fit with no contradiction in >= E = 3 judging rounds since admission (a misfit resets it).
ROOM: shadow capped at 1x originals; when full the body evicts the oldest HOLD conjecture with neither GAIN nor CORROB.
Goal: new true facts about addition mod 97, shared symbols, the jar starts from 1.5% of the table.
Fact kinds: ORIGINAL (seed data), DERIVED (confirmed), CONJECTURE (shadow only), DREAM (new, unjudged).
REAL jar = twin RelJar (law v4, corrected) on ORIGINAL + DERIVED.  SHADOW = the same jars (same seeds) on + CONJECTURES.
One judging round per dream round (the jar consolidates to the end each round, so there is one judgement per round).
Bits per candidate d = (a, b, c):
  DERIVES  twin-agreed REAL answer == c        CONTRA  REAL answers != c (or the question is already held with another c)
  FITS     residual 1 - mean cos(th_a + th_b - th_c) <= median ORIGINAL residual + 0.1 in BOTH real twins (0.1 = the answer margin)
  GAIN     shadow median ORIGINAL residual <= real's, AND over 4-fold held-out ORIGINALS touching a, b or c:
           shadow answers >= 1 more right and 0 new wrong
  SUPPORT  d dreamed again independently this round (a new dream, or the net re-asked with other example facts)
  STALE    age >= H = 4 judging rounds
MODE=net: the frozen Qwen2.5-Coder-0.5B dreams.  MODE=false: every dream and re-dream is a random FALSE answer (K5).
Run: SEED=31 MODE=net python3 conjecture_dream.py"""
import os, sys, json, re, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "conjecture_v2"))
from conjecture2_law import conjecture2_act as conjecture_act, NAMES, HOLD, ADMIT, REJECT, CONFIRM, REFUTE, EXPIRE
from combination_jar import RelJar

P = 97; FRAC = 0.015; ROUNDS = 6; DREAMS = 300; E = 3; FOLDS = 4; MARGIN = 0.1
SEED = int(os.environ.get("SEED", 41)); MODE = os.environ.get("MODE", "net")
rng = np.random.default_rng(SEED)
T = (np.arange(P)[:, None] + np.arange(P)[None, :]) % P
allp = np.array([(a, b) for a in range(P) for b in range(P)])
seed_idx = rng.choice(len(allp), int(FRAC * P * P), replace=False)
orig = {(int(a), int(b)): int(T[a, b]) for a, b in allp[seed_idx]}
derived, conj, false_set = {}, {}, set()
ENC, DEC = os.environ.get("ENCODE"), os.environ.get("DECODE")
if DEC:   # the decoder knows only the archive: seed facts + residual answers (never the table)
    ARC = json.load(open(DEC)); orig = {(a, b): c for a, b, c in ARC["seed"]}


def train(facts):
    k = np.array([(a, b, c) for (a, b), c in facts.items()]); js = []
    for s in (42, 42 + 7919):
        J = RelJar(P, 16, s, law_version=4); J.reduced_len, J.stop_when_locked = "median", True
        J.consolidate(k[:, :2], k[:, 2], max_rounds=3000, max_seconds=None); js.append(J)   # no time cap: replayable
    return js


def table(js, Q=allp):
    o = [J.answer(Q, np.arange(P)) for J in js]; return np.where(o[0] == o[1], o[0], -1)


def resid(js, trip):
    t = np.asarray(trip).reshape(-1, 3)
    return np.max([1 - np.cos(J.theta[t[:, 0]] + J.theta[t[:, 1]] - J.theta[t[:, 2]]).mean(1) for J in js], 0)


def score(tab):
    tab = tab.reshape(P, P); a = tab >= 0; return 100 * float((a & (tab == T)).mean()), 100 * float((a & (tab != T)).mean())


if MODE == "net":
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
    lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float32).to("mps").eval()
LINE = re.compile(r"(\d+) \+ (\d+) mod 97 = (\d+)")


def shots(facts, n=12):
    ks = list(facts); return "".join(f"{a} + {b} mod 97 = {facts[(a, b)]}\n" for a, b in (ks[i] for i in rng.choice(len(ks), n, replace=False)))


GSEED = [SEED * 100000]
def gen(prompt, n_new, k):
    torch.manual_seed(GSEED[0]); GSEED[0] += 1   # counter-seeded sampling: the decoder replays the same dreams
    ids = tok(prompt, return_tensors="pt").input_ids.to("mps")
    with torch.no_grad():
        g = lm.generate(ids, attention_mask=torch.ones_like(ids), max_new_tokens=n_new, do_sample=True, temperature=0.9,
                        top_p=0.95, pad_token_id=tok.eos_token_id, num_return_sequences=k)
    return [tok.decode(s[ids.shape[1]:]) for s in g]


def false_c(a, b):
    c = int(rng.integers(P - 1)); return c + (c >= T[a, b])


def dream(facts, n):
    out = []
    while len(out) < n:
        if MODE == "false":
            a, b = (int(x) for x in rng.integers(P, size=2)); out.append((a, b, false_c(a, b))); continue
        for txt in gen("Goal: new true facts about addition mod 97.\n" + shots(facts), 120, 4):
            out += [(int(a), int(b), int(c)) for a, b, c in LINE.findall(txt) if int(a) < P and int(b) < P and int(c) < P]
    return out[:n]


def redream(facts, a, b):
    if MODE == "false":
        return false_c(a, b)
    m = re.match(r"\s*(\d+)", gen("Goal: new true facts about addition mod 97.\n" + shots(facts) + f"{a} + {b} mod 97 =", 4, 1)[0])
    return int(m.group(1)) if m else -1


def gain_bits(R, Sh, real, shadow):
    """per-original held-out right/wrong for real and shadow (4 folds over ORIGINALS), and the median-residual condition"""
    ok_med = np.median(resid(shadow, [(a, b, c) for (a, b), c in orig.items()])) <= np.median(resid(real, [(a, b, c) for (a, b), c in orig.items()]))
    keys = list(orig); perm = np.random.default_rng(SEED + 1).permutation(len(keys)); res = {}
    for f in range(FOLDS):
        hold = [keys[i] for i in perm[f::FOLDS]]; Q = np.array(hold)
        tr = table(train({k: v for k, v in R.items() if k not in hold}), Q); ts = table(train({k: v for k, v in Sh.items() if k not in hold}), Q)
        for k, x, y in zip(hold, tr, ts):
            res[k] = (x == orig[k], x >= 0 and x != orig[k], y == orig[k], y >= 0 and y != orig[k])
    return ok_med, res


def gain_of(d, ok_med, res):
    if not ok_med:
        return False
    s = set(d); near = [v for k, v in res.items() if s & {k[0], k[1], orig[k]}]
    more = sum(v[2] for v in near) - sum(v[0] for v in near); new_wrong = sum(v[3] and not v[1] for v in near)
    return more >= 1 and new_wrong == 0


log, discoveries = [], []; expired_true = expired = evicted = 0
real0 = train(orig); tab0 = table(real0); c_r, c_w = score(tab0)
print(f"seed {SEED} mode {MODE}: {len(orig)} seed facts, real jar right {c_r:.1f}% wrong {c_w:.1f}%", flush=True)
for rnd in range(1, ROUNDS + 1):
    t0 = time.time(); R = {**orig, **derived}
    real = real0 if rnd == 1 else train(R); tab = table(real).reshape(P, P); right, wrong = score(tab)
    med = max(np.median(resid([J], [(a, b, c) for (a, b), c in orig.items()])) for J in real)
    support = {q: False for q in conj}; new = {}
    for a, b, c in dream(R, DREAMS):
        if (a, b) in conj:
            support[(a, b)] |= conj[(a, b)]["c"] == c
        elif (a, b) not in R and (a, b, c) not in false_set and (a, b) not in new:
            new[(a, b)] = c
    for q in conj:
        support[q] |= redream(R, *q) == conj[q]["c"]
    Sh = {**R, **{q: v["c"] for q, v in conj.items()}}
    ok_med, res = gain_bits(R, Sh, real, train(Sh)) if conj else (False, {})
    ks = list(conj); corrob = {q: False for q in ks}
    for f in range(min(FOLDS, len(ks))):
        out_ = ks[f::FOLDS]; ans = table(train({k: v for k, v in Sh.items() if k not in out_}), np.array(out_))
        for q, x in zip(out_, ans):
            corrob[q] = int(x) == conj[q]["c"]
    cands = [(q, v["c"], True) for q, v in conj.items()] + [(q, c, False) for q, c in new.items()]
    acts = []
    for (a, b), c, held in cands:
        known_c = R.get((a, b), -1); jt = int(tab[a, b])
        derives = known_c == c if known_c >= 0 else jt == c
        contra = known_c >= 0 and known_c != c or known_c < 0 and jt >= 0 and jt != c
        r = float(resid(real, (a, b, c))[0]); fits = r <= med + MARGIN
        g = held and gain_of((a, b, c), ok_med, res); sup = held and (support[(a, b)] or corrob[(a, b)]); stale = held and conj[(a, b)]["clean"] >= E
        x = 1 | int(bool(held)) << 1 | int(bool(derives)) << 2 | int(bool(contra)) << 3 | int(bool(fits)) << 4 | int(bool(g)) << 5 | int(bool(sup)) << 6 | int(bool(stale)) << 7
        acts.append(((a, b), c, held, conjecture_act(x), r, bool(g or sup), bool(fits)))
    cnt = {n: 0 for n in NAMES}; true_of = lambda q, c: int(T[q] == c)
    adm = sorted([z for z in acts if z[3] == ADMIT], key=lambda z: z[4]); holds = [z for z in acts if z[2] and z[3] == HOLD]
    free = len(orig) - len(holds); evict = sorted([z for z in holds if not z[5]], key=lambda z: -conj[z[0]]["age"])[:max(0, len(adm) - free)]
    for z in evict:
        conj.pop(z[0]); evicted += 1
    admit = adm[:max(0, free + len(evict))]
    tally = dict(admit=len(admit), admit_true=sum(true_of(q, c) for q, c, *_ in admit))
    for q, c, held, act, r, ev, fit in acts:
        if held and q not in conj:
            continue
        cnt[NAMES[act]] += 1
        if act == CONFIRM:
            derived[q] = c; conj.pop(q, None)
            if held:
                discoveries.append(dict(q=q, c=c, true=bool(T[q] == c), round=rnd))
        elif act in (REFUTE, EXPIRE):
            conj.pop(q, None); false_set.add((*q, c)) if act == REFUTE else None
            if act == EXPIRE:
                expired += 1; expired_true += int(T[q] == c)
        elif act == HOLD and held:
            conj[q]["age"] += 1; conj[q]["clean"] = conj[q]["clean"] + 1 if fit else 0
    for q, c, *_ in admit:
        conj[q] = dict(c=c, age=0, clean=1)
    conf = [(q, c) for q, c, h, a, *_ in acts if a == CONFIRM]
    row = dict(round=rnd, real_right=round(right, 1), real_wrong=round(wrong, 1), dreams=len(new), dreams_true=sum(true_of(q, c) for q, c in new.items()),
               **tally, acts=cnt, confirmed=len(conf), confirmed_true=sum(true_of(q, c) for q, c in conf),
               discoveries=sum(h and a == CONFIRM for _, _, h, a, *_ in acts), corrob=sum(corrob.values()), expired_true=expired_true, evicted=evicted, held=len(conj), held_true=sum(true_of(q, v["c"]) for q, v in conj.items()),
               seconds=round(time.time() - t0))
    log.append(row); print(json.dumps(row), flush=True)
final = train({**orig, **derived}); n = len(derived); tf = table(final)
if ENC or DEC:
    from math import lgamma, log as ln
    lb = lambda x: x / ln(2); C = lambda n_, k_: lb(lgamma(n_ + 1) - lgamma(k_ + 1) - lgamma(n_ - k_ + 1)); L97 = lb(ln(P))
    Tf = T.reshape(-1)
    if ENC:
        miss = np.flatnonzero(tf < 0); bad = np.flatnonzero((tf >= 0) & (tf != Tf)); miss0 = np.flatnonzero(tab0 < 0)
        arc = dict(seed=[[a, b, c] for (a, b), c in orig.items()], residual=[int(Tf[i]) for i in miss], fix=[[int(i), int(Tf[i])] for i in bad])
        json.dump(arc, open(ENC, "w"))
        k = len(orig); seed_bits = C(P * P, k) + k * L97
        bits = dict(raw_table=P * P * L97, seed=seed_bits, jar_alone=seed_bits + len(miss0) * L97,
                    jar_dreams=seed_bits + len(miss) * L97 + len(bad) * (lb(ln(max(2, P * P))) + L97))
        print("ENCODED", json.dumps({k_: round(v) for k_, v in bits.items()}), f"residual {len(miss)} (jar alone {len(miss0)}), fixes {len(bad)}", flush=True)
        json.dump(dict(bits=bits, residual=len(miss), residual_jar_alone=len(miss0), fixes=len(bad), rounds=log), open(ENC + ".bits.json", "w"), indent=1)
    else:
        out = tf.copy(); miss = np.flatnonzero(out < 0); out[miss] = ARC["residual"]
        for i, c in ARC["fix"]:
            out[i] = c
        print("DECODED byte-exact:", bool(np.array_equal(out, Tf)), f"({int((out == Tf).sum())}/{P * P})", flush=True)
    sys.exit()
fr, fw = score(tf)
ctrl = []
for draw in range(3):
    r2 = np.random.default_rng(1000 * SEED + draw); rest = [tuple(map(int, p)) for p in allp if tuple(map(int, p)) not in orig]
    extra = [rest[i] for i in r2.choice(len(rest), n, replace=False)] if n else []
    ctrl.append(score(table(train({**orig, **{q: int(T[q]) for q in extra}})))[0])
same = bool(np.array_equal(final[0].theta, real0[0].theta) and np.array_equal(final[1].theta, real0[1].theta)) if n == 0 else False
out = dict(law='v2', expired=expired, expired_true=expired_true, evicted=evicted, seed=SEED, mode=MODE, start=[c_r, c_w], final=[fr, fw], derived=n, derived_true=sum(int(T[q] == c) for q, c in derived.items()),
           discoveries=len(discoveries), discoveries_true=sum(d["true"] for d in discoveries), control_random_true=ctrl,
           control_mean=round(float(np.mean(ctrl)), 1), real_bit_for_bit_when_none_confirmed=same, rounds=log,
           discovery_list=[dict(d, q=list(d["q"])) for d in discoveries])
print(f"FINAL v2 seed {SEED} {MODE}: expired {expired} ({expired_true} true) evicted {evicted} | start {c_r:.1f}% -> {fr:.1f}% right, {fw:.1f}% wrong | confirmed {n} ({out['derived_true']} true), "
      f"discoveries {len(discoveries)} ({out['discoveries_true']} true) | control +{n} random true: {ctrl} | bit-for-bit {same}", flush=True)
json.dump(out, open(f"results_conjecture2_{MODE}_s{SEED}.json", "w"), indent=1)
