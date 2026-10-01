# Replay law: protocol and predictions, written before any run (2026-10-01)

Law: dotlaw/originals/replay.c, self-check CLEAN (Y5 "no example lost or duplicated" is a source
identity). Port in rule_jar.py matches the compiled C on all 256 bytes; body RulePool.replay, which
asserts conservation on every replayed example and after every sweep. Test: replay_test.py.
Pipeline everywhere: learn (rule law) -> replay (replay law) -> merge (merge law v2, as specified).

## Protocol (fixed now)
Synthetic: worlds of 200 bases and 5 rules in R^64 (as before), built from a world seed.
  Development worlds: seeds 100, 101, 102.  FRESH worlds (never used): seeds 200-204.
  Tasks per world: 5 rules at 50% noise; 5 rules at 75% noise; close rules (two at cosine 0.7)
  at 10% noise. Landing 0.9, rule-cell cap 120.
  rho_r from {0.6, 0.65, 0.7, 0.75, 0.8}, picked on the development worlds: highest mean right
  over the three tasks with wrong <= 2% on each. Then the fresh worlds are run once.
Real analogies: a FRESH random split of the analogy pairs (split seed 1; the old split was seed 0),
  same 50/25/25 proportions and 3 context pairs per question. rho_r and landing picked on its
  validation (best effort: most right; careful: most right with <= 2% wrong); test run once.
  Baselines on the same fresh split: 3CosAdd, and the jar without replay (learn only, picked the
  same way). The old split is also reported.
Protection: on a fresh 75%-noise world, 20 cells are protected after learning; after replay and
  merge they and the owners of their examples must be unchanged.

## Predictions
| test | target | predicted |
|---|---|---|
| rho_r picked on development | - | 0.75 (0.7 risks merging the close rules; 0.8 blocks 75% noise) |
| P1 fresh, 50% noise: cells / right / wrong | <= 10 / >= 80% / <= 2% | 5-8 / >= 85% / ~0% |
| P1 fresh, 75% noise: cells / right / wrong | <= 10 / >= 60% / <= 2% | 5-12 / 60-80% / <= 2% |
| P2 fresh close rules kept apart, each right | >= 95% | kept apart, ~100% (if rho_r >= 0.72) |
| P3 fresh split, best effort right / wrong / purity | >= 70% / <= 16% / >= 88% | 66-72% / 15-19% / 85-92% (coin flip) |
| P3 fresh split, careful right / wrong | >= 35% / <= 2% | 30-38% / <= 2% (coin flip) |
| P4 converged within 20 sweeps | every run | yes, mostly in 2-5 sweeps |
| P5 conservation | always | always (asserted) |
| P6 protected cells unchanged | yes | yes |
