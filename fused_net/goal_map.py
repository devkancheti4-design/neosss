"""Structured hallucination with a GOAL + MAP POINTS: the net dreams each page toward its map (title, link targets, section
headings) and we measure the exact-copy limit:  total = bits(map) + bits(page | map)  vs  bits(page) with no map.
Every page token is scored (2048-token chunks; the map is re-shown as context before each chunk but its bits count once).
python3 goal_map.py <pages>"""
import math, re, sys, json, numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from pages import load
NP = int(sys.argv[1]); m, st, en, _ = load(); P = len(st)
M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float32).to("mps").eval()
NL = tok("\n")["input_ids"]


def bits_of(ctx, tgt):
    """bits of tgt tokens given ctx tokens, chunked"""
    b = 0.0
    for c0 in range(0, len(tgt), 2048):
        prev = tgt[max(0, c0 - 1):c0] if c0 else []
        x = torch.tensor([ctx + prev + tgt[c0:c0 + 2048]], device="mps"); k = len(ctx) + len(prev)
        with torch.no_grad():
            lp = torch.log_softmax(lm(x).logits[0].float(), -1)
        y = x[0, k:]; b += float(-lp[k - 1:-1].gather(1, y[:, None]).sum()) / math.log(2)
    return b


def maps(t):
    s = t.decode("utf-8", "replace"); title = re.search(r"<title>(.*?)</title>", s); title = title.group(1) if title else ""
    links = list(dict.fromkeys(x.strip() for x in re.findall(r"\[\[([^\[\]|#\n]*)", s) if x.strip()))
    heads = re.findall(r"\n==+ *([^=\n]+?) *==+", s)
    return {"title": f"Goal: the Wikipedia article '{title}'.\n",
            "links": f"Goal: the Wikipedia article '{title}'.\nIt links to: " + "; ".join(links) + ".\n",
            "links+sections": f"Goal: the Wikipedia article '{title}'.\nIt links to: " + "; ".join(links) + ".\nSections: " + "; ".join(heads) + ".\n"}


TEMPLATE = "Goal: the Wikipedia article '"
R = {"none": [0, 0]}; nbytes = 0; done = 0
for i in np.sort(np.random.default_rng(302).choice(np.arange(1, P), NP, replace=False)):
    t = m[st[i]:en[i]]; nbytes += len(t); tid = tok(t.decode("utf-8", "replace"))["input_ids"]
    R["none"][1] += bits_of(NL, tid)
    for k, mp in maps(t).items():
        mid = tok(mp)["input_ids"]; r = R.setdefault(k, [0, 0]); pre = len(tok(TEMPLATE)["input_ids"])
        r[0] += bits_of(NL + mid[:pre], mid[pre:]); r[1] += bits_of(NL + mid[:1024], tid)   # fixed template not charged; map shown up to 1024 tokens
    done += 1; print(f"page {done}/{NP}: " + " ".join(f"{k} {(v[0] + v[1]) / nbytes:.3f}" for k, v in R.items()), flush=True)
    torch.mps.empty_cache()
base = R["none"][1]
for k, (mb, pb) in R.items():
    print(f"{k:15s} map {mb / nbytes:.4f} + page|map {pb / nbytes:.4f} = total {(mb + pb) / nbytes:.4f} bits/byte  "
          f"(vs no map {100 * (mb + pb - base) / base:+.1f}%; if the map were free {100 * (pb - base) / base:+.1f}%)", flush=True)
json.dump(dict(pages=NP, bytes=nbytes, R=R), open("results/goal_map.json", "w"), indent=1)
