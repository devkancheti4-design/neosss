# Predictions: MACHINES TEACHING MACHINES, a chain (written and committed BEFORE the run)

`chain_test.py`, fresh seeds 140, 141, 142. The task is the digit sum of a 4-digit number.

**The chain.**
- Generation 0 is Qwen2.5-7B (cached answers, about 66% right).
- Generation 1 learns from 1,000 of Qwen's answers.
- Generation k+1 learns ONLY from generation k's answers to 1,000 fresh questions. A jar teaches only what it answers; a
  backprop network answers everything.
- Every generation is scored against the truth on the same 2,000 held-out numbers.

**Two chains, each using the same machine at every generation:**
- the robust jar with twins (section 68);
- the MLP of section 68.

**Why this test.** When models are trained on the outputs of models, quality can decay from generation to generation
("model collapse": Shumailov et al., Nature 2024). The question is whether knowledge survives a chain of machines that teach
machines.

## What is known before the run

- Section 68: generation 1 is the same setup. The jar was 75-78% right with at most 1% wrong; backprop 18-22% / 78-82%.
- Theory (Prop 12b): the robust body hurts CLEAN data. From generation 2 on, the jar's teacher is almost never wrong, so the
  robust body may now cost something.
- Coverage: a jar abstains on every question that touches a cell it never locked. So generation k+1 never sees those symbols
  either, and cannot learn more than generation k covered.

## Predictions

- **C1 No collapse in the jar chain.** On at least 2 of 3 seeds:
  - the jar's right% at generation 4 is within 10 points of generation 1;
  - its wrong% is <= 2% at every generation.
- **C2 The backprop chain decays.** On 3 of 3 seeds:
  - backprop's right% at generation 4 is below generation 1;
  - its wrong% is >= 75% at every generation.
- **C3 The gap holds.** At every generation, on at least 2 of 3 seeds, the jar chain's right% is >= 3 x the backprop chain's.
- **C4 The jar chain stays above the original teacher.** On at least 2 of 3 seeds, every jar generation is right more often
  than Qwen (about 66%). My own odds: about 50/50, because of the coverage cap and Prop 12b.

A failed prediction is reported as failed.
