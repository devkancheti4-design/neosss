# Superoptimizer prompt: THE SPEED LAW (call the big net only where it is needed; lossless, decoder-reproducible)

```text
TASK
Author THE SPEED LAW for the jar, in the same form as the other laws: for ONE step of decoding (one position in one page),
one byte of measured facts in, one act out. Branchless lanes, priority by lowest set bit (EMIT(m) = m & -m, then ctz),
an independent branchy oracle, and a self-check main() that verifies:
- agreement with the oracle on all 256 words;
- totality over all 2^32 inputs;
- that every act stays in range BY CONSTRUCTION;
- monotonicity of every gate and hazard you declare;
- every rule below;
- the flip test for every bit you call inert;
- the act partition counts;
- that no two rules demand different acts on any word.

WHY THIS LAW (what the tests showed, 2026-12-18 to 2026-12-20)

Structured hallucination compresses well: on enwik9 the frozen 7B net + the jar's exact rules gave 0.5555 bits per byte
(69.44 MB of pages), and the jar's rules cut the net's bits by 8-13% at every size. Any single page decodes on its own.
But it is SLOW: the big net is called once per token, in order, so one 31 KB page took ~50 minutes to decode on this Mac.
That blocks every real use (opening a page on a laptop or a phone).

Most positions do not need the big net:
- the jar's rule state already fixes the next bytes (closing ]] and }} after a coded link or template, header boilerplate,
  the text tag): zero bits, no model at all;
- the jar's map gives a short exact candidate list (link targets from the page's own relations, template names, header
  columns): the jar's distribution is enough;
- long repeats from earlier in the page or the map: a copy model predicts them;
- easy text (after a space, inside a common word): a cheap byte model (context mixing, microseconds per byte) is close
  to the net.
Every position the big net skips does not need a sequential call: the net catches up later on all skipped tokens in ONE
batched pass (prefill), which costs a small fraction per token of a sequential step.

THE KEY CONSTRAINT: the encoder and the decoder must take the SAME act at every step, or the round trip breaks.
So every bit below is computed ONLY from what the decoder already has: the bytes decoded so far, the page's map (title,
links, sections, held by the jar), the jar's rule state, and counters. Nothing may look ahead. Prove this for each bit.

THE BODY (continuous half; owns every number, decides nothing)

Paths:
- BIG: the frozen net (Qwen2.5-7B or 0.5B, 16-bit exact on this Mac). Before predicting it first catches up on any
  skipped tokens in one batched pass.
- CHEAP: a byte-level context-mixing model (orders 0-5 + word + the jar's steering state), always updated on every byte.
- JAR: the jar's exact distribution over its candidate list (map links, template names, header columns), mixed with a
  small escape probability so a miss is still codable.
- COPY: the match model over the page so far plus its map.
- FORCE: the jar's rule state allows exactly one continuation; it is emitted with zero bits.
The arithmetic coder codes each byte (or token) under the chosen path's distribution. The bit cost is whatever that path
gives: skipping BIG may cost bits. This law trades bits against time.

Counters the body keeps (decoder-visible):
- RECENT: the code length of the last W = 64 bytes (from the coder itself).
- SINCE: the number of steps since the last BIG call.
- CALLS: the number of BIG calls on this page so far, against a budget B per KB.

Acts:
  FOLLOW   nothing (not a live step: end of page, or inside a span already being emitted)
  FORCE    emit the single legal continuation, zero bits, no model
  JAR      code with the jar's candidate distribution
  COPY     code with the match model
  CHEAP    code with the cheap byte model
  BIG      call the big net (with batched catch-up) and code with it

THE EIGHT MEASURED FACTS (bits), for one step
  bit 0 LIVE      a live decoding step (else FOLLOW)
  bit 1 FORCED    the jar's rule state allows exactly one continuation here
  bit 2 JARSURE   the rule state is a coded slot (link target, template name, header column) AND the jar's candidate
                  list from the map has at most K entries (state K and why)
  bit 3 COPYLONG  the match model has a match of length >= L bytes AND its last M predictions were all right (state L, M)
  bit 4 EASY      the cheap model's top probability at this step >= tau (state tau; computed by the cheap model, which
                  the decoder also runs, so it is decoder-visible)
  bit 5 HARD      RECENT is above h bits per byte (state h): the text has turned hard
  bit 6 OVER      CALLS has reached the budget B for this page so far (state B)
  bit 7 DRIFT     SINCE >= R steps (state R) AND RECENT is rising: the cheap paths have run too long without the big net

RULES
P1 Not live: ~LIVE -> FOLLOW, whatever any other bit says.
P2 Forced wins: LIVE & FORCED -> FORCE. Zero bits and no model; nothing can beat it.
P3 The jar's exact slot: LIVE & ~FORCED & JARSURE -> JAR, even when HARD (the jar's list is exact; the net adds little
   inside a coded slot). State the bit cost you expect from the escape probability.
P4 Drift is corrected: LIVE & ~FORCED & ~JARSURE & DRIFT -> BIG, even when OVER (a dream left alone drifts: free
   dreaming went 1.28 -> 2.64 bits per byte). This is the anti-drift rule of structured hallucination.
P5 Long copies: LIVE & ~FORCED & ~JARSURE & ~DRIFT & COPYLONG & ~HARD -> COPY.
P6 Easy text: LIVE & ~FORCED & ~JARSURE & ~DRIFT & ~COPYLONG & EASY & ~HARD -> CHEAP.
P7 Hard text: LIVE & ~FORCED & ~JARSURE & ~DRIFT & HARD -> BIG if ~OVER; if OVER, state the act you choose
   (CHEAP or COPY when COPYLONG) and prove the consequences for bits and time.
P8 Default: everything else live -> BIG if ~OVER, CHEAP if OVER.
P9 Safety, prove all:
   - every bit depends only on decoder-visible state (no lookahead);
   - FORCE only on FORCED (a wrong FORCE breaks the round trip; the body asserts it on encode);
   - JAR only on JARSURE (the candidate list exists);
   - every act other than FORCE codes with a distribution that gives every byte a nonzero probability (escape), so any
     page is codable;
   - BIG is never skipped for more than R steps without DRIFT being able to fire.
P10 Inert where stated, each proven by the flip test:
   - every bit but LIVE is ignored when ~LIVE;
   - every bit but LIVE is ignored when FORCED;
   - HARD, EASY, COPYLONG, OVER, DRIFT are ignored when JARSURE;
   - EASY is ignored when HARD;
   - OVER is ignored when DRIFT.
P11 State your priority order and why: why FORCE and JAR sit above the drift check, why DRIFT beats the budget, and why
    HARD overrides EASY and COPY.

WHAT SUCCESS MEANS (fixed before any run; fresh pages; the jar = the hutter_jar laws (CODE, STEER) + THIS law;
the net = the 16-bit exact Qwen2.5-0.5B on this Mac, then the 7B if the 0.5B passes)
V1 Speed: on 40 random enwik9 pages, big-net sequential calls per byte cut >= 4x against all-BIG, and wall time per page
   >= 3x faster on this Mac.
V2 Bits: total bits within +3% of all-BIG on the same pages (the map held by the jar, as in the full-loop test).
V3 Lossless: 40 of 40 pages decode byte-exact in a separate process on this Mac.
V4 One page: a 31 KB page opens in <= 2 minutes with the 0.5B (was ~50 minutes with the 7B).
V5 No drift: on no page does any 1 KB window cost more than 1.5x its all-BIG bits.
V6 Each test under 30 minutes on the laptop; one heavy job at a time.
```
