# Rule law (generalization step 3): predictions, written before any run (2026-10-01)

Law: dotlaw/originals/rule.c, self-check CLEAN; Python port matches the compiled C on all 256
bytes. Body: rule_jar.py. Test: rule_test.py.

## Setup (synthetic, as the prompt's U1-U5 specify)
200 base concepts a (random unit vectors in R^64), 5 hidden rules r_k (random, length 1).
Vocabulary = bases, every one-step target a + r_k, and every two-step target a + r_A + r_B:
3,200 concepts, each with its own concept cell (concept law, unlabelled, rho_c = 0.9). Training:
20 example pairs per rule (100 pairs from 100 bases), shuffled, rule identity never given. Test
cues: the other 100 bases, never in any pair. Rule vigilance rho_r = 0.8 (fixed, not tuned).

## Math
- One rule cell per rule: different rules' offsets have cosine ~ +-0.13 (random in R^64), far
  below 0.8; examples of one rule have cosine 1 (noise-free). Each cell's offset is the exact mean.
- Noise-free, x + r_k is EXACTLY the target concept: cosine 1, so U1 and U5 (offsets add) ~100%.
- Noise f (per-example offset noise of size f x |r|): rule error ~ f / sqrt(20); context offset
  cosine ~ 1 / sqrt(1 + f^2). Learning and querying both need cosine >= 0.8, i.e. f <= 0.75.
  The nearest wrong concept is about |r| = 1 away, so landing stays right until far larger noise.
  So past f ~ 0.75 the jar should fall SILENT (abstain), not answer wrongly.
- Unlearned context (U2): offset to an unrelated concept has cosine ~0.58 or less with any rule:
  no resonance, so the jar abstains.
- Exceptions (U4) are answered by their own relate link first; shown to the rule law too, each
  makes a one-example rule cell that is never CONFIRMED, so it can never answer.

## Predictions
| test | target | predicted |
|---|---|---|
| U1 unseen cues | >= 90% right, <= 2% wrong | >= 99% right, 0% wrong |
| U2 unlearned context | >= 95% abstain | ~100% abstain |
| U3 noise 10% | >= 85% right | >= 99% right |
| U4 exceptions / regular cues | >= 95% own partner; U1 still met | ~100% / ~100% |
| U5 two rules in a row | >= 80% right | ~100% right |
| sweep (not a target): noise 30 / 50 / 75 / 100% | - | right >= 95% up to 50%; mostly ABSTAIN at 75-100%; wrong <= 2% throughout |

Honest caveat: U1-U5 are idealized (rules are exact shifts), so the math says they should be
near perfect; they test the machinery and the no-hallucination guarantee. Real data (word
analogies, where shifts are only approximate) is the hard test and is not run here.
