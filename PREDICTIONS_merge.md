# Merge law: predictions, written before any run (2026-10-01)

Law: dotlaw/originals/merge.c, self-check CLEAN; Python port matches the compiled C on all 256
bytes. Body: RulePool.consolidate in rule_jar.py. Test: merge_test.py.

## A flaw in my prompt, found before running
M2 and M3 cannot both pass with the bits as I specified them:
- At 75% example noise, two single examples of ONE rule have cosine ~ 1/(1 + 0.75^2) = 0.64; the
  two DIFFERENT rules of M3 have cosine 0.7. No merge vigilance rho_m separates them.
- AGREE as specified (the merged shift within cosine rho_r = 0.8 of both parts) passes for equal
  supports whenever cos(r_i, r_j) >= 2(0.8)^2 - 1 = 0.28, so it does not stop the M3 merge.
Both versions are run; the law is identical, only the body's measurement of AGREE differs:
  cos   as specified
  stat  the two shifts differ no more than two samples of one rule would:
        |r_i - r_j|^2 <= 1.5 s2 (1/n_i + 1/n_j), s2 = pooled within-cell variance of example
        offsets (until some cell has 2 examples, the cos test is used)

Synthetic settings fixed now: rho_r 0.8, landing 0.9, rho_m 0.5. Real data: rho_r, rho_m and the
landing threshold picked on validation for each version (careful: most right with <= 2% wrong;
best effort: most right), test run once.

## Predictions
| test | cos (as specified) | stat |
|---|---|---|
| M2 cells after consolidation (<= 10) | ~5-8, pass | ~5-8, pass |
| M2 right (>= 80%), wrong (<= 2%) | right ~40-60% FAIL, wrong ~0 | same |
| M3 close rules kept apart, each >= 95% right | merged, rules A/B ~50% right, FAIL | kept apart, ~100%, pass |
| M4 protected cells bit-for-bit unchanged | pass | pass |
| M1 cells <= 25, purity >= 90% | cells pass; purity uncertain | same |
| M1 best effort >= 72% right, <= 20% wrong | likely FAIL (66-72% right) | likely FAIL (66-72%) |
| M1 careful >= 35% right, <= 2% wrong | uncertain (30-40%) | uncertain (30-40%) |

Why M2's right score fails in both: the query's context pair is itself one 75%-noise example, so
its cosine with the (now well-estimated) rule is ~0.8, right at the vigilance: about half the
queries resonate, the rest abstain. Merging fixes the rules, not the noisy context.
Why M1 is hard: real within-category offsets spread widely (cosines 0.3-0.7), so the statistical
test is permissive there too, and categories with similar shifts (e.g. plural nouns vs plural
verbs) can merge.
