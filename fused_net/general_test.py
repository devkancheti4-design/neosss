"""General-compressor test of the user's design (structured hallucination) on data that is not Wikipedia:
Python code (fluidgraph 1.0.4, Dec 2026, newer than the net), JSON lines and run logs (our own results, written this month).

  net      : a plain frozen net (Qwen2.5-Coder-0.5B, the only one in the local cache) predicts every token;
             size = sum of -log2 p (ideal code length; the real coder adds <0.1%, as the enwik9 round trips showed).
  net+jar  : one general rule, the same for all three kinds of data. The jar keeps the file's own name list (every word
             chunk of 3+ bytes already seen in this file: its relations) and speaks only where the net is unsure
             (top probability < 0.5 at a word-chunk start; the decoder sees the same probabilities, so it knows where).
             There an adaptive yes/no says whether the next chunk is an exact copy of a listed name, then its index
             (adaptive counts). Used only where cheaper than the net's own bits. Everything is counted; no outside tables.
  also     : xz -9e and zstd -19 for reference.
python3 general_test.py   -> results/general/result.json"""
import glob, json, lzma, math, os, re, sys

import numpy as np, torch
from compression import zstd
from transformers import AutoModelForCausalLM, AutoTokenizer

CAP = int(os.environ.get('CAP', 120_000)); THETA = 0.5; W, STRIDE = 1024, 768
HOME = os.path.expanduser("~")


def cut(b):
    b = b[:CAP]; return b[:b.rfind(b"\n") + 1]


DATA = {
    "python": cut(b"".join(open(f, "rb").read() for f in sorted(glob.glob(f"{HOME}/datatest/src/fluidgraph/**/*.py", recursive=True)))),
    "json": cut(open(f"{HOME}/neosss/fused_net/results/rigor/mem.jsonl", "rb").read()),
    "logs": cut(b"".join(open(f, "rb").read() for f in sorted(glob.glob(f"{HOME}/neosss/logs/*.log")))),
}
M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float32).to("mps").eval()
WORD = re.compile(r"^\s?[A-Za-z_][A-Za-z0-9_]{2,}$"); HEAD = re.compile(r"^\s?[A-Za-z_][A-Za-z0-9_]*$"); TAIL = re.compile(r"^[A-Za-z0-9_]+$")


def net_bits(ids):
    """-log2 p of every token (first token: uniform over the vocabulary) and the net's top probability before it"""
    n = len(ids); bits = np.zeros(n); top = np.zeros(n); bits[0] = math.log2(lm.config.vocab_size); top[0] = 0
    done = 1; s = 0
    while done < n:
        e = min(s + W, n); x = torch.tensor([ids[s:e]], device="mps")
        with torch.no_grad():
            lp = torch.log_softmax(lm(x).logits[0].float(), -1)
        for j in range(max(done, s + 1), e):
            row = lp[j - 1 - s]; bits[j] = -row[ids[j]].item() / math.log(2); top[j] = row.max().exp().item()
        done = e; s = e - (W - STRIDE) if e < n else e
    return bits, top


def run(name, b):
    text = b.decode("utf-8"); enc = tok(text, return_offsets_mapping=True); ids = enc["input_ids"]; off = enc["offset_mapping"]
    bits, top = net_bits(ids); NB = len(b)
    # word chunks = tokens of the pre-tokenizer's word pieces (" name" / "name"); a chunk may span several tokens
    pre = [(a, z) for _, (a, z) in tok.backend_tokenizer.pre_tokenizer.pre_tokenize_str(text)]
    # merge pieces into whole names: " foo" + "_bar" -> " foo_bar"
    spans, k = [], 0
    while k < len(pre):
        a, z = pre[k]
        if HEAD.match(text[a:z]):
            while k + 1 < len(pre) and TAIL.match(text[pre[k + 1][0]:pre[k + 1][1]]):
                k += 1; z = pre[k][1]
        spans.append((a, z)); k += 1
    tstart = {o[0]: i for i, o in reversed(list(enumerate(off)))}; tend = {o[1]: i + 1 for i, o in enumerate(off)}
    starts = {}  # token index -> (end token index exclusive, chunk text)
    for a, z in spans:
        chunk = text[a:z]
        if WORD.match(chunk) and a in tstart and z in tend and tend[z] > tstart[a]:
            starts[tstart[a]] = (tend[z], chunk)
    counts, total = {}, 0; n1 = n = 0; jar = flags = saved_net = 0.0; used = 0; t = 0; asks = 0
    seen_order = []
    while t < len(ids):
        if t in starts:
            tj, chunk = starts[t]
            if top[t] < THETA:  # the net is unsure here: the jar may speak
                asks += 1; K = len(counts)
                net_c = bits[t:tj].sum(); jc = None
                if chunk in counts:
                    jc = -math.log2((counts[chunk] + .5) / (total + .5 * K))
                use = jc is not None and jc < net_c
                q = (n1 + .5) / (n + 1); fl = -math.log2(q if use else 1 - q); flags += fl; n += 1; n1 += use
                if use:
                    jar += jc; saved_net += net_c; used += 1
            counts[chunk] = counts.get(chunk, 0) + 1; total += 1
            t = tj
        else:
            t += 1
    net = bits.sum(); nj = net - saved_net + jar + flags
    r = dict(kind=name, bytes=NB, tokens=len(ids), xz_bpb=8 * len(lzma.compress(b, preset=9 | lzma.PRESET_EXTREME)) / NB,
             zstd_bpb=8 * len(zstd.compress(b, level=19)) / NB, net_bpb=net / NB, net_jar_bpb=nj / NB,
             saving_pct=100 * (1 - nj / net), jar_asks=asks, jar_used=used, flag_bits=round(flags), jar_index_bits=round(jar),
             net_bits_replaced=round(saved_net))
    print(json.dumps(r), flush=True); return r


if __name__ == "__main__":
    os.makedirs("results/general", exist_ok=True)
    res = [run(k, v) for k, v in DATA.items()]
    json.dump(res, open("results/general/result.json", "w"), indent=1)
