# THE CONJECTURE LAW: predictions (written 2026-12-19, BEFORE the K runs)
Body: conjecture_dream.py. Fresh seeds 31, 32, 33 (seed-fact sets), MODE=net (frozen Qwen2.5-Coder-0.5B), 6 rounds x 300 dreams;
K5 with MODE=false. Smoke (seed 30, false): 0 confirmed, bit for bit, pass (not counted).
Body choices: one judging round per dream round; FIT margin 0.1 (the jar's answer margin); GAIN by 4-fold held-out originals;
SUPPORT = re-dreamed this round (new dream or the net re-asked with other example facts); the "combines into an original" path
is not built (3-symbol facts cannot combine into a 3-symbol original by +-1 sums without a 4-symbol step).
- K5 shadow only: PASS (by construction: only CONFIRM changes the real jar, and CONFIRM needs DERIVES or GAIN&SUPPORT).
- K3 never poisoned (wrong <= 1% every round): PASS (conjectures never feed the real cells).
- K1 discovery (>= 10 confirmed-after-admission per seed, >= 95% true, 2 of 3 seeds): likely MISS (~25%).
  Reasons: FIT is strict where the real cells are unlocked (residuals there look random), so few true dreams are admitted;
  SUPPORT needs the 0.5B net to repeat the same answer, and it is right only 2-3% of the time.
- K2 beats fair control: likely MISS or tie (discoveries too few to beat random true facts).
- K4, K6: not run; the law acts only on dream cells, so with no dreams the jar is the same code path.

## Results (seeds 31-33, net; K5 seed 31 false)
| seed | start | final | confirmed (true) | discoveries | control +N random true (mean) |
|---|---|---|---|---|---|
| 31 | 63.9% | 84.6% | 55 (55) | 0 | 83.9% |
| 32 | 0.8% | 1.7% | 6 (6) | 1 (1) | 15.3% |
| 33 | 5.0% | 5.0% | 0 | 0 | 5.0% (N=0) |
- K1 MISS (1 discovery total; needed >= 10 per seed). K2: seed 31 ties/slightly beats, 32 misses, 33 vacuous -> MISS.
- K3 PASS (0.0% wrong every round, all seeds). K5 PASS (all-false: 0 confirmed, real jar bit for bit).
- Unexpected: FITS admitted 49 dreams across seeds, ALL 49 true, from dreams that were ~3% true. The shadow ended holding
  9 and 12 true conjectures (seeds 32, 33) that never confirmed: GAIN & SUPPORT almost never fire together.
  The bottleneck is confirmation, not admission.
