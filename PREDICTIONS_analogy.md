# Rule law on real data (word analogies): predictions, written before any run (2026-10-01)

Data: GloVe 100-d vectors (Wikipedia + Gigaword, 400k words; the 30,000 most frequent kept, the
usual restriction), unit length; Google analogy set (14 categories). Every word is its own
concept cell (concept law with vigilance above every similarity). Each category's distinct word
pairs (both words in the vocabulary, each pair assigned once) are split 50% train / 25%
validation / 25% test. The jar learns rules from ALL training pairs mixed together, never told
the category. Each val/test pair (a, b) is asked 3 times, each with a different training pair of
its category as context: "x0 -> y0, a -> ?". As in every word-analogy evaluation, the cue and the
context words are excluded from the answer (in this space x + r usually lies closest to x itself).

Settings picked on validation, then the test is run once:
  careful      the setting with the most right answers among those with <= 2% wrong
  best effort  the setting with the most right answers, ignoring wrong answers
over rho_r in {0.2, 0.3, 0.4, 0.5, 0.6} and landing threshold in {0, 0.5, 0.6, 0.7}.

Baselines on the same queries (always answer):
  3CosAdd      the classic method: a + (y0 - x0), one context pair
  3CosAvg      a + the mean offset of the category's training pairs, GIVEN the category (oracle)

## Math and expectations
- Real analogy offsets are only roughly parallel: within a category their cosines are ~0.3-0.7,
  across categories ~0-0.3, so rule vigilance must be low and categories can merge or split.
- Averaging many offsets (what a rule cell does) beats a single pair (3CosAvg > 3CosAdd is a
  known result), so if the jar's rule cells recover the categories it should beat 3CosAdd.
- The no-hallucination guarantee only comes from abstaining: on real data a <= 2% wrong rate
  needs a strict landing threshold, so coverage will be small.

## Predictions
| method | right | wrong | abstain |
|---|---|---|---|
| 3CosAdd (one pair) | 55-70% | rest | 0 |
| 3CosAvg (oracle category) | 60-75% | rest | 0 |
| jar, best effort | 50-70% | 25-45% | <= 10% |
| jar, careful (<= 2% wrong on validation) | 5-25% | <= 3% | most |
Uncertain: whether the careful setting exists at all with useful coverage; and whether the jar
beats 3CosAdd (it needs its unsupervised rule cells to match the categories).
