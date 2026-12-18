# Survey: who compresses enwik9 with a language net (2026-12-18)

Fraction = compressed size / 1 GB. "Raw" = net weights not counted. Sources read directly unless marked.

## A. Frozen pretrained nets, weights NOT counted (our category)
| Who | Net | Setup | enwik9 raw |
|---|---|---|---|
| **Ours (fused_net)** | Qwen2.5-7B + jar | whole pages, untuned, random access per page | **6.94%** pages (0.5555 bpb); 7.7% with maps |
| Ours, memory-corrected (~+3.2%) | same | same | ~7.2% |
| Test-Time Steering (EMNLP 2025) | Llama3-8B + steering | chunked | 8.04% (8.10% bare) |
| DeepMind, Language Modeling Is Compression | Chinchilla 70B | 2048-byte chunks, no history | 8.3% |
| Revisiting Data Compression with LM (2026) | Llama-3.2-1B | 2048-token context | 8.5% |
| DeepMind | Llama 2 7B | 2048-byte chunks | 8.9% |
| SOTA2 leaderboard | "Llama3 8B" | source unclear | 0.722 bpb = 9.0% |
| SOTA2 leaderboard | RWKV 7B | source unclear | 0.774 bpb = 9.7% |
| DeepMind | Chinchilla 7B / 1B | 2048-byte chunks | 10.2% / 11.3% |
| Revisiting | Qwen2-0.5B / SmolLM-360M | 2048 tokens | 10.4% / 10.0% |
| Ours (formula, not run on full file) | Qwen2.5-0.5B + jar | whole pages | ~9.75% |
| ts_zip (Bellard) | RWKV 169M | | ~13.5% |

## B. Everything counted (decompressor + weights) — Large Text Compression Benchmark
| Who | Kind | enwik9 total |
|---|---|---|
| eternal-sunshine 1.0 | context mixing | 87,959,096 (rows 1-3 of the table not verified) |
| cmix-neif-brainfreeze | context mixing | 88,866,386 |
| ex-girlfriend 2.0 | context mixing | 88,983,124 |
| Hutter Prize record (time/memory limits) | context mixing | ~100.4 MB |
| tufazip v2 (Tufa Labs) | transformer, trained online during compression | 105,388,353 (best pure-neural) |
| nncp v3.2 (Bellard) | transformer, online | 107,261,318 |
| cmix v21 | context mixing + LSTM | 108,244,767 |
| Ours, if a 7B net (~15 GB) were counted | | not competitive |

## C. Random access
No entry found (LTCB, SOTA2, DeepMind, Revisiting, tufazip, nncp, cmx) claims decoding a single page without decoding the rest.
All of the above decode sequentially; online-trained ones (tufazip, nncp, cmix) must replay the whole file.

## D. Not comparable
- "Haiku to Opus in 10 bits" (0.03): LLM-generated text, not enwik9.
- Llamazip: only part of enwik9. Nacrith, Diffuse to Compress: enwik8. cmx (Scale): 1.187 bpb, classic per-file models.

## Verdict
- Lowest frozen-net raw figure found: ours, 6.94% (7.7% with maps), vs best published 8.04% and DeepMind 8.3%.
- Only result with per-page random access.
- Not a record when weights count: LTCB best ~88 MB; best pure-neural tufazip 105.4 MB.
- Part of our lead is setup (whole pages, longer context, newer net): Qwen2.5-7B bare in our setup ~7.5%. The jar adds 8-10% on top.

Sources: arxiv.org/html/2309.10668v2 (DeepMind Table 1); arxiv.org/html/2601.02875 (Revisiting);
sota2.com enwik9 leaderboards; mattmahoney.net/dc/text.html (LTCB); tufalabs.ai/research/tufazip;
labs.scale.com/blog/cmx-lossless-compression; Test-Time Steering EMNLP 2025 (read in earlier survey).
