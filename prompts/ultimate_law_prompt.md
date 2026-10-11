# Superoptimizer prompt: THE ULTIMATE LAW (learn from outcomes, adapt fast, keep every world)

```text
TASK
Author THE ULTIMATE LAW for the jar, in the same form as the other laws: for ONE concept cell at the
end of ONE episode, one byte of measured facts in, one act out. Branchless lanes, priority by lowest
set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that
verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below, the
flip test for every bit you call inert, the act partition counts, and that no two rules demand
different acts on any reachable word.

WHAT THE JAR DID IN REAL RUNS (why this law is needed)
The Blind Sandbox Grid: one never-reset stream, a 20-number sensor reading in, 1 of 4 actions out, a
reward back; the world changes without warning every 20,000 steps: Day 1 an 8x8 maze (shortest path
14), Day 2 balancing a 2-joint arm, Day 3 the arm with sensor noise and dead inputs, Day 4 the maze with
reversed controls. The jar had NO law for outcomes: it kept the moves of episodes that beat the mean of
the previous 20 (taught to the concept law: reading -> action) and nothing else. Seeds 0 / 1, last
quarter of each day:
  Day 1 maze      jar 100% / 99% at 18 / 56 steps (fast: 97-99% already in the first quarter)
                  tabular Q-learning 100% at 16
  Day 2 arm       jar 38 / 29 steps balanced of 200 (random 28, Q-learning 57 / 46)
  Day 3 noisy arm jar 33 / 34 (random 26, Q-learning 28)
  Day 4 reversed  jar 0% / 0%  (Q-learning 100% at 16)
  Day 1 kept?     greedy maze probe after Day 3: the jar lost it on one seed (0%); Q-learning kept it
  power           jar 6.0 W on one core (under the 10 W budget), ~5x the energy per step of Q-learning
Diagnosis.
  (1) No learning from failure. Under reversed controls every episode fails, so nothing is ever
      taught; the old cells keep answering the old, now wrong, actions and never change. Even RELABEL
      (the variant jar) is never reached, because it acts only on taught moves.
  (2) No exploration where knowledge has gone bad. Every reading still resonates with a Day-1 cell,
      so the jar keeps following it and explores only on its 10% random steps.
  (3) Worlds overwrite each other. Arm readings resonate with maze cells (the worlds share the sensor
      slots), and teaching moves the maze cells' prototypes toward arm readings, so the maze is lost.
  (4) The old trade-off. RELABEL v1 was fast on a real flip but jumpy under noise; v2 was calm but
      slow. A single bad outcome must not change a cell, but a real change of the world must change
      it at once.
This law should fix all four: learn from success AND failure; change a cell fast when the world has
really changed and only on persistent evidence otherwise; never overwrite proven knowledge (shelve it
and wake it when its world returns); and leave a proven cell untouched by readings it did not answer.

THE BODY (continuous half; owns every number, decides nothing)
Each concept cell holds: prototype, action (its label), success count, its last 3 evaluations as an
answering cell (better / worse / neither), the set of actions it has failed with since its last
success, a DORMANT latch, and a protection flag.
During an episode, at every step, the winner among the committed, non-dormant cells answers with its
action if it resonates with the reading (cosine >= rho); if none resonates, the jar explores (a random
action) and remembers (reading, action) as a candidate. Each cell records the readings it answered.
At the end of the episode the body scores the return R against a BASELINE (the mean m and standard
deviation s of the previous 50 episodes' returns), measures the eight facts for every committed cell,
and applies the law's act to that cell. Then, if the episode was BETTER, each candidate (reading,
action) that no cell resonates with is recruited as a new cell (the concept law's RECRUIT).
Acts:
  PASS       no change to prototype or action; the cell's counters (its last 3 evaluations, the failed
             set) are updated
  REINFORCE  success count += 1; failed set cleared; the prototype moves toward the mean of the
             readings it answered at cosine >= 0.9 (close readings only; others only count)
  HOLD       nothing about the cell changes, counters included
  SWITCH     action := the next action (cyclic) not in its failed set; the failed set gains the old
             action; its last 3 evaluations are cleared; prototype kept
  SHELVE     DORMANT := 1. The cell is kept bit for bit and stops answering, so the jar explores
             where it was.
  WAKE       DORMANT := 0; the cell answers again (prototype and action exactly as they were shelved)

THE EIGHT MEASURED FACTS (bits), for one committed cell at the end of one episode
  bit 0 ELIGIBLE   the cell answered at least once in this episode; for a DORMANT cell: it would have
                   answered (it was the resonating winner) at least once had it not been dormant
  bit 1 BETTER     R > m and R >= m + 0.25 s (this episode went better than usual)
  bit 2 WORSE      R < m and R <= m - 0.25 s (this episode went worse than usual)
  bit 3 STREAK     this cell's last 3 evaluations as an eligible cell, this one included, were all
                   WORSE (persistent failure, not one bad episode)
  bit 4 VERIFIED   success count >= 5 and at most one WORSE evaluation per 4 BETTER (proven knowledge)
  bit 5 SHIFT      the world has changed: the mean return of the last 10 episodes is below the mean of
                   the previous 100 by more than 3 standard errors (a drop of the whole stream, not of
                   one episode); it stays set while that holds
  bit 6 DORMANT    the cell is shelved
  bit 7 PROTECTED  something frozen reads this cell; it must never change
Body facts: BETTER and WORSE are exclusive; STREAK => WORSE & ELIGIBLE; a DORMANT cell answered
nothing (its ELIGIBLE is the "would have answered" fact above).
You may propose replacing up to two bits if you can argue they carry more information (for example a
fact that tells a cell's own world from another world's readings).

OUTPUT
act 0 PASS, 1 REINFORCE, 2 HOLD, 3 SWITCH, 4 SHELVE, 5 WAKE. Every act in 0..5 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
U1 Exact stability: PROTECTED -> HOLD on every word.
U2 A world returns: DORMANT & ELIGIBLE & SHIFT & ~PROTECTED -> WAKE.
U3 Shelved knowledge is kept: DORMANT & ~(ELIGIBLE & SHIFT) & ~PROTECTED -> HOLD.
U4 Proven cells change only through their own outcomes: ~ELIGIBLE & VERIFIED & ~DORMANT & ~PROTECTED
   -> HOLD (readings it did not answer, such as another world's, never touch it).
U5 Not involved: ~ELIGIBLE & ~VERIFIED & ~DORMANT & ~PROTECTED -> PASS.
U6 Success: ELIGIBLE & BETTER & ~DORMANT & ~PROTECTED -> REINFORCE.
U7 Proven knowledge that fails is shelved, never overwritten:
   ELIGIBLE & WORSE & (STREAK | SHIFT) & VERIFIED & ~DORMANT & ~PROTECTED -> SHELVE.
U8 Unproven knowledge that fails is changed:
   ELIGIBLE & WORSE & (STREAK | SHIFT) & ~VERIFIED & ~DORMANT & ~PROTECTED -> SWITCH.
U9 Rest -> PASS (in particular one WORSE episode with no STREAK and no SHIFT: noise never changes a cell).
U10 Safety, prove all: nothing changes on PROTECTED words; a VERIFIED cell is never SWITCHed; no
   SWITCH or SHELVE without WORSE and (STREAK or SHIFT); no WAKE without SHIFT and ELIGIBLE; a DORMANT
   cell's only possible act other than HOLD is WAKE; no REINFORCE without ELIGIBLE and BETTER.
U11 State your priority order and why (in particular U1 first, U2 over U3, U4 before U6-U8, and why a
   SHIFT may replace the STREAK: fast on a real change of the world, calm under noise).

WHAT SUCCESS MEANS (fixed before any run; the same Blind Sandbox stream, seeds 0 and 1, plus two
additions stated now: a Day 5 = the normal Day 1 maze again, and a control stream of the Day 1 maze
alone for 80,000 steps)
K1 Day 4, reversed controls: the last quarter reaches the goal >= 90% on both seeds (now 0%).
K2 Every world kept: every cell VERIFIED at the end of Day 1 has its prototype and action bit for bit
   unchanged at the start of Day 5, and the first quarter of Day 5 reaches the goal >= 90% (its
   knowledge wakes, it is not relearned); reported beside Q-learning on Day 5.
K3 Day 2, arm: the last quarter balances at least as long as Q-learning on each seed (57 / 46).
K4 Day 3, noisy arm: the last quarter >= 35 steps on both seeds (all learners now 26-37).
K5 Calm: on the control stream, once the maze is reached in 90% of a quarter-day's episodes it never
   falls below 80% in any later quarter, and SWITCH + SHELVE acts < 2% of cells.
K6 Day 1 learning stays fast: the first quarter of Day 1 reaches the goal >= 95% (now 97-99%).
K7 Power: under 10 W on one core throughout.
```
