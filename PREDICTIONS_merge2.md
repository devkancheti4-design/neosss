# Merge law v2: predictions, written before any run (2026-10-01)

Law: dotlaw/originals/merge2.c, self-check CLEAN (K5 "no false merges" is structural: with both
rules confirmed, the law's mux reads only CONSISTENT). Port in rule_jar.py matches the compiled C
on all 256 bytes; body RulePool.consolidate_v2. Test: merge2_test.py, the same tests as
merge_test.py with v2 consolidation. No merge threshold rho_m any more; real-data settings (rho_r,
landing) picked on validation, test run once. Synthetic: rho_r 0.8, landing 0.9.

## Math
- N2: two confirmed rules (n = 20 each, 10% noise) at cosine 0.7: |r_A - r_B|^2 = 0.6 against
  1.5 (v_A/20 + v_B/20) ~ 0.0015, so never CONSISTENT: kept apart by K5.
- N1 at 75% noise starts from 100 single examples. Two singletons merge only if FITS by cosine
  >= 0.8 (n_L = 1); same-rule singletons average cosine ~0.64 (spread ~0.1), but each cell's
  MUTUAL nearest is its closest one, often >= 0.8, so pairs form. Later FITS uses the larger
  cell's own variance, but small merged cells were formed from the closest pairs, so their
  variance is biased low and strays may still be refused. Hard to call; v1 reached 32 cells.
- N3: real within-category spreads are large, so FITS absorbs more fragments than v1 (good for
  right answers) but may also absorb fragments of a neighbouring category (purity risk); confirmed
  peers merge only when CONSISTENT, which should block most cross-category merges.

## Predictions
| test | target | predicted |
|---|---|---|
| N1 cells after consolidation | <= 10 | 15-40 (likely FAIL) |
| N1 right / wrong | >= 70% / <= 2% | 55-75% / ~0% |
| N2 close rules kept apart, each right | >= 95% | kept apart, ~100% (pass) |
| N4 protected cells unchanged | yes | yes |
| N3 best effort right / wrong | >= 72% / <= 16% | 68-73% / 14-18% (coin flip) |
| N3 purity / cells | >= 88% / <= 30 | 85-92% / 20-35 (coin flip) |
| N3 careful right / wrong | >= 35% / <= 2% | 30-38% / <= 2% (coin flip) |

## Follow-up, written after the v2 run and before the follow-up run
v2 as specified merged nothing at 75% noise (100 -> 100 cells) and once on real data. Diagnosis:
same-rule example cosines are 0.631 with spread 0.055 (I assumed ~0.1), so the closest pairs reach
only 0.786 < rho_r = 0.8, while every cell's nearest neighbour is the same rule (100%). For two
single examples FITS asked them to pass the very vigilance they failed when they became fragments.
Follow-up (law unchanged, one measurement changed): for a pair with n_L = 1, FITS = their cosine
lies far above the background of all rule-pair cosines: >= median + 4 x 1.4826 x MAD.
Predicted: N1 cells <= 10 (pass), right ~65-75%, wrong ~0; N2 still kept apart (the confirmed path
is unchanged); N4 unchanged; N3 more merges than v2, right 67-72%, purity 85-92%.
