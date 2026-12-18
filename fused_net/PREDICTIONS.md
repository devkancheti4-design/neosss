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
