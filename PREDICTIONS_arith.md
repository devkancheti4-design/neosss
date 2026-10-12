# SMALL ARITHMETIC TESTS: predictions (written before the first run of arith_test.py)

The user: "running out of memory, so run small tests that have concrete arithmetic". Numbers and operators are random
vectors (no structure given); every answer is exact. The jar: concept, relate and routing laws, each fact shown ONCE.
The rival: a backprop MLP trained until it gets every fact right.

| test | jar | MLP |
|---|---|---|
| T1 memorize 100 facts a + b | 100% from one showing each | 100% after tens to hundreds of epochs; >= 50x the jar's training multiply-adds |
| T2 chain a + k (k <= 9) from n -> n + 1 only, never shown | 100% | 100% only if iterated on its own answers (it learns the successor exactly); costs more |
| T3 a + b after learning a x b | 100%, unchanged (by construction: different key cells; routing protects the links too) | falls below 50% (forgetting) |
| T4 unseen digits 10-19; chains past 99 | abstains on all, 0% wrong | answers all, >= 90% wrong |
| T5 bytes learned | a few tens of KB (prototypes + links) | ~200 KB of weights |
Honest caveat stated in advance: T1 and T3 are memory tests; the jar's T3 result is structural, not a learned skill.
T2 is the one where the jar answers sums it was never shown.

## Results (arith_results.json, 5 seeds, 2 s in total)
T1 right (jar 100% from one showing; MLP 100% after 65-80 epochs, 1.04e9 vs 1.96e6 multiply-adds: 530x); T2 right (both
100%; the MLP iterated on its own answers, 10-15 epochs, 1.1e8 multiply-adds; the jar only wrote 99 links); T3 right (jar
100%; MLP + fell to 3-14% after learning x); T4 right (jar abstained on 100%, 0% wrong; MLP 97.5-100% wrong); T5 WRONG:
the jar's learned state is 206 KB (the 200 question keys' prototypes, 192 floats each), about the MLP's 202 KB.
