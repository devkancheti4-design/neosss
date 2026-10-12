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
