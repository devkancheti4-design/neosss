"""THE FULL STRUCTURED-HALLUCINATION LOOP on an enwik9 slice (the user's design), frozen 0.5B net, byte-exact bit counts.
For each page, in file order of the sample:
  1. GOAL    the jar sets the goal: the page title.
  2. MAP     the jar holds the page's map points: link targets + section headings.
  3. STEER   the net dreams the page with goal + map in front of it at every step (map shown up to 1024 tokens).
  4. EXACT   at every link the jar supplies the target from its map: p = w p_jar + (1-w) p_net (Bayesian w), p_jar = the
             target's share among the map's links.
  5. LEARN   the jar keeps every relation it confirmed on earlier pages; the next maps' link targets are coded with
             p = w p_learned + (1-w) p_net (p_learned = frequency among all targets confirmed so far).
Bits: map (title + links + sections, fixed template free) + page | map.  Baseline: the net alone, no goal, no map.
python3 full_loop.py <pages>"""
import json, math, re, sys, numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from pages import load
NP = int(sys.argv[1]); m, st, en, _ = load(); P = len(st)
M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float32).to("mps").eval()
NL = tok("\n")["input_ids"]; LINK = re.compile(r"\[\[([^\[\]|#\n]*)")


def tok_bits(ctx, tgt):
    """per-token bits of tgt given ctx (2048-token chunks)"""
    out = []
    for c0 in range(0, len(tgt), 2048):
        prev = tgt[max(0, c0 - 1):c0] if c0 else []
        x = torch.tensor([ctx + prev + tgt[c0:c0 + 2048]], device="mps"); k = len(ctx) + len(prev)
        with torch.no_grad():
            lp = torch.log_softmax(lm(x).logits[0].float(), -1)
        out += list((-lp[k - 1:-1].gather(1, x[0, k:, None])[:, 0] / math.log(2)).cpu().numpy())
    return np.array(out)


class Mix:
    def __init__(s): s.w = 0.5
    def bits(s, pj, net_bits):
        pn = 2.0 ** -net_bits; mix = s.w * pj + (1 - s.w) * pn; s.w = min(0.99, max(0.01, s.w * pj / mix)); return -math.log2(mix)


def span_bits(text, bits_tok, offs, spans):
    st_ = np.array([o[0] for o in offs]); out = []
    for a, b in spans:
        k0, k1 = int(np.searchsorted(st_, a)), int(np.searchsorted(st_, b)); out.append((k0, k1, float(bits_tok[k0:k1].sum())))
    return out


learned = {}; mix_map, mix_page = Mix(), Mix()
tot = dict(base=0.0, map_title=0.0, map_links=0.0, map_links_net=0.0, map_sections=0.0, page=0.0, page_no_jar=0.0); nbytes = 0
for n, i in enumerate(np.sort(np.random.default_rng(302).choice(np.arange(1, P), NP, replace=False)), 1):
    raw = m[st[i]:en[i]]; nbytes += len(raw); s = raw.decode("utf-8", "replace")
    title = (re.search(r"<title>(.*?)</title>", s) or [None, ""])[1]
    links = list(dict.fromkeys(x.strip() for x in LINK.findall(s) if x.strip())); heads = re.findall(r"\n==+ *([^=\n]+?) *==+", s)
    tid = tok(s)["input_ids"]; tot["base"] += float(tok_bits(NL, tid).sum())
    # MAP bits (fixed template free): title, links (net mixed with what the jar LEARNED on earlier pages), sections
    pre = "Goal: the Wikipedia article '"; mp = pre + title + "'.\nIt links to: " + "; ".join(links) + ".\nSections: " + "; ".join(heads) + ".\n"
    enc = tok(mp, return_offsets_mapping=True); mid, moff = enc["input_ids"], enc["offset_mapping"]; npre = len(tok(pre)["input_ids"])
    mb = np.concatenate([np.zeros(npre), tok_bits(NL + mid[:npre], mid[npre:])])
    lstart = mp.index("It links to: ") + len("It links to: "); spans, pos = [], lstart
    for L in links:
        spans.append((pos, pos + len(L))); pos += len(L) + 2
    sb = span_bits(mp, mb, moff, spans); in_links = np.zeros(len(mid), bool)
    ltot = sum(learned.values())
    for (k0, k1, nb), L in zip(sb, links):
        in_links[k0:k1] = True; pj = learned.get(L, 0) / (ltot + 1)
        tot["map_links"] += mix_map.bits(pj, nb); tot["map_links_net"] += nb
    tsec = mp.index("\nSections: ")
    tl = [k for k, o in enumerate(moff) if o[0] >= tsec]; t0 = [k for k, o in enumerate(moff) if o[0] < lstart]
    tot["map_title"] += float(mb[t0].sum()); tot["map_sections"] += float(mb[tl].sum())
    tot["map_links"] += float(mb[(~in_links) & (np.array([lstart <= o[0] < tsec for o in moff]))].sum())   # separators
    for L in links:
        learned[L] = learned.get(L, 0) + 1                      # LEARN: relations confirmed on this page
    # PAGE | MAP, with the jar supplying link targets from its map
    penc = tok(s, return_offsets_mapping=True); pb = tok_bits(NL + mid[:1024], penc["input_ids"])
    tot["page_no_jar"] += float(pb.sum())
    pspans = [(mt.start(1), mt.end(1)) for mt in LINK.finditer(s) if mt.group(1).strip()]
    cnt = {}
    for mt in LINK.finditer(s):
        t_ = mt.group(1).strip()
        if t_:
            cnt[t_] = cnt.get(t_, 0) + 1
    covered = np.zeros(len(pb), bool); jb = 0.0
    for (k0, k1, nb), mt in zip(span_bits(s, pb, penc["offset_mapping"], pspans), [x for x in LINK.finditer(s) if x.group(1).strip()]):
        if covered[k0:k1].any() or k1 <= k0:
            continue
        covered[k0:k1] = True; jb += mix_page.bits(1.0 / max(1, len(links)), nb)
    tot["page"] += float(pb[~covered].sum()) + jb
    if n % 5 == 0 or n == NP:
        mapb = tot["map_title"] + tot["map_links"] + tot["map_sections"]
        print(f"page {n}/{NP}: base {tot['base'] / nbytes:.4f} | full loop {(mapb + tot['page']) / nbytes:.4f} "
              f"(map {mapb / nbytes:.4f} + page {tot['page'] / nbytes:.4f})", flush=True)
    torch.mps.empty_cache()
mapb = tot["map_title"] + tot["map_links"] + tot["map_sections"]; B = tot["base"]
print(f"\n{NP} pages, {nbytes} bytes, bits/byte:")
print(f"  net alone (no goal, no map)        {B / nbytes:.4f}")
print(f"  FULL LOOP total (map counted)       {(mapb + tot['page']) / nbytes:.4f}   {100 * (mapb + tot['page'] - B) / B:+.1f}%")
print(f"    map: title {tot['map_title'] / nbytes:.4f}  links {tot['map_links'] / nbytes:.4f} (net alone {tot['map_links_net'] / nbytes:.4f})  sections {tot['map_sections'] / nbytes:.4f}")
print(f"    page | map: {tot['page'] / nbytes:.4f} (without the jar's exact links {tot['page_no_jar'] / nbytes:.4f})")
print(f"  FULL LOOP, map held by the jar      {tot['page'] / nbytes:.4f}   {100 * (tot['page'] - B) / B:+.1f}%")
json.dump(dict(pages=NP, bytes=nbytes, bits=tot), open("results/full_loop.json", "w"), indent=1)
