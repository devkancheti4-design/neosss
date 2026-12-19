"""Steered dreaming (the user's structured hallucination as a generator): the jar sets the goal of a page from the map
(its title, its exact header, its real list of linked pages) and the frozen net dreams the text. Whenever the net opens
a link '[[', the jar allows only targets from the page's relation list; the net picks which one (its own probability).
Control: the same net dreams the same page start with no jar. Measured: links that point to a real enwik9 page, and
links that are on the page's own relation list.  python3 dream_demo.py [pages] [tokens]"""
import json, math, re, sys

import numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from pages import load, segments
import header_jar

N = int(sys.argv[1]) if len(sys.argv) > 1 else 3; TOK = int(sys.argv[2]) if len(sys.argv) > 2 else 220
m, st, en, titles = load(); P = len(st)
M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float32).to("mps").eval()
name = {i: t for t, i in titles.items()}
VOC = [tok.decode([k]) for k in range(len(tok))]
BAN = torch.tensor([("<" in v or "[" in v or "]" in v) for v in VOC] + [False] * (lm.config.vocab_size - len(VOC)), device="mps")   # rule: stay inside the article
OPEN = torch.tensor([v.endswith("[[") for v in VOC] + [False] * (lm.config.vocab_size - len(VOC)), device="mps")  # goal: link the relations
LINKS = re.compile(r"\[\[([^\[\]|#\n{}<>]*)")


def logits(ids, past):
    with torch.no_grad():
        o = lm(torch.tensor([ids], device="mps"), past_key_values=past, use_cache=True)
    return o.logits[0, -1].float(), o.past_key_values


def dream(start, rel, steer, seed):
    g = torch.Generator(device="cpu").manual_seed(seed)
    ids = tok(start)["input_ids"]; lg, past = logits(ids, None); out = start; n = 0; used = 0; rel = list(rel)
    while n < TOK:
        if steer and out.endswith("[[") and rel:
            # jar: only real relations; net: picks among them by its own probability of the whole title
            best, bs = None, -1e9
            for t in rel:
                tid = tok(t)["input_ids"]; s = 0.0; l2, p2 = lg, past
                for k, x in enumerate(tid):
                    s += torch.log_softmax(l2, -1)[x].item()
                    if k + 1 < len(tid):
                        l2, p2 = logits([x], p2)
                if s / len(tid) > bs:
                    best, bs = t, s / len(tid)
            tid = tok(best)["input_ids"]; lg, past = logits(tid, past); out += best; n += len(tid); used += 1; rel.remove(best); continue
        if steer:  # rule: stay inside the article (no tag that ends it)
            lg = lg.masked_fill(BAN, -1e9)
        p = torch.softmax(lg / 0.8, -1).cpu(); x = int(torch.multinomial(p, 1, generator=g))
        if steer and rel:  # v3 goal: when the net starts to write one of the page's relations, the jar makes it an exact link
            hit = None
            for t in rel:
                tid = tok(" " + t)["input_ids"]
                if tid[0] == x:
                    s_, l2, p2 = 0.0, lg, past
                    for k, y in enumerate(tid):
                        s_ += torch.log_softmax(l2, -1)[y].item()
                        if k + 1 < len(tid):
                            l2, p2 = logits([y], p2)
                    if s_ / len(tid) > -2.5:
                        hit = t; break
            if hit:
                piece = " [[" + hit + "]]"; tid = tok(piece)["input_ids"]; lg, past = logits(tid, past)
                out += piece; n += len(tid); rel.remove(hit); continue
        out += tok.decode([x]); lg, past = logits([x], past); n += 1
    return out


pick = np.sort(np.random.default_rng(7).choice(np.arange(1, P), 400, replace=False))
res, shown = [], 0
for i in pick:
    t = m[st[i]:en[i]]
    if len(t) < 3000 or not header_jar.parts(t):
        continue
    rel = sorted({name[pc] for _, kd, pc in segments(t, titles) if kd == "target"})
    if len(rel) < 8:
        continue
    head = t[:t.index(b'<text xml:space="preserve">') + 27].decode("utf-8")  # the jar rebuilds this exactly from the map
    title = re.search(r"<title>(.*?)</title>", head).group(1)
    start = head + f"'''{title}''' "
    row = dict(piece=int(i), title=title, relations=len(rel))
    for mode in ("net alone", "jar-steered"):
        d = dream(start, rel, mode == "jar-steered", seed=int(i))[len(start):]
        L = LINKS.findall(d)
        row[mode] = dict(links=len(L), real_page=sum(x in titles for x in L), on_relation_list=sum(x in rel for x in L), text=d)
    res.append(row); print(json.dumps({k: (v if not isinstance(v, dict) else {a: b for a, b in v.items() if a != "text"}) for k, v in row.items()}), flush=True)
    if len(res) == N:
        break
json.dump(res, open("results/dream_demo_v4.json", "w"), indent=1)
for r in res[:1]:
    for mode in ("net alone", "jar-steered"):
        print(f"\n===== {r['title']} | {mode} =====\n{r[mode]['text'][:900]}")
tot = lambda mode, k: sum(r[mode][k] for r in res)
for mode in ("net alone", "jar-steered"):
    L = tot(mode, "links")
    print(f"{mode:12s}: {L} links, {tot(mode,'real_page')}/{L} real pages, {tot(mode,'on_relation_list')}/{L} on the page's relation list")
