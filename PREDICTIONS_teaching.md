# Predictions: MACHINE TEACHING (written and committed BEFORE the test seeds run)

A machine teaches a machine. TEACHER: Qwen2.5-7B-Instruct (4-bit, local, greedy), asked each question once
(teacher_pool.py, cached in teacher_pool.json). STUDENTS see only questions and the teacher's answers, never the truth,
and are scored against the truth on questions they never saw (teaching_test.py).

| task  | question                         | student is taught         | teacher on the whole pool |
|-------|----------------------------------|---------------------------|---------------------------|
| add   | a + b, a, b in 0..99             | 600 answers (6% of pairs) | 100% right                |
| mod17 | (a + b) mod 17                   | 145 of the 289 pairs      | 48% right: 137/153 when a + b < 17, 3/136 when it wraps (it never reduces correctly) |
| dsum  | sum of the digits of a 4-digit n | 1,000 answers             | 66% right; errors mostly small (+1: 238 of 674, +-2, +3) |

Students:
- **JAR**: combining jar (structure law v3 + combination law v1) with the ROBUST BODY, learned by two TWINS; it answers
  only when both twins give the same answer.
- **JAR PLAIN**: the same twins without the robust body.
- **BACKPROP**: an MLP on one-hot parts, AdamW, weight decay 1.0, the step picked on 10% of the TEACHER's answers.

## What was done on the dev seed (129) before writing this, all of it

- I looked at the teacher's error pattern (the table above) before writing the body.
- **The robust body, final form:**
  - a cell's residual is the median of its facts' residuals;
  - a fact is set aside from the consensus when it is outside its own fit margin (0.05 L / 3) AND worse than twice the median fact;
  - a cell whose facts are all set aside uses all of them;
  - flagged facts are set aside instead of freezing their symbols.
  - The rounds cap went from 3,000 to 10,000. Twins are capped at 150 s each.
- **Rules tried and rejected on dev:**
  - the cutoff max(0.5, 2 x median) let the off-by-one errors through (digit sums: twins answered 0% and 2%);
  - setting a fact aside only when all its cells fit (digit sums 0%);
  - judging a fact against the median of each of its own cells (digit sums 1-2%, addition 0-9%).
  - The first form of the chosen rule had no fallback, and a cell with every fact set aside was pulled to phase 0. That was fixed.
- **Known cost:** the robust body HURTS clean learning. On the dev seed, the robust jar answered 0% of addition while the plain jar answered 26%.
- **Backprop on dev:** weight decay 0, 0.01, 0.1 and 1 were all tried; all memorize and none generalize (addition 0%, mod 17 2%, digit sums 15-21%).
- **Dev results (seed 129), right / wrong / abstain:**
  - digit sums: JAR 76/1/23, teacher 68%, JAR right on 70% of the questions the teacher got wrong, never copying its error; BACKPROP 21/79/0;
  - addition: JAR 0/0/100, JAR PLAIN 26/0/74, BACKPROP 0/100/0;
  - mod 17: JAR 6/0/94, BACKPROP 2/98/0.

## Predictions for the test seeds 130, 131, 132 (fresh)

**T1. The student surpasses its teacher (digit sums, a teacher right 66% of the time).**
- On at least 2 of 3 seeds, JAR is right on MORE unseen questions than the teacher is on the same questions.
- On those seeds JAR is >= 60% right and <= 3% wrong.
- On the questions the teacher gets wrong, JAR is right >= 50% of the time and copies the teacher's error <= 3% of the time.

**T2. Backprop copies the teacher and generalizes badly.**
- BACKPROP right <= 30% on digit sums, <= 5% on addition and <= 10% on mod 17, on every seed.
- It is wrong on everything it does not get right (it never abstains).

**T3. What the teacher never showed is not invented (mod 17).**
- The facts never show the wrap-around: the teacher is almost always wrong there.
- JAR is <= 20% right and <= 2% wrong; it abstains on the rest.
- The robust body does not turn the teacher's systematic error into confident wrong answers.

**T4. A perfect teacher, 6% of the pairs (addition).**
- JAR PLAIN is 10-50% right and <= 1% wrong.
- JAR (robust) is <= 10% right: the robust body costs clean learning (known from dev).
- BACKPROP <= 5%.

**T5. The jar is almost never wrong.**
- Every JAR and JAR PLAIN arm is <= 3% wrong on every task and seed.
- BACKPROP is >= 70% wrong on every task and seed.

**T6. It is cheap.**
- No gradients. The jar takes under 5 minutes per task per seed on the CPU, with both twins included.

**Failure.** A failed prediction is reported as failed. In particular, if T1 fails, the jar did NOT surpass its teacher.

## Results (seeds 130, 131, 132), right / wrong

| task | teacher | JAR | JAR PLAIN | BACKPROP |
|---|---|---|---|---|
| digit sums | 65.3, 63.8, 65.1 | 75.4 / 0.4, 78.0 / 0.2, 76.9 / 1.0 | 0 / 0 (x3) | 22.3 / 77.7, 20.6 / 79.4, 18.4 / 81.6 |
| mod 17 | 48.6, 45.8, 50.7 | 1.4 / 0, 9.7 / 0, 20.8 / 0 | 0 / 0 (x3) | 1.4 / 98.6, 0.7 / 99.3, 3.5 / 96.5 |
| addition | 100 (x3) | 0 / 0, 0.1 / 0, 0 / 0 | 18.1 / 0, 4.4 / 0, 1.3 / 0 | 0 / 100, 0.5 / 99.5, 0 / 100 |

On the questions the teacher got wrong (digit sums):
- JAR right 72%, 68%, 74%; copied the teacher's error 0%, 0%, 0%;
- BACKPROP right 15%, 15%, 13%; copied 17%, 16%, 16%.

Verdicts:
- T1 PASS (3/3).
- T2 PASS.
- T3 FAILED on seed 132: 20.8% right > 20%. Wrong was 0% on all seeds, and the jar was right on 0% of the teacher's wrong answers.
- T4 FAILED: JAR PLAIN on addition was 18, 4 and 1% against 10-50%. The other parts of T4 held.
- T5 PASS (jar at most 1.0% wrong; backprop at least 77.7% wrong).
- T6 PASS (18-134 s per task).
