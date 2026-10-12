# ALL THE LAWS TOGETHER (no recursion): predictions (written before the test on fresh seeds 110-112; one development run
# on seed 109 was seen, with no change made after it)

The user: "no recursion; try with all laws, combination and lifetime, each cell relating, learning". `allaws_test.py`: the
lifetime law over 6 slots (body v4); in every small jar the structure law v3 and the combination law (combination_jar);
the routing law protecting retired jars. A stream of 12 mixed skills on fresh symbols: mod 97 / parity 10 / mod 89 / parity
12 / digit sum (4 digits) / mod 83 / NOISE / parity 14 / mod 79 / digit sum (5 digits) / parity 11 / mod 73.
Development (seed 109, all laws): all 11 real skills 100%, noise 0%, 0% wrong, 11 retired, 43 s.

| arm | prediction (seeds 110-112) |
|---|---|
| A all laws | 10-11 of 11 real skills >= 90% on every seed; 0-2% wrong; every retired jar bit for bit |
| B no combination (structure law alone in each jar) | the mod skills and parity 10 / 11 / 12 (<= 12 bits went through before); parity 14 and the digit sums 0%: 8-9 of 11 |
| C no lifetime (jars kept forever) | at most the first 6 skills (5 real ones and part of the noise's slot): <= 6 of 11 |
| the noise skill | never right, never mixed into a real skill, in every arm |

## Results (allaws_results.json; 7 min)
| arm | seed 110 | seed 111 | seed 112 |
|---|---|---|---|
| **A all laws** | **11 of 11** | **11 of 11** | **11 of 11** |
| B no combination | 8 (lost parity 14, digit sum 5, mod 89 85%) | 7 (lost parity 12, 14, 11, digit sum 5) | 9 (lost parity 14, digit sum 5) |
| C no lifetime | 6 (the first 6 skills) | 6 | 6 |
Every arm: 0% wrong answers; the noise skill never answered right; every retired jar bit for bit. A: 11 jars retired, at
most 2-3 living at once.
Predictions: A 10-11 right (11); B 8-9 right on 2 seeds, 7 on seed 111 (WRONG by one); C <= 6 right; noise right.
