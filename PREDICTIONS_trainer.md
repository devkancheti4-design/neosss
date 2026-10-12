# Predictions: THE JAR AS A TRAINING METHOD THAT TRAINS OTHER MACHINES (written and committed BEFORE the run)

`trainer_test.py`, fresh seeds 160, 161, 162. Task: the digit sum of a 4-digit number.

**The question.** In a future where machines train machines, does a machine trained by a jar learn better than one trained
directly by the noisy machine (Qwen-7B, about 66% right)?

**Setup.**
- The jar learns (robust twins) from 1,000 of Qwen's answers.
- It then trains a backprop student by answering fresh questions. It teaches only what it answers.
- Every student is the section-68 MLP. All are scored on the same 2,000 held-out numbers against the truth.
- Students:
  - A1 / A2: trained by Qwen directly (1,000 / 2,000 answers);
  - B1 / B2: trained by the jar (its answers to 1,000 / 5,000 fresh questions);
  - T1 / T2: trained on true answers (1,000 / 5,000), for reference.

## What is known before the run

- Section 68: the jar learning from Qwen is 75-78% right with at most 1% wrong. The MLP taught by Qwen is 18-22%.
- Section 72: facts the jar teaches are 97-100% right.
- The MLP's own ceiling on this task (taught the truth) has never been measured.
- The jar abstains on 15-35% of questions, and its answered questions may lack some (position, digit) values. A student it
  trains may therefore never see them.

## Predictions

- **P1 The jar trains better than Qwen does.** On 3 of 3 seeds, B1 is right on more held-out numbers than A1, with the same
  number of questions asked.
- **P2 A jar-trained student with more questions beats a Qwen-trained student with all of Qwen's answers.** On 3 of 3 seeds,
  B2 > A2.
- **P3 The jar's answers are nearly as good as the truth for training.** On at least 2 of 3 seeds, B2 is within 10 points of
  T2.
  - I am least sure of this one: the jar's coverage gaps may cost more.
- **P4 What the jar teaches is right.** The answers it gives its students are >= 95% right on 3 of 3 seeds, against about 66%
  for Qwen.

A failed prediction is reported as failed.

## Results (seeds 160 / 161 / 162), right % on 2,000 held-out numbers

| machine | taught | right % of what it was taught | right on held-out |
|---|---|---|---|
| Qwen (the noisy teacher) | - | - | 66% on its own answers |
| the JAR (learned from 1,000 Qwen answers) | - | - | 77.8 / 68.6 / 69.4 (0.1% wrong, the rest abstained) |
| A1 student trained by Qwen, 1,000 questions | 989-993 | 65-67% | 14.8 / 16.9 / 18.9 |
| A2 student trained by Qwen, all 2,000 | 1,983 | 67% | 25.3 / 25.0 / 26.2 |
| B1 student trained by the jar, 1,000 questions | 676-777 (the jar answers ~70%) | 99.7-100% | 29.3 / 24.1 / 25.0 |
| **B2 student trained by the jar, 5,000 questions** | 3,471-3,839 | 99.7-99.9% | **79.0 / 71.7 / 72.4** |
| T1 student trained on the truth, 1,000 | 1,000 | 100% | 35.5 / 35.1 / 35.2 |
| T2 student trained on the truth, 5,000 | 5,000 | 100% | 99.9 / 99.6 / 99.7 |

**Verdicts:**
- **P1 PASS (3/3):** B1 > A1, even with fewer answers (676-777 against about 990).
- **P2 PASS (3/3):** B2 > A2, by about 3×.
- **P3 FAIL:** B2 is 21-28 points below T2, not within 10. The jar's coverage gaps (it abstains on 22-31% of questions) cost
  more than predicted.
- **P4 PASS (3/3):** 99.7-100% of what the jar taught was right.
- **Not predicted:** the student the jar trained is right MORE often than the jar itself on 3 of 3 seeds (79.0 vs 77.8,
  71.7 vs 68.6, 72.4 vs 69.4). It answers everything and fills in questions the jar abstained on.
