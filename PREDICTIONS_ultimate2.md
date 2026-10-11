# Predictions: THE ULTIMATE LAW v2 on the Blind Sandbox Grid (written before the full runs)

Law: `dotlaw/originals/ultimate2.c`, saved verbatim (the paste was intact), self-check CLEAN. Partition:
PASS 34, REINFORCE 8, HOLD 200, SWITCH 2, SHELVE 2, WAKE 8, RELEASE 2; the rules partition all 256
words. Port: `ultimate_law.ultimate2_act` / `ULT2`, matching the compiled table on all 256 bytes. Test:
`ultimate2_test.py`, on the same streams as v1 (Days 1-5 of 20,000 steps, and the maze-only control),
seeds 0 and 1, with Q-learning and random beside it.

## Body choices (stated before the runs)
- The world reports SUCCESS / FAILURE. Maze: the goal is success, the step limit failure. Arm: a fall
  is failure, alive at the step limit success.
- HOLD leaves a dormant cell bit for bit, counters included. Its would-have outcomes (needed for
  STREAK, hence for WAKE) are therefore kept by the body in a separate watch record, cleared on WAKE.
- EXHAUSTED counts the current action when it failed now, so a cell whose last untried action fails
  is RELEASED instead of having nothing to SWITCH to.
- As in v1: candidates are recruited latest first (loops erased), dormant cells do not block
  recruiting, and 10% of steps are random for every learner.

## Smoke already seen (6,000 steps per day, seed 0; a bug check)
- Day 1 68% -> 100%; arm 34 -> 29; noisy arm 29; reversed maze 0% (30 episodes).
- Day 5: 98% in the first quarter. The shelved Day-1 cells woke, and the 19 VERIFIED Day-1 cells were
  bit for bit unchanged.
- Control: 0% -> 93-100%, and 0 SWITCH / SHELVE / RELEASE after reaching 90%.

## K1-K7 (fixed in the v2 prompt) and my prediction
| | target | prediction |
|---|---|---|
| K1 | Day 4 reversed: last quarter >= 90%, both seeds | **fail** (some progress, but under 50%) |
| K2 | Day-1 VERIFIED cells bit for bit at Day 5, and Day 5 first quarter >= 90% | **pass** |
| K3 | Day 2 arm >= Q-learning in the same run | **fail** (~30 vs 40-85) |
| K4 | Day 3 noisy arm >= 35 | **fail** (~30) |
| K5 | control stable after 90%, SWITCH + SHELVE + RELEASE after it < 2% of cells | **pass** |
| K6 | Day 1 first quarter >= 95% | **fail** (60-80%) |
| K7 | under 10 W | pass |
