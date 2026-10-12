# THE RECURSIVE JAR: predictions (written before the test run on fresh seeds 50-52; development on seed 49 only)

The user: "what if those dots inside the jar are also jars with cells: 1 big jar, many small jars, relating: a recursive
model"; "yes, design recursive jar and test". Design: recursive_jar.py (no new law: structure law v3 in every cell, the
concept law assigns a small jar's patterns to its output cells). Development on seed 49 changed three things, all stated
in recursive_jar.py and recursive_test.py: (1) a part fits only when the fact above its whole fits (without it the input
cells locked at random in the first rounds); (2) margins count the whole tree (without it the answers sat at 0.055 against
0.05 while the small jars had already compressed 32 patterns into outputs of one group parity each); (3) up to 20,000
rounds. Development results: parity 10 bits 100%; parity 14 and 20 bits: nothing locked even after 20,000 rounds (the big
jar's residual still falling slowly; the small jars kept one output per pattern).

| test | prediction |
|---|---|
| recursive, parity 10 | >= 90% right on at least 2 of 3 seeds, 0% wrong |
| recursive, parity 14 / 20 / 30 | 0% (abstains on all), as in development |
| flat jar, parity 10 / 14+ | ~99-100% / 0% (as the flat v3 runs) |
| backprop, parity | 50-62% (chance to a little above) |
| digit sum mod 10 (8 digits, pairs) | recursive: <= 50% right; flat: <= 50%; backprop 10-30% |
| random labels, 20 bits | nothing locks, abstains on all |
| wrong answers (both jars) | <= 2% everywhere |

## Results (recursive_results.json, logs/recursive.log; 83 min)
| test | recursive | flat | backprop |
|---|---|---|---|
| parity 10 (seeds 50-52) | 100 / 100 / 100% | 100% | 56-63% |
| parity 14 | 0% (abstained) | 0% | 49-51% |
| parity 20 | 0% | 0% | 50% |
| parity 30 (seed 50) | 0% | 0% | 51% |
| digit sum mod 10 | 0% (small jars kept one output per pattern: 100 each) | 0% | 10% |
| random labels 20 bits | nothing locked, 100% abstained | - | - |
Predictions: all right (parity 10 >= 90% on at least 2 of 3; 14 / 20 / 30 0%; flat 100% / 0%; backprop 50-62%; digits <= 50%;
random abstains; wrong <= 2%: 0% everywhere).
