# Reopen law: protocol and predictions, written before any run (2026-10-02)

Law: dotlaw/originals/reopen.c, self-check CLEAN (all rules, monotonicity, flip test, all 2^32
inputs). As pasted, a 3-line fragment of the header comment had landed above the file; the paste is
kept verbatim in dotlaw/originals/reopen_as_pasted.c, and reopen.c has that fragment moved back into
the comment where it belongs (no code changed). Act table: dotlaw/reopen_table.txt. The port in
develop_jar.py (reopen_act) matches the compiled C on all 256 bytes.

## Body (measurements), as specified in prompts/reopen_law_prompt.md
- runs at every checkpoint (2,000 experiences of a layer) for every cell, BEFORE the tenure law;
  cells it unlocks get no development act at that checkpoint and PASS from the tenure law
- REDUNDANT: another LOCKED cell of the layer with feature cosine >= 0.95 that won more this window
  (equal wins: the lower index counts as stronger)
- POORFIT: >= 10 wins, and mean fit (winner's cosine) < median of the locked cells' mean fits (cells
  with >= 1 win) - 2 x its own standard error (sample s.d. / sqrt(wins))
- NEED: >= 100 of the window's 2,000 experiences poorly explained (winner's cosine < 0.5, the feature
  law's own "poorly explained")
- STARVED: zero wins in 3 consecutive windows; SPENT: unlocked by this law twice already
- REOPEN: unlock, feature kept, step = s_0 / 2. RESEED: newborn at a recent poorly explained patch
  (a buffer of the 256 most recent, newest unused first; if empty, the most recent experience,
  counted as a fallback), threshold = the layer's median threshold
Everything else exactly as the two-fix runs (section 24). Runs: TENURE=1 STALL=stat FREEZE=1
REOPEN=1 SEED=s python3 develop_test.py mnist|fashion|cifar10, seeds 0 and 1.

## Pre-run diagnostic (training patches only, the saved two-fix states after 20 passes)
Poorly explained patches: MNIST 6.8%, Fashion 19.9%, CIFAR-10 10.8%, so NEED (>= 5%) will be on in
almost every window (MNIST borderline) and REOPEN (R6, needs ~NEED) will rarely fire: most unlocks
will be RESEEDs (R5 poor fit, R7 starved). Locked twins (cosine >= 0.95): 0-1 pairs, so R4 is rare.
Concern: POORFIT is relative to the median, so early in development many locked cells can qualify;
with 2 unlocks per cell the budget may be spent in the first passes, after which the law is quiet,
whereas the churning run's recycles were spread over all 20 passes.

## Predictions
| target | predicted |
|---|---|
| K1 exact stability on all six runs | yes, by construction (R2 + freezing read cells) |
| K4 unlocks <= 2 x cells and below 873 | yes (by construction <= 256 per layer); expect 100-250 in layer 1 |
| K3 layer 1 >= 95% locked, MNIST / Fashion | likely (budget spent early, then locking as before) |
| K3 CIFAR-10 layer 1 >= 80% locked | coin flip, lean no (77-78% before; reseeded cells restart) |
| K3 layer 2 starts on MNIST and Fashion | likely (perhaps a few passes later) |
| K2 Fashion full >= 86.2% | 83.5-86.0%: lean NO |
| K2 CIFAR-10 >= 45.6% | 39-44%: likely NO |
| K2 MNIST full >= 98.2% / 10 examples >= 88.7% (seed 0) | 97.8-98.4% / 86-89%: coin flips |
| K5 seeds within 1.5 points | likely |
| Stretch: Fashion >= 88.0%, CIFAR-10 >= 50.0% (Forward-Forward) | no |

## Addendum (before any valid result): body bug in the first launch
The first launch (commit a02a081) had a bug in my body code, not in the law: the per-window sum of
squared fits was never reset, so each cell's standard error grew without bound and POORFIT could
never fire (pass 1 of all six runs: 0-1 unlocks, lock fractions identical to the two-fix runs).
All six runs were stopped after pass 1; their logs are kept in logs/reopen_bug/. Fixed (reset with
the other window statistics) and checked on a fresh MNIST trace: after 50 checkpoints, 27 REOPEN and
67 RESEED, 22 cells already spent, layer 1 at 20 locked cells instead of ~74. The predictions above
are unchanged.
