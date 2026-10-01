# Jar vs MeZO (rematch, newer laws) and vs Forward-Forward: predictions before any run (2026-10-01)

## A. Fine-tuning rematch (finetune_v2.py)
Same task as finetune.py: a backprop network (784-256-128) pretrained on MNIST digits 0-4, adapted to
digits 5-9; same splits, seeds 0-2, budget 30,000 network runs (one run = 256 images through the
network; backprop's backward counts as two). Earlier: backprop 94.3% / 98.3%, MeZO 88.3% / 93.5%,
jar optimizer with dot + direction laws 85.9% / 91.1% (answer layer / last two layers).
Newer laws: the CONCEPT LAW replaces the part being tuned. "Answer layer": concept cells on the
frozen 128-number features. "Last two layers": concept cells on the frozen 256-number first-layer
features. No gradients, no weight changes; rho (0.5-0.9) and passes (1-3) picked on validation;
cap 2,000 concept cells. Budget: feature extraction counts as network runs, and all concept-cell
arithmetic is converted to network-run equivalents (multiply-adds / 59.9 M per run).
MeZO and backprop are rerun in the same script with their original learning-rate grids.

| | predicted |
|---|---|
| concept cells, answer layer | 90-94% (MeZO 88.3%): jar wins |
| concept cells, last two layers | 93-96% (MeZO 93.5%): coin flip |
| backprop | still best on last two layers (~98%) |
| concept-cell budget used | far below 30,000 run-equivalents |

## B. Forward-Forward (Hinton 2022), a strong supervised version (ff_test.py)
4 hidden layers x 2,000 ReLU units (Hinton's MNIST size); each layer's input length-normalized; the
label replaces the first 10 inputs (scaled to the image's maximum); positive = right label, negative =
a random wrong label; goodness = mean squared activity; loss softplus(theta - g_pos) + softplus(g_neg
- theta); each layer trained by its own Adam on its own loss (no backprop between layers);
prediction = the label with the highest goodness summed over layers 2-4 (Hinton's rule).
Settings picked on validation: full data, lr in {3e-4, 1e-3} x theta in {1, 2} judged after 2 epochs,
then up to 15 epochs keeping the best validation epoch; few-shot (MNIST, Fashion; 3 practice draws,
10 test draws), lr in {1e-3, 3e-3} x theta in {1, 2} x epochs in {30, 100}.
Jar numbers for comparison (patch features + concept cells, no gradients): MNIST 1/5/10/50 shot
59.9 / 82.1 / 88.7 / 94.8%, full 98.2-98.3%; Fashion 53.6 / 67.9 / 71.9 / 77.5%, full 84.0-86.2%;
CIFAR-10 40.0-45.6%.

| | predicted Forward-Forward | predicted winner |
|---|---|---|
| MNIST full (15 epochs; Hinton reports 98.6% at 60) | 97.5-98.6% | coin flip |
| Fashion full | 85-89% | Forward-Forward |
| CIFAR-10 full (fully connected) | 45-52% | Forward-Forward |
| MNIST 10 examples per class | 60-75% | jar (88.7%) |
| Fashion 10 examples per class | 55-68% | jar (71.9%) |
Honest framing: Forward-Forward uses gradients inside each layer (it removes backprop BETWEEN layers);
the jar uses none.

## Addendum, written before any TEST run (2026-10-01): Forward-Forward correction
Debugging on the training set and VALIDATION only (no test image touched): with the committed
learning rates (<= 3e-3) and random wrong labels, Forward-Forward sat BELOW chance on validation
(0.7%; deeper layers first learn to prefer wrong labels, and climb out only slowly: 0.4 / 2.9 / 4.5%
after 1 / 3 / 6 epochs on 20,000 images). Validation checks: Adam lr 0.03-0.1 (the value used by the
widely used public FF code) and Hinton's hard negatives fix it (92.4% validation after 3 short
epochs on 20,000 images). Changes, to make Forward-Forward strong and fair:
- negatives: Hinton's hard negatives (wrong label sampled in proportion to the network's own
  current preference among wrong labels), batch 100
- full data: lr {0.03, 0.1, 0.3} x theta {1, 2} judged after 2 epochs, then 60 epochs (Hinton's MNIST
  run) with his schedule (constant, then linear decay in the second half), best validation epoch
- few-shot: lr {0.03, 0.1} x theta {1, 2} x {300, 1000, 2000} steps (constant lr) on the 3 practice
  draws (validation), then 10 test draws. 100 epochs on 10 images per class was still at 5%: few-shot
  Forward-Forward needs ~10x more steps than the committed grid.
The predicted numbers in the table above are unchanged.
