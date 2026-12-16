# Predictions: PREDICTABILITY UNDER SCALING, the flagship jar against neural nets of the same size

Written and committed BEFORE any fresh seed runs.

**The user's request (2026-12-17):** "run the scaling test on the flagship jar, huge test that proves it ties the neural net of
same size"; then "we can always make it cheaper, my goal is it shouldn't be unpredictable like neural net".

A test cannot be set up to prove a tie. This one measures whether there is one, and which learner can be predicted. Cost is
recorded but is not a criterion.

## Setup (`predictability/`)

**Track A, scale.** a + b = c (mod p), p = 97, 307, 997, 3,001 and 9,973. At each size every learner gets the same training facts
and answers the same 2,000 held-out questions. Degree d = 3 x facts / p.

**Track B, kinds of task** (about 100 symbols). Three that fit the jar's form (add, times, squares) and two that do not
(a^2 + ab + b^2; composing shuffles of 5 things, where order matters).

| learner | size | trained by |
|---|---|---|
| jar | twins of 16 phases per symbol = 32p numbers | the laws: structure v3 + derivation v2, corrected body (section 76), search in C (bit-for-bit the same) |
| same form | 32 phases per symbol = 32p + 1 numbers | backprop (Adam, cross-entropy) on the jar's own representation |
| same size net | at most 32.7p parameters: embedding, one ReLU layer, answers | backprop (AdamW) |
| big net | 128-wide embedding, 512 hidden units: 5x to 50x the jar up to p = 997 | backprop (AdamW) |

- The jar has one setting for every size and task. The nets' learning rate and weight decay were tuned on dev seed 199 for
  p <= 997, with a decay schedule added because they stalled without it. For p >= 3,001 they keep the p = 997 settings.
- Every net may also abstain the way the jar does, by answering only where two copies agree.
- Fresh seeds: 300-304 (p <= 997), 300-302 (p = 3,001 and track B), 300 (p = 9,973).
- If a learner does not cross 90% on its grid, its grid is extended upward by factors of 1.4.

**Disclosed:** on dev seed 199 I already saw the jar at p = 3,001 (0% at degree 34, 100% at degree 48). So 3,001 is not a blind
forecast for the jar. No learner has been run to a result at p = 9,973. The forecast for that size is written to
`results/forecast_9973.json` and committed before it runs.

## Scoring (`analyse.py`, fixed now)

- **Data needed:** the degree at which the median seed crosses 90% right.
- **Tie rule, jar against a same-size rival:** TIE if the data needed is within a factor 1.5 either way at 3 or more of the 4 sizes
  up to 3,001. JAR AHEAD if the rival needs more than 1.5x at 3 or more. RIVAL AHEAD if it needs less than 1/1.5 at 3 or more.
  Otherwise MIXED.
- **Predictable means:** (a) the forecast for the unseen size is within a factor 1.25; (b) few coin-flip cells (same setup, different
  seed, 90% crossed or 10+ points apart); (c) it does not give wrong answers without a warning; (d) two copies do not contradict each
  other; (e) its answers do not change when it trains on.

## Predictions

- **P1 The jar needs less data than every net at every size.** Same form: 1.3x to 3.5x the jar's data. Same size net: at least 5x.
  Big net: at least 4x. So against the ordinary net the verdict is JAR AHEAD; against the same form it is JAR AHEAD or TIE.
- **P2 Data laws.** Jar: degree grows like p^0.45 to p^0.60 (theory: the square-root law, section 71).
- **P3 Forecast for p = 9,973.** Jar within 1.25x. Same form within 1.5x. Same size net within 1.5x. Big net within 2x.
- **P4 Coin flips.** Every learner, the jar included, has some coin-flip cells near its threshold. I do not expect the jar to be
  clearly better on this one.
- **P5 Silent mistakes.** The jar is at most 0.5% wrong in every single run. Every net has runs over 90% wrong. Letting the nets'
  twins abstain removes most of that but leaves runs over 2% wrong.
- **P6 Contradictions.** Two jars contradict each other on at most 0.1% of questions at any cell. Two nets do on over 50% at their
  worst cell.
- **P7 Training on.** The jar's answers do not change at all. The nets' do, by more than 20% at their worst cell.
- **P8 The training signal.** At least 5 net runs have near-zero training loss and are under half right.
- **P9 Outside the form.** On the two tasks that do not fit, the jar gets about 0% right and at most 1% wrong. On the shuffles task
  the nets pass 90%, so there the nets are far better.

A failed prediction is reported as failed.

## What this cannot show

It covers exact, rule-like tasks. On images the jar did not scale like backprop (section 58), and that stands.
