# CPU benchmark: the jar vs backprop and Forward-Forward. Predictions before any run (2026-10-10)

Machine: Apple M4 Pro (8 performance + 4 efficiency cores), macOS 26.5.2, torch 2.12.0, 8 threads.
Task: MNIST, (1) full data (55,000 training images, 10,000 test), (2) 10 examples per class (10
draws). Settings are the ones already picked on validation in earlier sections (no tuning here):
- jar: the hybrid (section 27, seed 0): feature + development laws, 128 patch cells, 20 unlabelled
  passes; concept cells rho 0.5 / 2 passes (full), rho 1.01 / 3 passes (10 per class). No gradients.
- backprop MLP 784-256-128-10, Adam 1e-3, batch 128, 10 epochs (full data only).
- backprop CNN (fewshot.py's: conv 16, conv 32, linear), Adam 1e-3; full: batch 128, 5 epochs;
  10 per class: 150 full-batch steps, weight decay 1e-3.
- Forward-Forward (section 25): 4 x 2,000, hard negatives, lr 0.1, theta 2, batch 100; full: 60
  epochs with Hinton's schedule, best validation epoch; 10 per class: 300 steps.
Measured: accuracy; training multiply-adds counted from the work actually done (backprop:
backward counted as 2 x forward; Forward-Forward: each layer's weight gradient as 1 x its forward,
plus the 10-label goodness passes that pick hard negatives; jar: every response, update and concept
comparison); training wall-clock and CPU seconds; inference multiply-adds per image; latency for
1 image and for 10,000 images.

## Predictions
| full data | jar | MLP | CNN | Forward-Forward |
|---|---|---|---|---|
| test accuracy | 98.27% (reproduces section 27) | 97.6-98.2% | 98.6-99.1% | 97.3-97.8% |
| training multiply-adds | 0.3-0.5 T | ~0.39 T | ~0.55 T | 650-720 T |
| training wall-clock | 15-30 min (per-patch Python loop) | 0.3-2 min | 0.5-3 min | 25-60 min |
| inference multiply-adds per image | ~4.2-4.4 M | 0.23 M | 0.66 M | 136 M |

| 10 per class | jar | CNN | Forward-Forward |
|---|---|---|---|
| test accuracy | 88.7% | 78-85% | 66-70% |
| training multiply-adds (labelled part) | < 0.1 G (100 comparisons x up to 100 cells x 3 passes) | ~30 G | ~5-6 T |
| plus unlabelled feature learning (once) | ~28-30 G | - | - |

Expected headline, honestly: the jar trains with roughly 1,500-2,500x fewer multiply-adds than
Forward-Forward at higher accuracy, and needs less labelled-data compute than anything else; but it
uses about the same as a small backprop MLP or CNN on full data, it is SLOWER than them in
wall-clock (unoptimized per-sample Python, not fewer operations), and it costs more per image at
inference than the MLP/CNN.
