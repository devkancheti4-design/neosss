# A big model teaches, the jar replaces it on the laptop: predictions before any run (2026-10-11)

The user's idea: the jar as the adaptive part that lets a laptop get a big model's ability WITHOUT
downloading or running the big model. Honest scope: no method runs a big model without its weights;
what is tested is DISTILLATION: the big model answers a set of examples once, the jar learns those
answers, and afterwards only the small jar runs.

Teacher ("the big model"): Qwen2.5-Coder-0.5B, asked zero-shot ("Review: ... Sentiment (positive or
negative):", " positive" vs " negative"); measured earlier at 87.06% on 5,000 test reviews.
Corpus: 25,000 reviews from IMDB's UNLABELLED split, labelled by the teacher only (no human label is
used to train or to choose settings): 22,500 to learn from, 2,500 to choose settings (agreement with
the teacher). Test: the same 5,000 test reviews (human labels), plus agreement with the teacher.
Script: `distill.py`.

Students
- JAR-WORDS: concept cells on the review's words only (lower-cased words and word pairs, hashed to
  8,192 numbers, log term counts x inverse document frequency from the unlabelled corpus, unit
  length, centred). No neural network at all when it runs.
- JAR-GPT2: concept cells on GPT-2 (124 M, already cached) mean-pooled hidden states, each dimension
  standardized (label-free; fixes the scale problem seen in lm_adapt.py's frozen-feature run).
- Fair no-gradient references on the same inputs and teacher labels: ridge (closed form) and naive
  Bayes (words).
- Reference: the same students trained on HUMAN labels (22,500 IMDB training reviews).
Measured: test accuracy, agreement with the teacher, memory to run, multiply-adds per review, latency.

## Predictions
| | test accuracy | memory to run | multiply-adds per review |
|---|---|---|---|
| teacher (0.5 B model, zero-shot) | 87% | ~1 GB of weights | ~90 G |
| JAR-WORDS, taught by the teacher | 76-83% | ~66 MB (2,000 cells x 8,192) | ~16 M (~5,000x less) |
| ridge / naive Bayes on words, taught by the teacher | 82-86% | < 1 MB | ~16 k |
| JAR-GPT2, taught by the teacher | 76-84% | ~0.5 GB (GPT-2) + cells | ~22 G |
| students on human labels instead | +1-4 points over the same student taught by the teacher | | |

Expected, honestly: the jar learns most of the big model's ability (roughly 85-95% of its accuracy)
and runs with ~1/15 the memory and ~1/5,000 the compute of the big model; but a simple linear model on
the same words will likely match or beat the jar here, so the claim to test is "a small no-gradient
student can replace the big model on a laptop", not "the jar is the best student".
