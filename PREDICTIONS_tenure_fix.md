# Two measurement fixes for the tenure-law runs: predictions, written before any run (2026-10-01)

No law changes (feature, development and tenure laws run exactly as written). Two measurements:

## Fix 1: a statistical STALLED (premature locking)
Before: STALLED = the window fit rose by <= 0.001. A cell wins ~16 times per window, so its fit
wobbles by ~0.025: "<= 0.001" happened about half the time by chance, cells cooled and locked while
still improving, and tenure made those early locks permanent (accuracy fell).
After: STALLED = the cell's feature is only jittering, not drifting. Over the window, with Dw the
cell's update steps: net = |w_end - w_start|, jitter = sqrt(sum |Dw|^2). A drifting cell moves in a
consistent direction, so net ~ sum |Dw|, far above jitter; a cell at its optimum moves like a random
walk, net ~ jitter. STALLED iff at least 10 updates and net <= 2 x jitter (a standard stationarity
test for stochastic updates, in the spirit of Pflug's test).
## Fix 2: freeze a read cell before anything depends on it
Before: concepts read unlocked cells that kept learning, so the representation shifted (K2 failed).
After: an UNLOCKED cell that something reads (a locked cell above, or a concept) is measured as not
READY, so the development law gives it WAIT (D2: dormant, the feature law is not applied: neither
its feature nor its threshold moves). The law is evaluated for such cells as soon as concepts form
(an extra checkpoint for those cells only). Concepts keep reading exactly the parts of the
representation that existed when they formed (a layer 2 born later is not read by them).

## Protocol
Same as the tenure runs (MNIST, Fashion-MNIST, CIFAR-10; seeds 0 and 1; 20 passes), with both fixes.
Test: TENURE=1 STALL=stat FREEZE=1 SEED=s python3 develop_test.py.

## Predictions
| target | tenure runs (for reference) | predicted with both fixes |
|---|---|---|
| K2 depended cells unchanged + concept accuracy EXACTLY unchanged | failed (-0.3 to -6.4 points) | pass, exactly (every read cell is locked or waiting) |
| K1 layer 1 >= 95% locked in 20 passes | 70-95% | 80-98% (coin flip on 95): locking is slower but sticks |
| K3 MNIST 10 examples / full | 84-86% / 97.2-97.5% | 87-90% / 98.0-98.5% (back near the development-law run) |
| K3 Fashion 10 examples / full | 70-71% / 85.0-85.3% | 71-73% / 85.8-86.8% |
| K3 CIFAR-10 | 40-41% | 43-47% |
| K5 locked-cell recycles | 0 | ~0 |
| K4 cells used >= 90% | 87-97% | 88-97% |
| K6 seeds within 1.5 points | all but one | all but at most one |
