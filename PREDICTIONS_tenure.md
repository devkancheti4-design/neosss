# Tenure law: protocol and predictions, written before any run (2026-10-01)

Law: dotlaw/originals/tenure.c, self-check CLEAN. The law reported, and proved, that my rules
contradict each other only on 12 unreachable words, and that the EMPTY bit is inert (STARVED
subsumes it); it proposed replacing EMPTY with RISING (not implemented: the law is run as written).
Port in develop_jar.py matches the compiled C on all 256 bytes. The tenure law replaces the
development law's HOLD/RECYCLE for locked cells; everything else is the development-law protocol
(PREDICTIONS_develop.md). Runs: MNIST, Fashion-MNIST, CIFAR-10, each with seed 0 (same seeds as the
development-law runs) and seed 1 (fresh check, K6). Test: TENURE=1 SEED=s python3 develop_test.py.

K5 baseline: the development-law Fashion-MNIST run recycled locked cells 873 times (from its saved
results; the MNIST and CIFAR development runs were killed before saving their counts).

## Predictions
| target | predicted |
|---|---|
| K1 layer 1 >= 95% locked within 20 passes | likely (90-100%); coin flip on reaching 95 on CIFAR |
| K1 layer 2 starts; >= 80% of it locks | starts on MNIST/Fashion; 80% of layer 2 locked: coin flip |
| K2 depended cells unchanged bit for bit | locked depended cells yes (T3); but any UNLOCKED cell that concepts read keeps learning (the development law does not freeze unlocked cells), so "every depended cell unchanged" and "concept accuracy exactly unchanged" hold only if every read cell is locked: likely FAIL by a small drift unless lock reaches 100% |
| K3 MNIST 10 examples / full (>= 88.7% / 98.3%) | 87-90% / 98.0-98.6% (coin flips) |
| K3 Fashion 10 examples / full (>= 71.9% / 86.2%) | 70-74% / 85.5-87.5% (coin flips) |
| K3 CIFAR-10 (>= 45.6%) | 44-48% (coin flip) |
| K4 cells used >= 90% | yes (90-98%) |
| K5 locked-cell recycles fall >= 90% (Fashion: 873) | yes (RETIRE needs 3 empty windows at full eagerness) |
| K6 seed 1 within 1.5 points of seed 0 on every K3 number | full data yes; few-shot borderline |
