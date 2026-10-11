# The variant jar

A separate jar: the main jar (concept law, relate law, and the rest, in the repository root) plus two
extra laws written by the superoptimizer for the user's tests 2 and 4. The main jar does not use these
laws and does not import anything from this folder; this jar imports the main jar's modules and data.

| law | what it adds | versions |
|---|---|---|
| RELABEL | a concept cell can change its answer when the rule it learned is inverted | v1 `laws/relabel.c`, v2 `laws/relabel2.c` |
| BIND | a link between two cells is latched when the two keep co-occurring well beyond chance, and released when they fall back to chance | v1 `laws/bind.c`, v2 `laws/bind2.c` |

Every law is saved verbatim; its self-check is CLEAN (`cc -O2 -Wall -Wextra -Werror -o x laws/<law>.c && ./x`),
and its Python port in `variant_laws.py` matches the compiled table (`laws/<law>_table.txt`) on all 256 bytes.

## Results (RESEARCH.md sections 37-40; all reproduced exactly on a second run)

**Test 2, the logic flip** (MNIST on the jar's patch features; rule even -> RIGHT, inverted, then back).

| | before | to 90% after the flip | to 90% after flipping back | 5% wrong labels, no flip |
|---|---|---|---|---|
| main jar (concept law only) | 97.6% | 19,587 | never | 92.67% |
| variant jar, RELABEL v1 | 97.2% | **687** | **931** | 90.25% (1,516 relabels) |
| variant jar, RELABEL v2 | 97.5% | 1,241 | 3,006 | **92.58%** (168 relabels, 7 reverted) |
| MLP (SGD) | 97.8% | 113 | 117 | - |

**Test 4, fragmented input** (Fashion-MNIST quarters, 2 objects per window, no labels).

| | bound links | cross-class bound | completion, same class | groups' purity | control: bound |
|---|---|---|---|---|---|
| main jar (relate law; no binding) | - | - | 29.8% | 15.4% (no links: 52.1%) | - |
| variant jar, BIND v1 | 30% | 48% | 31.7% | 10.1% | 9.6% |
| variant jar, BIND v2 | 22% | 37% | **44.9%** | 10.2% | **0.35%** |

**Blind Sandbox Grid** (RESEARCH section 42): the same as the main jar on the maze, the arm and the
noisy arm; reversed controls 0% (RELABEL is never reached, because no episode is good enough to be taught);
6-10 relabels per run, 0 reverts; 5.3-6.2 W.

Open: RELABEL is either fast but jumpy (v1) or calm but slow (v2); BIND v2 stops chance binding, but
quarters shared by several classes still join them into one group.

## Run (from anywhere)
```
python3 variant_jar/relabel2_test.py
SEED=0 python3 variant_jar/bind2_test.py [control]
```
`SMOKE=1` gives a tiny bug-check run. Results go to `results/`; prompts in `prompts/`, predictions
(committed before each full run) in `predictions/`, logs in `logs/`.
