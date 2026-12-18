# Predictions: a small net hallucinates Python, the jar judges (written before the run)

The user asked (2026-12-18): "let a small neural net hallucinate on Python basics, give the jar the truth logic to check
against, live dashboard"; and "teach logic to the jar, not hardcoded facts, so it will generalize".

The setup is in `run.py`. There are 12 questions, each a function f(a, b) on whole numbers up to 96: 8 whose rule fits the jar's
form and 4 controls that do not (mixed, max, abs_diff, floor_div). The jar is shown 25% of the correct examples. The small net,
Qwen2.5-Coder-0.5B, writes 10 tries per question at temperature 1.0. Seed 300.

- C1 On at least 7 of the 8 in-form questions the jar answers 90% or more of the inputs it never saw, with 0 wrong answers.
- C2 The jar never accepts wrong code on a question it judges (0 wrong tries let in), and never refuses a right try.
- C3 On the 4 controls the jar says "cannot judge" every time: it is silent, not wrong.
- C4 The ordinary unit test on the same 25% examples agrees with the jar on 95% or more of the judged tries. Honest expectation:
  the jar adds little over that test here. Its extra value would only show on code that is right on the shown examples and
  wrong on the others.
- C5 The small net's first try is right on 3 to 6 of the 12 questions. Taking the try the jar accepts is right on every in-form
  question where any try is right.

## Results (seed 300, 2026-12-18): all five predictions passed

- C1 passed: on all 8 in-form questions the jar answered 100% of the inputs it never saw, 100% right, in 0-2 s each.
- C2 passed: of 80 tries it judged, the jar accepted 52 and rejected 28. It let in 0 wrong tries and refused 0 right ones.
- C3 passed: on all 4 controls it said "cannot judge", answering 0-0.2% of the inputs with 0 wrong answers.
- C4 passed: the unit test on the same 25% examples agreed with the jar on 80 of 80 tries (100%). Here the jar added nothing
  over an ordinary test: no try was right on the shown examples and wrong on the others.
- C5 passed: the small net's first try was right on 5 of 12 questions. Taking the try the jar accepts was right on 8 of 8
  in-form questions. Overall the net wrote 74 of 120 tries right.
