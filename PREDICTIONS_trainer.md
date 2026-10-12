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
