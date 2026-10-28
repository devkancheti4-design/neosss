"""THE JAR AGENT v1 for ARC-AGI-3 (one file; spliced into the Kaggle notebook by scripts/build_notebook.py).

The jar plays by what it knows exactly and explores only what it does not know:
  - EXACT MEMORY. Every distinct screen is a cell; every move tried is a fact "(screen, move) -> screen", kept in
    the recall jar (THE RELATE LAW; memrecall, Apache-2.0). Nothing is ever forgotten across deaths, resets and
    levels, so the jar never repeats a move it has already tried from the same screen.
  - ABSTAIN FROM THE KNOWN-USELESS. A move that changed nothing is never tried again on that screen; a move that
    ended the game is never taken again.
  - RULES ACROSS LEVELS. Per game, the jar counts which kinds of moves (a direction, or a click on a given colour)
    changed the screen; later screens and later levels try the moves that worked first.
  - CHAINS. When the current screen has nothing left to try, the jar follows remembered facts (a chain of moves,
    breadth first) to the nearest screen that still has untried moves, preferring the highest level reached.
  - WIDER WHEN STUCK. When every object on every reachable screen has been tried, the jar widens its clicks to a
    grid over the whole screen (every 8, then 4, then 2 pixels); when even that is exhausted it wanders among the
    moves that did something (hidden state), resetting now and then. It never stops before its budget.
  - CLOCKS IGNORED. A straight line (row or column) whose pixels change on small steps again and again is a clock
    (a step counter or energy bar), and pixels that change on most steps whatever the move are counters; both are
    left out of the screen's identity, so a ticking clock does not make every screen look new.
Contract: subclass agents.agent.Agent, class MyAgent, is_done() and choose_action().
"""
from __future__ import annotations

import json
import random
import time
from collections import deque
from typing import Any

import numpy as np
from arcengine import FrameData, GameAction, GameState

from agents.agent import Agent

# ---------------------------------------------------------------------------------------------------------------
# THE RELATE LAW (exact port of relate_act() in memrecall/law/relate.c; equal to the compiled C on all 256 bytes)
HOLD, STRENGTHEN, WEAKEN, FORM, REPLACE, PRUNE = range(6)


def relate_act(x):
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


REL = np.array([relate_act(x) for x in range(256)], np.int64)
L_SLOTS, FADE = 8, 50


class RecallJar:
    """The recall jar (memrecall 0.1.0, trimmed): items are cells, a fact is a window (key, then value), and the
    relate law picks every link slot's act; recall follows the key's strongest link, or abstains."""

    def __init__(self, capacity=1024, fade=FADE):
        self.fade = fade
        self.items, self.index = [], {}
        self.tgt = np.full((capacity, L_SLOTS), -1, np.int64)
        self.w = np.zeros((capacity, L_SLOTS), np.float32)
        self.protected = np.zeros((capacity, L_SLOTS), bool)
        self.unused = np.zeros((capacity, L_SLOTS), np.int64)
        self.stale = set()

    def cell(self, item, create=False):
        c = json.dumps(item, sort_keys=True, separators=(",", ":"))
        i = self.index.get(c)
        if i is None and create:
            i = len(self.items)
            if i == len(self.tgt):
                n = len(self.tgt)
                self.tgt = np.concatenate([self.tgt, np.full((n, L_SLOTS), -1, np.int64)])
                self.w = np.concatenate([self.w, np.zeros((n, L_SLOTS), np.float32)])
                self.protected = np.concatenate([self.protected, np.zeros((n, L_SLOTS), bool)])
                self.unused = np.concatenate([self.unused, np.zeros((n, L_SLOTS), np.int64)])
            self.items.append(c)
            self.index[c] = i
        return i

    def window(self, seq):
        first = {}
        for t, c in enumerate(seq):
            first.setdefault(c, t)
        rows = np.array(sorted(set(first) | self.stale), np.int64)
        n = len(rows)
        tgt, w, unused = self.tgt[rows], self.w[rows], self.unused[rows]
        linked = tgt >= 0
        pre = np.array([int(i) in first for i in rows], bool)
        post = np.zeros((n, L_SLOTS), bool)
        cand = np.zeros((n, L_SLOTS), bool)
        cand_t = np.full(n, -1, np.int64)
        for r in np.flatnonzero(pre):
            i = int(rows[r])
            partners = [c for c in seq[first[i]:] if c != i]
            pset, mine = set(partners), tgt[r].tolist()
            post[r] = np.array([m in pset for m in mine]) & linked[r]
            new = [j for j in partners if j not in mine]
            if new:
                empty = np.flatnonzero(~linked[r])
                k = int(empty[0]) if len(empty) else int(np.argmin(w[r]))
                cand[r, k], cand_t[r] = True, new[0]
        full = np.broadcast_to(linked.all(1, keepdims=True), (n, L_SLOTS))
        b = lambda a: a.astype(np.int64)
        bits = (b(linked) | (b(pre)[:, None] << 1) | (b(post) << 2) | (b(cand) << 3) | (b(full) << 4)
                | (b(w >= 0.8) << 5) | (b(self.protected[rows]) << 6) | (b(unused >= self.fade) << 7))
        act = REL[bits]
        used = pre[:, None] & post
        unused = np.where(used, 0, unused + pre[:, None])
        s = act == STRENGTHEN
        w = np.where(s, w + 0.3 * (1 - w), w)
        s = act == WEAKEN
        w = np.where(s, w - 0.3 * w, w)
        s = (act == FORM) | (act == REPLACE)
        tgt = np.where(s, cand_t[:, None], tgt)
        w = np.where(s, np.float32(0.3), w)
        unused = np.where(s, 0, unused)
        s = act == PRUNE
        tgt = np.where(s, -1, tgt)
        w = np.where(s, np.float32(0.0), w)
        self.tgt[rows], self.w[rows], self.unused[rows] = tgt, w, unused
        st = ((tgt >= 0) & (unused >= self.fade) & ~self.protected[rows]).any(1)
        for i, f in zip(rows.tolist(), st.tolist()):
            (self.stale.add if f else self.stale.discard)(i)

    def put(self, key, value):
        self.window([self.cell(key, True), self.cell(value, True)])

    def get(self, key, default=None):
        i = self.cell(key)
        if i is None:
            return default
        t = self.tgt[i]
        lk = t >= 0
        if not lk.any():
            return default
        return json.loads(self.items[int(t[int(np.argmax(np.where(lk, self.w[i], -1.0)))])])


# ---------------------------------------------------------------------------------------------------------------
# Seeing: objects on the screen (4-connected same-colour regions), for clicks
def components(g):
    """Connected same-colour regions of a 64x64 grid: list of (colour, size, (x, y) pixel nearest the centre)."""
    H, W = g.shape
    lab = -np.ones((H, W), np.int32)
    out = []
    flat = g.tolist()
    for y0 in range(H):
        for x0 in range(W):
            if lab[y0, x0] >= 0:
                continue
            c = flat[y0][x0]
            k = len(out)
            stack = [(y0, x0)]
            lab[y0, x0] = k
            pix = []
            while stack:
                y, x = stack.pop()
                pix.append((y, x))
                for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= yy < H and 0 <= xx < W and lab[yy, xx] < 0 and flat[yy][xx] == c:
                        lab[yy, xx] = k
                        stack.append((yy, xx))
            P = np.array(pix)
            cy, cx = P.mean(0)
            j = int(((P[:, 0] - cy) ** 2 + (P[:, 1] - cx) ** 2).argmin())
            out.append((int(c), len(pix), (int(P[j, 1]), int(P[j, 0]))))
    return out


SIMPLE = {1: GameAction.ACTION1, 2: GameAction.ACTION2, 3: GameAction.ACTION3, 4: GameAction.ACTION4,
          5: GameAction.ACTION5, 7: GameAction.ACTION7}
MAX_CLICKS = 128          # click candidates per screen (one per object)
SMALL_STEP = 4            # a step that changed at most this many pixels shows only the clock
GRID_TIERS = {1: 8, 2: 4, 3: 2}                             # widening: click every k pixels
WANDER_STEPS = 300        # random steps among effective moves before a RESET, once everything is tried
TIME_LIMIT = 7.5 * 3600   # stop every game this long after the first game started (Kaggle allows 9 h)
T0 = time.time()
VOLATILE_AFTER = 30       # steps before a pixel can be judged a counter
VOLATILE_FRAC = 0.5       # a pixel that changed on more than half the steps is a counter


class MyAgent(Agent):
    """THE JAR AGENT v1."""

    MAX_ACTIONS = 15000

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.jar = RecallJar()            # exact facts: [screen, move] -> screen
        self.tried = {}                   # screen -> {move: outcome}  ("same", "new", "dead", "level")
        self.level_of = {}                # screen -> levels completed when it was seen
        self.cands = {}                   # screen -> candidate moves, best first
        self.kind_of = {}                 # (screen, move) -> kind of the move, for the rule counts
        self.rule = {}                    # kind -> [times tried, times the screen changed]
        self.reset_to = {}                # level -> screen a RESET led to
        self.prev = None                  # (screen, move, grid) of the last move taken
        self.grid_prev = None
        self.change_count = None
        self.steps_seen = 0
        self.mask = None                  # counter pixels (left out of a screen's identity)
        self.clock_rows, self.clock_cols = {}, {}   # line -> {position along it: small steps that changed it}
        self.plan = deque()
        self.exhausted = False
        self.avail_of = {}                # screen -> available actions
        self.tier = {}                    # level -> widening tier (0 = objects only)
        self.wander = 0
        self.rng = random.Random(hash(self.game_id) & 0xFFFF)

    @property
    def name(self) -> str:
        return f"{super().name}.jar1"

    # ---- screens
    def screen(self, grid):
        g = grid.copy()
        if self.mask is not None:
            g[self.mask] = -1
        return str(hash(g.tobytes()))

    def candidates(self, s, grid, avail):
        if s in self.cands:
            return self.cands[s]
        moves = []
        for a in avail:
            if a in SIMPLE and a != 7:
                moves.append((f"A{a}", f"A{a}"))
        if 6 in avail:
            g = grid.copy()
            if self.mask is not None:
                g[self.mask] = -2
            comps = [c for c in components(g) if c[0] >= 0]
            by_colour = {}
            for c in comps:
                by_colour[c[0]] = by_colour.get(c[0], 0) + 1
            big = max((c[1] for c in comps), default=0)
            # objects first (not the background, not single pixels), colours that worked before first, rare colours first
            comps.sort(key=lambda c: (c[1] == big or c[1] == 1 or c[1] > 1000, -self.worth(f"click{c[0]}"),
                                      by_colour[c[0]], c[1]))
            for colour, size, (x, y) in comps[:MAX_CLICKS]:
                moves.append((f"C{x},{y}", f"click{colour}"))
        if 7 in avail and not moves:
            moves.append(("A7", "A7"))
        self.cands[s] = moves
        for m, kind in moves:
            self.kind_of[(s, m)] = kind
        return moves

    def worth(self, kind):
        t, c = self.rule.get(kind, (0, 0))
        return (c + 1) / (t + 2)                                     # rule memory: moves of this kind that worked

    # ---- learning from what happened
    def learn(self, frame, grid):
        if self.prev is None:
            return
        s0, m, g0 = self.prev
        self.prev = None
        if m == "RESET":
            return
        if frame.state is GameState.GAME_OVER:
            outcome, s1 = "dead", None
        else:
            s1 = self.screen(grid)
            if frame.levels_completed > self.level_of.get(s0, 0):
                outcome = "level"
            elif s1 == s0:
                outcome = "same"
            else:
                outcome = "new"
        self.tried.setdefault(s0, {})[m] = outcome
        if s1 is not None and outcome != "same":
            self.jar.put([s0, m], s1)                                 # the fact, kept exactly
        kind = self.kind_of.get((s0, m))
        if kind is not None:
            r = self.rule.setdefault(kind, [0, 0])
            r[0] += 1
            r[1] += outcome in ("new", "level")
        if g0 is not None and grid is not None and g0.shape == grid.shape:
            if self.change_count is None:
                self.change_count = np.zeros(grid.shape, np.int32)
            d = g0 != grid
            self.change_count += d
            self.steps_seen += 1
            n = int(d.sum())
            if 0 < n <= SMALL_STEP:                                    # a small step: what changed may be the clock
                for y, x in zip(*np.nonzero(d)):
                    self.clock_rows.setdefault(int(y), {}).setdefault(int(x), set()).add(self.steps_seen)
                    self.clock_cols.setdefault(int(x), {}).setdefault(int(y), set()).add(self.steps_seen)

    def update_mask(self):
        if self.change_count is None:
            return
        new = np.zeros(self.change_count.shape, bool)
        clock = lambda pos: len(pos) >= 3 and len(set().union(*pos.values())) >= 2
        for y, pos in self.clock_rows.items():          # a line ticking along: 3+ positions over 2+ small steps
            if clock(pos):
                new[y, :] = True
        for x, pos in self.clock_cols.items():
            if clock(pos):
                new[:, x] = True
        if self.steps_seen >= VOLATILE_AFTER:
            new |= self.change_count > VOLATILE_FRAC * self.steps_seen
        if self.mask is None or (new & ~self.mask).any():
            self.mask = new if self.mask is None else (self.mask | new)
            self.forget_identities()

    def forget_identities(self):
        """The counter mask grew: screens are named anew. Facts and screens restart; the rule counts are kept."""
        self.jar = RecallJar()
        self.tried, self.level_of, self.cands, self.kind_of = {}, {}, {}, {}
        self.reset_to, self.plan = {}, deque()

    # ---- chains: the nearest remembered screen with untried moves
    def untried(self, s):
        done = self.tried.get(s, {})
        out = [(m, k) for m, k in self.cands.get(s, []) if m not in done]
        tier = self.tier.get(self.level_of.get(s, 0), 0)
        if tier and 6 in self.avail_of.get(s, ()):
            for t in range(1, tier + 1):
                k = GRID_TIERS[t]
                for y in range(k // 2, 64, k):
                    for x in range(k // 2, 64, k):
                        m = f"C{x},{y}"
                        if m not in done:
                            out.append((m, "grid"))
        return out

    def route(self, start):
        top = max(self.level_of.values(), default=0)
        prev = {start: None}
        q = deque([start])
        found = []
        while q:
            s = q.popleft()
            if s != start and self.untried(s):
                found.append(s)
                if self.level_of.get(s, 0) >= top:
                    break
            for m, out in self.tried.get(s, {}).items():
                if out in ("new", "level"):
                    t = self.jar.get([s, m])
                    if t is not None and t not in prev and t in self.cands:
                        prev[t] = (s, m)
                        q.append(t)
        if not found:
            return None
        best = max(found, key=lambda s: self.level_of.get(s, 0))
        path = []
        while prev[best] is not None:
            s, m = prev[best]
            path.append((s, m))
            best = s
        return deque(reversed(path))

    # ---- the agent contract
    def is_done(self, frames: list[FrameData], latest_frame: FrameData) -> bool:
        return latest_frame.state is GameState.WIN or self.exhausted or time.time() - T0 > TIME_LIMIT

    def choose_action(self, frames: list[FrameData], latest_frame: FrameData) -> GameAction:
        f = latest_frame
        grid = np.array(f.frame[-1], np.int16) if f.frame else None
        self.learn(f, grid)
        if grid is not None:
            self.update_mask()
        if f.state in (GameState.NOT_PLAYED, GameState.GAME_OVER) or grid is None:
            return self.take("RESET", None, None, grid)

        s = self.screen(grid)
        self.level_of.setdefault(s, f.levels_completed)
        avail = [int(a) for a in (f.available_actions or [])] or [1, 2, 3, 4, 5, 6]
        self.avail_of[s] = avail
        self.candidates(s, grid, avail)
        if self.prev_was_reset:
            self.reset_to[f.levels_completed] = s
            self.prev_was_reset = False

        if self.plan and self.plan[0][0] == s:                     # follow a chain of remembered moves
            _, m = self.plan.popleft()
            return self.take(m, s, grid, grid)
        self.plan = deque()
        todo = self.untried(s)
        if todo:
            m, _ = max(todo, key=lambda mk: self.worth(mk[1]))
            return self.take(m, s, grid, grid)
        path = self.route(s)
        if path:
            self.plan = path
            _, m = self.plan.popleft()
            return self.take(m, s, grid, grid)
        # (never two RESETs in a row: a RESET at a level's start restarts the whole game)
        if not self.last_was_reset and getattr(self, "reset_tried_from", None) != s:
            self.reset_tried_from = s                               # back to the level start, then look again
            return self.take("RESET", None, None, grid)
        lvl = f.levels_completed
        if self.tier.get(lvl, 0) < max(GRID_TIERS) and 6 in avail:  # widen the clicks, then look again
            self.tier[lvl] = self.tier.get(lvl, 0) + 1
            return self.choose_action(frames, latest_frame)
        self.wander += 1                                            # everything known is tried: wander
        if self.wander % WANDER_STEPS == 0 and not self.last_was_reset:
            return self.take("RESET", None, None, grid)
        moves = self.cands.get(s, [])
        good = [m for m, _ in moves if self.tried.get(s, {}).get(m) in ("new", "level")] or [m for m, _ in moves]
        if not good:
            good = [f"A{a}" for a in avail if a in SIMPLE] or ["C32,32"]
        return self.take(self.rng.choice(good), s, grid, grid)

    prev_was_reset = False
    last_was_reset = False

    def take(self, m, s, g0, grid):
        self.last_was_reset = m == "RESET"
        if m == "RESET":
            self.prev = None
            self.prev_was_reset = True
            self.plan = deque()
            return GameAction.RESET
        self.prev = (s, m, g0)
        if m.startswith("A"):
            a = SIMPLE[int(m[1:])]
            a.reasoning = {"jar": m}
            return a
        x, y = (int(v) for v in m[1:].split(","))
        a = GameAction.ACTION6
        a.set_data({"x": x, "y": y})
        a.reasoning = {"jar": m}
        return a
