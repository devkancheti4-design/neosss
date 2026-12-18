"""Scaling curve b(N): the same text scored by Qwen2.5 base nets of 5 sizes (same tokenizer, same windows as the build).
 E = article text of 300 random enwik9 pages (as coded: raw, XML-escaped), about 1 MB
 C = articles created on Wikipedia in the last 30 days (unseen by every net), about 1 MB
Fit later: b(N) = E0 + A / N^alpha for each set; the gap C - E per size shows how memory grows with size.
OUT=... E9=... python3 gpu/scaling.py   -> $OUT/scaling.jsonl (resumable, one line per net and set)"""
import json, math, os, re, sys, time, urllib.parse, urllib.request
import numpy as np, torch
sys.path.insert(0, __file__.rsplit("/gpu/", 1)[0])
from pages import load

OUT = os.environ.get("OUT", "out"); os.makedirs(OUT, exist_ok=True); F = f"{OUT}/scaling.jsonl"; TARGET = 1_000_000
NETS = [("Qwen/Qwen2.5-0.5B", 0.49e9), ("Qwen/Qwen2.5-1.5B", 1.54e9), ("Qwen/Qwen2.5-3B", 3.09e9), ("Qwen/Qwen2.5-7B", 7.62e9), ("Qwen/Qwen2.5-14B", 14.7e9)]
API = "https://en.wikipedia.org/w/api.php"; UA = {"User-Agent": "wiki-compression-research/0.1 (research script)"}


def api(**q):
    q.update(format="json", formatversion=2)
    for k in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API + "?" + urllib.parse.urlencode(q), headers=UA), timeout=60))
        except Exception:
            time.sleep(3 * (k + 1))
    return {}


if os.path.exists(f"{OUT}/scaling_texts.json"):
    E, C = json.load(open(f"{OUT}/scaling_texts.json"))
else:
    m, st, en, titles = load(); rng = np.random.default_rng(4242); TX = re.compile(rb'<text xml:space="preserve">(.*?)</text>', re.S); E, n = [], 0
    for i in rng.permutation(np.arange(1, len(st))):
        mt = TX.search(m[st[i]:en[i]])
        if mt and len(mt.group(1)) >= 1000 and not mt.group(1)[:9].lower().startswith(b"#redirect"):
            E.append(mt.group(1).decode("utf-8", "replace")); n += len(mt.group(1))
        if n >= TARGET:
            break
    newt, cont = [], {}
    while len(newt) < 4000:
        r = api(action="query", list="recentchanges", rctype="new", rcnamespace=0, rclimit=500, rcprop="title", **cont)
        newt += [x["title"] for x in r.get("query", {}).get("recentchanges", [])]
        if "continue" not in r:
            break
        cont = r["continue"]
    C, n = [], 0
    for k in range(0, len(newt), 50):
        r = api(action="query", prop="revisions", rvprop="content", rvslots="main", titles="|".join(newt[k:k + 50]))
        for p in r.get("query", {}).get("pages", []):
            if "revisions" in p:
                x = p["revisions"][0]["slots"]["main"]["content"]
                if len(x.encode()) >= 1000 and not x.lower().startswith("#redirect"):
                    C.append(x); n += len(x.encode())
        if n >= TARGET:
            break
        time.sleep(0.5)
    json.dump([E, C], open(f"{OUT}/scaling_texts.json", "w"))
print(f"E {len(E)} texts {sum(len(t.encode()) for t in E)} B; C {len(C)} texts {sum(len(t.encode()) for t in C)} B", flush=True)

from transformers import AutoModelForCausalLM, AutoTokenizer
W, CTX = 2048, 512
done = {(r["net"], r["set"]) for r in map(json.loads, open(F))} if os.path.exists(F) else set()
for net, N in NETS:
    if all((net, s) in done for s in ("E", "C")):
        continue
    tok = AutoTokenizer.from_pretrained(net); lm = AutoModelForCausalLM.from_pretrained(net, dtype=torch.bfloat16, device_map="cuda").eval()
    for name, S in (("E", E), ("C", C)):
        if (net, name) in done:
            continue
        t0 = time.time(); b = 0.0; nb = 0
        with torch.no_grad():
            for text in S:
                ids = tok(text)["input_ids"]; nb += len(text.encode())
                for s in range(1, len(ids), W - CTX):
                    a = max(0, s - CTX); e = min(len(ids), a + W); x = torch.tensor([ids[a:e]], device="cuda")
                    lg = lm(input_ids=x).logits[0, :-1].float(); y = x[0, 1:]
                    b += -(lg.gather(-1, y[:, None])[:, 0] - torch.logsumexp(lg, -1))[s - a - 1:].sum().item() / math.log(2)
        r = dict(net=net, params=N, set=name, bytes=nb, bpb=round(b / nb, 4), seconds=round(time.time() - t0)); print(json.dumps(r), flush=True)
        with open(F, "a") as fh:
            fh.write(json.dumps(r) + "\n")
    del lm; torch.cuda.empty_cache()
