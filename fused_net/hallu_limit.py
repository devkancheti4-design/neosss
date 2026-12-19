"""Structured hallucination limit: the fewest bits that make the net generate an EXACT copy of a text = -log2 P(text).
(1) DREAM: the 0.5B net hallucinates enwik9-style text freely (temperature 1, from a real page start); the bits to steer it
    to that exact copy = sum -log2 p(each sampled token).  Reported as the text grows (the limit converges).
(2) REAL: the same bound on real enwik9 pages (every token scored, bytes counted only for the scored text).
python3 hallu_limit.py <dream_tokens> <real_pages>"""
import math, sys, numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from pages import load
L, NP = int(sys.argv[1]), int(sys.argv[2]); m, st, en, _ = load(); P = len(st)
M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float32).to("mps").eval()
torch.manual_seed(7); i0 = int(np.random.default_rng(301).integers(1, P))
seed_txt = m[st[i0]:st[i0] + 600].decode("utf-8", "replace"); ids = tok(seed_txt)["input_ids"]; n0 = len(ids)
bits, nbytes, marks = 0.0, 0, [1000, 2000, 4000, 8000, 16000, 32000]
while len(ids) - n0 < L:
    x = torch.tensor([ids[-1024:]], device="mps")
    with torch.no_grad():
        g = lm.generate(x, attention_mask=torch.ones_like(x), max_new_tokens=256, do_sample=True, temperature=1.0, top_k=0, top_p=1.0,
                        output_scores=True, return_dict_in_generate=True, pad_token_id=tok.eos_token_id)
    new = g.sequences[0, x.shape[1]:].tolist()
    for t_, sc in zip(new, g.scores):
        bits += float(-torch.log_softmax(sc[0].float(), -1)[t_]) / math.log(2)
    before = len(ids) - n0; ids += new; nbytes += len(tok.decode(new).encode("utf-8"))
    for mk in marks:
        if before < mk <= len(ids) - n0:
            print(f"DREAM {mk:6d} tokens: {bits / nbytes:.4f} bits/byte  ({bits / (len(ids) - n0):.3f} bits/token)", flush=True)
print("sample of the dream:", repr(tok.decode(ids[n0:n0 + 300])[:400]), flush=True)
rb = rn = 0.0
for i in np.sort(np.random.default_rng(302).choice(np.arange(1, P), NP, replace=False)):
    t = m[st[i]:en[i]]; tid = tok(t.decode("utf-8", "replace"))["input_ids"]; rn += len(t)
    for c0 in range(0, len(tid), 2048):
        x = torch.tensor([tid[max(0, c0 - 1):c0 + 2048]], device="mps")
        with torch.no_grad():
            lp = torch.log_softmax(lm(x).logits[0, :-1].float(), -1)
        rb += float(-lp.gather(1, x[0, 1:, None]).sum()) / math.log(2)
print(f"REAL {NP} pages, {int(rn)} bytes: {rb / rn:.4f} bits/byte (net alone, no jar)", flush=True)
