"""THE COMBINING JAR: the structure law v3 over RELATIONS, with derivation rounds under THE COMBINATION LAW
(prompt: prompts/combination_law_prompt.md; the law: dotlaw/originals/combination.c, port combination_law.py).

A FACT CELL is a relation: symbols with coefficients (an original fact "parts compose to a whole" has +1 for every part
and -1 for the whole), exact when sum c_s theta_s = 0 (mod 2 pi). The structure law v3 body (as structure3_test.py) runs
on every fact cell, original or derived: the target of symbol s in a fact is theta_s - c_s * (the fact's sum), the
consensus is their circular mean, and FITS / AGREE / STALLED / OUTLIER / BLAMED and the acts are exactly v3's.
Every 25 consolidation rounds, a DERIVATION ROUND: every fact cell f that is not flagged is paired with the fact cell
sharing the most symbols (ties: lowest index; flagged ones excluded), the combination r = f - g or f + g is the one that
cancels more symbols among those whose coefficients all stay in {-1, +1} (ties: f - g; if neither stays, there is no
combination: CANCELS = 0), and THE COMBINATION LAW decides from the byte FACT | PARTNER | CANCELS | SHORTER | NOVEL |
CONFLICT | ROOM | PROTECTED: DERIVE stores r as a new derived fact cell; FLAG marks f and g CONFLICTING (never combined
again, and no symbol of a flagged fact may LOCK: its FITS is read as 0). Derived facts are capped at 4 x the originals.
ANSWER symbols = wholes of original facts. CONFLICT = r holds exactly two answer symbols with opposite coefficients and
nothing else ("two different answers are the same").
Answering: as the flat jar (every part LOCKED, the composition lands on a LOCKED whole at 1 - 0.1 n / 3).
"""
import time

import numpy as np
import scipy.sparse as sp

from combination_law import DERIVE, FLAG, REPLACE, TABLE as CT, TABLE2 as CT2
import derivation_law as dl
from structure_law import LOCK, MOVE, REOPEN, RESEED, TABLE3

ETA, TAU = 0.5, 2 * np.pi


def wrap(a):
    return (a + np.pi) % TAU - np.pi


def key_of(rel):
    """Canonical key of a relation {sym: coef}; a relation and its negation share one key."""
    items = sorted(rel.items())
    if items and items[0][1] < 0:
        items = [(s, -c) for s, c in items]
    return tuple(items)


class RelJar:
    def __init__(self, S, m, seed, use_combination=True, derive_every=25, law_version=1, robust=False):
        self.rng = np.random.default_rng(seed)
        self.S, self.m = S, m
        self.theta = self.rng.uniform(0, TAU, (S, m)).astype(np.float32)
        self.locked = np.zeros(S, bool); self.protected = np.zeros(S, bool)
        self.reseeds = np.zeros(S, int); self.reopens = np.zeros(S, int)
        self.acts = np.zeros(6, int); self.ops = 0; self.reseed_share = []
        self.use_comb, self.derive_every = use_combination, derive_every
        self.law_version = law_version                 # 2: THE COMBINATION LAW v2 and its body (partner by shortest result)
        # 3: THE DERIVATION LAW (dotlaw/originals/derivation.c): derivations may grow as STEPs (never feed the cells)
        # 4: THE DERIVATION LAW v2 (derivation2.c): data-length facts count as reductions, steps live until STALE (H rounds),
        #    a reduction may SWAP out a step or a derived fact
        self.stale_after = 4                           # H
        self.room_factor = 4                           # ROOM: derived + steps < room_factor x the originals
        self.max_total = 0                             # the largest derived + steps ever held (Z7)
        self.robust = robust                           # noise-robust body (a teacher that is sometimes wrong): a cell's
        # residual is the MEDIAN of its facts'; a fact outside its own fit margin and worse than twice the median fact is set
        # aside from the consensus (a teacher's error; a cell whose facts are all set aside uses all of them); flagged facts
        # are set aside (instead of freezing their symbols)
        self.comb_acts = np.zeros(5, int)
        self.comb_acts3 = np.zeros(7, int)
        self.clear_derived()

    def clear_derived(self):
        self.derived = []                      # list of {sym: coef} (local symbols)
        self.steps = []                        # law 3/4: intermediate facts; combined, never fed to the cells
        self.step_age = []                     # law 4: derivation rounds since each step was stored (reset when it reduces)
        self.flagged = set()                   # keys of flagged facts

    # ---------- facts ----------
    def originals(self, P, W):
        rels = []
        for parts, w in zip(P, W):
            r = {}
            for s in parts:
                r[int(s)] = r.get(int(s), 0) + 1
            r[int(w)] = r.get(int(w), 0) - 1
            rels.append({s: c for s, c in r.items() if c != 0})
        return rels

    @staticmethod
    def grouped(rels):
        """Relations grouped by length: [(sym (F, L), coef (F, L))]."""
        by = {}
        for r in rels:
            if r:
                by.setdefault(len(r), []).append(r)
        out = []
        for L, rs in by.items():
            out.append((np.array([list(r.keys()) for r in rs]), np.array([list(r.values()) for r in rs], np.float32)))
        return out

    def cell_median(self, syms, rs):
        """Each cell's median fact residual (nan for a cell in no fact). syms: [(F, L)], rs: [(F,)]."""
        ps_ = np.concatenate([s_.ravel() for s_ in syms])
        pr_ = np.concatenate([np.repeat(r, s_.shape[1]) for s_, r in zip(syms, rs)])
        order = np.lexsort((pr_, ps_))
        ps_, pr_ = ps_[order], pr_[order]
        starts = np.searchsorted(ps_, np.arange(self.S)); ends = np.searchsorted(ps_, np.arange(self.S), side="right")
        mid = np.clip((starts + ends - 1) // 2, 0, max(len(pr_) - 1, 0))
        return np.where(ends > starts, pr_[mid] if len(pr_) else np.nan, np.nan)

    # ---------- the structure law v3 over relations ----------
    def round(self, groups, flagged_sym, hist, ghist, rnd):
        S, m = self.S, self.m
        th = self.theta
        C = np.zeros((S, m), np.float32); Sn = np.zeros((S, m), np.float32)
        rs = np.zeros(S); occ = np.zeros(S); nsum = np.zeros(S); wsum = np.zeros(S)
        allr = []
        fact_inc = []                                                         # (S, F) per group: symbol in fact
        if self.robust:
            rs_all = [1 - np.cos((coef[:, :, None] * th[sym]).sum(1)).mean(1) for sym, coef in groups]
            gmed = float(np.median(np.concatenate(rs_all))) if rs_all else 1.0
            Ca = np.zeros((S, m), np.float32); Sa = np.zeros((S, m), np.float32); wa = np.zeros(S)   # all facts (fallback)
            pairs_s, pairs_r = [], []
        for sym, coef in groups:
            F_, L = sym.shape
            comp = (coef[:, :, None] * th[sym]).sum(1)                       # (F, m)
            r = 1 - np.cos(comp).mean(1)
            allr.append(r)
            if self.robust:
                pairs_s.append(sym.ravel()); pairs_r.append(np.repeat(r, L))
                # a fact outside its own fit margin AND worse than twice the median fact is set aside (a teacher's error)
                keep = (r <= max(0.05 * L / 3, 2 * gmed)).astype(np.float32)
            fact_inc.append(sp.csr_matrix((np.ones(F_ * L, np.float32), (sym.ravel(), np.repeat(np.arange(F_), L))), shape=(S, F_)))
            wgt = 1.0 / max(L - 1, 1) if self.law_version >= 2 else 1.0     # v2 body: inverse-length (precision) weight
            for j in range(L):
                vals = np.full(F_, wgt, np.float32) * (keep if self.robust else 1.0)
                inc = sp.csr_matrix((vals, (sym[:, j], np.arange(F_))), shape=(S, F_))
                t = th[sym[:, j]] - coef[:, j, None] * comp
                C += inc @ np.cos(t); Sn += inc @ np.sin(t)
                if self.robust:
                    inc_a = sp.csr_matrix((np.full(F_, wgt, np.float32), (sym[:, j], np.arange(F_))), shape=(S, F_))
                    Ca += inc_a @ np.cos(t); Sa += inc_a @ np.sin(t); wa += np.bincount(sym[:, j], minlength=S) * wgt
                rs += (inc @ r) / wgt
                c = np.bincount(sym[:, j], minlength=S)
                kept_c = np.bincount(sym[:, j], weights=(keep if self.robust else None), minlength=S) if self.robust else c
                occ += c; nsum += c * L; wsum += kept_c * wgt
            self.ops += F_ * L * m * 6
        n_cell = np.where(occ > 0, nsum / np.maximum(occ, 1), 3)
        tol_fit, tol_agree = 0.05 * n_cell / 3, 1 - 0.1 * n_cell / 3
        if self.robust:                                   # a cell whose facts were all set aside uses all of them
            none = wsum <= 0
            C[none], Sn[none], wsum[none] = Ca[none], Sa[none], wa[none]
        consensus = np.arctan2(Sn, C)
        agreement = (np.sqrt(C ** 2 + Sn ** 2) / np.maximum(wsum, 1e-9)[:, None]).mean(1)
        res = (rs / np.maximum(occ, 1)).astype(np.float32)
        if self.robust and pairs_s:                                           # a cell's residual: the median of its facts'
            med = self.cell_median([s_.reshape(-1, 1) for s_ in pairs_s], pairs_r)
            res = np.where(np.isnan(med), res, med).astype(np.float32)
        g = float(np.concatenate(allr).mean()) if allr else 0.0
        ghist.append(g)
        Wp = 5
        for k in range(1, min(200, len(ghist) - 1) + 1):
            if ghist[-1 - k] >= g / 0.9:
                Wp = max(5, k); break
        else:
            if len(ghist) > 200 and ghist[-201] < g / 0.9:
                Wp = 200
        hist[:, rnd % 201] = res
        old = hist[:, (rnd - Wp) % 201] if rnd >= Wp else np.full(S, np.nan, np.float32)
        active = occ >= 2
        stalled = active & ~np.isnan(old) & ((old - res) < 0.01 * np.maximum(old, tol_fit))
        fits = active & (res <= tol_fit) & ~flagged_sym                      # a flagged symbol never fits (never locks)
        agree = active & (agreement >= tol_agree)
        free = active & ~self.locked & ~self.protected
        need = np.flatnonzero(free & ~fits & stalled)
        outlier = np.zeros(S, bool); blamed = np.zeros(S, bool)
        if len(need):
            A = sp.hstack(fact_inc).tocsr()
            AT = A.T.tocsr()
            ok = self.locked & ~self.protected & (self.reopens < 2)
            for s in need:
                facts = A[s].indices
                ps = np.unique(AT[facts].indices) if len(facts) else np.array([], int)
                ps = ps[ps != s]
                if not len(ps):
                    continue
                if agree[s]:
                    q = ps[ok[ps]]
                    if len(q):
                        blamed[q[np.argmax(res[q])]] = True
                elif res[s] >= 2 * np.median(res[ps]) and res[s] > tol_fit[s]:
                    outlier[s] = True
        bits = (active.astype(int) | (outlier.astype(int) << 1) | (fits.astype(int) << 2) | (agree.astype(int) << 3)
                | (blamed.astype(int) << 4) | (stalled.astype(int) << 5) | (self.locked.astype(int) << 6)
                | (self.protected.astype(int) << 7))
        act = np.array(TABLE3)[bits]
        self.acts += np.bincount(act, minlength=6)
        mv, rsd, lk, ro = act == MOVE, act == RESEED, act == LOCK, act == REOPEN
        step = (ETA / np.maximum(n_cell, 1))[:, None]
        self.theta = np.where(mv[:, None], (th + step * wrap(consensus - th)) % TAU, th).astype(np.float32)
        k = int(rsd.sum())
        if k:
            self.theta[rsd] = self.rng.uniform(0, TAU, (k, m)).astype(np.float32); self.reseeds[rsd] += 1
        self.reseed_share.append(k / max(int(active.sum()), 1))
        self.locked |= lk
        self.locked[ro] = False; self.reopens[ro] += 1
        hist[rsd | ro] = np.nan
        return bool(mv.any() or rsd.any() or lk.any() or ro.any())

    # ---------- THE COMBINATION LAW ----------
    def derive(self, origs, answers):
        if self.law_version == 4 and getattr(self, "fast_search", False):
            return self.derive_c(origs, answers)
        if self.law_version in (3, 4):
            return self.derive3(origs, answers)
        if self.law_version == 2:
            return self.derive2(origs, answers)
        facts = origs + self.derived
        keys = [key_of(r) for r in facts]
        held = set(keys)
        usable = [i for i, k in enumerate(keys) if k not in self.flagged and all(abs(c) == 1 for c in facts[i].values())]
        if len(usable) < 2:
            return 0
        idx = {s: j for j, s in enumerate(sorted({s for i in usable for s in facts[i]}))}
        rows, cols = [], []
        for a, i in enumerate(usable):
            for s in facts[i]:
                rows.append(a); cols.append(idx[s])
        A = sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(len(usable), len(idx)))
        partner = np.full(len(usable), -1); overlap = np.zeros(len(usable))
        for c0 in range(0, len(usable), 1000):
            O = (A[c0:c0 + 1000] @ A.T).toarray()
            O[np.arange(O.shape[0]), np.arange(c0, c0 + O.shape[0])] = -1
            partner[c0:c0 + O.shape[0]] = O.argmax(1)
            overlap[c0:c0 + O.shape[0]] = O.max(1)
        room = len(self.derived) < 4 * len(origs)
        new, flags = {}, set()
        for a, i in enumerate(usable):
            f = facts[i]
            has_partner = overlap[a] >= 1
            cancels = shorter = novel = conflict = False
            r = None
            prot = False
            if has_partner:
                g = facts[usable[partner[a]]]
                prot = any(self.protected[s] for s in f) or any(self.protected[s] for s in g)
                best = None
                for sign in (-1, 1):                                        # f - g first (ties: f - g)
                    rr = dict(f)
                    for s, c in g.items():
                        rr[s] = rr.get(s, 0) + sign * c
                    rr = {s: c for s, c in rr.items() if c != 0}
                    if all(abs(c) == 1 for c in rr.values()) and (best is None or len(rr) < len(best)):
                        best = rr
                if best is not None:
                    r = best
                    union = len(set(f) | set(g))
                    cancels = len(r) < union
                    shorter = len(r) < min(len(f), len(g))
                    novel = bool(r) and key_of(r) not in held
                    conflict = (len(r) == 2 and set(r) <= answers and sorted(r.values()) == [-1, 1])
            x = (1 | (int(has_partner) << 1) | (int(cancels) << 2) | (int(shorter) << 3) | (int(novel) << 4)
                 | (int(conflict) << 5) | (int(room) << 6) | (int(prot) << 7))
            act = CT[x]
            self.comb_acts[act] += 1
            if act == DERIVE:
                new[key_of(r)] = r
            elif act == FLAG:
                flags.add(keys[i]); flags.add(keys[usable[partner[a]]])
        cap = 4 * len(origs) - len(self.derived)
        self.derived += list(new.values())[:max(cap, 0)]
        self.flagged |= flags
        return len(new)

    @staticmethod
    def combine(f, g):
        """The difference or sum of two relations that cancels more, coefficients staying in {-1, +1} (ties: f - g)."""
        best = None
        for sign in (-1, 1):
            rr = dict(f)
            for s, c in g.items():
                rr[s] = rr.get(s, 0) + sign * c
            rr = {s: c for s, c in rr.items() if c != 0}
            if all(abs(c) == 1 for c in rr.values()) and (best is None or len(rr) < len(best)):
                best = rr
        return best

    def derive2(self, origs, answers):
        """THE COMBINATION LAW v2: partner = among the 10 facts sharing most symbols, the one whose combination is
        SHORTEST and not yet held (ties: lowest index); acts DERIVE / FLAG / REPLACE as the law decides."""
        n_orig = len(origs)
        facts = origs + self.derived
        keys = [key_of(r) for r in facts]
        held = set(keys)
        usable = [i for i, k in enumerate(keys) if k not in self.flagged and all(abs(c) == 1 for c in facts[i].values())]
        if len(usable) < 2:
            return 0
        idx = {s: j for j, s in enumerate(sorted({s for i in usable for s in facts[i]}))}
        rows, cols = [], []
        for a, i in enumerate(usable):
            for s in facts[i]:
                rows.append(a); cols.append(idx[s])
        A = sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(len(usable), len(idx)))
        cand = np.zeros((len(usable), 10), int); candn = np.zeros(len(usable), int)
        for c0 in range(0, len(usable), 1000):
            O = (A[c0:c0 + 1000] @ A.T).toarray()
            O[np.arange(O.shape[0]), np.arange(c0, c0 + O.shape[0])] = -1
            top = np.argsort(-O, axis=1, kind="stable")[:, :10]
            ok = np.take_along_axis(O, top, 1) >= 1
            cand[c0:c0 + O.shape[0]] = top
            candn[c0:c0 + O.shape[0]] = ok.sum(1)
        room = len(self.derived) < 4 * n_orig
        store, remove, flags = {}, set(), set()
        for a, i in enumerate(usable):
            f = facts[i]
            best, g_i = None, None
            for t in range(candn[a]):
                gi = usable[cand[a, t]]
                r = self.combine(f, facts[gi])
                if r is None or not r:
                    continue
                if key_of(r) in held:
                    continue
                if best is None or len(r) < len(best) or (len(r) == len(best) and gi < g_i):
                    best, g_i = r, gi
            reduces = short = novel = conflict = prot = False
            if best is not None:
                g = facts[g_i]
                prot = any(self.protected[s] for s in f) or any(self.protected[s] for s in g)
                reduces = len(best) < max(len(f), len(g))
                short = len(best) <= min(len(f), len(g))
                novel = True
                conflict = (len(best) == 2 and set(best) <= answers and sorted(best.values()) == [-1, 1])
            derived_f = i >= n_orig
            x = (1 | (int(derived_f) << 1) | (int(reduces) << 2) | (int(short) << 3) | (int(novel) << 4)
                 | (int(conflict) << 5) | (int(room) << 6) | (int(prot) << 7))
            act = CT2[x]
            self.comb_acts[act] += 1
            if act == DERIVE:
                store[key_of(best)] = best
            elif act == FLAG:
                flags.add(keys[i]); flags.add(keys[g_i])
            elif act == REPLACE:
                remove.add(i - n_orig); store[key_of(best)] = best
        kept = [r for j, r in enumerate(self.derived) if j not in remove]
        cap = 4 * n_orig
        self.derived = (kept + list(store.values()))[:cap]
        self.flagged |= flags
        return len(store)

    def derive_c(self, origs, answers):
        """derive3 for law 4 with its search in C (derive_fast.c): same partners, ties, results and law; checked bit for bit."""
        import derive_fast
        n_orig, n_der = len(origs), len(self.derived)
        facts = origs + self.derived + self.steps
        pm1 = np.fromiter((all(c == 1 or c == -1 for c in r.values()) for r in facts), bool, len(facts))
        ok = pm1 if not self.flagged else pm1 & np.fromiter((key_of(r) not in self.flagged for r in facts), bool, len(facts))
        usable = np.flatnonzero(ok).astype(np.int64)
        if len(usable) < 2:
            return 0
        bound = max(len(r) for r in origs) + 2
        cap = self.room_factor * n_orig
        room = len(self.derived) + len(self.steps) < cap
        shortest_orig = min(len(r) for r in origs)
        if getattr(self, "reduced_len", None) == "median":
            shortest_orig = int(np.median([len(r) for r in origs]))
        if len(self.step_age) != len(self.steps):
            self.step_age = [0] * len(self.steps)
        lens = np.fromiter((len(r) if k else 0 for r, k in zip(facts, pm1)), np.int64, len(facts))
        g, n, rs, rc = derive_fast.search(facts, pm1, lens, usable, self.S, bound)
        has = n > 0
        fl, gl = lens[usable], lens[np.maximum(g, 0)]
        shorter = has & ((n < np.minimum(fl, gl)) | (n <= shortest_orig))
        ans = np.zeros(self.S, bool); ans[list(answers)] = True
        conflict = has & (n == 2)
        c2 = np.flatnonzero(conflict)
        conflict[c2] = ans[rs[c2, 0]] & ans[rs[c2, 1]] & (rc[c2, 0] + rc[c2, 1] == 0)
        prot = np.zeros(len(usable), bool)
        if self.protected.any():
            pf = np.fromiter((any(self.protected[s] for s in r) for r in facts), bool, len(facts))
            prot = has & (pf[usable] | pf[np.maximum(g, 0)])
        age = np.zeros(len(facts), np.int64); age[n_orig + n_der:] = self.step_age
        stepcell = usable >= n_orig + n_der
        x = (1 | ((usable >= n_orig).astype(int) << 1) | (shorter.astype(int) << 2) | ((stepcell & (age[usable] >= self.stale_after)).astype(int) << 3)
             | (has.astype(int) << 4) | (conflict.astype(int) << 5) | (int(room) << 6) | (prot.astype(int) << 7))
        act = np.asarray(dl.TABLE2)[x]
        self.comb_acts3 += np.bincount(act, minlength=7)
        new_der, new_steps, drop_steps, drop_der, flags, parents = {}, {}, set(), set(), set(), set()
        for a in np.flatnonzero((act != dl.FOLLOW) & (act != dl.HOLD)).tolist():
            i, g_i, ac = int(usable[a]), int(g[a]), act[a]
            if ac == dl.DROP:
                drop_steps.add(i - n_orig - n_der); continue
            if ac == dl.FLAG:
                flags.add(key_of(facts[i])); flags.add(key_of(facts[g_i])); continue
            L = int(n[a]); best = dict(zip(rs[a, :L].tolist(), rc[a, :L].tolist())); k = key_of(best)
            if ac == dl.STEP:
                new_steps[k] = best; continue
            if ac == dl.SWAP:
                drop_steps.add(i - n_orig - n_der) if i >= n_orig + n_der else drop_der.add(i - n_orig)
            new_der[k] = best; parents.update((i, g_i))
        ages = [0 if (n_orig + n_der + j) in parents else a_ + 1 for j, a_ in enumerate(self.step_age)]
        keep_s = [j for j in range(len(self.steps)) if j not in drop_steps]
        steps = [self.steps[j] for j in keep_s]; ages = [ages[j] for j in keep_s]
        derived = [r for j, r in enumerate(self.derived) if j not in drop_der]
        free = cap - len(derived) - len(steps)
        der_add = [r for k, r in new_der.items() if k not in new_steps][:max(free, 0)]
        self.derived = derived + der_add
        free -= len(der_add)
        step_add = [r for k, r in new_steps.items() if k not in new_der][:max(free, 0)]
        self.steps = steps + step_add
        self.step_age = ages + [0] * len(step_add)
        self.flagged |= flags
        self.max_total = max(self.max_total, len(self.derived) + len(self.steps))
        return len(der_add) + len(step_add) + len(drop_steps) + len(drop_der)

    def derive3(self, origs, answers):
        """THE DERIVATION LAW. Fact cells: ORIGINAL (data), DERIVED (reductions; feed the cells), STEP (intermediates; never
        feed the cells). Partner (v2's rule): among the 10 facts sharing most symbols, the one whose combination is SHORTEST
        and not yet held (ties: lowest index). Acts DERIVE / STEP / FLAG / SWAP / DROP as the law decides."""
        n_orig, n_der = len(origs), len(self.derived)
        facts = origs + self.derived + self.steps
        keys = [key_of(r) for r in facts]
        held = set(keys)
        usable = [i for i, k in enumerate(keys) if k not in self.flagged and all(abs(c) == 1 for c in facts[i].values())]
        if len(usable) < 2:
            return 0
        bound = max(len(r) for r in origs) + 2                      # B: the longest original + 2 symbols
        idx = {s: j for j, s in enumerate(sorted({s for i in usable for s in facts[i]}))}
        rows, cols = [], []
        for a, i in enumerate(usable):
            for s in facts[i]:
                rows.append(a); cols.append(idx[s])
        A = sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(len(usable), len(idx)))
        cand = np.zeros((len(usable), 10), int); candn = np.zeros(len(usable), int)
        if getattr(self, "sparse_search", False):              # the same 10 partners, found without the dense N x N table
            AT = A.T.tocsr()
            for c0 in range(0, len(usable), 2000):
                M = (A[c0:c0 + 2000] @ AT).tocsr()
                n_ = M.shape[0]
                ro = np.repeat(np.arange(n_), np.diff(M.indptr)); co = M.indices; va = M.data
                k_ = co != ro + c0
                ro, co, va = ro[k_], co[k_], va[k_]
                o_ = np.lexsort((co, -va, ro)); ro, co = ro[o_], co[o_]
                first = np.searchsorted(ro, np.arange(n_)); rank = np.arange(len(ro)) - first[ro]
                k_ = rank < 10
                cand[c0 + ro[k_], rank[k_]] = co[k_]
                candn[c0:c0 + n_] = np.bincount(ro[k_], minlength=n_)
        else:
            for c0 in range(0, len(usable), 1000):
                O = (A[c0:c0 + 1000] @ A.T).toarray()
                O[np.arange(O.shape[0]), np.arange(c0, c0 + O.shape[0])] = -1
                top = np.argsort(-O, axis=1, kind="stable")[:, :10]
                ok = np.take_along_axis(O, top, 1) >= 1
                cand[c0:c0 + O.shape[0]] = top
                candn[c0:c0 + O.shape[0]] = ok.sum(1)
        cap = self.room_factor * n_orig
        room = len(self.derived) + len(self.steps) < cap
        v2 = self.law_version == 4
        shortest_orig = min(len(r) for r in origs)
        if getattr(self, "reduced_len", None) == "median":            # corrected body (RESEARCH 74/76): the typical original length
            shortest_orig = int(np.median([len(r) for r in origs]))
        if len(self.step_age) != len(self.steps):
            self.step_age = [0] * len(self.steps)
        new_der, new_steps, drop_steps, drop_der, flags, parents = {}, {}, set(), set(), set(), set()
        for a, i in enumerate(usable):
            f = facts[i]
            best, g_i = None, None
            for t in range(candn[a]):
                gi = usable[cand[a, t]]
                r = self.combine(f, facts[gi])
                if not r or key_of(r) in held:
                    continue
                if v2 and len(r) > bound:                              # v2: the bound is part of NOVEL
                    continue
                if best is None or len(r) < len(best) or (len(r) == len(best) and gi < g_i):
                    best, g_i = r, gi
            shorter = within = novel = conflict = prot = False
            if best is not None:
                g = facts[g_i]
                prot = any(self.protected[s] for s in f) or any(self.protected[s] for s in g)
                shorter = len(best) < min(len(f), len(g)) or (v2 and len(best) <= shortest_orig)   # v2: REDUCED
                within = len(best) <= bound
                novel = True
                conflict = (len(best) == 2 and set(best) <= answers and sorted(best.values()) == [-1, 1])
            stepcell = i >= n_orig + n_der
            if v2:
                removable = i >= n_orig
                stale = stepcell and self.step_age[i - n_orig - n_der] >= self.stale_after
                x = (1 | (int(removable) << 1) | (int(shorter) << 2) | (int(stale) << 3) | (int(novel) << 4)
                     | (int(conflict) << 5) | (int(room) << 6) | (int(prot) << 7))
                act = dl.TABLE2[x]
            else:
                x = (1 | (int(stepcell) << 1) | (int(shorter) << 2) | (int(within) << 3) | (int(novel) << 4)
                     | (int(conflict) << 5) | (int(room) << 6) | (int(prot) << 7))
                act = dl.TABLE[x]
            self.comb_acts3[act] += 1
            if act == dl.DERIVE:
                new_der[key_of(best)] = best; parents.update((i, g_i))
            elif act == dl.STEP:
                new_steps[key_of(best)] = best
            elif act == dl.FLAG:
                flags.add(keys[i]); flags.add(keys[g_i])
            elif act == dl.SWAP:
                if stepcell:
                    drop_steps.add(i - n_orig - n_der)
                else:
                    drop_der.add(i - n_orig)
                new_der[key_of(best)] = best; parents.update((i, g_i))
            elif act == dl.DROP:
                drop_steps.add(i - n_orig - n_der)
        ages = [0 if (n_orig + n_der + j) in parents else a_ + 1 for j, a_ in enumerate(self.step_age)]
        keep_s = [j for j in range(len(self.steps)) if j not in drop_steps]
        steps = [self.steps[j] for j in keep_s]; ages = [ages[j] for j in keep_s]
        derived = [r for j, r in enumerate(self.derived) if j not in drop_der]
        free = cap - len(derived) - len(steps)                       # the cap holds: reductions first, then steps
        der_add = [r for k, r in new_der.items() if k not in new_steps][:max(free, 0)]
        self.derived = derived + der_add
        free -= len(der_add)
        step_add = [r for k, r in new_steps.items() if k not in new_der][:max(free, 0)]
        self.steps = steps + step_add
        self.step_age = ages + [0] * len(step_add)
        self.flagged |= flags
        self.max_total = max(self.max_total, len(self.derived) + len(self.steps))
        return len(der_add) + len(step_add) + len(drop_steps) + len(drop_der)

    # ---------- learning and answering (the s3.Jar interface) ----------
    def consolidate(self, P, W, max_seconds=None, max_rounds=3000):
        origs = self.originals(P, W)
        answers = set(int(w) for w in np.unique(W))
        hist = np.full((self.S, 201), np.nan, np.float32)
        ghist = []
        t0 = time.time()
        last_derived = -1
        used = np.unique([s for r in origs for s in r]) if origs else np.zeros(0, int)
        groups = flagged_sym = None
        for rnd in range(max_rounds or 3000):
            added, derived_now = 0, False
            # corrected body (RESEARCH 76): derive only while some cell of the facts is still unlocked
            done = getattr(self, "stop_when_locked", False) and len(used) and self.locked[used].all()
            if self.use_comb and rnd % self.derive_every == 0 and not done:
                added = self.derive(origs, answers)
                last_derived = rnd if added else last_derived
                derived_now = True
            if groups is None or derived_now:
                groups, flagged_sym = self.fed_facts(origs)
            changed = self.round(groups, flagged_sym, hist, ghist, rnd)
            if not changed and not added and (not self.use_comb or rnd - last_derived > self.derive_every):
                break
            if max_seconds and time.time() - t0 > max_seconds:
                break
        return rnd + 1

    def fed_facts(self, origs):
        """The facts that feed the cells now (grouped by length) and the symbols frozen by flagged facts."""
        if True:
            facts = origs + self.derived
            if self.law_version == 2 and origs:
                # v2 body: long derived facts are stepping stones for further combining; only derived facts shorter than
                # half the shortest original fact (a stronger signal than any datum) feed the cells
                lim = 0.5 * min(len(r) for r in origs)
                facts = origs + [r for r in self.derived if len(r) < lim]
            flagged_sym = np.zeros(self.S, bool)
            if self.robust:
                facts = [r for r in facts if key_of(r) not in self.flagged]
            else:
                for r in (facts if self.flagged else ()):
                    if key_of(r) in self.flagged:
                        flagged_sym[list(r)] = True
            return self.grouped(facts), flagged_sym

    def answer(self, P, wholes):
        out = np.full(len(P), -1)
        land_at = 1 - 0.1 * (P.shape[1] + 1) / 3
        ok = np.flatnonzero(self.locked[P].all(1))
        wholes = np.asarray(wholes)
        Wt = self.theta[wholes]
        cW, sW = np.cos(Wt), np.sin(Wt)
        for i in range(0, len(ok), 2000):
            q = ok[i:i + 2000]
            comp = self.theta[P[q]].sum(1)
            cos = (np.cos(comp) @ cW.T + np.sin(comp) @ sW.T) / self.m
            best = cos.argmax(1)
            land = (cos[np.arange(len(q)), best] >= land_at) & self.locked[wholes[best]]
            out[q[land]] = wholes[best[land]]
        return out
