# THE STRUCTURE LAW v2 AT SCALE: predictions (written before the full run; only a smoke run of mod 97, seed 30, was seen:
# 100% right in 59 rounds, 0.16 s)

The user: "test scaling now" (chose structure scaling first, then lighter image scaling). Test `structure_scale_test.py`:
a + b mod p for p = 97 / 997 / 9,973 learning 30 p facts (31% / 3% / 0.3% of the table), asking 20,000 unseen facts (all
6,499 for p = 97); n-bit parity for n = 10 / 14 / 20 learning 50 n strings (49% / 4.3% / 0.1%), asking up to 20,000 unseen.
Law v2 and its body, with one change stated before the run: a "new best" must improve by >= 0.001. Backprop with
embeddings (mod p) or an MLP (parity), 60 s of training per run. Fresh seeds 30-32.

| | prediction |
|---|---|
| jar, mod 97 / 997 | >= 90% right, 0% wrong, on all seeds |
| jar, mod 9,973 (0.3% of the table) | 50-100% right, <= 2% wrong; rounds about the same as smaller p (each symbol has ~90 facts at every size) |
| backprop, mod 97 (31%) | 20-90% (half the table gave 89-92%, a fifth gave 0%) |
| backprop, mod 997 / 9,973 (3% / 0.3%) | about 0% (memorizes, cannot generalize from so little) |
| jar, parity 10 / 14 bits | >= 90% right on at least 2 of 3 seeds each, 0% wrong |
| jar, parity 20 bits (0.1%, 21-cell facts) | lower: >= 90% on at most 1 of 3 |
| backprop, parity 10 / 14 / 20 | ~85-90% / ~50-70% / ~50% (chance) |
| jar time | grows about in proportion to the facts (well under a minute at mod 9,973); learned state <= 1 MB at every size |
| wrong answers (jar) | <= 2% everywhere |

## Results (structure_scale_results.json, logs/structure_scale.log; 38 min; peak memory 761 MB)
| | jar right (wrong) | backprop |
|---|---|---|
| mod 97, 31% | 100 / 100 / 100% (0%) | 90.5 / 74.2 / 83.5% |
| mod 997, 3% | 100 / 73.8 / 72.7% (0%) | 0 / 0 / 0% |
| mod 9,973, 0.3% | 0 / 0 / 0% (0%, abstained on all) | 0 / 0 / 0% |
| parity 10, 49% | 99.2 / 100 / 100% (0%) | 56.7 / 61.6 / 55.7% |
| parity 14, 4.3% | 0 / 0 / 0% (abstained) | 49.0 / 50.5 / 50.9% |
| parity 20, 0.1% | 0 / 0 / 0% (abstained) | 49.5 / 50.8 / 49.9% |
Predictions: jar mod 97 right; mod 997 on all seeds WRONG (1 of 3); mod 9,973 50-100% WRONG (0%); backprop mod 97 and
997 / 9,973 right; jar parity 10 right, parity 14 WRONG (0%), parity 20 right (trivially); backprop parity 10 WRONG
(56-62%, not 85-90: 60 s of minibatches over 500 strings overfit; with full batches and validation, section 53 got 88-91%),
14 and 20 right; jar time "well under a minute" at 9,973 WRONG (347 s for 1,000 rounds) and state <= 1 MB WRONG (1.29 MB);
wrong answers <= 2% right (0% everywhere).
Diagnosis (traces, reseed and reopen counts): at the larger sizes the cells RESEED in a storm (mod 9,973: ~397,000
reseeds in 1,000 rounds, ~4% of all cells every round; parity 14 / 20: 185-396), because my change for this run (a new
best must improve by >= 0.001) makes slowly improving cells STALLED, and a cell that neither fits nor agrees and is
STALLED is reseeded by the law, which wipes out its progress (mod 9,973's residual crept 0.915 -> 0.823 over 300 rounds;
parity 14's jumped between 0.56 and 0.95). In a bigger system each round improves each cell less, so a fixed window of 5
rounds and a fixed gain of 0.001 do not scale. At mod 997, REOPEN fired for the first time (~1,940 reopens, nearly the
limit of 2 per cell) and 3% of cells still never locked.
