"""Does the relation reasoner GENERALISE to new questions? The hidden-link law (law.json, authored once on 5-option, >=10-link,
'which page does A link to' practice) is used UNCHANGED, on the 76 MB file's map (map76 shim), on question kinds it never saw:
  N1 ten options   : same question, 9 decoys (random = 10%)
  N2 short pages   : pages with 3-9 links (practice and test used only pages with >= 10)
  G1 reverse       : 'which of these pages links to B?' - one page X's link to B is cut from X's text; options = X + 4 pages
                     two steps from B (they link to a page that links to B) that do NOT link to B. Evidence mirrored:
                     f1 = how many of O's visible links relate to B; f3 = pages relating to both O and B; f2 = B links to O;
                     f4 = B's title in O's prose. Same 6-bit word, same law, same act (answer if alone at level >= 2).
Arms: LAW, 'f1 top alone', 'f3 top alone', RANDOM. 200 fresh questions per set, seeds 20261221/22/23, no page used in practice.
Page text is served by the map76 shim (byte-identical to the net decoder); relations come from the map file only."""
import ast, json, os, random, re, sys, time
import numpy as np
HL = os.path.expanduser("~/model dev 1/dynamic_compression/3_hidden_link")
FN = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(FN, "results/map76/shim"), os.path.expanduser("~/model dev 1/live_learner/ask_arch"), FN]
import importlib.util
spec = importlib.util.spec_from_file_location("hidden", os.path.join(HL, "hidden.py")); H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
A = H.A
OUT = os.path.join(FN, "results/map76"); NQ = 200


def s32(v):
    v &= 0xFFFFFFFF; return v - (1 << 32) if v >> 31 else v


def _eval(expr, x):   # int32 law evaluator, as in the sealed judge
    OP = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.BitAnd: lambda a, b: a & b,
          ast.BitOr: lambda a, b: a | b, ast.BitXor: lambda a, b: a ^ b, ast.LShift: lambda a, b: a << (b & 31), ast.RShift: lambda a, b: a >> (b & 31)}
    def ev(n):
        if isinstance(n, ast.Name): return s32(x)
        if isinstance(n, ast.Constant): return s32(n.value)
        if isinstance(n, ast.UnaryOp):
            v = ev(n.operand); return s32(-v if isinstance(n.op, ast.USub) else ~v if isinstance(n.op, ast.Invert) else v)
        return s32(OP[type(n.op)](ev(n.left), ev(n.right)))
    return ev(ast.parse(expr, mode="eval").body)


LAW = json.load(open(os.path.join(HL, "law.json")))
law = lambda w: (lambda v: v if 0 <= v <= 3 else 0)(_eval(LAW["law"], s32(w)))
PRACTICE_PAGES = {q["a"] for q in json.load(open(os.path.join(HL, "practice.json")))} | {q["a"] for q in json.load(open(os.path.join(HL, "test.json")))}


def make_forward(M, rng, n, nopt, lo, hi):
    Q, used = [], set(); arts = np.nonzero(M.rlen > 0)[0]
    while len(Q) < n:
        a = int(rng.choice(arts))
        if a in PRACTICE_PAGES or a in used:
            continue
        text = M.text(a)
        if A.REDIR.search(text):
            continue
        real = set(M.links(text)); cand = [k for k in real if M.rlen[k] > 0 and k != a]
        if not (lo <= len(real) <= hi) or not cand:
            continue
        b = rng.choice(sorted(cand)); bt = A.norm(M.title[b])
        cut = H.SPAN.sub(lambda m: "" if A.norm(m.group(1)) == bt else m.group(0), text)
        vis = set(M.links(cut))
        if b in vis:
            continue
        two = set()
        for l in vis:
            two.update(M.out_rel(l).tolist())
        two = sorted(k for k in two if k not in real and k != a and M.rlen[k] > 0)
        if len(two) < nopt - 1:
            continue
        opts = rng.sample(two, nopt - 1) + [b]; rng.shuffle(opts); used.add(a)
        Q.append(dict(kind="forward", a=a, truth=b, options=opts))
    return Q


def make_reverse(M, rng, n):
    Q, used = [], set(); arts = np.nonzero(M.rlen > 0)[0]
    while len(Q) < n:
        b = int(rng.choice(arts))
        if b in PRACTICE_PAGES or b in used:
            continue
        srcs = [x for x in M.in_rel(b).tolist() if x != b and M.rlen[x] > 0]
        if len(srcs) < 3:
            continue
        x = rng.choice(sorted(srcs)); tx = M.text(x)
        if A.REDIR.search(tx) or b not in set(M.links(tx)):
            continue
        bt = A.norm(M.title[b]); cut = H.SPAN.sub(lambda m: "" if A.norm(m.group(1)) == bt else m.group(0), tx)
        if b in set(M.links(cut)):
            continue
        two = set()
        for y in srcs:
            if y != x:
                two.update(M.in_rel(y).tolist())
        two = sorted(k for k in two if k != b and k != x and M.rlen[k] > 0 and b not in set(M.out_rel(k).tolist()))
        if len(two) < 4:
            continue
        opts = rng.sample(two, 4) + [x]; rng.shuffle(opts); used.add(b)
        Q.append(dict(kind="reverse", b=b, truth=x, options=opts))
    return Q


def evidence_reverse(M, q):
    b = q["b"]; bt = A.norm(M.title[b]); inb = set(M.in_rel(b).tolist()); outb = set(M.out_rel(b).tolist()); F = []
    for o in q["options"]:
        t = M.text(o); cut = H.SPAN.sub(lambda m: "" if A.norm(m.group(1)) == bt else m.group(0), t)
        vis = set(M.links(cut)); prose = H.SPAN.sub(" ", cut)
        f1 = sum(1 for y in vis if b in set(M.out_rel(y).tolist()))      # O's visible links that relate to B
        f3 = len(set(M.in_rel(o).tolist()) & inb)                         # pages relating to both O and B
        f2 = int(o in outb)                                               # B links to O
        f4 = int(len(M.title[b]) > 2 and re.search(r"(?<!\w)" + re.escape(M.title[b]) + r"(?!\w)", prose) is not None)
        F.append((f1, f3, f2, f4))
    return F


def judge(M, Q, ev):
    rng = random.Random(7); res = {k: [0, 0, 0] for k in ("law", "f1 top alone", "f3 top alone", "random")}
    for q in Q:
        W = H.words(ev(M, q))
        pick = {"law": H.act([law(w) for w in W]), "f1 top alone": next((i for i, w in enumerate(W) if w & 3 == 3), None),
                "f3 top alone": next((i for i, w in enumerate(W) if (w >> 2) & 3 == 3), None), "random": rng.randrange(len(W))}
        for k, i in pick.items():
            res[k][0 if i is None else (1 if q["options"][i] == q["truth"] else 2)] += 1
    return res


if __name__ == "__main__":
    M = H.Map(); out = {}
    sets = [("N1 ten options", lambda: make_forward(M, random.Random(20261221), NQ, 10, 10, 10 ** 9), H.evidence),
            ("N2 short pages (3-9 links)", lambda: make_forward(M, random.Random(20261222), NQ, 5, 3, 9), H.evidence),
            ("G1 reverse (which page links to B)", lambda: make_reverse(M, random.Random(20261223), NQ), evidence_reverse)]
    for name, mk, ev in sets:
        t0 = time.time(); Q = mk(); res = judge(M, Q, ev); out[name] = res
        print(name, f"({time.time() - t0:.0f} s)")
        for k, (dk, r, w) in res.items():
            print(f"   {k:13} right {r:3}  wrong {w:3}  don't know {dk:3}   precision {r / max(r + w, 1):.1%}")
    json.dump(out, open(os.path.join(OUT, "generalise.json"), "w"), indent=1)
