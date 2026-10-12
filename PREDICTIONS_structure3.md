# THE STRUCTURE LAW v3: predictions (written before the full run; only smoke runs were seen: mod 97 seeds 40-41 100%
# after the STALLED fix below; parity 10 seed 40 98.7%; mod 9,973 m = 64 at 0.44 s per round)

The law: dotlaw/originals/structure3.c (verbatim), -Werror, self-check CLEAN; port equal to the C on all 256 bytes.
The body as prompts/structure_law_v3_prompt.md, with two statements made before the full run:
- STALLED measures 1% of max(own residual, fit margin), not 1% of its own value: in the smoke run an exactly solvable
  structure (mod 97) never stalled (its residual shrinks by a constant fraction towards 0), so nothing locked;
- every run stops at 3,000 rounds or 20 minutes.
Sizes and seeds (40-42) as the prompt; m = 256 at mod 9,973 on one seed (time). Backprop: the scaling test's numbers.

| test | prediction |
|---|---|
| T1 mod 97 / 997 (m = 16) | >= 90%, <= 2% wrong on all 3 / on at least 2 of 3 seeds |
| T1 mod 9,973 | m = 16: below 80% on all; m = 64: >= 80% on at most 1 of 3 (uncertain: the storm is gone, but 0.3% of the table is little) |
| T2 parity 10 / 14 (m = 16) | >= 90% on all 3 / on at least 1 of 3 |
| T2 parity 20 | m = 64: >= 80% on at most 1 of 3 |
| T3 big jar | at mod 9,973 and parity 20, m = 64 is at least as right as m = 16 on every seed; m = 256 at least as right as m = 64 |
| T4 no storm | max reseeds < 1% of cells in any round and mean < 0.1% per round, at every size |
| T5 / T6 | random wholes lock nothing, answers abstained; unseen symbol 100% abstained; protected positions bit for bit |
| wrong answers | <= 2% everywhere |

## Results (structure3_results.json, logs/structure3.log; 2.2 h; peak 2.5 GB)
| test | result (seeds 40-42) |
|---|---|
| mod 97 / 997 (m = 16) | 100% on every seed, 0% wrong (997: 53-87 reopens, 0 reseeds) |
| mod 9,973 m = 16 / 64 / 256 | 0% (abstained) on every run; nothing locked (m = 64 / 256 stopped at the 20-minute cap, 1,024-2,366 rounds) |
| parity 10 / 14 / 20 (m = 16, 64, 256) | 99-100% / 0% / 0% (abstained) |
| no storm | 0 reseeds at every size (v2: ~397,000 at mod 9,973) |
| random wholes / unseen symbol | nothing locks, 100% abstained / 100% abstained |
| never forget | mod 97 bit for bit after mod 89 (100% both) |
Predictions: mod 97 / 997 right (997 better than predicted: 3 of 3); mod 9,973 m = 16 below 80% right; m = 64 >= 80% on at
most 1 of 3 right (0 of 3); parity 10 right; parity 14 (>= 90% on 1 of 3) WRONG (0); parity 20 right; T3 big jar (m = 64 /
256 at least as right as m = 16) trivially right (all 0%), but bigger never helped; T4 no storm right; T5, T6 right; wrong
<= 2% right (0% everywhere).
