# Predictions: THE JAR AS AN AUTONOMOUS OPTIMIZER for frontier models (written and committed BEFORE the run)

**The user's idea:** "the jar is best in machines training machines, so what if the jar is an autonomous optimizer for
models like Sonnet and Opus". The user approved the full test (about $40-50 on their Claude Code plan, 2-3 hours).

**The jar never sees the answer key.** Every decision uses only agreement between model answers; the key is used once,
at scoring. All models are called through the user's Claude Code account (`claude -p`, no tools).

**Tiers:**
- cheap Sonnet: reads A and B from section 79, 40 questions per call;
- cheap Haiku: new reads H1 and H2, 40 per call (H2 shuffled);
- careful Sonnet (S) and careful Opus (O): high effort, 5 per call.

**Split:** MMLU's 14,042 questions are split per subject, at random (seed 0), into a LEARN half and a FRESH half. Every
score is on FRESH (7,021 questions).

**The jar** (the flagship's concept law over bge-base embeddings, no labels):
- Its threshold rho is chosen from the embeddings alone, so that cells average about 20 questions.
- **Learn:** it audits 2,500 agreed LEARN questions with careful Sonnet. A cell's trust is how often the audit agrees
  with the cheap twins (smoothed).
- **Apply on FRESH:**
  - agreed questions in the least-trusted cells (about 20% of agreed questions) are escalated;
  - every disagreement goes up the ladder: careful-Sonnet twins, then Opus if they disagree.

**Arms, on FRESH:**
1. cheap single read;
2. careful Sonnet on everything;
3. careful Opus on everything;
4. plain cascade (disagreements only, no learning);
5. jar optimizer, cheap base Sonnet;
6. jar optimizer, cheap base Haiku.

**Cost:** each arm's cost is the list cost of the calls it needs. The jar's LEARN audits are shown separately, as a
one-time learning cost.

**Budget guard:** no new calls after $60 of list cost in this test.

## Predictions

- **P1** Careful Opus on everything: 90-93%. Careful Sonnet on everything: 89-92%. Most of section 79's 87.6% gap is the
  40-per-call, low-effort setting.
- **P2** The plain cascade (Sonnet base) reaches 88.5-90.5%.
- **P3** The jar optimizer (Sonnet base) beats the plain cascade by at least +0.3 points.
- **P4** The jar optimizer on the Haiku base comes within 2 points of careful Opus on everything, at no more than 50% of
  its cost.
- **P5** The Sonnet-base pipelines cost at least 70% of careful Opus on everything: at MMLU's short questions, the cheap
  Sonnet base is not cheap.
- **P6** The jar uses no labels (a design check).

The MMLU key itself has errors (MMLU-Redux: 6.49% of questions), so no arm can reach 100%. A failed prediction is
reported as failed.
