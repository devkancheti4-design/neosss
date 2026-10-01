# Feature law: protocol and predictions, written before any run (2026-10-01)

Law: dotlaw/originals/feature.c, self-check CLEAN; port in feature_jar.py matches the compiled C
on all 256 bytes. Test: feature_test.py.

## Protocol (fixed now)
- 1,000 feature cells, each born as a random training experience (seed 0); top-20 response code;
  win-rate average with alpha = 1e-4. No labels while features develop.
- Experiences: images centred by the mean (unlabelled) training image, unit length.
- Development: replay the training set, reshuffled each pass, up to 20 passes (MNIST) and 10
  (CIFAR-10); stop early once >= 95% of cells are mature.
- Two step versions (the law is the same): "as specified" (GROW 0.02, INHIBIT 0.005, constant) and
  "decaying" (both divided by 1 + age/100).
- Concept cells on the codes, exactly the concept-law protocol: few-shot (k = 1, 5, 10, 50;
  settings on 3 practice draws scored on validation; 10 fresh test draws; all 10,000 test images)
  and full data (<= 2,000 concept cells; rho in 0.5-0.9 and 1-3 passes picked on validation).
- G4: after development, 5 more replay passes; features compared bit for bit; full-MNIST concept
  accuracy before and after. G5: share of cells that won in the last pass. G6: mean |cosine|
  between feature cells.
- CIFAR-10 baseline: concept cells on the raw centred pixels, same protocol.

## A flaw in my prompt, found before running
MATURE needs a cell's feature to move < 1% over 100 updates, but GROW uses a CONSTANT step 0.02:
each update moves a cell ~0.02 x sin(angle) ~ 0.012, so 100 updates move it ~0.1 even at its best
position. As specified, no cell can ever mature and the critical period never closes (G4 cannot
pass). The "decaying" version shrinks the step with age so that maturity becomes reachable: at
~55 wins per MNIST pass a cell reaches age ~1,100 in 20 passes, where 100 updates move ~0.01,
right at the threshold.

## Predictions
| target | as specified | decaying |
|---|---|---|
| mature cells after development | 0% (G4 FAIL by construction) | 20-70% |
| G1 MNIST k = 10 (>= 82%; pixels 75.5%) | 78-85% (coin flip) | 78-85% (coin flip) |
| G2 full MNIST (>= 97.5% with <= 2,000 concepts; pixels 95.8%) | 96-97.5% (likely just short) | same |
| G3 CIFAR-10 (>= 42%) | 33-40% (likely FAIL) | same |
| G4 5 more passes change nothing | FAIL | only mature cells unchanged; FAIL overall unless all mature |
| G5 >= 95% of cells win in the last pass | pass | pass |
| G6 mean abs cosine <= 0.3 | pass (~0.1-0.2) | pass |
Why CIFAR is expected to fail: features of WHOLE images (no small patches, no convolution) are
the weak form of Hebbian learning; the published Hebbian results near 50% use patches or
convolutional pooling.
