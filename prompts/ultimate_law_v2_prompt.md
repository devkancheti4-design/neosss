# Superoptimizer prompt: THE ULTIMATE LAW v2 (credit per cell, absolute failure, a way out)

```text
TASK
Author THE ULTIMATE LAW v2 for the jar, in the same form as the other laws: for ONE committed concept
cell at the end of ONE episode, one byte of measured facts in, one act out. Branchless lanes, priority
by lowest set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main()
that verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below, the
flip test for every bit you call inert, the act partition counts, and that no two rules demand
different acts on any reachable word.

WHAT v1 DID IN REAL RUNS (why v2 is needed)
The Blind Sandbox Grid: one never-reset stream; a 20-number reading in, 1 of 4 actions out, a reward
back; the world changes without warning every 20,000 steps. Day 1 an 8x8 maze, Day 2 a 2-joint arm
to balance, Day 3 the arm with noisy and dead sensors, Day 4 the maze with reversed controls, Day 5
the normal maze again. Control: the maze alone, 80,000 steps. v1's self-check was CLEAN, and its
guarantees held in the runs:
  - no cell was changed by an episode it did not answer;
  - no VERIFIED cell was switched while VERIFIED;
  - no prototype moved.
But it failed K1-K6. Seed 0 / 1 (Q-learning beside it):
  Day 1 maze, first quarter  61% / 88% reached the goal (97-98%); last quarter 0% / 98% (100%)
  Day 2 arm                  44 / 45 steps balanced of 200 (85 / 40)
  Day 3 noisy arm            33 / 38 (27 / 26)
  Day 4 reversed maze        0% / 0% (100%)
  Day 5 maze again           0% / 0% (100%)
  control                    seed 0 collapsed to 0% and stayed there; seed 1 held 88-99%, but with
                             24.8 SWITCH + SHELVE acts per cell
Its own two proposals (STREAK only on R <= m - 1 s; a two-sided SHIFT) made it worse: Day 1 collapsed
on both seeds. Diagnosis: the faults are in v1's MEASUREMENTS, not in its ladder.
  (1) Episode-level credit. BETTER / WORSE judged the whole episode against the last 50, and every
      cell that answered got the same verdict. A correct cell was punished when the episode went badly
      for another reason; ~40% of episodes are WORSE by chance, so STREAKs switched good cells. The
      broken path made more episodes WORSE and set SHIFT, which switched every answering cell at once:
      a collapse.
  (2) No way out of total failure. When every episode times out at -200, R equals the baseline, so
      nothing is BETTER or WORSE and no act fires. Every reading still resonates, so the jar barely
      explores. Days 4-5 and the collapsed controls stayed at 0% for good.
  (3) WAKE never came. It needed a DROP of the stream's returns, and Day 5 paid the same -200 as Day 4.
      VERIFIED was not a latch: Day-1 cells lost it after later WORSE evaluations, and were then
      switched (seed 0: 3 of 4).
v2's measurements:
  - Blame is ABSOLUTE and LOCAL. A failure counts only when the episode really failed (a fall, or the
    step limit without the goal), and only for cells that answered near the end, where it failed.
  - Credit may be relative, but credit alone cannot change a cell's action.
  - Unproven knowledge is cheap to change on one failure. Proven knowledge is a latch: it needs a
    STREAK, and it is shelved, never overwritten.
  - A cell whose every action has failed is RELEASED, so the jar explores there.
  - A shelved cell WAKES when the cells now answering its readings keep failing.

THE BODY (continuous half; owns every number, decides nothing)
The world tells only how an episode ended: SUCCESS (the goal reached, or survival to the step limit in a
world that pays for staying alive) or FAILURE (a fall, or the step limit without the goal). Each cell
holds: prototype, action, credit count, failure count, its last 3 evaluations, the set of actions that
have failed at it since its last credit, a VERIFIED latch, a DORMANT latch, a protection flag.
During an episode, at every step, the winner among the committed, awake cells answers with its action
if it resonates with the reading (cosine >= rho); otherwise the jar explores (a random action) and keeps
(reading, action) as a candidate. A dormant cell notes every step at which it would have been the
resonating winner had it been awake. At the end of the episode the body measures the eight facts for
every committed cell and applies the law's act. Then, if the episode gave credit (below), each candidate
outside the last K = 20 moves before a FAILURE end that no awake cell resonates with is recruited,
latest first (the concept law's RECRUIT).
Acts:
  PASS       no change to prototype or action; the cell's counters update
  REINFORCE  credit count += 1; failed set cleared; the prototype moves toward the mean of the readings
             it answered at cosine >= 0.9 (close readings only)
  HOLD       nothing about the cell changes, counters included
  SWITCH     action := the next action not in its failed set; the failed set gains the old action
  SHELVE     DORMANT := 1; kept bit for bit; it stops answering
  WAKE       DORMANT := 0; it answers again, exactly as shelved
  RELEASE    the cell is emptied (uncommitted). Its readings now go unanswered, so the jar explores
             there and can recruit anew.
The VERIFIED latch is set when the credit count reaches 5 with at most 1 failure per 4 credits, and it
is never cleared.

THE EIGHT MEASURED FACTS (bits), for one committed cell at the end of one episode
  bit 0 ELIGIBLE   awake: it answered at least once this episode. Dormant: it would have been the
                   resonating winner at least once.
  bit 1 CREDIT     awake only: the episode ended in SUCCESS, or its return beat the previous 50 episodes'
                   mean by at least 0.5 of their standard deviation; AND at least one of the cell's moves
                   survives loop erasure (it was the last move made at its reading) and lies outside the
                   last K = 20 moves before a FAILURE end
  bit 2 FAILED     the episode ended in FAILURE, and the cell answered (dormant: would have answered)
                   within the last K = 20 moves before that end. For a dormant cell: anywhere in the
                   episode (the cells now answering its readings failed).
  bit 3 STREAK     this and the cell's previous 2 eligible evaluations were all FAILED
  bit 4 EXHAUSTED  awake and eligible only: every action has failed at this cell since its last credit
                   (its failed set holds all 4)
  bit 5 VERIFIED   the latch: proven knowledge
  bit 6 DORMANT    the cell is shelved
  bit 7 PROTECTED  something frozen reads this cell; it must never change
Body facts: CREDIT, FAILED, STREAK and EXHAUSTED each imply ELIGIBLE; STREAK => FAILED;
CREDIT and EXHAUSTED are 0 on a DORMANT cell; CREDIT and FAILED may BOTH hold (an episode that beat the
baseline and still ended in a fall, the cell answering both early and late).
You may propose replacing up to two bits if you can argue they carry more information.

OUTPUT
act 0 PASS, 1 REINFORCE, 2 HOLD, 3 SWITCH, 4 SHELVE, 5 WAKE, 6 RELEASE. Every act in 0..6 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
W1  Exact stability: PROTECTED -> HOLD on every word.
W2  A world returns: DORMANT & ELIGIBLE & FAILED & STREAK & ~PROTECTED -> WAKE (the cells now answering its
    readings have failed three episodes running; the proven cell gets its turn back).
W3  Shelved knowledge is kept: DORMANT & ~(ELIGIBLE & FAILED & STREAK) & ~PROTECTED -> HOLD.
W4  Proven cells change only through their own outcomes: ~ELIGIBLE & VERIFIED & ~DORMANT & ~PROTECTED -> HOLD.
W5  Not involved: ~ELIGIBLE & ~VERIFIED & ~DORMANT & ~PROTECTED -> PASS.
W6  Mixed evidence: ELIGIBLE & CREDIT & FAILED & ~DORMANT & ~PROTECTED -> PASS.
W7  Success: ELIGIBLE & CREDIT & ~FAILED & ~DORMANT & ~PROTECTED -> REINFORCE.
W8  Proven knowledge that keeps failing is shelved, never overwritten:
    ELIGIBLE & FAILED & ~CREDIT & STREAK & VERIFIED & ~DORMANT & ~PROTECTED -> SHELVE.
W9  One failure never touches proven knowledge:
    ELIGIBLE & FAILED & ~CREDIT & ~STREAK & VERIFIED & ~DORMANT & ~PROTECTED -> PASS.
W10 A dead end is released: ELIGIBLE & FAILED & ~CREDIT & EXHAUSTED & ~VERIFIED & ~DORMANT & ~PROTECTED -> RELEASE.
W11 Unproven knowledge is cheap: ELIGIBLE & FAILED & ~CREDIT & ~EXHAUSTED & ~VERIFIED & ~DORMANT & ~PROTECTED
    -> SWITCH (one real failure is enough).
W12 Rest -> PASS.
W13 Safety, prove all:
    - nothing changes on PROTECTED words;
    - a VERIFIED cell is never SWITCHed or RELEASEd;
    - no SWITCH, SHELVE or RELEASE without FAILED (no change without a real failure), and none
      with CREDIT;
    - no SHELVE and no WAKE without STREAK;
    - a DORMANT cell's only acts are HOLD and WAKE;
    - no REINFORCE without CREDIT, and none with FAILED;
    - a cell that did not answer is never changed.
W14 State your priority order and why: in particular W1 first, W2 over W3, W4 before W6-W11, W6 over
    W7-W11, and why proven and unproven knowledge need different evidence.

WHAT SUCCESS MEANS (fixed before any run; the same streams as v1: Days 1-5, seeds 0 and 1, and the control)
K1 Day 4, reversed controls: the last quarter reaches the goal >= 90% on both seeds (v1: 0%).
K2 Every world kept: every cell VERIFIED at the end of Day 1 has its prototype and action bit for bit
   unchanged at the start of Day 5, and the first quarter of Day 5 reaches the goal >= 90% (v1: 0%).
K3 Day 2, arm: the last quarter balances at least as long as Q-learning in the same run, on each seed.
K4 Day 3, noisy arm: the last quarter >= 35 steps on both seeds.
K5 Calm: on the control, once the maze is reached in 90% of a quarter-day's episodes it never falls
   below 80% in any later quarter, and SWITCH + SHELVE + RELEASE acts after that point < 2% of cells.
K6 Day 1 learning stays fast: the first quarter of Day 1 reaches the goal >= 95% (v1: 61% / 88%).
K7 Power: under 10 W on one core throughout.
```
