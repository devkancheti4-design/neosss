# Concept law (generalization step 1): predictions, written before any run (2026-10-01)

Law: dotlaw/originals/concept.c, self-check CLEAN (0 failed, all 2^32 inputs).
Body: pool of concept cells; s_i = cosine between a cell's prototype and the input (pixels,
centred by the mean unlabelled training image); answer = label of the most similar committed
cell. Static images, so the non-pool jar dots (FOLLOW) play no part here. Settings (vigilance
rho, passes over the examples) picked on 3 practice draws scored on validation, exactly as in
fewshot.py; scored on 10 fresh draws on all 10,000 test images.

## Math
- LEARN with step 1/n makes a prototype exactly the mean of the inputs it won: a concept.
- rho above every similarity -> every example gets its own cell -> the law is exactly 1-nearest-
  neighbour by cosine. Lower rho -> cells average several examples (class sub-means). So the law
  can do at least as well as cosine 1-NN, if validation picks well.
- Cover-Hart: 1-NN error <= 2x the best possible error, asymptotically.

## Predictions
P1 (S1, k = 10): 72-78%, at or above the pixel nearest-neighbour baseline (72.7%), about double
   today's jar (35.9%). k = 1: about the same as nearest neighbour (one example per class, nothing
   to average).
P2 (S2): 93-96% on the full test set with <= 2,000 cells. Uncertain: once 2,000 cells are used,
   later mistakes can only REPEL, and averaging on raw pixels is weaker than 1-NN on all 55,000.
P3 (S3): NOT unchanged. The law's comment says S3 follows from the ladder, but REPEL changes an
   old concept whenever it wins (wrongly) for a new digit, so some 0-4 prototypes will move; and
   new 5-9 concepts can capture 0-4 test images. Predicted: drift > 0, and a drop of a few points
   on digits 0-4. Freezing old cells (routing-law style) should make drift exactly 0, leaving only
   the competition effect.
