# Predictions: fused engine with structured hallucination (small net + jar), written before the 2,000-page run

The user asked (2026-12-18) to compress enwik9 the fused-engine way (github devkancheti4-design/fused-engine): one unit per page,
relations kept, any page opened on its own. Here the small net predicts each page, and the jar supplies link targets from the
page's own relation list, which the fused file keeps anyway.

Seen before writing this, disclosed: a 20-page smoke run (net 0.913 bits per byte, net + jar 0.904, zstd + dictionary 2.32)
and one round trip (a 458-byte page, bit-exact, 0.80 bits per byte, 2.6 s to decode).

Setup: 2,000 random pages (seed 300) of the 243,427. Net: Qwen2.5-Coder-0.5B, local. Sizes are ideal code lengths
(`score.py`). The real coder (`roundtrip.py`) is checked on 10 pages of at most 600 tokens.

- F1 zstd-22 + dictionary: 2.1 to 2.4 bits per byte (the fused engine got 2.21 on all of enwik9).
- F2 Net alone: 0.85 to 1.0 bits per byte.
- F3 Net + jar: 0.5% to 3% smaller than the net alone. The jar's link memory replaces most link names.
- F4 Estimated full enwik9, pages only: 105 to 125 MB, against the fused engine's 276.2 MB of pages. Add the fused file's 7.3 MB
  of relations, titles and index.
- F5 Round trip: 10 of 10 pages bit-exact. Real coded size within 1% of the ideal plus 8 bytes per page.
- F6 Opening one page takes 0.5 to 10 s on this laptop's CPU, not 0.03 ms. The decompressor is the net's weights (~1 GB
  as 16-bit), so this is not a Hutter Prize entry.

## Full enwik9 build, Qwen2.5-7B + jar (links, headers, template names) — written 2026-12-18 before the run

Setup: 3 × A100 40GB (E2E TIR containers), pages split by bytes: [0,47104) [47104,135168) [135168,243427), about 333 MB each.
Measured on the same rules with the 0.5B net: 0.831 bits per byte (100-page slice), 0.899 (pages 1000-1100).

- G1: pages coded at 0.68-0.75 bits per byte (best guess 0.72).
- G2: page bits 85-94 MB; plus about 7.3 MB of maps (relations, titles, index) = 92-101 MB total, best guess about 95 MB. The net's weights are not counted.
- G3: text stays above 85% of all bits; the jar parts (links, headers, templates) are under 10%.
- G4: the 7B net beats the 0.5B net on every one of the three shares.
- G5: a GPU round trip on a sample of pages comes back bit-exact (or this is recorded as a failure).
A result outside these ranges is recorded as a miss.
- G5 sample (added 2026-12-18, before any GPU round trip ran): the 95 toughest pages from all of enwik9 (results/tough_pages.json, gpu/tough.py):
  10 non-standard headers, 10 most links per byte, 10 most templates per byte, 10 most tables, 10 most non-ASCII, 10 biggest (20-40 KB),
  5 smallest, 30 random. Prediction: 95/95 bit-exact on GPU (7B, bf16, deterministic kernels, same one-token path both ways). Any miss is a failure.
- G5 sample cut to 40 pages before any GPU round trip ran (budget): the first 5 of each kind from the 95 (the most extreme ones),
  all 8 kinds kept. The 95-page list is kept in results/tough_pages_95.json. Prediction unchanged: 40/40 bit-exact.

### Results of the full build (2026-12-18, 5 x A100 40GB, about 1h50m)
All 1,000,000,000 bytes, 243,427 pieces, 476 chunks, no gaps. Pages: 69.44 MB = 0.5555 bits per byte
(text 62.97 MB 90.7%, header jar 2.40, links 2.34, header net 1.31, templates 0.32, template table 0.09). Plus ~7.3 MB maps (carried over, not re-measured) = ~76.7 MB.
The 7B net's weights (~15 GB) are NOT counted: not comparable to LTCB/Hutter totals, which include the decompressor.
- G1 MISS (better than predicted): 0.5555, outside 0.68-0.75.
- G2 MISS (better than predicted): ~76.7 MB, outside 92-101.
- G3 PASS: text 90.7%, jar parts 7.5%.
- G4 NOT TESTED: the 0.5B net was never run on the same shares.
- G5: round trip running (see results/gpu7b/roundtrip.jsonl).

## Memory test: did the 7B net memorize Wikipedia? (written 2026-12-18, before the run) — gpu/unseen.py
A = enwik9 2006 text of random articles, B = today's text of the same articles (likely seen), C = articles created in the last 30 days (unseen).
Text only (no jar), same net and windows as the build. About 1.5 MB per set.
- U1: C is worse than B. If C/B is under 1.10 the net is mostly predicting; 1.10-1.30 means a real memory share; over 1.30 means the 0.5555 leans heavily on memory.
- Best guess: C/B about 1.15-1.25 (some memory).
- U2: A (2006 text) lands between B and C.

## Scaling curve (written 2026-12-18, before the run) — gpu/scaling.py
Qwen2.5 base 0.5B, 1.5B, 3B, 7B, 14B; E = 1 MB of enwik9 article text, C = 1 MB of articles created in the last 30 days (unseen).
- S1: bits per byte falls with size on both sets, every step.
- S2: on E, 14B is 3-8% below 7B.
- S3: the gap C - E grows with size (bigger nets remember more); if it does not grow, the size gains are mostly real prediction.
- Fit b(N) = E0 + A / N^alpha on each set; the fit is only trusted if all 5 points sit within 2% of the curve.

### Scaling curve results (2026-12-18, 1x A100, about 6 min)
bits per byte, enwik9 E / unseen new C / ratio: 0.5B 0.923/0.744/0.81, 1.5B 0.774/0.620/0.80, 3B 0.716/0.572/0.80, 7B 0.657/0.529/0.80, 14B 0.577/0.483/0.84.
Fit b(N)=E0+A/N^alpha: C E0=0.364 alpha=0.33 max miss 1.8% (trusted), 70B -> 0.44; E E0=0.190 alpha=0.18 max miss 2.9% (NOT trusted, bends at 14B).
- S1 PASS. S2 MISS: 14B is 12% below 7B (predicted 3-8%), part of it memory. S3 PARTLY: gap flat through 7B, grows at 14B.
Reading: up to 7B the gains look like real prediction; at 14B memory of Wikipedia shows up.
Caveat: E (2006, XML-escaped) and C (2026, template-heavy) differ in style, so only the ratio's trend is used, not its level.

## Baseline: bare net (no jar, no rules) vs net + jar, 0.5B / 7B / 14B (written 2026-12-18, before the run)
Same enwik9 pages for all: 12 random chunks of 512 pages (starts 52224,52736,55296,81920,119296,141824,173568,182784,187904,197632,207872,228864), about 25 MB.
- J1: the jar lowers the size at every net size.
- J2: jar saving: 0.5B 6-12%, 7B 4-9%, 14B 3-8% (bigger nets already guess more of the structure, so the jar's share shrinks).
- J3: 7B net + jar on this sample lands within 5% of the full-file 0.5555 (if not, the sample is not representative and is reported as such).

### Memory test results (2026-12-18)
A enwik9 2006 text 0.6564 (236 articles, 1.69 MB); B same articles today 0.6028 (9.34 MB); C new last 30 days 0.5267 (151 articles, 1.50 MB). Qwen2.5-7B, text only.
- U1 MISS (the good direction): unseen C is BETTER than likely-seen B (C/B = 0.87). No sign that memory drives the result.
- U2 MISS: A is not between B and C; 2006 text is the hardest.
Caveat: new articles differ in kind (shorter, template-heavy), so this does not prove zero memory; it shows memory is not the main effect at 7B.

### Round trip results (G5) and baseline results (J1-J3), 2026-12-18
- G5 PASS: 40/40 toughest pages bit-exact on GPU (Qwen2.5-7B, bf16, deterministic kernels), 601,791 bytes, real stream + side tables = 0.4613 bits per byte, pages up to 38 KB, 0 errors.
  Note: the compressed streams were decoded in memory and checked; they were not saved to disk.
- Baseline, same 12 random chunks (21.8 MB): bare net / net + jar / saving: 0.5B 0.8853/0.8030/9.3%, 7B 0.6314/0.5835/7.6%, 14B 0.5634/0.5170/8.2%.
  J1 PASS (jar helps at every size). J2 MOSTLY: 0.5B and 7B inside, 14B 8.2% just above 3-8%, and the saving did not shrink from 7B to 14B.
  J3 BORDERLINE: 7B + jar on the sample is 5.0% above the full-file 0.5555.
- Memory index mu(N) = 1 - b_E(N) / (b_E(0.5B) * b_C(N) / b_C(0.5B)): 1.5B -0.6%, 3B -0.8%, 7B -0.1%, 14B +3.9%.
  Scaling slope d ln b / d ln N, 0.5B->7B: enwik9 -0.124, unseen new articles -0.124 (equal); 7B->14B: -0.199 vs -0.137.
  Reading: through 7B the gains are prediction, not memory (beyond whatever 0.5B already holds); memory appears at 14B.

## Rigorous test: jar scaling formula + memory, 6 x A100 (written 2026-12-18, before the run)
Formula: S(N) = 1e9 * b_net(N) * (1 - j(N)) / 8 + M, with b_net = bare net bits per byte, j = jar saving, M ~ 7.3 MB maps.
Sample: 30 fresh random chunks of 512 pages (starts 24576,39936,58880,65536,67072,71680,72704,74240,80896,82944,94208,110080,114688,117248,129024,130048,132096,142848,144384,151552,165888,172544,218112,218624,222720,224256,225280,226304,240640,241664), none shared with the earlier 12.
Nets: Qwen2.5 base 0.5B, 1.5B, 3B, 7B, 14B. 95% error bars by bootstrap over chunks (jar) and over articles (memory).
- R1 (calibration): the sample's 7B net + jar, as a ratio-to-full-file estimate, has a 95% interval that contains the measured full-file 0.5555. If not, the sample-based formula is not trusted.
- R2 (jar scaling): j(N) is between 5% and 11% at every size; fit j(N) = j0 * N^-beta with |beta| < 0.1 (the jar's share stays roughly constant).
- R3 (net scaling): b_net(N) falls at every step; fit b = E0 + A/N^alpha within 2% at every point.
- Memory, same era: B = today's text of random enwik9 articles (seen), C = articles created in the last 30 days and not in enwik9 (unseen), first 6,000 bytes of each.
  mu(N) = 1 - [b_B(N)/b_B(0.5B)] / [b_C(N)/b_C(0.5B)].
- R4: for 1.5B, 3B and 7B the 95% interval of mu contains 0 (or lies below +1%).
- R5: slope d ln b / d ln N from 0.5B to 7B: the B and C slopes' 95% intervals overlap.
- R6: at 14B, mu > 0 (memory appears), as in the first scaling run.

### Rigorous test results (2026-12-18, 6 x A100) — results/rigor/analysis.txt
30 fresh chunks (all 5 nets), 600 seen + 400 unseen articles, 95% bootstrap intervals.
Jar saving: 0.5B 9.62% [8.46,10.81], 1.5B 9.44%, 3B 8.17%, 7B 8.06% [6.92,9.35], 14B 8.57% [7.40,9.89].
- R1 PASS: sample 7B net+jar 0.5436 [0.5043,0.5771] contains the full-file 0.5555.
- R2 PASS: j(N) = 9.22% * N^-0.047, all sizes inside 5-11%. The jar's share is roughly constant with net size.
- R3 MISS (narrowly): b_net(N) = 0.275 + 0.483/N^0.228 falls every step, but largest miss 2.12% > 2%.
- R4 MISS: memory index mu at 7B is +3.23% [+2.31,+4.08] (3B +1.74%, 1.5B +0.47%), above the +1% limit.
- R5 MISS: slope 0.5B->7B seen -0.1448 vs unseen -0.1328, difference [-0.0152,-0.0085] (does not include 0).
- R6 PASS: 14B mu +6.46% [+5.31,+7.54].
CORRECTION of the earlier memory reading: the first test (enwik9 2006 vs new articles) showed mu ~0 at 7B, but that compared different eras/formats.
With a same-era control, memory is measurable and grows with size: about +3.2% of bits at 7B (beyond what 0.5B holds), +6.5% at 14B.
It is a minor part of the gain (the 0.5B->7B drop on seen text is ~33%; memory accounts for ~3 points of it), not the driver.
Memory-corrected 7B full file: about 0.5555 * 1.033 = 0.574 bpb -> ~71.7 MB pages, still below the best published frozen-net figure (8.04%).

## Unseen jar test (written 2026-12-18, before the run) — gpu/jar_unseen.py
Jar link + template rules, identical to the build, applied to the same 600 seen (B) and 400 unseen (C) articles as the memory test,
at 0.5B, 7B, 14B; per-article results, 95% bootstrap intervals. (No header rule: these texts have no XML header.)
Logic: memory can only help the net predict links/templates of text it has seen, which would SHRINK the jar's saving on seen text.
- JU1 (main): the jar's saving on unseen text is not lower than on seen text: 95% interval of j_C - j_B lies above -1 point.
- JU2: the jar's saving on unseen text does not fall with net size faster than on seen text (no sign the jar rides on memory).
If JU1 fails, the jar's gain partly depends on what the net has seen, and that is reported.

### Unseen jar test results (2026-12-18) — results/rigor/jar_unseen.jsonl
Jar saving on modern articles (2006 tables): 0.5B seen 0.93% / unseen 0.36%; 7B 0.20% / 0.02%; 14B 0.03% / -0.11%.
Only 33% (seen) / 18% (unseen) of links point to a 2006 enwik9 title, and few template names match, so the jar has little to supply here.
- JU1 PASS on its stated bar (j_C - j_B: 0.5B [-0.66,-0.49] points, 7B [-0.24,-0.12], both above -1), but the test is weak: the jar barely acts on modern text.
- Net bits per jar-eligible link target are LOWER on unseen text (0.5B 7.65 vs 9.06; 7B 4.28 vs 4.71): no sign that memory makes the links the jar supplies cheaper for the net.
- JU2: the saving falls with net size on both sets.
Reading: this test cannot show the jar's 8% on enwik9 is memory-free, because the jar's tables are built from enwik9 itself and do not transfer to 2026 text.
A fair version needs the jar's tables rebuilt from the modern corpus.

### Formula checks (2026-12-18, after the run; checks designed after seeing R1-R6, so they are post-hoc) — results/rigor/check.txt, check2.txt
All 6 E2E containers deleted after every result was copied home.
ABSOLUTE formula b(N)=0.275+0.483/N^0.228, j(N)=9.22%*N^-0.047: 5/10 checks. FAILS as an absolute law:
- reproducibility PASS (same chunk, two machines: 0.0000% difference); full-file 7B inside the sample's interval PASS.
- held-out 12 chunks MISS at 0.5B and 7B (5-9% off: chunk difficulty differs); leave-one-size-out MISS at 0.5B, 7B, 14B (3-7%).
- jar exponent beta 0.047 [0.037,0.057] excludes 0: the jar's saving declines slowly with size (about 10% relative per 10x), not perfectly flat.
RELATIVE formula S(N) = S(7B) * R(N), R(N) = (N/7.6B)^-0.128 (largest miss 2.3%): 7/7 checks PASS.
- R(N) measured on 30 chunks predicts the 12 held-out chunks: 0.5B within 2.0%, 14B within 0.4% (intervals overlap).
- jar saving on held-out chunks matches the 30-chunk value at every size (0.5B 9.3 vs 9.6, 7B 7.6 vs 8.1, 14B 8.2 vs 8.6).
- R(14B) per chunk varies only 1.9% while the chunks' own difficulty varies 18.8%.
Full-file forecast from measured 7B (0.5555): 0.5B 97.5 MB, 1.5B 81.8, 3B 75.8, 7B 69.4 (measured), 14B 61.8 [61.3,62.3] MB pages (+7.3 maps).
Rigorous claim: the RELATIVE law holds (ratios and jar saving transfer across chunks); the absolute curve does not.

## Any-device net tier (written 2026-12-18, before the run) — exactnet.py, exact_rt.py
Design: Qwen2.5-Coder-0.5B with integer-exact matrix sums in float64 (weights int16/row, activations 20-bit, all sums < 2^53),
only IEEE-exact ops elsewhere, own exp/sin/cos polynomials, int64 probability counts. Claim: same bits on any IEEE-754 device.
Sanity (already seen): 42-token text, exact net 194.0 bits vs float32 net 194.0 bits; 48 ms/token on M4 Pro, 6.5 GB RAM.
Test: 8 tough pages (one per kind, 91 KB). Encode once -> real compressed files. Decode in separate processes:
 A default (Accelerate BLAS, all threads), B one BLAS thread, C no BLAS + random summation order (only the 5 smallest pages: slow).
- X1: 8/8 exact in A and B, 5/5 in C (any failure = the claim is false as built).
- X2: bits per byte within 1% of the float32 net on the same pages.
- X3: x86 (Rosetta, OpenBLAS) decode of the same files: exact, if the user allows installing x86 numpy/torch.

### Any-device results (2026-12-19)
- X1 PASS: decode A (default BLAS) 8/8 byte-exact, B (1 thread) 8/8, C (random sum order) 5/5. 8 pages, 91,194 B -> 6,010 B stream (0.527 bpb).
- X2 not yet run (needs a float32 run on the same pages).
- X3 skipped: user chose not to install x86 numpy/torch.
- Speed: ~48-170 ms/token; 31 KB page takes ~50 min to decode on this Mac. Not instant.

## Cheap LTCB check: jar on top of cmix, 10 MB slice, everything counted (2026-12-19, before the run)
Slice: first 9,997,127 B of enwik9 (1,325 pages). Predictor: cmix v21 (online learner). A = cmix(slice).
B = cmix(residual) + xz(header columns) + jar choice bits. Residual built by ltcb_check.py; inverse verified byte-exact.
- strict (self-contained; only links to the slice's own titles, 1,844 of 110,784): side 24,496 B.
- full (links to any enwik9 title, as in the full file where every title is present anyway; 48,293 links): side 112,109 B.
Decision rule set earlier: saving >15% -> LTCB within reach; ~8% or less -> not.
- L1: strict saving 0-2%.
- L2: full saving 1-5%. Both below 15% -> this route does not win LTCB.

## General-compressor test: Python, JSON, logs (2026-12-19, before the run)
Net: Qwen2.5-Coder-0.5B, frozen. Jar: one general rule for all kinds (the file's own name list, speaks only where the
net's top probability < 0.5, exact copy + index, all costs counted). 120 KB each: fluidgraph 1.0.4 source (Dec 2026),
results/rigor/mem.jsonl, ~/neosss/logs/*.log. Measured as saving of net+jar against net alone.
- G1: net beats xz on all three.
- G2: jar saving python 0.5-3%, json 1-6%, logs 2-8%; positive on all three.
- G3: far below the enwik9 8-10% (there the link list came free from the fused file; here the jar pays for everything).

### General-compressor results (2026-12-19)
| kind | bytes | xz bpb | net bpb | net+jar bpb | jar saving |
|---|---|---|---|---|---|
| python (fluidgraph) | 119,951 | 2.078 | 0.621 | 0.623 | -0.40% |
| json (mem.jsonl) | 119,989 | 0.954 | 0.633 | 0.633 | -0.00% (jar asked only 5 times: net sure) |
| logs | 119,311 | 1.007 | 0.740 | 0.675 | +8.84% |
- G1 PASS: the net beats xz on all three (3.3x, 1.5x, 1.4x).
- G2 MISS: python negative (the net already copies names well; flags cost more), json zero; logs +8.8%, above the 2-8% range.
- G3 MISS for logs (8.8% is as large as enwik9's 8-10%); holds for python and json.

## Structured hallucination on Python/JSON/logs: jar holds each kind's rules and relations (2026-12-19, before the run)
sh_test.py; same net and files. JSON: schema + value relations (same / +1). Logs: line templates + slot relations.
Python: indentation, 'self', call graph (self.<attr>, module.<name>). All bits counted.
- S1: JSON saving large, 15-35% (keys and punctuation are most of each line and the schema fixes them).
- S2: logs 5-15%.
- S3: python 0-3% (the net already knows syntax and copies names).
- Note before the full run: a 6 KB sanity run without gating lost badly (python -3%, json -29%, logs -37%): the net
  already predicts keys, punctuation and templates almost free from the lines before, so the jar's yes/no costs more
  than the bits it replaces. Gate added (the jar speaks only where the net's top probability < 0.5, as in general_test.py);
  6 KB with the gate: -0.2%, -1.6%, -0.6%. Full run follows with the gate; S1-S3 kept as written.

### Structured hallucination results, full 120 KB each (2026-12-19)
| kind | net bpb | net + jar (rules+relations) | saving | generic name rule (general_test) |
|---|---|---|---|---|
| python | 0.621 | 0.622 | -0.19% | -0.40% |
| json | 0.633 | 0.642 | -1.34% | -0.00% |
| logs | 0.740 | 0.714 | +3.59% | +8.84% |
- S1 MISS (json negative, predicted 15-35%): the net learns the schema from the lines before; where it is unsure
  (number digits) the schema cannot help, and the 'value ended?' guesses inside numbers cost 1,795 flag bits.
- S2 MISS low-side (logs +3.6%, predicted 5-15%); the generic name rule did better (+8.8%).
- S3 MISS (python slightly negative, predicted 0-3%).
Reading: a frozen net already learns a file's rules and relations in context; a jar only pays where it knows
something the context does not show (on enwik9: the full link list and global tables, from outside the page).

## Structured hallucination with outside knowledge in the jar (2026-12-19, before the run)
sh_outside.py. Jar preloaded from data outside the sample: python = symbol table of fluidgraph's other files + stdlib
attribute usage; json = schema/values from the rest of mem.jsonl; logs = templates from all other logs under ~/neosss.
Outside knowledge shared like the net (not counted), its xz size reported. A = whole sample; B = random access
(each file / JSON line coded alone; jar keeps only outside knowledge between units).
- O1: B json 20-40% (a lone line gives the net no schema; the jar has it).
- O2: B logs 5-15%; B python 1-5%.
- O3: A within 2 points of the earlier results (the net already sees the sample's own structure).

### Outside-knowledge results (2026-12-19)
| kind | A whole sample | B random access (units) | B net -> net+jar bpb | outside knowledge (xz) |
|---|---|---|---|---|
| python | -0.13% | -0.12% (8 files) | 0.625 -> 0.626 | 1,372 B |
| json | -1.29% | **+17.76%** (1,292 lines) | 2.807 -> 2.308 | 160 B |
| logs | +4.00% | +0.57% (63 files) | 0.852 -> 0.848 | 5,572 B |
- O1 MISS low (json B +17.8%, predicted 20-40%), but the one large win: a lone line gives the net no schema, the jar has it.
- O2 MISS: logs B +0.6% (predicted 5-15%), python B -0.1% (predicted 1-5%).
- O3 PASS: A within 2 points of before (python -0.13 vs -0.19, json -1.29 vs -1.34, logs +4.0 vs +3.6).
Note: random access costs a lot by itself on short units (json 0.633 -> 2.807 bpb for the net alone); the jar wins back 18% of that.

## 16-bit exact 0.5B (phone-sized memory), 2026-12-19, before the run
EXACT_LOWMEM=1: weights kept as int16 and widened to float64 a block at a time; the sums are the same exact integers, so it
must decode the SAME streams written by the 64-bit version. Pages 190562 (377 B) and 219944 (6,169 B), one CPU thread.
- P1: both byte-exact (same streams).  - P2: peak memory <= 2 GB (was 8.8 GB).  - P3: 2-5x slower than 7.0 s / 160 s.
### 16-bit results
| run | 377 B page | 6,169 B page | peak memory |
|---|---|---|---|
| 64-bit (before) | exact, 7.0 s | exact, 160 s | 8.8 GB |
| 16-bit, built in process | exact, 23.0 s | exact, 345 s | 8.1 GB (load copies not returned) |
| 16-bit file, memory-mapped | exact, 21.8 s | exact, 347 s | **2.83 GB** |
- P1 PASS: same streams decode byte-exact with 16-bit weights.
- P2 MISS: 2.83 GB, not <= 2 GB. Includes Python, torch, the tokenizer and the test harness mapping enwik9 (1 GB) to check
  the page; weights are 1.4 GB.
- P3 PASS: 2.2-3.1x slower (Python widens int16 blocks per token; native code would not need to).

## Speed law test, 40 enwik9 pages (2026-12-20, written before the run)
Body: speed_test.py (law = speed_law/speed.c via ctypes). BIG = Qwen2.5-Coder-0.5B, CPU float32, skipped tokens caught up in one
batched pass. Baseline = same coder and jar, every token BIG, one token at a time. Pages: 40 random pieces > 20,000, seed 302,
at most 800 tokens. Decode in a separate process.
Dev tuning (3 dev pages, seed 999, not test pages): the cheap token model is far worse than the net. Budget B = 70 calls/KB gave
2-4x speed but +40% to +80% bits; B = 140 gave +13% to +25%; B = 200 never used CHEAP, bits equal to baseline, 1.4-1.8x faster
(the gain comes from FORCE and JAR: header and jar-supplied names fed in one batch). Fixed for the test: B = 200, tau 0.9, h 1.5.
- V1 (calls cut >= 4x, time >= 3x): MISS predicted; calls ~1.5x fewer, time ~1.5x faster.
- V2 (bits within +3%): PASS predicted (about 0%).
- V3 (40/40 byte-exact, separate process): PASS predicted.
- V4 (31 KB page <= 2 min): not tested here (pages capped at 800 tokens).
- V5 (no 1 KB window > 1.5x): PASS predicted.
Result (40 pages, 33,048 bytes, seed 302):
- V1 MISS: big-net calls 10,947 -> 5,365 (2.04x fewer); time 196 s -> 120 s (1.63x faster). Predicted ~1.5x: speed slightly better.
- V2 MISS (against prediction): stream 2,599 -> 2,845 bytes (+9.5%). 29 of 40 pages identical size; the loss is on the
  11 pages where the law handed tokens to the weak cheap token model (mostly over budget).
- V3 PASS: 40/40 byte-exact, decoded in a separate process.
- V4 not tested. V5 PASS: worst 1 KB window 1.41x its all-BIG bits.
Reading: batching what the jar fixes (header, jar names) is free speed (~1.5x). More needs a cheap path close to the net.

## Does the relation reasoner generalise to new questions? (2026-12-20, written before the run) — gen_test.py
The hidden-link law (authored once on 5-option forward questions, pages with >= 10 links) used UNCHANGED on the 76 MB file's map,
on 3 question kinds it never practised. 200 fresh questions each, no practice page reused. Sealed baseline: 146 right / 10 wrong
/ 44 don't know (precision 93.6%).
Pass = law precision >= 80% AND law right - wrong above every single-evidence arm and random, per set.
- N1 ten options: PASS predicted, precision ~85%, fewer answers (~110 right).
- N2 short pages (3-9 links): PASS predicted, precision ~80%, more don't-knows (less evidence).
- G1 reverse ('which page links to B?', mirrored evidence): uncertain; predicted precision 70-85%.
Result (results/map76/generalise.json): all 3 PASS, each better than predicted.
- N1 ten options: law 133 right / 15 wrong / 52 don't know, precision 89.9% (best single evidence 47.4%, random 9.0%).
- N2 short pages: law 148 / 1 / 51, precision 99.3% (best single 64.5%, random 14.0%).
- G1 reverse: law 129 / 10 / 61, precision 92.8% (best single 52.2%, random 20.0%).
The law, authored once for one question kind, transfers unchanged to a bigger option set, sparser pages and the reverse question.
