# THE COMBINATION LAW: predictions (written before the test on fresh seeds 100-102; one development run on seed 99 seen)

The law: dotlaw/originals/combination.c (verbatim), -Werror, self-check CLEAN; port combination_law.py equal to the C on all
256 bytes. The body: combination_jar.py (the structure law v3 body over relations with +-1 coefficients; a derivation
round every 25 rounds; combinations keep coefficients in {-1, +1}; flagged symbols never lock). Development (seed 99, no
change made after it): 14-bit parity from 700 strings (4%): 100% right, 0% wrong, 766 rounds, 2.8 s, 208 derived facts,
the shortest of length 4 ("flipping bit i flips the answer"); mod 97 still 100%.

| test | prediction (seeds 100-102) |
|---|---|
| X1 parity 14 (4% of strings) | >= 90% on 3 of 3 |
| X1 parity 20 (0.1%) | >= 90% on at least 2 of 3 (pairs one bit apart are rare at 20 bits: derivations must chain) |
| X1 parity 30 (~0%) | >= 90% on 1-2 of 3 (no pairs close together; the shortest derivations will be long) |
| X2 parity 20 from 40 strings | >= 90% on at most 1 of 3 (too few facts to combine down) |
| X3 digit sum mod 10, 8 digits, 2,000 numbers | >= 90% on 1-3 of 3 (uncertain) |
| X4 random labels | contradictions FLAGged, nothing locks, >= 95% abstained, <= 2% wrong |
| X5 mod 97 / 997 / parity 10 | >= 90% (no harm) |
| X6 | derived <= 4 x originals; each run < 10 min; state well under 50 MB |
| X7 | the protected skill's positions bit for bit; parity 10 learned alongside |
| control (no combination) | 0% on parity 14 / 20 / 30 and digits, as before |
| Part 2, lifetime + combining small jars | the 12-skill stream still 12 of 12; parity 14 >= 90%; parity 20 and digits uncertain (restarts may cut them) |
| wrong answers | <= 2% everywhere |

## Results (combination_results.json, logs/combination.log; 15 min; peak 843 MB)
| test | combining jar | control (no combination) |
|---|---|---|
| X1 parity 14 (4% of strings) | **100 / 100 / 100%**, 0% wrong, 0.6-2.9 s | 0% |
| X1 parity 20 / 30 | 0% (abstained) on all seeds | 0% |
| X2 parity 20 from 40 strings | 4.2-4.7% right, 3.9-4.4% WRONG, ~91% abstained | - |
| X3 digit sum mod 10 | 0% (abstained) | 0% |
| X4 random labels | 6-14 contradictions flagged, nothing locked, 100% abstained | - |
| X5 mod 97 / mod 997 / parity 10 | 100% / 100% / 100% | - |
| X7 | mod 97 bit for bit, parity 10 learned alongside 100% | - |
| Part 2 (lifetime law, combining small jars) | 12-skill stream 12 of 12; parity 14 99.9% (0.1% wrong); parity 20 and digits 0% | - |
Predictions: X1 parity 14 right; parity 20 (>= 2 of 3) WRONG; parity 30 (1-2 of 3) WRONG; X2 (at most 1 of 3) right but its
wrong answers 4% break "<= 2% everywhere" (WRONG); X3 (1-3 of 3) WRONG; X4, X5, X6, X7, control, Part 2 stream and parity 14
right.
Diagnosis (seed 100): at 14 bits every bit got its 4-symbol "flip bit i" fact (14 of 14); at 20 bits only 14 of 20 did, and
770 derived facts say "flip bits i and j together". Combining one of those with bit i's flip fact gives bit j's flip fact
(4 symbols) - the step elimination needs - but my prompt's SHORTER ("shorter than the SHORTER parent") forbids a result as
long as the shorter parent, so the remaining 6 bits never get theirs. With 40 strings the facts do not pin the structure
down, the cells still lock, and 4% of answers are wrong: nothing tells the jar that the solution is not unique.
