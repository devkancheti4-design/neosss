# THE LIFETIME LAW on the problems one big jar could not settle: predictions (written before the run)

The user: "now try them with lifetime law". lifetime_hard_test.py: each problem streams in 10 batches through the lifetime
jar (body v4, unchanged; generalized to facts with any number of parts and re-checked: seed 69 still 12 of 12): jars adopt
new symbols as they arrive, a jar without potential or use dissolves and is reborn fresh, a settled jar retires.
The flat jar (structure law v3) got 0% on parity 14 / 20 and on mod 9,973 (it never converged); 100% on mod 997.

| problem | prediction |
|---|---|
| mod 997 (sanity) | >= 90% (growth from a core should not hurt what already works) |
| parity 14 | 0-1 of 3 seeds >= 90%: every string contains every bit, so the first jar holds all symbols from the first batch; there is nothing to grow, and restarts only help if a jar is stuck rather than slow |
| parity 20 | 0 of 3 |
| mod 9,973 | 0-50%: growing from a core of the first 10% of the facts could help, but 6,000 rounds is about what the flat jar had |
| wrong answers | <= 2% everywhere |

## Results (lifetime_hard_results.json, logs/lifetime_hard.log; 13 min)
| problem | result |
|---|---|
| parity 14, seeds 80-82 | 0 / 0 / 0% (abstained; 9-11 dissolves and 10-12 spawns per run, nothing retired) |
| parity 20, seeds 80-82 | 0 / 0 / 0% (abstained; 11 dissolves, 11-12 spawns) |
| mod 997, seed 80 | 100% (retired after 10 checkpoints) |
| mod 9,973, seed 80 | 0% (abstained; 6 dissolves, 7 spawns, nothing retired) |
Predictions: mod 997 right; parity 14 (0-1 of 3) right; parity 20 right; mod 9,973 (0-50%) right; wrong <= 2% right (0%).
The lifetime law gave these problems growth from a core and restarts; neither helped. A newborn jar has 2 windows of grace
(600 rounds), then must improve by 1% per 300-round window; these slow problems were dissolved and reborn ~11 times, so no
jar ever ran long enough. Section 61 explains why they are slow at all.
