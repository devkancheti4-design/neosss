# CLASSIC LEARNING TESTS of jar learning: predictions (written before the first run of learning_tests.py)

The user: "it's a new way of learning, jar learning, just like ML; those are the tests I want" (chose all four).
Small, exact, low memory; rival: backprop MLP. The jar learns with its own laws only:
- L1-L3: the CONCEPT LAW with a teacher (labelled prototypes; vigilance rho picked on validation, or rho 1.01 = one cell per
  example, as in the few-shot tests), every example shown once;
- L4: the INFERENCE LAW (D = B + C - A mod 256) computes; the jar learns from training sequences WHICH analogy pattern of
  earlier terms predicts (credit per pattern cell), uses the most-credited pattern that reproduces the new sequence's
  shown terms, and abstains when none does.

| test | jar | backprop MLP |
|---|---|---|
| L1 a + b mod 97, learn from half the table, answer the other half (one-hot symbols) | <= 3% (prototypes have no way to discover the structure of symbols) | >= 50% with weight decay in 5,000 steps (it learns embeddings; may "grok") |
| L2 XOR (all 4) | 100% | 100% (a linear model: <= 75%) |
| L2 10-bit parity, held-out half | <= 10% (the nearest stored string differs by one bit: always the wrong parity) | 40-60% (chance) |
| L3 digits 8x8, 1 / 5 / 10 / 50 per class | ahead at 1 and 5 by >= 5 points, within 3 at 50; >= 100x fewer multiply-adds | behind with few examples |
| L4 continue unseen arithmetic and Fibonacci sequences | 100% exact | below 100% exact (regression is approximate) |
| L4 geometric (x2, x3) sequences | abstains on 100%, 0% wrong (its law is additive) | answers all, mostly wrong outside its training range |
