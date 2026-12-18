"""Sizes on a random sample of pages (seed 300), three ways, each page on its own (random access kept):
  zstd   : level 22 + a 1 MB dictionary trained on every 20th page outside the sample (the fused engine's method)
  net    : the small net predicts every token of the page; size = sum of -log2 p (ideal code length; the real coder adds <0.1%)
  net+jar: the same, but for every link target that is exactly a page title, the cheaper of (a) the net spelling it or (b) the
           jar's exact link memory: the page's own list of linked pages, which the fused file keeps anyway for reasoning
           (its relations section), so the target costs log2(pages on the list) bits; one adaptive yes/no at every '[[' says which.
All three keep the fused file's relations + titles + index (about 6.3 MB for all of enwik9), so they are left out of the bits.
python3 score.py <pages>"""
import json
import math
import sys
import time

import numpy as np
import torch
from compression import zstd
from transformers import AutoModelForCausalLM, AutoTokenizer

from pages import load, segments

N = int(sys.argv[1]); SEED = 300; W, CTX = 1024, 256
m, st, en, titles = load(); P = len(st); JAR_BITS = math.log2(P)
pick = np.sort(np.random.default_rng(SEED).choice(np.arange(1, P), N, replace=False))
texts = [m[st[i]:en[i]] for i in pick]; raw = sum(map(len, texts))
print(f"{N} pages, {raw/1e6:.2f} MB of {len(m)/1e9:.1f} GB; {P} pieces", flush=True)

t0 = time.time(); others = [m[st[i]:en[i]] for i in range(1, P, 20) if i not in set(pick)]
d = zstd.train_dict(others, 1 << 20); zs = sum(len(zstd.compress(t, level=22, zstd_dict=d)) for t in texts)
print(f"zstd-22 + dict: {8*zs/raw:.3f} bits per byte ({time.time()-t0:.0f}s)", flush=True); del others

M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float16).to("mps").eval()
NL = tok("\n")["input_ids"][0]
pages, wins = [], []
for pi, t in enumerate(texts):
    ids, spans = [NL], []
    for b, kind, piece in segments(t, titles):
        x = tok(b.decode("utf-8"))["input_ids"] if b else []
        if kind == "open":
            spans.append(None)
        if kind == "target":
            spans[-1] = (len(ids), len(ids) + len(x))
        ids += x
    assert tok.decode(ids[1:]).encode() == t, pi
    pages.append(dict(ids=ids, spans=spans, bits=np.zeros(len(ids)), k=len({pc for _, kd, pc in segments(t, titles) if kd == "target"})))
    for s in range(1, len(ids), W - CTX):
        a = max(0, s - CTX); wins.append((pi, a, s, min(len(ids), a + W)))
wins.sort(key=lambda w: w[3] - w[1]); t0 = time.time(); done = 0
with torch.no_grad():
    for k in range(0, len(wins), 4):
        B = wins[k:k + 4]; L = max(w[3] - w[1] for w in B)
        x = torch.zeros(len(B), L, dtype=torch.long); am = torch.zeros(len(B), L, dtype=torch.long)
        for r, (pi, a, s, e) in enumerate(B):
            x[r, :e - a] = torch.tensor(pages[pi]["ids"][a:e]); am[r, :e - a] = 1
        lg = lm(input_ids=x.to("mps"), attention_mask=am.to("mps")).logits
        for r, (pi, a, s, e) in enumerate(B):
            lp = lg[r, :e - a - 1].float().log_softmax(-1).gather(-1, x[r, 1:e - a, None].to("mps"))[:, 0].cpu().numpy()
            pages[pi]["bits"][s:e] = -lp[s - a - 1:] / math.log(2)
        done += sum(w[3] - w[2] for w in B)
        if k % 400 == 0:
            print(f"  {done} tokens, {done/(time.time()-t0):.0f}/s", flush=True)
net = jar = 0.0; links = used = 0; link_net = 0.0
for p in pages:
    b = p["bits"][1:].sum(); net += b; n1 = n = 0; cost = b; JAR_BITS = math.log2(max(p["k"], 1))
    for sp in p["spans"]:
        c = p["bits"][sp[0]:sp[1]].sum() if sp else 0.0; use = bool(sp) and c > JAR_BITS
        if sp:
            link_net += c; links += 1
        q = (n1 + .5) / (n + 1); cost += -math.log2(q if use else 1 - q); n += 1; n1 += use
        if use:
            cost += JAR_BITS - c; used += 1
    jar += cost
r = dict(pages=N, mb=raw / 1e6, zstd_bpb=8 * zs / raw, net_bpb=net / raw, netjar_bpb=jar / raw, links=links, jar_links=used,
         net_bits_per_link=link_net / max(links, 1), tokens=sum(len(p["ids"]) for p in pages), seconds=time.time() - t0)
for k in ("zstd", "net", "netjar"):
    r[k + "_full_mb_est"] = r[k + "_bpb"] * len(m) / 8 / 1e6
print(json.dumps(r, indent=1)); json.dump(r, open(f"results/score_{N}.json", "w"), indent=1)
