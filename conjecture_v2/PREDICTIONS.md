# THE CONJECTURE LAW v2: predictions (2026-12-19, BEFORE the Q runs)
Body: conjecture2_dream.py (v1 body + CORROB by 4 leave-out shadow folds over conjectures, ENDURED by a clean-round counter,
ROOM eviction). Fresh seeds 41/42/43, MODE=net; Q4 with MODE=false seed 41. Smoke seed 40 false: pass (not counted).
- Q3 never poisoned, Q4 shadow only, Q6 confirmed false <= 5%: PASS (gates unchanged; v1 admitted 49/49 true).
- Q5 fewer true conjectures expired (v1: 19 expired over 3 seeds): PASS likely (one misfit now holds for enduring ones).
- Q1 discovery >= 10 per seed on 2 of 3: likely MISS (~30%). Endurance + CORROB helps, but on seeds where the jar starts
  near 1-5% the shadow holds only ~10 extra facts, too few to derive a left-out one; on high seeds the real jar derives
  most dreams itself (counted as DERIVES-on-arrival, not discovery).
- Q2 beats fair control on 2 of 3: likely MISS.

## Results (seeds 41-43 net; Q4 seed 41 false)
| seed | start | final | confirmed (true) | discoveries (true) | true expired | control +N random true (mean) |
|---|---|---|---|---|---|---|
| 41 | 4.4% | 71.9% | 31 (31) | 11 (11) | 10 | 87.6% |
| 42 | 0.6% | 1.6% | 22 (22) | 9 (9) | 1 | 72.4% |
| 43 | 0.8% | 52.2% | 17 (17) | 7 (7) | 0 | 56.4% |
- Q1 MISS, close: 27 discoveries, all true (v1: 1). >= 10 only on seed 41 (42: 9, 43: 7).
- Q2 MISS: below the random-true-facts control on all 3 seeds (43 is close: 52.2 vs 56.4).
- Q3 PASS (0.0% wrong every round). Q4 PASS (all-false: 0 confirmed, bit for bit). Q6 PASS (70/70 confirmed true).
- Q5 MISS: 11 true expired (v1 19); needed <= half (9.5).
- Why below control: the 0.5B net dreams easy facts (x + 0, sums under 97); only 1 of 27 discoveries wraps mod 97
  (20 + 88 = 11). Clustered dreams unlock less of the table than random facts spread across it.
