"""Rigorous memory test, same era on both sides, per-article scores (for bootstrap error bars).
 B = today's text of random enwik9 articles (existed in 2006, so very likely in every net's training data)
 C = articles created on Wikipedia in the last 30 days and absent from enwik9 (after every net's training)
Each article: first 6,000 bytes (same cap both sides). Scored by Qwen2.5 base 0.5B/1.5B/3B/7B/14B, same windows as the build.
OUT=... E9=... python3 gpu/mem.py   -> $OUT/mem_texts.json, $OUT/mem.jsonl (one line per net, set, article)"""
import json, math, os, sys, time, urllib.parse, urllib.request
import numpy as np, torch
sys.path.insert(0, __file__.rsplit("/gpu/", 1)[0])
from pages import load

OUT = os.environ.get("OUT", "out"); os.makedirs(OUT, exist_ok=True); CAP, MINB = 6000, 1500
NETS = ["Qwen/Qwen2.5-0.5B", "Qwen/Qwen2.5-1.5B", "Qwen/Qwen2.5-3B", "Qwen/Qwen2.5-7B", "Qwen/Qwen2.5-14B"]
API = "https://en.wikipedia.org/w/api.php"; UA = {"User-Agent": "wiki-compression-research/0.1 (research script)"}


def api(**q):
    q.update(format="json", formatversion=2)
    for k in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API + "?" + urllib.parse.urlencode(q), headers=UA), timeout=60))
        except Exception:
            time.sleep(3 * (k + 1))
    return {}


def contents(titles):
    out = {}
    for k in range(0, len(titles), 50):
        r = api(action="query", prop="revisions", rvprop="content", rvslots="main", titles="|".join(titles[k:k + 50]))
        for p in r.get("query", {}).get("pages", []):
            if "revisions" in p:
                x = p["revisions"][0]["slots"]["main"]["content"]
                if len(x.encode()) >= MINB and not x.lower().startswith("#redirect"):
                    out[p["title"]] = x.encode()[:CAP].decode("utf-8", "ignore")
        time.sleep(0.3)
    return out


TF = f"{OUT}/mem_texts.json"
if os.path.exists(TF):
    T = json.load(open(TF))
else:
    m, st, en, titles = load(); rng = np.random.default_rng(7)
    newt, cont = [], {}
    while True:
        r = api(action="query", list="recentchanges", rctype="new", rcnamespace=0, rclimit=500, rcprop="title", **cont)
        newt += [x["title"] for x in r.get("query", {}).get("recentchanges", [])]
        if "continue" not in r or len(newt) > 20000:
            break
        cont = r["continue"]
    newt = [t for t in dict.fromkeys(newt) if t not in titles]
    rng.shuffle(newt); C = {}
    for k in range(0, len(newt), 500):
        C.update(contents(newt[k:k + 500]))
        if len(C) >= 400:
            break
    C = dict(list(C.items())[:400])
    old = [t for t in titles if ":" not in t]; rng.shuffle(old); B = {}
    for k in range(0, len(old), 500):
        B.update(contents(old[k:k + 500]))
        if len(B) >= 600:
            break
    B = dict(list(B.items())[:600])
    T = dict(B=list(B.items()), C=list(C.items())); json.dump(T, open(TF, "w"))
print({k: (len(v), sum(len(x.encode()) for _, x in v)) for k, v in T.items()}, flush=True)

from transformers import AutoModelForCausalLM, AutoTokenizer
W, CTX = 2048, 512; F = f"{OUT}/mem.jsonl"
done = {(r["net"], r["set"]) for r in map(json.loads, open(F))} if os.path.exists(F) else set()
for net in NETS:
    if all((net, s) in done for s in "BC"):
        continue
    tok = AutoTokenizer.from_pretrained(net); lm = AutoModelForCausalLM.from_pretrained(net, dtype=torch.bfloat16, device_map="cuda").eval()
    for s in "BC":
        if (net, s) in done:
            continue
        rows = []
        with torch.no_grad():
            for i, (title, text) in enumerate(T[s]):
                ids = tok(text)["input_ids"]; b = 0.0
                for a0 in range(1, len(ids), W - CTX):
                    a = max(0, a0 - CTX); e = min(len(ids), a + W); x = torch.tensor([ids[a:e]], device="cuda")
                    lg = lm(input_ids=x).logits[0, :-1].float(); y = x[0, 1:]
                    b += -(lg.gather(-1, y[:, None])[:, 0] - torch.logsumexp(lg, -1))[a0 - a - 1:].sum().item() / math.log(2)
                rows.append(dict(net=net, set=s, i=i, bytes=len(text.encode()), bits=b))
        with open(F, "a") as fh:
            fh.write("".join(json.dumps(r) + "\n" for r in rows))
        print(net, s, round(sum(r["bits"] for r in rows) / sum(r["bytes"] for r in rows), 4), flush=True)
    del lm; torch.cuda.empty_cache()
