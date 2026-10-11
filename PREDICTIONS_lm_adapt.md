# Adapting a language model: the jar vs LoRA (Soup's method). Predictions before any run (2026-10-11)

Model: Qwen2.5-Coder-0.5B (494 M parameters, 24 layers; already cached, fp16/bf16 on the Mac's MPS
GPU). Task: IMDB sentiment (already cached): 22,500 training reviews, 2,500 validation (held out of
the training split), first 256 tokens of each review. Test: all 25,000 test reviews for full data; a
fixed stratified 5,000 of them for 16 examples per class (10 draws, settings picked on 3 practice
draws scored on validation). Script: `lm_adapt.py`.

Methods
- JAR (no gradients, model frozen): concept cells (concept law) on the model's mean-pooled hidden
  state; layer (12 / 16 / 20 / 24), rho and passes picked on validation; at most 2,000 cells.
- LINEAR PROBE (no gradients): closed-form ridge on the same features, layer and penalty on validation.
- ZERO-SHOT: prompt "Review: ... Sentiment (positive or negative):", compare " positive" vs " negative".
- LoRA (gradients, the method Soup uses): rank 8 on the query and value projections of all 24 layers
  plus a linear head on the mean-pooled last hidden state, AdamW, batch 8; full data: 1 epoch, learning
  rate {1e-4, 3e-4} picked on validation after 2,000 training reviews; 16 per class: 100 steps,
  learning rate {1e-4, 1e-3} picked on the practice draws.
Compute counted as multiply-adds of the language model (~358 M per token for the non-embedding
weights) plus every jar comparison; LoRA's backward pass counted as 1x forward (activation gradients
through all layers; the adapter weight gradients are tiny).

## Predictions
| | jar | linear probe | zero-shot | LoRA |
|---|---|---|---|---|
| full data, test accuracy | 84-89% | 88-92% | 65-85% | 91-94% (best) |
| 16 per class, test accuracy | 68-82% | 60-80% | (same as above) | 55-80%, unstable |
| model multiply-adds to adapt, full | ~2 P (one forward pass over the training set) | same as jar | 0 | ~4-5 P (1 epoch forward + backward, plus the rate search) |
| compute to adapt, 16 per class | ~0.01 P (32 reviews) | same | 0 | ~2 P (100 steps x 8 reviews x 2, x runs) |

Expected, honestly: with all the data, LoRA's gradient training wins on accuracy; the jar costs about
half of LoRA's compute and does not touch the model's weights. With 16 examples per class the jar
should be competitive or better at a tiny fraction of the compute. This tests the jar against Soup's
METHOD (LoRA) on one small model and one task; it does not test Soup's software or its scale.
