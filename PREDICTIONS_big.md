# Big tests on bigger datasets: protocol and predictions, written before any run (2026-10-01)

The complete jar: one jar whose dots all carry every law. In these tests the operative laws are:
words: concept (every word its own concept cell), rule, replay, merge v2; images: feature,
development (layer-1 patch features), concept. The memory, routing, dot, direction and relate laws
are carried by every dot but have no work in these datasets (their gates stay closed: FOLLOW).

## B1 BATS 3.0 (40 relation types, 4 groups of 10)
- Vocabulary: the 100,000 most frequent GloVe-100 words (unit length).
- Pairs: (word, acceptable answers); kept if the word and at least one answer are in vocabulary.
  An answer is right if it is ANY acceptable answer.
- Per category: 50% train / 25% validation / 25% test (split seed 1); each val/test pair asked 3
  times with different training pairs of its category as context; cue and context words excluded.
- Jar: learn (rule law) -> replay -> merge v2; rho_r in {0.2..0.6} x landing in {0, 0.5-0.9} picked
  on validation (best effort: most right; careful: most right with <= 2% wrong); test once.
- Baselines on the same queries: 3CosAdd (one context pair); 3CosAvg with the category given
  (oracle); the jar without replay/merge.
- Body note: LANDS is measured for the WIN rule cell only (no other cell can APPLY without WIN).
## B2 MSR (8,000 questions, 16 grammar types): same protocol, pairs from its rows.
## B3 Fashion-MNIST (70,000 clothing images): the development-law pipeline exactly as for MNIST
  (128 layer-1 cells on 7x7 patches, 20 passes), concept cells few-shot (k = 1, 5, 10, 50) and full
  data; baselines: concept cells on raw pixels, nearest neighbour, backprop MLP and CNN (the
  fewshot.py protocol).

## Predictions
| test | predicted |
|---|---|
| B1 3CosAdd overall | 30-40% (inflectional ~60-70, derivational ~25-40, encyclopedic ~25-35, lexicographic ~5-15) |
| B1 jar best effort | 3CosAdd + 2 to 8 points; fewer wrong answers; lexicographic stays low (~10%) |
| B1 jar careful | 15-30% right at <= 3% wrong |
| B2 3CosAdd | 55-65%; jar best effort +0 to 6 points |
| B3 Fashion k = 10: raw-pixel concepts / patch features / backprop CNN | ~62-68% / 68-76% / 68-75% |
| B3 Fashion full data: raw-pixel concepts / patch features | ~83-85% / 84-88% |
Why lexicographic stays low: synonyms, antonyms and hypernyms are not consistent shifts in word
vectors, so no averaging of shifts can fix them.
