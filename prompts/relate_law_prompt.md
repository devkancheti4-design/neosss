# Superoptimizer prompt: THE RELATE LAW (generalization step 2: relations between concepts)

```text
TASK
Author THE RELATE LAW for the jar, in the same form as the dot, direction, memory, routing and
concept laws: for ONE link slot of ONE concept cell at the END of one window (an episode), one
byte of measured facts in, one act out. Branchless lanes, priority by lowest set bit
(EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that
verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, that every
act stays in range WITHOUT relying on an unreachable rung, monotonicity of every gate and hazard
you declare, every rule below, the flip test for every bit you call inert, and prints the act
partition counts.

PURPOSE
The concept law gives the jar concepts (cells that recognize). This law lets concepts RELATE:
a cell learns which other concepts reliably come with it or after it, using a few sparse links,
so the jar can answer "what goes with this?", complete a memory from a partial cue, and follow
chains (A -> B -> C). Complexity must come from many simple cells, never from runaway links.

THE BODY (continuous half; owns every number, decides nothing)
Each committed concept cell i has L = 8 link slots; slot k holds (target j, strength w in [0,1])
or is empty. A window is one episode (for example: a key, then its value). A cell is ACTIVE in
the window if it won (concept law WIN) for any input in it. Links are directed: i -> j means
j was active together with or after i in the window. At the end of each window the body
measures the byte for every slot of every committed cell, applies the act, and does exactly:
  HOLD        nothing changes
  STRENGTHEN  w += 0.3 * (1 - w)
  WEAKEN      w -= 0.3 * w
  FORM        slot takes the candidate partner j with w = 0.3
  REPLACE     slot drops its old target and takes the candidate partner j with w = 0.3
  PRUNE       slot becomes empty
To use relations: a cue activates its concept i; the answer is the target of i's strongest
link (chains: repeat from that target).

THE EIGHT MEASURED FACTS (bits, per slot)
  bit 0 LINKED     the slot holds a link
  bit 1 PRE        this cell was ACTIVE in the window
  bit 2 POST       the slot's target was active with or after this cell in the window
                   (always 0 for an empty slot)
  bit 3 CANDIDATE  some concept was active with or after this cell, this cell has no link to it,
                   and THIS slot is the one designated to take it: the lowest empty slot, or if
                   the cell is full, its weakest slot (ties: lowest index). At most one per cell.
  bit 4 FULL       every slot of this cell holds a link
  bit 5 STRONG     w >= 0.8 (a consolidated relation)
  bit 6 PROTECT    the slot belongs to an old, finished skill (routing-law ownership)
  bit 7 STALE      the link has not been used (PRE & POST) for 50 windows
You may propose replacing up to two bits if you can argue they carry more information; every
bit must stay measurable from activity, link strengths, slot occupancy and counters only.

OUTPUT
act 0 HOLD, 1 STRENGTHEN, 2 WEAKEN, 3 FORM, 4 REPLACE, 5 PRUNE, 6 RESERVED (returning 6, or any
value outside 0..5, is a violation; acts must stay in range by construction, not because a rung
is unreachable).

RULES THE LAW MUST DISCHARGE (by construction, not by test)
R1 Protection: PROTECT -> HOLD on every word. Old skills' relations can never change.
R2 Hebb: LINKED & PRE & POST -> STRENGTHEN (fire together, wire together).
R3 Miss: LINKED & PRE & ~POST & ~STRONG -> WEAKEN (the cell fired, its partner did not come).
R4 Consolidation: a STRONG link is never weakened by a single miss (LINKED & PRE & ~POST &
   STRONG -> HOLD); it can only fade through R7.
R5 Form: ~LINKED & CANDIDATE & PRE -> FORM.
R6 Replace: LINKED & CANDIDATE & FULL & PRE & ~STRONG & ~POST -> REPLACE (the weakest link
   gives way to a new partner, unless it is consolidated or was just used).
R7 Fade: LINKED & STALE & ~PRE: ~STRONG -> PRUNE; STRONG -> WEAKEN (strong links fade slowly,
   weak unused links disappear).
R8 Rest: every other word is HOLD. In particular an inactive cell's non-stale links never change,
   and an empty slot that is not the candidate stays empty.
R9 Bounded by construction: at most one FORM or REPLACE per cell per window (CANDIDATE is
   unique), strengths stay in [0,1] (the body's updates), at most L links per cell.
R10 State your priority order and why, where two rules could both apply (for example R2 vs R6,
   R3 vs R6, R7 vs R1), and which wins.

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this)
T1 Key -> value: 1,000 random (key, value) word pairs, each shown 3 times as a window
   (key, then value). Query every key: at least 90% return the right value (chance 0.1%;
   the jar without relations scored 31.8% even with 4 pairs).
T2 Partial cue: MNIST with concept cells for top halves and for bottom halves, linked by
   co-occurrence in the same image. Cue with only the top half of an unseen test image; the
   completed image (top half + the linked bottom-half prototype) is recognized as the right digit
   by a fixed classifier at least 85% of the time, and its bottom-half pixel error is lower than
   filling in the average bottom half.
T3 Chains: 200 chains A -> B -> C -> D, trained only as separate pairs (A,B), (B,C), (C,D), never
   A with C or D. From A: 2 hops reach C at least 90%, 3 hops reach D at least 80%.
T4 No forgetting: learn 500 pairs, mark their links PROTECT, learn 500 new pairs; the first 500
   still at least their earlier accuracy.
```
