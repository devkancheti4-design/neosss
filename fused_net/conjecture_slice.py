"""THE CONJECTURE LAW v2 on an enwik9 slice: does a jar that learns link relations from the net's dreams code link names in
fewer bits?  Same frozen 0.5B net for every column; byte-exact coding (each scheme is a valid code: flag + index or net).
Pages in file order (consecutive), judged one page at a time (one judging round per page).
At every '[[' the net DREAMS a link target (greedy, from the last 384 tokens).  A dream is a candidate relation 'X is a
link target here'.  Link-name bits per scheme:
  A net        the net's own bits for the target tokens
  B cache      jar set = targets already seen (ORIGINAL data); hit: flag + frequency index; miss: flag + net bits
  C law        B + dreamed targets CONFIRMED by the conjecture law v2 (conjectures never enter the set)
  D all dreams B + every dreamed target that is a real page title (no law)
Bits per dreamed target X (global relation), at the end of each page:
  CAND 1 | HELD X is a conjecture | DERIVES X already in the set | CONTRA X is not a page title (titles are in the maps, as
  in fused_net) | FITS X appears as plain text in some page read so far | GAIN X was linked (truly) after it was admitted |
  CORROB X was dreamed again on another page | ENDURED held >= 3 pages, no misfit
python3 conjecture_slice.py <pages>"""
import json, math, os, re, sys, time
import numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from pages import load, norm
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "conjecture_v2"))
from conjecture2_law import conjecture2_act, NAMES, HOLD, ADMIT, CONFIRM, REFUTE, EXPIRE

N = int(sys.argv[1]); CH = 2048; CTX = 384
m, st, en, titles = load(); P = len(st)
start = int(np.random.default_rng(301).integers(1, P - 20 * N)); pick = []
i = start
while len(pick) < N:
    if en[i] - st[i] > 3000 and b"#REDIRECT" not in m[st[i]:st[i] + 600]:
        pick.append(i)
    i += 1
M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float32).to("mps").eval()
LINK = re.compile(r"\[\[([^\[\]|#\n{}<>]*)")


def dream_target(ctx_ids):
    x = torch.tensor([ctx_ids[-CTX:]], device="mps")
    with torch.no_grad():
        g = lm.generate(x, attention_mask=torch.ones_like(x), max_new_tokens=12, do_sample=False, pad_token_id=tok.eos_token_id)
    s = tok.decode(g[0, x.shape[1]:]); mt = re.match(r"([^\[\]|#\n{}<>]*)", s)
    return norm(mt.group(1)) if mt else ""


class Coder:
    """Bayesian mixture of the jar (frequency over its set) and the net: p = w p_jar + (1-w) p_net, w updated by evidence"""
    def __init__(s): s.w = 0.5; s.bits = 0.0; s.hits = 0
    def code(s, tgt, sett, cnt, net_bits):
        pn = 2.0 ** -net_bits; pj = 0.0
        if tgt in sett:
            tot = sum(cnt.get(t, 0) + .5 for t in sett); pj = (cnt.get(tgt, 0) + .5) / tot; s.hits += 1
        mix = s.w * pj + (1 - s.w) * pn; s.bits += -math.log2(mix)
        s.w = min(0.99, max(0.01, s.w * pj / mix))


seen, cnt = set(), {}; derived = set(); conj = {}; false_set = set(); alld = set(); mentioned_text = ""
A = 0.0; B, C, D = Coder(), Coder(), Coder(); nlinks = 0; dreams_n = dreams_right = 0; log = []; t0 = time.time()
for pi, i in enumerate(pick):
    t = m[st[i]:en[i]].decode("utf-8", "replace"); enc = tok(t, return_offsets_mapping=True); ids, offs = enc["input_ids"], enc["offset_mapping"]
    lp_all = []
    for c0 in range(0, len(ids), CH):
        x = torch.tensor([ids[max(0, c0 - 1):c0 + CH]], device="mps")
        with torch.no_grad():
            lp = torch.log_softmax(lm(x).logits[0].float(), -1)
        y = x[0, 1:]; lpt = lp[:-1].gather(1, y[:, None])[:, 0].cpu().numpy()
        lp_all += ([0.0] if c0 == 0 else []) + list(-lpt / math.log(2))
    lp_all = np.array(lp_all[:len(ids)]); starts_tok = np.array([o[0] for o in offs])
    page_dreams = []
    for mt in LINK.finditer(t):
        tgt = norm(mt.group(1)); a, b = mt.start(1), mt.end(1)
        if not tgt:
            continue
        k0 = int(np.searchsorted(starts_tok, a)); k1 = int(np.searchsorted(starts_tok, b)); net_bits = float(lp_all[k0:k1].sum())
        dr = dream_target(ids[:k0]); dreams_n += 1; dreams_right += dr == tgt
        if dr:
            page_dreams.append(dr)
        A += net_bits; nlinks += 1
        B.code(tgt, seen, cnt, net_bits); C.code(tgt, seen | derived, cnt, net_bits); D.code(tgt, seen | alld, cnt, net_bits)
        if tgt in conj:
            conj[tgt]["gain"] = True
        seen.add(tgt); cnt[tgt] = cnt.get(tgt, 0) + 1
    mentioned_text += " " + re.sub(r"\[\[[^\]]*\]\]", " ", t)[:20000]
    for dr in page_dreams:
        if dr in titles:
            alld.add(dr)
    # judging round (end of page)
    pd = set(page_dreams); acts = {n: 0 for n in NAMES}
    cands = [(x, True) for x in list(conj)] + [(x, False) for x in pd if x not in conj and x not in false_set]
    for x, held in cands:
        derives = x in seen or x in derived; contra = x not in titles; fits = (" " + x + " ") in mentioned_text
        c = conj.get(x, {}); g = held and c.get("gain", False); cor = held and x in pd and c.get("page") != pi
        endu = held and c.get("clean", 0) >= 3
        bits = 1 | held << 1 | derives << 2 | contra << 3 | fits << 4 | bool(g) << 5 | bool(cor) << 6 | bool(endu) << 7
        act = conjecture2_act(bits); acts[NAMES[act]] += 1
        if act == CONFIRM:
            derived.add(x); conj.pop(x, None)
        elif act == ADMIT and len(conj) < 2000:
            conj[x] = dict(page=pi, clean=1, gain=False)
        elif act in (REFUTE, EXPIRE):
            conj.pop(x, None)
            if act == REFUTE:
                false_set.add(x)
        elif act == HOLD and held:
            conj[x]["clean"] = c.get("clean", 0) + 1 if fits else 0
    if pi % 10 == 9 or pi == N - 1:
        row = dict(pages=pi + 1, links=nlinks, A_net=round(A), B_cache=round(B.bits), C_law=round(C.bits), D_all=round(D.bits),
                   dream_right=round(100 * dreams_right / max(1, dreams_n), 1), held=len(conj), confirmed=len(derived), acts=acts, sec=round(time.time() - t0))
        log.append(row); print(json.dumps(row), flush=True)
json.dump(dict(pages=pick, log=log), open("results/conjecture_slice.json", "w"), indent=1)
print(f"FINAL {N} pages, {nlinks} links: link-name bits  net {A:.0f} | cache {B.bits:.0f} | cache+law {C.bits:.0f} | cache+all dreams {D.bits:.0f}")
