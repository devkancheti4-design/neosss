"""Relations between concepts: every link slot of every concept cell runs THE RELATE LAW
(dotlaw/originals/relate.c) at the end of each window.

Each committed concept cell has L = 8 link slots (target cell, strength w). A window is one
episode (e.g. a key, then its value); a cell is ACTIVE in it if it is the concept of one of its
inputs. Links are directed: i -> j when j is active with or after i. Per slot, per window:
  LINKED     slot holds a link                 PRE        this cell was active
  POST       the slot's target was active with or after this cell
  CANDIDATE  an active partner with no link from this cell, and this slot takes it: lowest empty
             slot, or if full the weakest (ties: lowest index); at most one per cell
  FULL       all slots linked                  STRONG     w >= 0.8
  PROTECT    the slot belongs to an old, finished skill
  STALE      the link went unused (PRE & POST) for FADE windows; counted over ALL windows
             (fade="global", as the prompt specified) or only over windows in which this cell
             was active (fade="own", use it or lose it)
Acts: HOLD, STRENGTHEN w += 0.3 (1 - w), WEAKEN w -= 0.3 w, FORM / REPLACE (take the candidate,
w = 0.3), PRUNE (empty the slot). Using relations: a cue's concept follows its strongest link.
"""
import torch

HOLD, STRENGTHEN, WEAKEN, FORM, REPLACE, PRUNE = range(6)


def relate_act(x):
    """Exact port of relate_act() in dotlaw/originals/relate.c (checked on all 256 bytes)."""
    x &= 0xFF
    lk, pre, po, ca, fu, st, pt, sl = [(x >> i) & 1 for i in range(8)]
    replace = lk & ca & fu & pre & (1 - st) & (1 - po)
    strengthen = lk & pre & po
    miss = lk & pre & (1 - po) & (1 - st)
    fade = lk & sl & (1 - pre)
    weaken = miss | (fade & st)
    prune = fade & (1 - st)
    form = ca & (1 - lk) & pre
    m = pt | (replace << 1) | (strengthen << 2) | (weaken << 3) | (prune << 4) | (form << 5) | 64
    p = (m & -m).bit_length() - 1
    return (1 & ((p + 3) >> 2)) + ((p ^ 2) & (8 - p))


REL = torch.tensor([relate_act(x) for x in range(256)])


class Links:
    def __init__(self, cap, L=8, fade=50, fade_mode="global"):
        self.tgt = torch.full((cap, L), -1)
        self.w = torch.zeros(cap, L)
        self.protect = torch.zeros(cap, L, dtype=torch.bool)
        self.unused = torch.zeros(cap, L)
        self.fade, self.mode = fade, fade_mode
        self.acts = torch.zeros(6, dtype=torch.long)

    def window(self, seq):
        """seq: the active concept cell of each input in the window, in order."""
        cap, L = self.tgt.shape
        linked = self.tgt >= 0
        pre = torch.zeros(cap, dtype=torch.bool)
        pre[torch.tensor(sorted(set(seq)))] = True
        post = torch.zeros(cap, L, dtype=torch.bool)
        cand = torch.zeros(cap, L, dtype=torch.bool)
        cand_t = torch.full((cap,), -1)
        first = {}
        for t, c in enumerate(seq):
            first.setdefault(c, t)
        for i, t0 in first.items():
            partners = [c for t, c in enumerate(seq) if t >= t0 and c != i]
            pset, mine = set(partners), self.tgt[i].tolist()
            post[i] = torch.tensor([m in pset for m in mine]) & linked[i]
            new = [j for j in partners if j not in mine]
            if new:
                empty = (~linked[i]).nonzero().flatten()
                k = int(empty[0]) if len(empty) else int(torch.argmin(self.w[i]))
                cand[i, k], cand_t[i] = True, new[0]
        full = linked.all(1, keepdim=True).expand(-1, L)
        strong = self.w >= 0.8
        stale = self.unused >= self.fade
        b = lambda t: t.long()
        bits = (b(linked) | (b(pre)[:, None] << 1) | (b(post) << 2) | (b(cand) << 3) | (b(full) << 4)
                | (b(strong) << 5) | (b(self.protect) << 6) | (b(stale) << 7))
        act = REL[bits]
        self.acts += torch.bincount(act.flatten(), minlength=6)
        used = pre[:, None] & post
        if self.mode == "global":
            self.unused = torch.where(used, torch.zeros_like(self.unused), self.unused + 1)
        else:                                       # only windows in which this cell was active count
            self.unused = torch.where(used, torch.zeros_like(self.unused),
                                      self.unused + pre[:, None].float())
        s = act == STRENGTHEN
        self.w = torch.where(s, self.w + 0.3 * (1 - self.w), self.w)
        s = act == WEAKEN
        self.w = torch.where(s, self.w - 0.3 * self.w, self.w)
        s = (act == FORM) | (act == REPLACE)
        self.tgt = torch.where(s, cand_t[:, None].expand(-1, L), self.tgt)
        self.w = torch.where(s, torch.full_like(self.w, 0.3), self.w)
        self.unused = torch.where(s, torch.zeros_like(self.unused), self.unused)
        s = act == PRUNE
        self.tgt = torch.where(s, torch.full_like(self.tgt, -1), self.tgt)
        self.w = torch.where(s, torch.zeros_like(self.w), self.w)

    def follow(self, i):
        """The target of cell i's strongest link (ties: lowest slot), or -1 if it has none."""
        linked = self.tgt[i] >= 0
        if not bool(linked.any()):
            return -1
        w = torch.where(linked, self.w[i], torch.full_like(self.w[i], -1.0))
        return int(self.tgt[i, int(torch.argmax(w))])
