# Agent prompt: a Hutter Prize entry built on exact rules + an online-learning small net

```text
GOAL
Build a lossless compressor for enwik9 whose TOTAL S = size(archive) + size(decompressor, zipped, including every weight,
table and dictionary it uses) beats the current record. Records to beat, as of 2026-12:
  - the last awarded Hutter Prize record: S = 100,424,672 bytes;
  - the best known submissions: S = 92,377,889 (brainfreeze, archive 88,866,386) and 93,388,956 (cmix-neif-2.0).
A prize needs a gain of >= 1% over the standing record.
Rules (verify on the official page before you start): Linux x86-64; one core; <= 10 GB RAM; <= ~50 hours wall time on the
reference machine; no GPU; no network; and the decompressor must rebuild enwik9 byte-exact.

KEY FACT (do not try to get around it)
With arithmetic coding, the decompressor must reproduce the compressor's predictions EXACTLY, so the predictor is part of
the decompressor and its size counts. A frozen big pretrained net (GBs of weights) can never fit. The predictor must be
small, or it must LEARN WHILE IT DECODES (online), so it stores no trained weights.

DESIGN (structured hallucination, Hutter-legal)
1. DREAMER: an online-learning predictor that starts from zero every run and updates after every byte. Start from the best
   open engine, cmix-neif-brainfreeze (github: cmix-neif-brainfreeze; a local clone is at ~/hutter/cmix-neif-brainfreeze).
   Keep its model mixing, LSTM and its preprocessing.
2. EXACT RULES AND RELATIONS (the jar), applied as a reversible transform BEFORE the dreamer and undone AFTER it:
   - page headers: XML fields that follow from rules (ids in order, fixed tags, timestamp formats) become a short code
     plus the parts no rule explains;
   - links: [[Target]] where Target is an existing page title becomes [[<marker> plus an index into a title table that
     the decoder rebuilds from the text it has already decoded (no stored side table if possible);
   - template names: {{Name}} from a frequency table rebuilt online, the same way;
   - anything a rule cannot explain stays as plain text. The transform must be EXACTLY invertible on every byte.
   Reference implementation of a checked version of this transform: ~/neosss/fused_net/ltcb_check.py (strict and full
   variants; the inverse was verified byte-exact; side info on a 10 MB slice: 24,496 B strict, 112,109 B full).
3. STEERING: the dreamer's contexts get the rule state as extra inputs (e.g. "inside a link", "inside a header field",
   "inside a template name", the current page title), so it predicts within the structure the rules impose.

METHOD (one change at a time, every claim measured)
A. Build and run the unmodified engine on a 10 MB slice of enwik9 (the first 9,997,127 bytes cut at a page boundary).
   Record its archive size and time. This is the baseline.
B. Apply the transform to the slice, compress with the same engine, and add the side info. Accept only if
   archive + side info < baseline. Report the exact bytes.
C. Add the steering contexts. Accept only if the slice shrinks again.
D. Only when B or C wins on the slice: run full enwik9 on rented Linux x86 hardware matching the rules. Report S exactly,
   archive and decompressor separately, plus time and peak RAM. Decompress and compare byte for byte (cmp) before any claim.
E. Never count a gain that was not decoded byte-exact. Record every failed variant with its numbers.

DELIVERABLES
- the transform and its inverse (C or C++, one core, deterministic);
- the patched engine;
- a script: slice test -> full run -> decompress -> cmp;
- a results table: baseline vs each variant, in bytes, with times;
- an honest verdict: does S beat 92,377,889? By how much? Is it >= 1% under the standing record?

DO NOT
- use any pretrained weights you would not count in S;
- use GPU, network or a second core in the decompressor;
- tune on the full file and then report the same file as unseen without saying so;
- claim a record before a byte-exact decode of the full file.
```
