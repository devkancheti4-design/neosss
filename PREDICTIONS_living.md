# Predictions: THE LIVING JAR (written before the full runs)

The user's design: the laws are not for one jar but for each cell in it. `living_jar.py` builds one jar
whose every cell carries the concept, rule, relate and ultimate (v2) laws, each law owning one part of
the cell:
- concept law: its situation (prototype);
- rule law: the shift its own action makes, i.e. its imagination of the next reading;
- relate law: links to the cells that came next;
- ultimate law: its action, proof and sleep / wake.
Before acting, the top 3 resonating cells each predict where their action leads (rule, else link) and
the one predicted to land on the best-proven cell answers. Test `living_test.py`: the same worlds,
streams and measures as `ultimate2_test.py` (sandbox Days 1-5 and the control) and `drone_test.py`,
seeds 0 and 1, compared with the single-law v2 jar (sections 44-45) and the rivals there.

## Body choices (stated before the runs)
- Dormant cells sit outside the concept law's competition, kept bit for bit. VERIFIED cells are frozen
  for the concept law (freeze on read).
- A newborn cell has no action. It explores until an episode credits one of its moves, and takes that
  move as its action. In the first smoke, newborns got a random action at once and the maze was never
  solved (0%, the policy became a fixed loop), so this rule was set before any full run.
- SWITCH empties the cell's rule slot; RELEASE empties the whole cell.

## Smoke already seen (6,000 steps per day, seed 0; a bug check)
- Sandbox: Day 1 53% -> 95%; arm 37; noisy arm 29; reversed 0%; Day 5 78% -> 100%. Day-1 VERIFIED
  cells unchanged (17).
- Control: 90-100% after the first quarter-day, but 3 changes after reaching 90% (6% of cells).
- About 60% of answers came from a cell's imagined result (rule 6,408, link 3,726, resonance alone
  7,028); thinking overruled the best resonance 1,091 times.
- Drone: 135 / 95 / 162 (last quarter of Days 1-3); answers almost all by rule (10,293 of 10,578).

## My predictions (seed 0 / 1), against the single-law v2 jar
| | v2 jar | living jar, predicted |
|---|---|---|
| sandbox Day 1 first quarter / last quarter | 92 / 100%, 99 / 100% | 50-85%, >= 90% (slower: it must first form situations) |
| arm / noisy arm | 84 / 44, 29 / 29 | 30-60, ~30 |
| reversed maze | 0% | 0% (the same WAKE measurement) |
| Day 5 first quarter | 97 / 99% | 70-95% |
| control: stable after 90%, changes after < 2% of cells | yes, 0 | stable yes, changes 2-10% of cells (fail) |
| drone Day 1 / Day 3 last quarter | 213 / 178, 224 / 192 | about the same (150-250); thinking by rule dominates |
Overall: I do not expect the living jar to beat the single-law jar on these two worlds yet. Its parts
work together, but the worlds reward exact table-like control more than imagination.
