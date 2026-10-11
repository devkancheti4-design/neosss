# Relabel law v2 (Test 2 again): predictions before the full run (2026-10-11)

Law: dotlaw/originals/relabel2.c (from prompts/relabel_law_v2_prompt.md), self-check CLEAN (adds body fact
B6 UNDONE => WINNER); port in laws_extra.py matches the compiled C on all 256 bytes. Test: relabel2_test.py,
same streams as v1 (relabel_test.py). Body: EVIDENCE 3 of the winner's last 4 wins wrong toward the taught
label; a relabel is CONFIRMED once its cell is right on 2 wins since; CONFIRMED_NB and REGIME (>= 3) count
confirmed relabels from the winner's label to the taught one in the last 50 examples; UNDONE = recent and
>= 2 wins since, all wrong toward the previous label. A smoke run (tiny data) was seen before writing this.
| | v1 | predicted v2 |
|---|---|---|
| K1 flip: back to 90% within 300 | 687 (fail) | 250-500: coin flip |
| K2 flip back within 300; cells < 2,000 | 931 (fail); 1,520 | 300-600: lean fail; cells yes |
| K3 before any flip within 0.5 of 97.6% | 97.2 (pass) | pass |
| K4 5% noise: within 1 point of 92.7%, net relabels < 2% of cells | 90.3%, 1,516 relabels (fail) | accuracy: likely pass; net relabels < 2%: coin flip |
| K5 protected cells unchanged | pass | pass |
