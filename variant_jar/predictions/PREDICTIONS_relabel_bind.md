# Relabel law (Test 2 again) and bind law (Test 4 again): predictions before any full run (2026-10-11)

Laws: dotlaw/originals/relabel.c and bind.c (the user's superoptimizer, from prompts/relabel_law_prompt.md
and prompts/bind_law_prompt.md), both self-checks CLEAN; ports in laws_extra.py match the compiled C on all
256 bytes. Success criteria K1-K5 are the ones fixed in the prompts. Smoke runs (tiny data, not results)
were seen before writing this, and are reflected below.

## Relabel law (`relabel_test.py`): same flip stream as Test 2
Body: EVIDENCE = 3 of the winner's last 4 wins wrong (this one included); NEIGHBOUR = a cell whose
prototype resonates with the winner's (cosine >= 0.5) relabelled from the winner's label to the taught
label within the last 50 examples; COOLING = relabelled within the last 50; PROTECTED = the concept law's
frozen flag. Only the winner can relabel; the concept law then runs as before.
| | predicted |
|---|---|
| K1 back to 90% after the flip within 300 examples | coin flip (smoke: 272); 200-1,000 |
| K2 back to 90% after the flip back within 300, cells < 2,000 | coin flip; cells: yes |
| K3 before any flip, within 0.5 of 97.6% | likely |
| K4 5% label noise, no flip: within 1 point of the concept law alone, relabels < 2% of cells | FAIL (smoke: many relabels, -8 points): noise produces 3-of-4 wrong wins in small regions |
| K5 protected cells bit for bit unchanged | yes (by construction) |

## Bind law (`bind_test.py`): same fragment stream as Test 4, seeds 0 and 1, plus a control
Body: per slot, counts since the slot formed (n_ij; n_i, n_j and N over the slot's lifetime); E = n_i n_j / N;
RECURRED n_ij >= 3; BEYOND n_ij >= E + 3 sqrt(E); MATURE >= 20 windows with this cell active; BELOW
(after MATURE) n_ij <= E + sqrt(E); bound slots are protected from the relate law; macro-concepts from
bound links only.
| | predicted |
|---|---|
| K1 macro-concepts beat no links (purity > 52.1%, NMI > 0.44) | FAIL (smoke: 14%; ~40% of bound links cross classes) |
| K2 completion via a bound link, same class >= 50% | FAIL (25-40%) |
| K3 bound links joining two classes < 10% | FAIL (30-50%) |
| K4 control stream: < 1% of links bind | coin flip (smoke: 1.3%) |
| K5 seed 1 within 5 points of seed 0 | likely |
