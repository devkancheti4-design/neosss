# Predictions: THE FULL JAR (written before the full runs)

The user's design: some laws are for the jar, some for its cells (RESEARCH section 47).
`full_jar.py` runs the four JAR laws at jar level and the cell laws inside every cell:
- memory law: memory dots hold the current world's id;
- routing law: at a world's end, its proven cells and controller are claimed and kept, and they answer
  only in that world;
- dot + direction v2 laws: a 16-dot swarm searches a controller in imagination, through the cells' own
  rules;
- cells: concept, rule (one per push), relate and ultimate v2, as in the living jar.
Worlds are found by:
- a world cell (concept law over an episode's first readings, change persisting 3 episodes);
- a robust outcome alarm (success rate, else median return);
- trials of known worlds of the same signature (kept only if the returns fall in that world's own band);
- probes of an older same-signature world every 20 episodes.

## Development, stated plainly
The design was changed during development on SEED 0 (smoke runs of 6,000-10,000 steps a day and one
full-length sandbox run). Each change, and why:
1. Two-sided alarm -> drop only. A rise during learning split the maze into 22 worlds.
2. The controller may no longer overrule a cell's own action. Ablation: with overruling, the control
   collapsed; without it, stable.
3. Robust alarm (success rate / median). The mean was moved by single timeouts, giving false alarms
   on the control.
4. Recall needs the returns inside the old world's own band. It used to compare returns across worlds,
   and arm returns "beat" the maze record.
5. A signature change must persist 3 episodes.
6. The controller acts for a newborn cell only when it imagines a better next situation. Earlier
   gates: "positive value" never opened in the drone; "above average" slowed the maze.

So seed 0 results are DEVELOPMENT results. Seeds 1 and 2 are the clean test. Seed 2 also gets fresh
runs of the v2 jar, the living jar and the rivals.

Last development numbers (seed 0, smoke): maze 99% -> 100%; Day 5 41% -> 100%; control stable, 0
changes; reversed maze 0% (too few episodes in smoke); drone 156 / 87 / 172. One earlier variant at
full length (seed 0): reversed maze 75% -> 90%, Day 5 97%.

## Predictions for seeds 1 and 2 (seed 0 reported, not predicted)
| | prediction |
|---|---|
| Day 1 maze, first quarter / last quarter | >= 90% / 100% |
| Day 2 arm / Day 3 noisy arm | 25-40 / 25-30 (below the v2 jar's 84 / 44) |
| Day 4 reversed maze, last quarter (K1 >= 90%) | 40-95%: **a coin flip on K1**, but well above every earlier jar (0%) |
| Day 5 maze again, first quarter (K2 >= 90%) | >= 90% (pass) |
| Day-1 VERIFIED cells bit for bit at Day 5 | yes |
| control: stable after 90%, changes after | yes, ~0 |
| drone Day 1 / Day 2 / Day 3 last quarter | 140-200 / 80-120 / 140-200: no better than the v2 jar |
| world events | maze and arm separated; the reversed maze becomes its own world; the plain maze is recalled |
