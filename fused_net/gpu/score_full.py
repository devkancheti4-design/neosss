"""THE BIG BUILD: all of enwik9, the full design (net + jar links + jar header rules + jar template names), on GPU.
Ideal code length per page (sum of -log2 p); the real coder adds < 0.5% (checked by roundtrip2.py on a sample).
Resumable: one line per chunk of pages in $OUT/chunks.jsonl.
  MODEL=Qwen/Qwen2.5-7B E9=/data/enwik9 OUT=/data/out python3 gpu/score_full.py [first_page last_page]"""
import json, math, os, re, sys, time
import numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transformers import AutoModelForCausalLM, AutoTokenizer
import header_jar
from pages import load, segments

MODEL = os.environ.get("MODEL", "Qwen/Qwen2.5-7B"); OUT = os.environ.get("OUT", "out"); os.makedirs(OUT, exist_ok=True)
W, CTX, BATCH, CHUNK = int(os.environ.get("W", 2048)), 512, int(os.environ.get("BATCH", 8)), 512
DEV = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HJ = json.load(open(f"{HERE}/results/header_cols.json")); HBITS = HJ["bits_per_page"]; HRATE = HJ["standard"] / HJ["pages"]
TJ = json.load(open(f"{HERE}/results/template_names.json")); TTOT = sum(TJ["counts"])
TCOST = {n.encode(): -math.log2(c / TTOT) for n, c in zip(TJ["names"], TJ["counts"])}; TTABLE = 8 * TJ["table_bytes"] / TJ["pages"]
TOPEN = re.compile(rb"\{\{"); TNAME = re.compile(rb"[^|}\n]+")

m, st, en, titles = load(); P = len(st)
a0, a1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, P)
tok = AutoTokenizer.from_pretrained(MODEL)
lm = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16 if DEV == "cuda" else torch.float16,
                                          device_map="auto" if DEV == "cuda" else None)
if DEV != "cuda":
    lm = lm.to(DEV)
lm.eval(); NL = tok("\n")["input_ids"][0]; first = next(lm.parameters()).device


def prepare(i):
    """token ids of the page + which tokens the jar can supply (same rules as slice.py)"""
    t = m[st[i]:en[i]]; ids, cat, lspans, tspans = [NL], [None], [], []; hjar = 0.0
    hp = header_jar.parts(t) if i > 0 else None
    if hp:
        h = sum(len(b) for b, _ in hp); hjar = HBITS - math.log2(HRATE)
        for b, by_jar in hp:
            x = tok(b.decode("utf-8", "surrogateescape"))["input_ids"]; ids += x; cat += ["jar" if by_jar else "header"] * len(x)
    else:
        h = 0; hjar = -math.log2(1 - HRATE) if i > 0 else 0.0
    segs = segments(t[h:], titles); K = len({pc for _, kd, pc in segs if kd == "target"}); segs2 = []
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
        ids += x; cat += [kind if kind in ("target", "tname") else "text"] * len(x)
    return dict(i=i, n=len(t), ids=ids, cat=np.array(cat[1:]), l=lspans, t=tspans, k=K, hjar=hjar, bits=np.zeros(len(ids)))


def cost(p):
    b = p["bits"]; B = dict(header_jar=p["hjar"], templates_table=TTABLE)
    B["text"] = b[1:][p["cat"] == "text"].sum(); B["header_net"] = b[1:][p["cat"] == "header"].sum()
    jb = math.log2(max(p["k"], 1)); n1 = n = 0; B["links"] = 0.0
    for sp in p["l"]:
        c = b[sp[0]:sp[1]].sum() if sp else 0.0; use = bool(sp) and c > jb; q = (n1 + .5) / (n + 1)
        B["links"] += (jb if use else c) - math.log2(q if use else 1 - q); n += 1; n1 += use
    n1 = n = 0; B["templates"] = 0.0
    for s, e, jc in p["t"]:
        c = b[s:e].sum(); use = c > jc; q = (n1 + .5) / (n + 1); B["templates"] += (jc if use else c) - math.log2(q if use else 1 - q); n += 1; n1 += use
    return B


done = set()
if os.path.exists(f"{OUT}/chunks.jsonl"):
    done = {json.loads(l)["start"] for l in open(f"{OUT}/chunks.jsonl")}
STARTS = [int(x) for x in os.environ["CHUNKS"].split(",")] if os.environ.get("CHUNKS") else range(a0, a1, CHUNK)
for c0 in STARTS:
    if c0 in done:
        continue
    t0 = time.time(); pages = [prepare(i) for i in range(c0, min(c0 + CHUNK, a1))]
    wins = [(pi, max(0, s - CTX), s, min(len(p["ids"]), max(0, s - CTX) + W)) for pi, p in enumerate(pages) for s in range(1, len(p["ids"]), W - CTX)]
    wins.sort(key=lambda w: w[3] - w[1])
    with torch.no_grad():
        for k in range(0, len(wins), BATCH):
            Bw = wins[k:k + BATCH]; L = max(w[3] - w[1] for w in Bw)
            x = torch.zeros(len(Bw), L, dtype=torch.long); am = torch.zeros(len(Bw), L, dtype=torch.long)
            for r, (pi, a, s, e) in enumerate(Bw):
                x[r, :e - a] = torch.tensor(pages[pi]["ids"][a:e]); am[r, :e - a] = 1
            lg = lm(input_ids=x.to(first), attention_mask=am.to(first)).logits
            for r, (pi, a, s, e) in enumerate(Bw):
                y = x[r, 1:e - a].to(lg.device); lp = []
                for c in range(0, e - a - 1, 512):
                    z = lg[r, c:min(c + 512, e - a - 1)].float(); lp.append((z.gather(-1, y[c:c + 512, None])[:, 0] - torch.logsumexp(z, -1)).cpu())
                pages[pi]["bits"][s:e] = -torch.cat(lp).numpy()[s - a - 1:] / math.log(2)
            del lg
    tot = {}
    for p in pages:
        for kk, v in cost(p).items():
            tot[kk] = tot.get(kk, 0.0) + float(v)
    alone = sum(float(p["bits"][1:].sum()) + math.log2(lm.config.vocab_size) for p in pages)  # the bare net on every token, no jar
    rec = dict(start=c0, net_alone_bits=alone, pages=len(pages), bytes=sum(p["n"] for p in pages), tokens=sum(len(p["ids"]) for p in pages), bits=tot,
               bpb=sum(tot.values()) / sum(p["n"] for p in pages), seconds=round(time.time() - t0, 1), model=MODEL)
    with open(f"{OUT}/chunks.jsonl", "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(f"pages {c0}-{c0+len(pages)}: {rec['bpb']:.3f} bits per byte, {rec['tokens']/rec['seconds']:.0f} tokens/s", flush=True)
