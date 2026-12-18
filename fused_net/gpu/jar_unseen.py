"""Is the jar's gain memory-free?  Apply the jar's exact link + template rules (identical to score_full.py: links to exact
enwik9 page titles coded as an index into the page's own relation list, template names from the enwik9 name table,
adaptive yes/no flags) to same-era seen (B) and unseen (C) articles from mem_texts.json, per article, at several net sizes.
OUT=... E9=... python3 gpu/jar_unseen.py <texts.json>   -> $OUT/jar_unseen.jsonl"""
import json, math, os, re, sys
import numpy as np, torch
sys.path.insert(0, __file__.rsplit("/gpu/", 1)[0]); HERE = __file__.rsplit("/gpu/", 1)[0]
from pages import load, segments
from transformers import AutoModelForCausalLM, AutoTokenizer

OUT = os.environ.get("OUT", "out"); os.makedirs(OUT, exist_ok=True); F = f"{OUT}/jar_unseen.jsonl"
T = json.load(open(sys.argv[1])); m, st, en, titles = load()
TJ = json.load(open(f"{HERE}/results/template_names.json")); TTOT = sum(TJ["counts"])
TCOST = {n.encode(): -math.log2(c / TTOT) for n, c in zip(TJ["names"], TJ["counts"])}
TOPEN = re.compile(rb"\{\{"); TNAME = re.compile(rb"[^|}\n]+"); W, CTX = 2048, 512
NETS = os.environ.get("NETS", "0.5B,7B,14B").split(",")


def prepare(t, tok, NL):
    ids, cat, lspans, tspans = [NL], [None], [], []
    segs = segments(t, titles); K = len({pc for _, kd, pc in segs if kd == "target"}); segs2 = []
    for b, kind, piece in segs:
        if kind == "target":
            segs2.append((b, kind, piece)); continue
        pos = 0
        for mt in TOPEN.finditer(b):
            nm = TNAME.match(b, mt.end())
            if nm and nm.group(0) in TCOST:
                segs2.append((b[pos:mt.end()], "text", None)); segs2.append((nm.group(0), "tname", TCOST[nm.group(0)])); pos = nm.end()
        segs2.append((b[pos:], kind, piece))
    for b, kind, piece in segs2:
        x = tok(b.decode("utf-8", "surrogateescape"))["input_ids"] if b else []
        if kind == "open":
            lspans.append(None)
        elif kind == "target":
            lspans[-1] = (len(ids), len(ids) + len(x))
        elif kind == "tname":
            tspans.append((len(ids), len(ids) + len(x), piece))
        ids += x
    return ids, lspans, tspans, K


def cost(bits, lsp, tsp, K):
    jb = math.log2(max(K, 1)); n1 = n = 0; L = 0.0; Ln = 0.0
    for sp in lsp:
        c = bits[sp[0]:sp[1]].sum() if sp else 0.0; use = bool(sp) and c > jb; q = (n1 + .5) / (n + 1)
        L += (jb if use else c) - math.log2(q if use else 1 - q); Ln += c; n += 1; n1 += use
    n1 = n = 0; Tm = 0.0; Tn = 0.0
    for s, e, jc in tsp:
        c = bits[s:e].sum(); use = c > jc; q = (n1 + .5) / (n + 1); Tm += (jc if use else c) - math.log2(q if use else 1 - q); Tn += c; n += 1; n1 += use
    return L, Ln, Tm, Tn


done = {(r["net"], r["set"]) for r in map(json.loads, open(F))} if os.path.exists(F) else set()
for size in NETS:
    net = f"Qwen/Qwen2.5-{size}"
    if all((net, s) in done for s in "BC"):
        continue
    tok = AutoTokenizer.from_pretrained(net); lm = AutoModelForCausalLM.from_pretrained(net, dtype=torch.bfloat16, device_map="cuda").eval()
    NL = tok("\n")["input_ids"][0]
    for s in "BC":
        if (net, s) in done:
            continue
        rows = []
        for i, (title, text) in enumerate(T[s]):
            t = text.encode(); ids, lsp, tsp, K = prepare(t, tok, NL); bits = np.zeros(len(ids))
            with torch.no_grad():
                for a0 in range(1, len(ids), W - CTX):
                    a = max(0, a0 - CTX); e = min(len(ids), a + W); x = torch.tensor([ids[a:e]], device="cuda")
                    lg = lm(input_ids=x).logits[0, :-1].float(); y = x[0, 1:]
                    bits[a0:e] = (-(lg.gather(-1, y[:, None])[:, 0] - torch.logsumexp(lg, -1)) / math.log(2))[a0 - a - 1:].cpu().numpy()
            alone = float(bits[1:].sum()); L, Ln, Tm, Tn = cost(bits, lsp, tsp, K)
            jar = alone - Ln - Tn + L + Tm
            rows.append(dict(net=net, set=s, i=i, bytes=len(t), net_alone=alone, net_jar=jar, links=len(lsp), linked=sum(1 for x in lsp if x),
                             link_net=Ln, link_jar=L, templates=len(tsp), tmpl_net=Tn, tmpl_jar=Tm))
        with open(F, "a") as fh:
            fh.write("".join(json.dumps(r) + "\n" for r in rows))
        A = sum(r["net_alone"] for r in rows); J = sum(r["net_jar"] for r in rows); B = sum(r["bytes"] for r in rows)
        print(f"{size} {s}: alone {A/B:.4f} jar {J/B:.4f} saves {100*(1-J/A):.2f}%", flush=True)
    del lm; torch.cuda.empty_cache()
