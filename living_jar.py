"""THE LIVING JAR: one jar whose every cell carries all the laws (the user's design, 2026-10-11).

Every cell runs every law on its own byte; each law owns one part of the cell:
  concept law   (dotlaw/originals/concept.c)   the cell's prototype: the situation it stands for.
                Every reading is presented; the awake cells compete (dormant cells sit outside the
                competition, kept bit for bit); the resonating winner LEARNs, a reading no awake
                cell resonates with RECRUITs a new cell. A newborn cell has no action yet: while it has
                none it explores (a random push each time), and the first episode that gives CREDIT to
                one of its moves (the same CREDIT the ultimate law measures: loops erased, outside a
                failure's last K moves) gives it that move as its action. Until then the ultimate law
                does not judge it (it answered nothing of its own).
                A VERIFIED cell is frozen for this law (freeze on read: behaviour reads it).
  rule law      (dotlaw/originals/rule.c)      the cell's own rule: the shift its action makes,
                d = next reading - reading. After the cell answers it presents (x, x_next) as a
                learn example to its single rule slot (WIN = its own slot): RECRUIT when empty,
                LEARN when d resonates with its rule (cos >= rho_r), HOLD otherwise. When thinking,
                it is queried: APPLY when its rule is CONFIRMED (>= 3) and x + r LANDS on an awake
                cell (cos >= rho). That is how a cell imagines where its action leads.
  relate law    (dotlaw/originals/relate.c)    the cell's links: to the cells that answered after
                it, in windows of 4 answering steps (relate_jar.Links); a VERIFIED cell's links
                are protected (HOLD).
  ultimate law  (dotlaw/originals/ultimate2.c) the cell's action, credit, failures, failed set,
                VERIFIED latch and DORMANT latch, at the end of each episode, measured exactly
                as in ultimate2_test.py. SWITCH empties the cell's rule slot (the old action's
                effect is no longer its effect); RELEASE empties the whole cell.
THINKING (the society): before acting, the top 3 awake cells resonating with the reading each
predict where their action leads: by their rule if it APPLYs, otherwise by their strongest link
(relate law, weight >= 0.8), otherwise unknown. Each prediction is scored by the record of the
cell it lands on (credit - failures); unknown scores 0. The best-scored cell answers (ties: the
best resonance). No new law: the choice is a competition among the cells' own predictions.
"""
from collections import deque

import numpy as np
import torch

import concept_jar as cj
import relate_jar as rj
import rule_jar as rl
import ultimate_law as ul

CON = cj.CON.numpy()
RULE = rl.RULE.numpy()
ACTS = ("PASS", "REINFORCE", "HOLD", "SWITCH", "SHELVE", "WAKE", "RELEASE")


class LivingJar:
    name = "living_jar"

    def __init__(self, rng, D, A, cap, rho, code=None, eps=0.1, rho_r=0.8, K=20, think=3):
        self.rng, self.D, self.nA, self.cap, self.rho, self.code, self.eps = rng, D, A, cap, rho, code, eps
        self.rho_r, self.K, self.think = rho_r, K, think
        z = lambda dt=float: np.zeros(cap, dtype=dt)
        # concept law
        self.P, self.U, self.n, self.com = np.zeros((cap, D)), np.zeros((cap, D), dtype=np.float32), z(), z(bool)
        # rule law (one slot per cell)
        self.R, self.nr, self.rcom = np.zeros((cap, D)), z(), z(bool)
        # relate law
        self.links = rj.Links(cap, L=8, fade=50, fade_mode="own")
        # ultimate law
        self.action, self.credit, self.fails = np.full(cap, -1), z(int), z(int)
        self.verified, self.dormant, self.protected = z(bool), z(bool), z(bool)
        self.hist = [deque(maxlen=2) for _ in range(cap)]
        self.watch = [deque(maxlen=2) for _ in range(cap)]
        self.failed = [set() for _ in range(cap)]
        self.returns = []
        self.acts = np.zeros(7, dtype=int)
        self.con_acts, self.rule_acts = np.zeros(5, dtype=int), np.zeros(5, dtype=int)
        self.thought = np.zeros(3, dtype=int)            # answers chosen by: rule, link, resonance only
        self.overruled = 0                               # thinking picked a cell other than the best resonance
        self.new_episode()

    def new_episode(self):
        self.t = 0
        self.keys, self.answered, self.would, self.seq, self.explored = [], {}, {}, [], {}
        self.pending = None

    # ---------------------------------------------------------------- the concept law, every reading
    def _perceive(self, x, xn):
        aw = self.com & ~self.dormant
        sims = np.full(self.cap, -np.inf, dtype=np.float32)
        idx = np.flatnonzero(aw)
        if len(idx):
            sims[idx] = self.U[idx] @ xn
        w = int(np.argmax(sims)) if len(idx) else -1
        res = sims >= self.rho
        free = np.flatnonzero(~self.com)
        need = not bool(res.any())
        bits = 1 | (aw.astype(int) << 1) | (np.isin(np.arange(self.cap), [w]).astype(int) << 2) | (res.astype(int) << 3)
        if len(free):
            bits[free[0]] |= 1 << 6
        bits |= int(need) << 7
        act = CON[bits]
        act = np.where(self.verified | self.dormant, cj.HOLD, act)       # frozen: proven cells, and shelved ones
        before = sims.copy()                                             # the competition before any recruit
        self.con_acts += np.bincount(act, minlength=5)
        if w >= 0 and act[w] == cj.LEARN:
            self.n[w] += 1
            self.P[w] += (x - self.P[w]) / self.n[w]
            self.U[w] = self.P[w] / (np.linalg.norm(self.P[w]) + 1e-12)
        rec = np.flatnonzero(act == cj.RECRUIT)
        for j in rec.tolist():
            self._born(j, x, xn)
            sims[j] = 1.0
        return sims, before

    def _born(self, j, x, xn):
        self.P[j], self.U[j], self.n[j], self.com[j] = x, xn, 1, True
        self.action[j] = -1                                             # no action yet: it explores
        self.credit[j] = self.fails[j] = 0
        self.verified[j] = self.dormant[j] = False
        self.hist[j].clear(); self.watch[j].clear(); self.failed[j] = set()
        self.R[j], self.nr[j], self.rcom[j] = 0, 0, False
        self.links.tgt[j], self.links.w[j], self.links.unused[j] = -1, 0.0, 0

    # ---------------------------------------------------------------- thinking, then acting
    def _landing(self, c, x):
        """Where cell c imagines its action leads: (cell, how) or (-1, 2)."""
        if self.rcom[c] and self.nr[c] >= 3:                       # rule law, query: CONFIRMED; LANDS?
            p = x + self.R[c]
            pn = p / (np.linalg.norm(p) + 1e-12)
            aw = np.flatnonzero(self.com & ~self.dormant)
            s = self.U[aw] @ pn
            k = int(np.argmax(s))
            lands = s[k] >= self.rho
            bits = 1 | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 5) | (int(lands) << 6)
            if RULE[bits] == rl.APPLY:
                self.rule_acts[rl.APPLY] += 1
                return int(aw[k]), 0
        ks = np.flatnonzero(self.links.tgt[c].numpy() >= 0)
        if len(ks):
            wts = self.links.w[c].numpy()[ks]
            k = int(np.argmax(wts))
            tgt = int(self.links.tgt[c, ks[k]])
            if wts[k] >= 0.8 and self.com[tgt] and not self.dormant[tgt]:
                return tgt, 1
        return -1, 2

    def act(self, s, explore=True):
        x = (self.code(s) if self.code else s).astype(np.float32)
        xn = x / (np.linalg.norm(x) + 1e-12)
        t = self.t
        self.t += 1
        self.keys.append(x.tobytes())
        sims, before = self._perceive(x, xn)
        # dormant cells that would have won (for the ultimate law's dormant facts), against the awake
        # competition before any recruit
        di = np.flatnonzero(self.com & self.dormant)
        if len(di):
            ds = self.U[di] @ xn
            best = before.max() if np.isfinite(before.max()) else -np.inf
            kbest = int(np.argmax(before)) if np.isfinite(before.max()) else self.cap
            ok = (ds >= self.rho) & ((ds > best) | ((ds == best) & (di < kbest)))
            if ok.any():
                top = np.flatnonzero(ok)[ds[ok] == ds[ok].max()]
                self.would.setdefault(int(di[top.min()]), []).append(t)
        if explore and self.rng.random() < self.eps:
            self.pending = None
            return int(self.rng.integers(self.nA))
        cand = np.flatnonzero(sims >= self.rho)
        if not len(cand):                                  # the pool is full: explore
            self.pending = None
            return int(self.rng.integers(self.nA))
        cand = cand[np.argsort(-sims[cand], kind="stable")][: self.think]
        if self.action[cand[0]] < 0:                       # the nearest cell has no action yet: it explores
            a = int(self.rng.integers(self.nA))
            self.explored.setdefault(int(cand[0]), []).append((t, a))
            self.pending = None
            return a
        cand = cand[self.action[cand] >= 0]
        best_c, best_score, how = int(cand[0]), None, 2
        for c in cand.tolist():
            land, h = self._landing(c, x)
            score = float(self.credit[land] - self.fails[land]) if land >= 0 else 0.0
            if best_score is None or score > best_score:
                best_c, best_score, how = c, score, h
        self.thought[how] += 1
        self.overruled += int(best_c != int(cand[0]))
        self.answered.setdefault(best_c, []).append((t, x))
        self.seq.append(best_c)
        self.pending = (best_c, x)
        return int(self.action[best_c])

    # ---------------------------------------------------------------- the rule law, after each answer
    def observe(self, s, a, r, s2, terminal):
        if self.pending is None:
            return
        c, x = self.pending
        self.pending = None
        x2 = (self.code(s2) if self.code else s2).astype(np.float32)
        d = x2 - x
        nd = np.linalg.norm(d)
        res = bool(self.rcom[c]) and nd > 0 and float(self.R[c] @ d) / (np.linalg.norm(self.R[c]) * nd + 1e-12) >= self.rho_r
        bits = 1 | (int(self.rcom[c]) << 1) | (1 << 3) | (int(res) << 4) | (int(self.nr[c] >= 3) << 5) | (int(not self.rcom[c]) << 7)
        a_ = int(RULE[bits])
        self.rule_acts[a_] += 1
        if a_ == rl.LEARN:
            self.nr[c] += 1
            self.R[c] += (d - self.R[c]) / self.nr[c]
        elif a_ == rl.RECRUIT:
            self.R[c], self.nr[c], self.rcom[c] = d, 1, True

    # ---------------------------------------------------------------- the ultimate law and the relate law, per episode
    def end_episode2(self, R, success):
        T, tail = self.t, self.t - self.K
        prev = self.returns[-50:]
        self.returns.append(R)
        better = len(prev) >= 5 and R > np.mean(prev) and R >= np.mean(prev) + 0.5 * np.std(prev)
        ep_credit = success or better
        last = {}
        for t, k in enumerate(self.keys):
            last[k] = t
        survive, failure = set(last.values()), not success
        for i in np.flatnonzero(self.com).tolist():
            dm = bool(self.dormant[i])
            if dm:
                el = i in self.would
                fa, cr, ex = el and failure, False, False
                st = fa and len(self.watch[i]) == 2 and all(h == "F" for h in self.watch[i])
            else:
                ts = [t for t, _ in self.answered.get(i, [])]
                el = bool(ts)
                fa = el and failure and any(t >= tail for t in ts)
                cr = el and ep_credit and any(t in survive and not (failure and t >= tail) for t in ts)
                st = fa and len(self.hist[i]) == 2 and all(h == "F" for h in self.hist[i])
                ex = el and len(self.failed[i] | ({int(self.action[i])} if fa else set())) >= self.nA
            bits = int(el) | (int(cr) << 1) | (int(fa) << 2) | (int(st) << 3) | (int(ex) << 4) \
                | (int(self.verified[i]) << 5) | (int(dm) << 6) | (int(self.protected[i]) << 7)
            a = int(ul.ULT2[bits])
            self.acts[a] += 1
            if dm:
                if a == ul.WAKE:
                    self.dormant[i] = False
                    self.watch[i].clear()
                elif el:
                    self.watch[i].append("F" if fa else "N")
                continue
            if a == ul.PASS and el:
                self.hist[i].append("F" if fa else "C" if cr else "N")
                if fa:
                    self.fails[i] += 1
                    self.failed[i].add(int(self.action[i]))
            elif a == ul.REINFORCE:
                self.credit[i] += 1
                self.hist[i].append("C")
                self.failed[i].clear()
            elif a == ul.SWITCH:
                old = int(self.action[i])
                self.failed[i].add(old)
                self.fails[i] += 1
                self.hist[i].append("F")
                self.action[i] = next((old + k) % self.nA for k in range(1, self.nA) if (old + k) % self.nA not in self.failed[i])
                self.R[i], self.nr[i], self.rcom[i] = 0, 0, False
            elif a == ul.SHELVE:
                self.dormant[i] = True
                self.watch[i].clear()
            elif a == ul.RELEASE:
                self.com[i] = False
                self.P[i] = 0; self.U[i] = 0; self.n[i] = 0; self.action[i] = -1
                self.credit[i] = self.fails[i] = 0; self.verified[i] = False
                self.hist[i].clear(); self.failed[i] = set()
                self.R[i], self.nr[i], self.rcom[i] = 0, 0, False
                self.links.tgt[i], self.links.w[i] = -1, 0.0
            if self.credit[i] >= 5 and 4 * self.fails[i] <= self.credit[i]:
                self.verified[i] = True
        # newborn cells: the first credited move becomes the cell's action
        if ep_credit:
            for i, moves in self.explored.items():
                if not self.com[i] or self.action[i] >= 0:
                    continue
                for t, a in reversed(moves):
                    if t in survive and not (failure and t >= tail):
                        self.action[i] = a
                        break
        # the relate law: windows of 4 answering steps
        self.links.protect = torch.from_numpy(self.verified.copy())[:, None].expand(-1, self.links.tgt.shape[1]).clone()
        for k in range(0, len(self.seq) - 1, 4):
            win = [c for c in self.seq[k:k + 5] if self.com[c]]
            if len(win) >= 2:
                self.links.window(win)
        self.new_episode()

    def stats(self):
        return {"cells": int(self.com.sum()), "dormant": int(self.dormant.sum()), "verified": int(self.verified.sum()),
                "rules_confirmed": int((self.rcom & (self.nr >= 3)).sum()), "links": int((self.links.tgt >= 0).sum()),
                "acts": dict(zip(ACTS, self.acts.tolist())),
                "concept_acts_FOLLOW_HOLD_LEARN_REPEL_RECRUIT": self.con_acts.tolist(),
                "rule_acts_FOLLOW_HOLD_LEARN_RECRUIT_APPLY": self.rule_acts.tolist(),
                "answers_chosen_by_rule_link_resonance": self.thought.tolist(), "thinking_overruled_best_resonance": self.overruled}
