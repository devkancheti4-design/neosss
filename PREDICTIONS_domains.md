# Many domains in sequence around one LLM oracle, few examples each: predictions before any run (2026-10-11)

The user's idea: the jar learns from few examples and never forgets, so a jar built around one large
language model (the oracle) can cover many domains, one after another, cheaply. Test: `domains_test.py`.

Oracle: Qwen2.5-Coder-0.5B, frozen (mean-pooled hidden states of layers 12 / 16 / 20 / 24; IMDB's are
reused from lm_adapt.py). Four domains, learned in this order, 8 labelled examples per class each:
1. IMDB sentiment (2 classes)   2. AG News topic (4)   3. emotion (6)   4. TREC question type (6).
(Banking77 was approved but is not loadable in the current library format; not used.)
Each domain: a labelled pool (draws), a validation set (settings), a test set (IMDB 2,000 of the 5,000
used before, AG News 2,000, emotion 2,000, TREC 500). Features are standardized per dimension with
statistics from that domain's UNLABELLED pool (label-free; fixes the scale problem of section 33).
Settings (layer, rho/penalty, passes) chosen on 3 practice draws scored on validation; 5 test draws.

Methods
- PROMPT (the oracle alone): zero-shot, the label words in the prompt, highest-scoring label word.
- JAR: one concept-cell pool per domain (concept law). Old pools are never touched again.
- PROBE: ridge per domain (no gradients), same features and selection.
- LoRA, one adapter per domain (gradients; lr 1e-3, 100 steps of 8, as picked on IMDB in section 33),
  3 draws per domain.
- LoRA in sequence: ONE adapter trained domain after domain (a head per domain), 3 sequences; each
  domain measured right after it was learned and again at the end (forgetting).
Domain known at test time (task-aware), the usual multi-domain setting.

## Predictions (8 examples per class)
| domain | prompt | jar | probe | LoRA per domain |
|---|---|---|---|---|
| IMDB | 87% | 72-84% | 74-82% | 60-75% |
| AG News | 55-80% | 75-86% | 76-86% | 60-82% |
| emotion | 25-45% | 30-45% | 30-45% | 25-45% |
| TREC | 25-50% | 50-72% | 52-75% | 40-70% |

| | predicted |
|---|---|
| forgetting, jar and probe | exactly 0 (separate pools / heads on a frozen oracle; by construction) |
| forgetting, LoRA in sequence | earlier domains drop 5-30 points by the end |
| compute to add a domain | jar and probe: one oracle pass over 8 x classes examples; LoRA: ~100x more (100 steps x 8 x forward + backward) |
| jar vs probe | within +-4 points of each other on every domain (coin flip which is higher) |
Honest expectation: both frozen-oracle students (jar and probe) beat LoRA on keeping old domains and on
cost; the prompt wins where the label names say it all (IMDB); the jar is NOT expected to clearly beat
the probe. What would support "the jar is the best few-shot learner here": jar > probe on most domains.
