# Superoptimizer prompt: THE STRUCTURE LAW v3 (a big jar on big data: no reseed storms, cells reseed only as outliers)

```text
TASK
Author THE STRUCTURE LAW v3 for the jar, in the same form as v1, v2 and the other laws: for ONE symbol cell at ONE
consolidation round, one byte of measured facts in, one act out. Branchless lanes, priority by lowest set bit
(EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that verifies: agreement with the
oracle on all 256 words, totality over all 2^32 inputs, that every act stays in range BY CONSTRUCTION (no free rung whose
value could leave the range), monotonicity of every gate and hazard you declare, every rule below, the flip test for
every bit you call inert, the act partition counts, and that no two rules demand different acts on any word.

WHAT THE JAR DID WITH v2 (why v3 is needed)
v2 (symbol cells hold m = 16 phases; a fact says its parts compose, by adding, to its whole; LOCK only when STALLED; a
locked cell blamed for a trapped partner REOPENS):
  a + b mod 97, half the table      100% on 5 of 5 fresh seeds, 0% wrong        backprop 89-92%
  the same from 20%                 100% on 5 of 5                              backprop 0%
  10-bit parity, half               98-100% on 4 of 5, 0% wrong                 backprop 88-91%
Then THE SCALING TEST: the same problems grown, with a FIXED amount of data per symbol (30 facts per symbol; 50 strings
per bit), so the share of the table falls as the problem grows (fresh seeds, backprop 60 s per run):
  mod 97 (31% of the table)       jar 100 / 100 / 100%           backprop 74-91%
  mod 997 (3%)                    jar 100 / 74 / 73%             backprop 0%
  mod 9,973 (0.3%)                jar 0% (abstained on all)      backprop 0%
  parity 10 bits (49%)            jar 99-100%                    backprop 56-62%
  parity 14 bits (4.3%)           jar 0% (abstained on all)      backprop ~50% (chance)
  parity 20 bits (0.1%)           jar 0% (abstained on all)      backprop ~50% (chance)
It never answered wrong at any size. It failed at the large sizes because of a RESEED STORM: at mod 9,973 about 397,000
reseeds in 1,000 rounds, ~4% of all cells EVERY round (parity 14 / 20: hundreds). In a big system each round improves
each cell only a little, so the body's STALLED (no new best gaining >= 0.001 within 5 rounds) called slowly improving
cells stalled, and v2 RESEEDS any free cell that neither fits nor agrees and is STALLED, which wipes out the progress it
had made with its partners; their partners then lose their footing too. v2's residual at mod 9,973 crept 0.915 -> 0.823
over 300 rounds while the storm kept tearing it down. At mod 997, REOPEN fired for the first time (~1,940 reopens, near
the limit of 2 per cell) and 3% of cells still never locked.
Two things must change.
(1) A cell that is slow LIKE ITS NEIGHBOURHOOD is not frustrated; the whole system is converging. Only a cell that is
    clearly WORSE than its partners (an OUTLIER) and has stopped improving should be reseeded.
(2) STALLED must be measured at the system's own pace, not on a fixed clock.
The user's claim to test: "a big jar scales more, so with big data it wins." The body therefore grows the jar with the
problem: more phases per cell (m = 16 / 64 / 256), so a large problem gets a larger jar.

THE BODY (continuous half; owns every number, decides nothing)
A SYMBOL CELL exists for every symbol seen in a fact. Each holds a POSITION of m phases (m is the jar's size: 16, 64 or
256, chosen with the problem's size), a LOCKED latch, its best mean residual and when it was reached, a reseed count and a
reopen count. Positions are stored as 32-bit floats (memory).
A FACT: PARTS compose to a WHOLE (a + b mod p = c: parts {a, b}, whole c; parity: parts {"bit i is x_i"}, whole "even" /
"odd"). Composition theta(P) = sum of the parts' phases (mod 2 pi); residual r = 1 - mean_k cos(theta(P)_k - theta(whole)_k).
n_f = the cells in fact f; a cell's n is the mean n_f over its facts. A cell's PARTNERS are the cells that share a fact
with it.
TARGET, CONSENSUS (circular mean of targets) and AGREEMENT (mean resultant length) as in v1-v2.
Margins grow with the cells in a fact: fit 0.05 n / 3, agreement 1 - 0.1 n / 3, landing 1 - 0.1 n / 3.
THE SYSTEM'S PACE: the jar records its global mean residual every round; W = the number of rounds its last 10% fall took
(the most recent stretch over which the global residual fell by 10% of its value), at least 5 and at most 200 (5 before
any such fall).
In a round the body measures the byte for every symbol cell, applies all acts at once, and does exactly:
  FOLLOW   nothing (an idle cell: a symbol in fewer than 2 facts never moves, never locks)
  HOLD     nothing changes
  MOVE     theta_s += (0.5 / n) * wrap(consensus - theta_s), per coordinate
  RESEED   theta_s = fresh random phases; its best restarts; reseed count += 1
  LOCK     LOCKED = 1
  REOPEN   LOCKED = 0; the position is KEPT; its best restarts; reopen count += 1
BLAME (as v2): for every TRAPPED cell (free, does not FIT, AGREEs, STALLED) the body names its LOCKED, unPROTECTED partner
with the highest own mean residual (ties: lowest index) reopened fewer than 2 times.
Rounds repeat until one changes nothing or 3,000 rounds pass.
ANSWERING (body, never a law act): an unseen combination is answered only when EVERY part is LOCKED: compose, and give
the closest whole if its mean cosine reaches the landing margin; otherwise abstain.

THE EIGHT MEASURED FACTS (bits), for one symbol cell at one round
  bit 0 ACTIVE     a symbol cell that takes part in at least 2 facts (v2's SYMBOL and INVOLVED in one: a symbol cell with
                   fewer than 2 facts is idle and is treated like any non-symbol dot)
  bit 1 OUTLIER    its mean residual is at least TWICE the median of its partners' mean residuals AND above its fit margin:
                   clearly worse than its neighbourhood, not merely slow with it
  bit 2 FITS       its facts' mean residual <= 0.05 n / 3
  bit 3 AGREE      its agreement >= 1 - 0.1 n / 3
  bit 4 BLAMED     LOCKED, unPROTECTED, reopened fewer than 2 times, and named as the partner most to blame for at least one
                   TRAPPED cell (always 0 on a free or PROTECTED cell)
  bit 5 STALLED    at the system's pace: its mean residual has not improved by at least 1% of its own value over the last W
                   rounds
  bit 6 LOCKED     the latch
  bit 7 PROTECTED  it belongs to an old, finished skill (the routing law)
Body facts: FITS => AGREE; FITS => ~OUTLIER (OUTLIER needs a residual above the fit margin); BLAMED => LOCKED & ~PROTECTED.
You may propose replacing up to two bits if you can argue they carry more information; every bit must stay measurable
from positions, residuals, partners, the global residual's history, counts, latches and ownership.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 MOVE, 3 RESEED, 4 LOCK, 5 REOPEN. Every act must stay in 0..5 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)   ("free" = ACTIVE & ~LOCKED & ~PROTECTED)
S1 Idle: ~ACTIVE -> FOLLOW on every word.
S2 Owned structure is absolute: ACTIVE & PROTECTED -> HOLD, whatever any other bit says.
S3 Release a trapped partner: ACTIVE & LOCKED & BLAMED & ~PROTECTED -> REOPEN.
S4 Structure is kept otherwise: ACTIVE & LOCKED & ~BLAMED & ~PROTECTED -> HOLD.
S5 Settle when it has stopped finding better: free & FITS & AGREE & STALLED -> LOCK.
S6 Refine while it still finds better: free & FITS & AGREE & ~STALLED -> MOVE.
S7 Unreachable but total: free & FITS & ~AGREE -> HOLD (never LOCK on it).
S8 Follow agreement: free & ~FITS & AGREE -> MOVE (a trapped cell's release comes from S3).
S9 NO STORM: free & ~FITS & ~AGREE & ~(STALLED & OUTLIER) -> MOVE. A cell that is slow like its neighbourhood, or still
   improving, keeps moving with its partners.
S10 Escape only as an outlier: free & ~FITS & ~AGREE & STALLED & OUTLIER -> RESEED.
S11 Safety, prove all: no LOCK without FITS & AGREE & STALLED; REOPEN only on LOCKED & BLAMED & ~PROTECTED; no act but HOLD
   on a PROTECTED cell; no act but HOLD or REOPEN on a LOCKED cell; RESEED only on a free cell that is STALLED AND an
   OUTLIER and neither FITS nor AGREEs; MOVE only on a free cell.
S12 Inert where stated: OUTLIER is ignored unless the cell is free, ~FITS, ~AGREE and STALLED (it can only turn MOVE into
   RESEED); BLAMED is ignored on a free or PROTECTED cell; FITS, AGREE, STALLED and OUTLIER are ignored on a LOCKED or
   PROTECTED cell; every fact but ACTIVE is ignored when ~ACTIVE. Prove each by the flip test.
S13 State your priority order and why; in particular why OUTLIER must join STALLED before a reseed (v2's storm: slow is not
   frustrated), why OUTLIER can never cause LOCK or REOPEN, and why PROTECTED stays above everything.

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this; FRESH seeds 40-42; the same data per
symbol as the scaling test: 30 facts per symbol, 50 strings per bit; backprop as in the scaling test)
T1 a + b mod 97 / 997 / 9,973 (31% / 3% / 0.3% of the table): >= 90% right and <= 2% wrong on every seed at 97 and 997,
   and >= 80% at 9,973 with the jar grown to m = 64. (v2: 100 / 73-100 / 0%; backprop 74-91 / 0 / 0%)
T2 parity 10 / 14 / 20 bits (49% / 4.3% / 0.1%): >= 90% right, <= 2% wrong at 10 and 14 bits; >= 80% at 20 bits with
   m = 64. (v2: 99-100 / 0 / 0%; backprop 56-62 / ~50 / ~50%)
T3 THE BIG JAR (the user's claim): at the largest sizes, m = 16 -> 64 -> 256 does not lose accuracy and gains where m = 16
   falls short; at every size the jar is at least as right as backprop given the same facts.
T4 No storm: at every size, fewer than 1% of cells reseed in any round, and fewer than 0.1% per round on average.
T5 No structure, no answer: random wholes lock <= 5% of cells and >= 95% of questions are abstained; a symbol never seen
   is always abstained. Wrong answers <= 2% in every test.
T6 Never forget: mod 97 learned, then mod 89 on new symbols: every protected position bit for bit unchanged.
T7 Cost: no gradients; time grows no faster than (facts x m); at most 1 GB of memory at the largest size; at most 1/10 of
   backprop's training multiply-adds wherever backprop reaches the same accuracy.
```
