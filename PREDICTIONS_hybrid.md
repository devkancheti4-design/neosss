# Hybrid: churn while developing, freeze on read. Predictions written before any run (2026-10-02)

No new law. The development law exactly as in section 21 (the run with the best accuracy: locked
cells recycled when they lose a window, original STALLED), plus fix 2 from section 24 (an unlocked
cell that something reads is measured as not READY, so the development law gives it WAIT, evaluated
as soon as concepts form). No tenure law, no reopen law.
Idea: the churn helped while nothing depended on the cells; exact stability matters only once
something reads them. The development law already never recycles a read cell (RECYCLE needs
~DEPENDED and ~USED), and freezing on read stops the unlocked read cells that broke H1 in section 21
(86.19% -> 84.98%).
Runs: STALL=fit FREEZE=1 SEED=s python3 develop_test.py mnist|fashion|cifar10, seeds 0 and 1.
During development nothing reads layer 1 (layer 2 never started in section 21), so for seed 0 the
development should be the same as section 21's.

## Predictions
| target | predicted |
|---|---|
| K2 exact stability: read cells bit for bit unchanged, concept accuracy exactly unchanged after 5 more passes | yes on all six runs (every layer-1 cell is read by concepts, so every one is locked-and-held or waiting) |
| seed 0 accuracy = the section 21 run: MNIST 88.7% (10 per class) / 98.3% full, Fashion 71.9% / 86.2%, CIFAR-10 45.6% | yes, within 0.5 points |
| seed 1 within 1.5 points of seed 0 | likely |
| layer 1 locked after 20 passes | 55-70%, as in section 21 (the critical period does not close) |
| layer 2 during development | does not start |
| locked-cell recycles | hundreds (Fashion ~873) |
| layer 2 born during the 5 extra passes (all layer-1 cells then count as stable) | likely; concepts do not read it, so it cannot change their accuracy |
Limitation, stated now: once concepts read all of layer 1, the whole layer is frozen; later learning
must come from new cells (layer 2, new concept cells), not from layer 1.
