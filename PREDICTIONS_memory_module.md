# Can the jar be the memory part of a text-writing system? Math and predictions (before any run)

Written 2026-09-30, before `memory_module_test.py` was run. Jar: the trained 128-player,
32-symbol memory jar (scale/K32_N128, seed 71). A writing system would hand the jar a word
EMBEDDING (a dense vector e in R^32) instead of a one-hot symbol.

## M1. Keeping: storage is exact
After CLEAR then TAKE, a memory cell sits at t(e) = 3 * g * tanh(W e) and HOLD copies it every
step, so the held state after D steps equals t(e) exactly, for any D.
**Prediction P1:** held cell positions after 1,000 noisy steps differ from t(e) by exactly 0.

## M2. Storing a word from a big vocabulary
Decoding by nearest stored template is an affine linear readout:
  argmin_k |z - t_k|^2 = argmax_k ( t_k . z - |t_k|^2 / 2 ).
So ANY number of distinct templates can be decoded exactly by a linear readout (one output
per word). The earlier bound 3c >= K - 1 was for arbitrary labellings; one point per word needs
only distinct points, and distinct embeddings give distinct points (tanh is injective; W is
random).
**Prediction P2:** exact reads decode 100% at K = 32, 1,000, 10,000 and 50,000 words.

## M3. Storing under noisy reads (what limits capacity in practice)
With read noise of r (in units of each coordinate's spread), a word is confused with another
at distance ~ sqrt(2 d) when noise pushes it halfway: per pair Q(sqrt(d / 2) / r); union bound
  P_error <= (K - 1) * Q( sqrt(d_eff / 2) / r ).
The templates are (almost) a linear image of a 32-dim embedding, so d_eff = min(3c, 32) = 32,
not 3c: the jar holds at most what the embedding carries.
**Prediction P3:** at K = 50,000, near-perfect for r <= 0.5 (bound ~ 1e-11), failing around
r ~ 1 (bound ~ 1.6); smaller vocabularies tolerate more noise.

## M4. Looking up by content (key -> value)
Store n (key, value) pairs in 2n slots; given a query key, answer its value. The answer is a
selection: value_i where key_i = query. This is not an affine function of (keys, values,
query) for n >= 2 (with two pairs it contains a multiplexer, which is not linearly
separable). Memory cells are out of the game, so the query never interacts with them inside
the jar. A linear readout can at best always answer one fixed slot.
**Prediction P4:** jar + linear readout ~ 1/n (n = 4: ~25%); a host that compares the query with
each stored key (a dot product, as attention does) and reads that slot: 100%.

## M5. Size
One stored word = 3c numbers (c memory cells, 3 coordinates each), ~100 here. A transformer
keeps 2 * width * layers numbers per word, but those carry context, not just the word's
identity.

## What would count as "yes"
Yes as exact, compact word storage that a host model reads and searches (P1-P3 hold, and P4
host lookup = 100%). Not by itself as a memory that can look things up (P4 linear ~ 1/n).
