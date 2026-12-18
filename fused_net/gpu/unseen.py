"""Did the 7B net memorize Wikipedia?  Score three sets of wiki text with the same net and windows as the build:
 A  enwik9 (2006) text of random enwik9 articles
 B  today's text of the same articles (modern style; the net has very likely seen it)
 C  articles created on Wikipedia in the last 30 days (modern style; after the net's training, so unseen)
B vs C isolates memory (same era and style); A vs B shows the style shift.
MODEL=Qwen/Qwen2.5-7B E9=... OUT=... python3 gpu/unseen.py   -> $OUT/unseen.json"""
import json, math, os, re, sys, time, urllib.parse, urllib.request
import numpy as np, torch
sys.path.insert(0, __file__.rsplit("/gpu/", 1)[0])
from pages import load

MODEL = os.environ.get("MODEL", "Qwen/Qwen2.5-7B"); OUT = os.environ.get("OUT", "out"); TARGET = int(os.environ.get("BYTES", 1_500_000))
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
                out[p["title"]] = p["revisions"][0]["slots"]["main"]["content"]
        time.sleep(0.5)
    return out


def body(t):
    return t if not t.lower().startswith("#redirect") else ""


# C: new articles, last 30 days
newt, cont = [], {}
while len(newt) < 6000:
    r = api(action="query", list="recentchanges", rctype="new", rcnamespace=0, rclimit=500, rcprop="title|timestamp", **cont)
    newt += [x["title"] for x in r.get("query", {}).get("recentchanges", [])]
    if "continue" not in r:
        break
    cont = r["continue"]
C, nC = [], 0
for k in range(0, len(newt), 500):
    for t, x in contents(newt[k:k + 500]).items():
        x = body(x)
        if len(x.encode()) >= 2000 and nC < TARGET:
            C.append(x); nC += len(x.encode())
    if nC >= TARGET:
        break

# A and B: random enwik9 articles, 2006 text vs today's text
m, st, en, titles = load(); rng = np.random.default_rng(2026)
TX = re.compile(rb'<text xml:space="preserve">(.*?)</text>', re.S); A, B, nA, nB = [], [], 0, 0
cand = [t for t in titles if ":" not in t]; rng.shuffle(cand)
for k in range(0, len(cand), 50):
    now = contents(cand[k:k + 50])
    for t in cand[k:k + 50]:
        i = titles[t]; mt = TX.search(m[st[i]:en[i]]); old = mt.group(1).decode("utf-8", "replace") if mt else ""
        import html; old = html.unescape(old)
        new = body(now.get(t, ""))
        if len(old.encode()) >= 2000 and not old.lower().startswith("#redirect") and len(new.encode()) >= 2000:
            A.append(old); B.append(new); nA += len(old.encode()); nB += len(new.encode())
    if min(nA, nB) >= TARGET:
        break
print(f"texts: A {len(A)} ({nA} B), B {len(B)} ({nB} B), C {len(C)} ({nC} B)", flush=True)

from transformers import AutoModelForCausalLM, AutoTokenizer
tok = AutoTokenizer.from_pretrained(MODEL); lm = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="cuda").eval()
W, CTX = 2048, 512


def bits(text):
    ids = tok(text)["input_ids"]; tot = 0.0
    with torch.no_grad():
        for s in range(1, len(ids), W - CTX):
            a = max(0, s - CTX); e = min(len(ids), a + W); x = torch.tensor([ids[a:e]], device="cuda")
            lg = lm(input_ids=x).logits[0, :-1].float(); y = x[0, 1:]
            lp = lg.gather(-1, y[:, None])[:, 0] - torch.logsumexp(lg, -1)
            tot += -lp[s - a - 1:].sum().item() / math.log(2)
    return tot


res = {}
for name, S in (("A_enwik9_2006", A), ("B_same_articles_today", B), ("C_new_last_30_days", C)):
    b = sum(bits(t) for t in S); n = sum(len(t.encode()) for t in S)
    res[name] = dict(texts=len(S), bytes=n, bpb=round(b / n, 4)); print(name, res[name], flush=True)
os.makedirs(OUT, exist_ok=True); json.dump(res, open(f"{OUT}/unseen.json", "w"), indent=1)
