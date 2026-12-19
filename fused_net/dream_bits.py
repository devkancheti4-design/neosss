"""Dreaming vs arithmetic coding on enwik9 pages, same frozen 0.5B net, byte-exact both ways.
(a) AC: sum -log2 p(true token).
(b) DREAM: the net dreams its top guess per token; a stream of match/miss flags (entropy-coded at the measured rate,
    and also at an adaptive per-token rate = the net's own p(top)), and for a miss the true token coded with the net's
    distribution with the dreamed token removed: -log2 p(true)/(1-p(top)).
python3 dream_bits.py <pages>"""
import math, sys, numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from pages import load
N = int(sys.argv[1]); m, st, en, _ = load(); P = len(st)
pick = np.sort(np.random.default_rng(301).choice(np.arange(1, P), N, replace=False))
M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float32).to("mps").eval()
ac = miss_b = 0.0; flags_adapt = 0.0; n = hits = 0; nbytes = 0
for i in pick:
    t = m[st[i]:en[i]]; nbytes += len(t)
    ids = tok(t.decode("utf-8", "replace"))["input_ids"][:4096]
    x = torch.tensor([[tok("\n")["input_ids"][0]] + ids], device="mps")
    with torch.no_grad():
        lp = torch.log_softmax(lm(x).logits[0, :-1].float(), -1)
    y = x[0, 1:]; lpt = lp.gather(1, y[:, None])[:, 0]; top = lp.argmax(1); ptop = lp.max(1).values.exp()
    hit = top == y; n += len(y); hits += int(hit.sum())
    ac += float(-lpt.sum()) / math.log(2)
    flags_adapt += float(-(torch.where(hit, ptop.log(), (1 - ptop).clamp_min(1e-12).log())).sum()) / math.log(2)
    mb = -(lpt - (1 - ptop).clamp_min(1e-12).log()); miss_b += float(mb[~hit].sum()) / math.log(2)
r = hits / n; flags_fixed = n * -(r * math.log2(r) + (1 - r) * math.log2(1 - r))
print(f"{N} pages, {nbytes} bytes, {n} tokens, dream right {100 * r:.1f}%")
print(f"(a) arithmetic coding : {ac:9.0f} bits  {ac / nbytes:.4f} bpb")
print(f"(b) dream, fixed flags: {flags_fixed + miss_b:9.0f} bits  {(flags_fixed + miss_b) / nbytes:.4f} bpb")
print(f"(b) dream, net flags  : {flags_adapt + miss_b:9.0f} bits  {(flags_adapt + miss_b) / nbytes:.4f} bpb")
