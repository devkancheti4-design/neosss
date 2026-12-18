"""Where do the text bits go? Same 100 pages (seed 301). Regions: templates {{...}}, tables {|...|}, template names, parameter names."""
import json, math, re, sys
import numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from pages import load
m, st, en, titles = load(); P = len(st)
pick = np.sort(np.random.default_rng(301).choice(np.arange(1, P), 100, replace=False))
M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float16).to("mps").eval()
TN = re.compile(rb"\{\{\s*([^|}\n]+)"); PN = re.compile(rb"\n\s*\|\s*([^=|\n{}\[\]]+?)\s*=")
agg = {}; nb = {}
def region(t):
    r = np.zeros(len(t), np.int8)  # 0 text, 1 template, 2 table
    for o, c, k in ((b"{|", b"|}", 2), (b"{{", b"}}", 1)):
        depth = 0; i = 0
        while i < len(t) - 1:
            if t[i:i+2] == o: depth += 1; s0 = i if depth == 1 else s0; i += 2; continue
            if t[i:i+2] == c and depth: depth -= 1; i += 2
            else: i += 1; continue
            if depth == 0: r[s0:i] = np.maximum(r[s0:i], k) if k == 1 else k
    return r
for pi in pick:
    t = m[st[pi]:en[pi]]; s = t.decode("utf-8")
    enc = tok(s, return_offsets_mapping=True); ids = enc["input_ids"]; off = enc["offset_mapping"]
    bo = [len(s[:a].encode()) for a, b in off]
    reg = region(t); lab = {}
    for mt in TN.finditer(t): lab.update({i: "template name" for i in range(*mt.span(1))})
    for mt in PN.finditer(t):
        if reg[mt.start(1)] == 1: lab.update({i: "parameter name" for i in range(*mt.span(1))})
    x = torch.tensor([tok("\n")["input_ids"][0]] + ids); bits = np.zeros(len(ids))
    with torch.no_grad():
        for s0 in range(0, len(ids), 768):
            a = max(0, s0 - 256); e = min(len(ids), a + 1024); y = x[a:e + 1]
            lg = lm(input_ids=y[None].to("mps")).logits[0, :-1].float()
            lp = (lg.gather(-1, y[1:, None].to("mps"))[:, 0] - torch.logsumexp(lg, -1)).cpu().numpy()
            bits[s0:e] = -lp[s0 - a:] / math.log(2)
    torch.mps.empty_cache()
    for j, b in enumerate(bo):
        k = lab.get(b) or ["text", "template", "table"][reg[min(b, len(t) - 1)]]
        agg[k] = agg.get(k, 0) + bits[j]
    for i in range(len(t)):
        k = lab.get(i) or ["text", "template", "table"][reg[i]]; nb[k] = nb.get(k, 0) + 1
T = sum(agg.values())
print(json.dumps({k: dict(share_of_bits=f"{100*v/T:.1f}%", share_of_bytes=f"{100*nb[k]/sum(nb.values()):.1f}%", bits_per_byte=round(v/nb[k], 3)) for k, v in agg.items()}, indent=1))
