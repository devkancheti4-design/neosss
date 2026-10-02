# Online law, follow-up: judging old and new concepts together (predictions before any run, 2026-10-02)

Problem (section 28): "all ten digits" fell to 84-90% whenever many new cells were added, while each
pool alone was fine. Cause: old concepts score in the old view and new concepts in a different, larger
view, and raw cosines were compared across the two.
Follow-up (VIEW=union, labelled; the law, streams and seeds are unchanged, so the new cells are the
same as in section 28): new cells get their OWN top-20 code block, appended to the old view; new
concepts form on [old view, new block]. Two ways to judge everything together:
- single space: every concept on the same appended vector (old concepts are zero on the new block).
  Smoke runs showed it fails: the new block is active for every image, so new concepts gain on all
  images and take old digits too.
- two stages (designed on smoke runs only): stage 1 picks the old or the new task by comparing both
  pools in the OLD VIEW, which every concept contains; stage 2 lets the chosen pool decide in its own
  space (old concepts exactly as before). Smoke (tiny data): FROZEN 93.83%, SPEC 94.17%, FIXED 94.00%.
Runs: VIEW=union python3 online_test.py A|B, seeds 0 and 1 (K4 not repeated). Scenario B also gets
the jar's "everything together" (MNIST test + Fashion test, 20 labels), for comparison with
Forward-Forward's 48.66 / 54.87% (section 29).

## Predictions
| | predicted |
|---|---|
| A all ten digits, two stages, SPEC and FIXED | 97.0-98.3% (back at the FROZEN level 97.7%, maybe slightly above) |
| A all ten digits, single space | below FROZEN (80-95%) |
| A new digits on the appended view | 98.5-99.2% (about as in section 28) |
| B everything together (MNIST + Fashion), two stages | 85-92% (far above Forward-Forward's 49-55%) |
| K1 (old concepts exactly unchanged) | yes, all runs |
