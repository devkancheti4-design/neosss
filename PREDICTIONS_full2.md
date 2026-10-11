# Predictions: THE FULL JAR, VERSION 2 (written before the test runs)

Version 2 (`full_jar_v2.py`) keeps every law and part of version 1 (`full_jar.py`, RESEARCH section
48) except two things.

1. **World identity: what the cells' rules explain.** A step is explained by world k when one of k's
   cells recognizes the reading and, if that cell has a confirmed rule for the push, the observed
   shift agrees with it. fit_k is the share of explained steps in an episode; it does not depend on
   the jar's own path.
   - CHANGE: after >= 30 episodes in a world, its last-5-episode fit falls 3 standard errors and
     >= 0.15 below its own past, or the robust outcome alarm fires.
   - RETURN: after >= 20 episodes in the current world, another world explains the last 5 episodes
     better by 3 standard errors and >= 0.15, within its own usual fit.
   - The outcome-alarm probe of version 1 is kept for worlds left by an alarm.
2. **The search's controller no longer acts.** The dot and direction laws still search in imagination,
   and routing still claims each world's controller.

## Development, stated plainly (nothing below used test seeds 1, 2, 3)
- 3-episode windows with no minimum stay flapped between worlds every few episodes, so 5-episode
  windows, minimum stays (30 / 20) and an effect size (0.15) were added.
- On the maze control, development seeds 10-25 (16 seeds), maze learning was:
  - 0.65 with the controller acting (4 seeds never learned);
  - 0.87 with it off;
  - 0.59-0.67 for every other way of letting it act;
  - the living jar: 0.94.
- A 10-episode settle period after switches was tried and rejected, on development seeds 10-15 at
  full length:
  - without it: Day 1 0.95, reversed 0.84, Day 5 0.90;
  - with it: 0.95, 0.60, 0.89.
- Seed 0 was used for development, at full length too. Its results are reported, not predicted.

## Predictions for test seeds 1, 2, 3
| | v1 (seeds 0-2) | prediction for v2 |
|---|---|---|
| Day 1 maze, last quarter | 100 / 100 / 0% | >= 90% on all three (one may be lower, as dev seed 11 was 72%) |
| Day 4 reversed maze, last quarter (K1 >= 90%) | 94 / 0 / 100% | >= 90% on 2 of 3; mean ~0.8 |
| Day 5 maze again, first quarter (K2 >= 90%) | 61 / 99 / 4% | >= 90% on 2 of 3; mean ~0.9 |
| Day-1 VERIFIED cells unchanged at Day 5 | yes | yes |
| arm / noisy arm | 29-44 / 26-27 | 25-40 / 25-30 (no better) |
| control: stable after 90% | yes | yes on most seeds; some spurious world switches |
| drone calm / crosswind / calm | 152-179 / 104-108 / 120-193 | about the same (no better than the v2 single-law jar) |
| more reliable than v1 on the maze tasks | - | yes: no seed with Day 1 at 0% |
