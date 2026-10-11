"""THE FULL JAR, version 2: a world identity that does not follow the jar's own path (2026-10-11).

Version 1 (full_jar.py, RESEARCH section 48) told worlds apart by the mean of an episode's first 10
readings. That changes whenever the jar's own path changes, so spurious worlds opened (8-14 for 5
real days). Version 2 keeps every law and every other part of version 1, and replaces only the
world identity:

  A WORLD IS WHAT ITS CELLS' RULES EXPLAIN. Every cell has a home world (the world current at its
  birth). At every step, for every known world k, the step (reading, push, next reading) is EXPLAINED
  by k when one of k's cells resonates with the reading (concept law) and, if that cell has a
  confirmed rule for the push (rule law, >= 3), the observed shift resonates with it (cos >= rho_r,
  or both are no-shift). fit_k(episode) = explained steps / steps. It does not depend on where the
  path goes, only on how the readings respond to pushes.
  CHANGE: after at least 30 episodes in the current world, its fit over the last 5 episodes falls
  3 standard errors AND at least 0.15 below its own previous fits (up to 50), or the robust outcome
  alarm of version 1 fires.
  RETURN: after at least 20 episodes in the current world, another world k explains the last 5
  episodes better than the current world (by 3 pooled standard errors and by at least 0.15) and
  within its own usual fit; the jar recalls k with no extra flight.
  (In the first smoke, 3-episode windows with no minimum stay and no effect size flapped between
  worlds every few episodes; these are the only changes to the identity. In the full-length development
  run on seed 0 the probe and the rule-fit recall then disagreed on the noisy arm days and the jar
  flipped worlds every episode or two; so after any switch the jar now stays 10 episodes.)
SECOND CHANGE, found while testing: the search's controller no longer acts (full_test.py passes
ctl_mode="off"). On 16 development seeds (10-25, the maze control) maze learning was 0.65 with the
controller acting for newborn cells (4 seeds never learned), 0.87 without it, and 0.59-0.67 for every
other way of letting it act. The dot and direction laws still search in imagination and the routing
law still claims each world's controller; that controller is held, not used.
  On a CHANGE the jar recalls the best such world, else it opens a new world. The memory law (MARK,
  TAKE, HOLD) and the routing law (CONSOLIDATE, CLAIM, KEEP) act exactly as in version 1. The
  outcome-alarm probe of version 1 (one episode flown as the world just left, every 20 episodes) is
  kept for worlds left by an outcome alarm, where the rules may not differ (calm air and crosswinds).
"""
import numpy as np

import full_jar as fj


class FullJar2(fj.FullJar):
    name = "full_jar_v2"
    SETTLE = 0                                  # chosen on development seeds 10-15 (see PREDICTIONS_full2.md)

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.home = np.full(self.cap, -1)
        self.fit_now = {}                 # world -> explained steps this episode
        self.fits = {}                    # world -> list of per-episode fits, every episode since it existed
        self.own = {}                     # world -> its fits during its own episodes
        self.left_by_alarm = None
        self.last = None
        self.n_steps = 0

    # the first world opens at once; there is no signature any more
    def _world_start(self, sig):
        return

    def _born(self, j, x, xn):
        super()._born(j, x, xn)
        if hasattr(self, "home"):
            self.home[j] = self.cur

    def act(self, s, explore=True):
        if self.cur < 0:
            self.worlds.append({"sig": -1, "theta": None, "record": None, "random_mean": None, "probe_base": None, "band": None})
            self.events.append((0, "new world", 0))
            self._memory(True, False, 0)
            self._enter(0, True)
            self.started = True
        self.started = True
        x = self.code(s).astype(np.float32)
        a = super().act(s, explore)
        self.last = (x, self.raw(s).astype(np.float64), a)
        return a

    def observe(self, s, a, r, s2, terminal):
        if self.last is not None:
            x, z, a0 = self.last
            self.last = None
            d = self.raw(s2).astype(np.float64) - z
            nd = np.linalg.norm(d)
            xn = x / (np.linalg.norm(x) + 1e-12)
            com = np.flatnonzero(self.com)
            self.n_steps += 1
            if len(com):
                sims = self.U[com] @ xn
                for k in range(len(self.worlds)):
                    mine = self.home[com] == k
                    if not mine.any():
                        continue
                    j = int(np.argmax(np.where(mine, sims, -np.inf)))
                    if sims[j] < self.rho:
                        continue
                    c = int(com[j])
                    ok = True
                    if self.rcom[c, a] and self.nr[c, a] >= 3:
                        Rc = self.R[c, a]
                        nR = np.linalg.norm(Rc)
                        ok = (nR < 1e-3 and nd < 1e-6) or (nR > 0 and nd > 0 and float(Rc @ d) / (nR * nd) >= self.rho_r)
                    if ok:
                        self.fit_now[k] = self.fit_now.get(k, 0) + 1
        super().observe(s, a, r, s2, terminal)

    def end_episode2(self, R, success):
        T = max(self.n_steps, 1)
        for k in range(len(self.worlds)):
            self.fits.setdefault(k, []).append(self.fit_now.get(k, 0) / T)
        self.fit_now, self.n_steps = {}, 0
        w = self.cur
        self.own.setdefault(w, []).append(self.fits[w][-1])
        super().end_episode2(R, success)
        self._decide()

    def _band(self, k):
        f = self.own.get(k, [])
        if len(f) < 10:
            return None
        f = np.array(f[-50:])
        return float(f.mean()), float(f.std() + 1e-3)

    def _decide(self):
        w = self.cur
        self.settle = getattr(self, "settle", 0) - 1
        if self.probe is None and self.settle > 0:      # after a switch the jar stays SETTLE episodes
            return
        if self.probe is not None:                        # an outcome-alarm probe was just flown
            k, back = self.probe
            self.probe = None
            r = self.returns[-1]
            mine = self.worlds[back]["probe_base"]
            if mine is not None and r > mine[0] + 3 * mine[1]:
                self.cur = back
                self._switch(k, "probe recalled")
                return
            self.cur = back
            self.search, self.controller, self.wreturns, self.credit_w, self.wsucc = self.saved
            return
        if self.trial is not None:
            self.trial = None
        W = 5
        recent = {k: float(np.mean(v[-W:])) for k, v in self.fits.items() if len(v) >= W}
        # RETURN: an older world explains the present better than the current one
        own_w = self.own.get(w, [])
        sd_w = float(np.std(own_w[-50:]) + 1e-3) if own_w else 1.0
        best, gain = None, 0.0
        for k in range(len(self.worlds)):
            b = self._band(k)
            if len(own_w) < 20 or k == w or b is None or k not in recent or w not in recent:
                continue
            within = recent[k] >= b[0] - 3 * b[1] / np.sqrt(W)
            beats = recent[k] - recent[w] > max(0.15, 3 * np.sqrt((b[1] ** 2 + sd_w ** 2) / 2) / np.sqrt(W))
            if within and beats and recent[k] - recent[w] > gain:
                best, gain = k, recent[k] - recent[w]
        if best is not None:
            self._switch(best, "recalled (rules fit)")
            return
        # CHANGE: the current world stops explaining, or the outcome alarm
        change = False
        if len(own_w) >= 30:
            prev = np.array(own_w[-55:-W])
            change = np.mean(own_w[-W:]) < prev.mean() - max(0.15, 3 * (prev.std() + 1e-3) / np.sqrt(W))
        why = "rules stopped fitting" if change else None
        alarm = False
        if not change and len(self.wreturns) >= 30:
            last, before = self.wreturns[-10:], self.wreturns[-110:-10]
            sl, sb = self.wsucc[-10:], self.wsucc[-110:-10]
            p = float(np.mean(sb))
            if p >= 0.5:
                alarm = sum(sl) < 10 * p - 3 * np.sqrt(10 * p * (1 - p) + 1e-9) - 1e-9
            else:
                mad = 1.4826 * float(np.median(np.abs(np.array(before) - np.median(before)))) + 1e-9
                alarm = np.median(last) < np.median(before) - 3 * 1.25 * mad / np.sqrt(10)
            why = "outcome alarm" if alarm else None
        if change or alarm:
            cands = []
            for k in range(len(self.worlds)):
                b = self._band(k)
                if k != w and b is not None and k in recent and recent[k] >= b[0] - 3 * b[1] / np.sqrt(W):
                    cands.append((recent[k], k))
            if cands:
                self._switch(max(cands)[1], f"{why}; recalled")
            else:
                self._consolidate()
                self.marks += 1
                self.events.append((len(self.returns), why, w))
                self.left_by_alarm = w if alarm else None
                self._new_world(-1)
                self.settle = self.SETTLE
            return
        # the outcome-alarm probe: fly one episode as the world left by an alarm, every 20 episodes
        lb = self.left_by_alarm
        if lb is not None and lb != w and len(self.wreturns) >= 20 and len(self.wreturns) % 20 == 0:
            last = self.wreturns[-10:]
            self.worlds[w]["probe_base"] = (float(np.mean(last)), float(np.std(last) + 1e-9) / np.sqrt(10))
            self.saved = (self.search, self.controller, self.wreturns, self.credit_w, self.wsucc)
            self.probe = (lb, w)
            self.cur = lb
            th = self.worlds[lb]["theta"]
            self.controller = th.clone() if th is not None else self.controller

    def _switch(self, k, why):
        w = self.cur
        self.marks += 1
        self.recalls += 1
        self.events.append((len(self.returns), why, k))
        self._consolidate()
        self._memory(True, False, k)
        self.left_by_alarm = w if "alarm" in why else self.left_by_alarm
        self._enter(k, False)
        self.settle = self.SETTLE
