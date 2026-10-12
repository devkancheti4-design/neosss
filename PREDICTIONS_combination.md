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
