# THEORY OF THE JAR, part 1 (experiment branch, 2026-10-12)

Every numbered claim has a proof here. Every claim marked **Checked** is also tested by `theory_checks.py`
(exact integer arithmetic for the lattices, ~35 s; output in `theory_checks.json` and `logs/theory_checks.log`).
Status labels:
- **PROVEN**: a complete proof is given;
- **PROVEN (if ...)**: the proof holds under the assumption named;
- **OPEN**: not proven.

## What the theory says, in short

1. **What can be learned at all is a lattice question (Thm 1).** A question follows from the facts exactly when its fact is
   an integer combination of them. This gives the information limit of every experiment, and it overturns two statements in
   the record (Cor 4a, Cor 3c).
2. **The jar's Fourier features are forced (Thm 2).** For group tasks, the exact solutions are the group's characters, and
   nothing else.
3. **MOVE is a damped Newton step on the jar's own residual (Thm 5).** The body's step 0.5 / (cells per fact) is exactly the
   stability condition. The constant step 0.5 provably diverges on parity, which is the section 55 overshoot.
4. **Parity defeats averaging (Thm 6).** At a random start the parity signal in a cell's consensus has expected square
   2^-(n-1), so averaging needs about 2^(n-1) facts per cell. Combining facts lowers the order from n to 3, which is why the
   combination law works.
5. **A teacher's errors make exact fitting useless (Thm 3).** The language model's own facts force different answers to be
   equal, so a student must reject facts to beat it. The robust body locks a cell at the truth only where most of its facts
   are right (Prop 12).
6. **Twins square the error that comes from luck, but not the error that comes from the facts (Thm 10).**
7. **Never forgetting is a property of the law tables, checked on every word (Thm 9).**

**Part 2 (section V), the open problems:**

8. **Learning from facts has two thresholds.**
   - The facts decide the answers at a degree of about ln p; no learner can do better.
   - The jar's move dynamics needs about 1.6 √p (measured for p = 31 to 997).
   - Addition from 6% fell between them. A single stuck coordinate stalled the cell, the law locked approximate positions, and
     the errors grew on unseen questions.
   - Prediction, confirmed: from 2,000 addition facts the jar is 99.4% right, 0% wrong. The √p law also explains the old
     mod 9,973 failure.
9. **Combination is elimination over GF(2) on supports, gated by signs (Lemma 13).**
   - The ±1 limit lost nothing in 110 of 110 exhaustive parity cases.
   - The limits are v1's length rule (0 of 110) and the room cap. With 100× room, v2 solves 20-bit parity from 40 strings.
   - The length rules make elimination impossible on 3-term facts (Prop 16). A prediction that combination would rescue mod p
     FAILED for exactly that reason.
10. **The robust body's set-aside rule creates false fixed points (Prop 12b).** That is why it hurts clean data.
11. **At exact solutions a jar never answers what the facts leave open (Prop 15).** The twin guard is needed only against
    approximate locks.

---

## 0. Setting

- **Symbols and cells.** There are S symbols. Symbol s has a cell holding m phases θ_s ∈ T^m, where T = ℝ/2πℤ. The m
  coordinates are independent copies of the same problem, so most statements are for one coordinate. |x|_T is the distance
  from x to 0 in T.
- **Facts.** A fact is an integer vector f ∈ ℤ^S: +1 for each part, −1 for the whole, with coefficients adding up when a symbol
  repeats. It holds at θ when f(θ) := Σ_s f_s θ_s = 0 in T.
- **Facts and their solutions.** F is a set of facts. L(F) ⊂ ℤ^S is its integer span (a lattice). The exact solutions are
  Sol(F) = {θ ∈ T^S : f(θ) = 0 for all f ∈ F}.
- **Questions.** A question q with candidate whole w is the vector r_{q,w} = Σ_{parts} e_s − e_w; w\* is the true whole.
- **Answering.** The jar's score for w is s(w) = (1/m) Σ_k cos r_{q,w}(θ^(k)). The jar answers the argmax w when every part
  cell is LOCKED and s(w) ≥ λ_L = 1 − 0.1·(cells)/3.
- **Residual.** A fact's residual is r_f(θ) = (1/m) Σ_k (1 − cos f(θ^(k))). The energy is E(θ) = Σ_f r_f(θ).

## I. What the facts decide

### Theorem 1 (decidability is lattice membership). PROVEN

For r ∈ ℤ^S:
- r(θ) = 0 for every θ ∈ Sol(F) **if and only if** r ∈ L(F).
- If r ∉ L(F), the values {r(θ) : θ ∈ Sol(F)} form all of T, or the cyclic group {2πj/k}, where k ≥ 2 is the least integer
  with k·r ∈ L(F).

*Proof.*
- Sol(F) is the annihilator in T^S of the subgroup L(F) of the dual group ℤ^S: a fact vanishes on θ iff every integer
  combination does.
- By Pontryagin duality, a closed subgroup H of the discrete group ℤ^S (every subgroup is closed) is the annihilator of its
  annihilator, Ann(Ann(H)) = H (Hewitt–Ross, Abstract Harmonic Analysis I, (24.10); Rudin, Fourier Analysis on Groups,
  2.1.3). This gives the first claim.
- For the second claim: θ ↦ r(θ) is a continuous homomorphism from the compact group Sol(F) to T. Its image is a closed
  subgroup of T, so it is either T or a finite cyclic group {2πj/k}.
- The image lies in {2πj/k} iff k·r vanishes on Sol(F), i.e. iff k·r ∈ L(F) (first claim). It is nontrivial because r ∉ L(F). ∎

**Corollary 1a (combination is sound).** Every derived fact f ± g, at any depth, lies in L(F). So it holds at every exact
solution of the original facts. The combination law can make implicit truths explicit; it can never derive a falsehood from
true facts. (Completeness is OPEN, P2.)

**Corollary 1b (the information limit).** If r_{q,w\*} ∉ L(F), some exact solutions put the question's composition elsewhere.
No learner that fits the facts exactly is forced to be right; whatever it answers is a guess.
- If the image is T, a uniform (Haar) random exact solution lands on w\* with probability 0.
- If the image is {2πj/k}, it lands with probability 1/k per coordinate.

### Theorem 2 (group tasks: the exact solutions are the characters). PROVEN

**Statement.**
- **Setup.** Let G be a finite abelian group, let the symbols be the elements of G (parts and wholes share them, as in the jar's
  mod-p encoding), and take the full table of facts e_a + e_b − e_{a+b}.
- **The solutions.** Then Sol = Hom(G, T) ≅ Ĝ in each coordinate: exactly the characters of G.
- **Correctness.** At an exact solution, every answered question is right whenever the m characters separate the wholes.
- **For G = ℤ_p, p prime.** Each coordinate is θ_a = 2πja/p for some j. The answers fail only if every coordinate has j = 0,
  which has Haar probability p^-m.

*Proof.*
- θ satisfies every fact iff θ(a+b) = θ(a) + θ(b) for all a, b, i.e. iff θ is a homomorphism G → T.
- For ℤ_p, a homomorphism is fixed by θ(1) with pθ(1) = 0, so θ(1) = 2πj/p.
- The true whole scores exactly 1. Another whole w′ scores (1/m) Σ_k cos(θ^(k)(w′) − θ^(k)(w\*)) < 1 as soon as one coordinate
  separates w′ from w\*. So the argmax is right. Landing only affects abstaining, never correctness. ∎

**Checked.** From 30p facts (3% of mod 97, the jar's data), L has full rank 97 and contains 100% of the unseen facts. So the
training facts already force the characters. The structure law's 100% on mod 97 / 997 (sections 54-58) is exactly this:
the facts decide, and the jar reached an exact solution.

The Fourier features were not designed in; they are the only exact solutions. (The body does supply the group form, phases
that add on circles; that caveat from section 54 stands.)

### Theorem 3 (what a teacher's facts imply). PROVEN; numbers Checked

**(a)** If e_a − e_b ∈ L(F), every exact solution gives the wholes a and b the same phase and the same score, so no exact fit
can tell them apart (Thm 1). The Qwen teacher's own facts, on the seed 130 split:
- **mod 17:** 128 facts force all 136 of 136 pairs of different answers to be equal;
- **digit sums:** 990 facts force 561 of 666 pairs to be equal.

**Corollary 3b (beating the teacher requires rejecting facts).** No learner that fits all of this teacher's facts exactly can
do better than a tie-break between answers forced to be equal. So the robust body's setting-aside is necessary, not a tuning
trick. The plain jar's 0% on digit sums (section 68) is this theorem showing up.

**(c) What the truth would have decided** (the true answers of the same taught questions, seeds 130-132):

| task | taught questions | unseen questions decided by their TRUE answers | the jar got (section 68) |
|---|---|---|---|
| digit sums | 1,000 | 99.7-100% | 75-78% (from the noisy teacher) |
| mod 17 | 145 | 100% | 1-21% |
| addition | 600 (6%) | **97.4-98.0%** | 0% (robust), 1-18% (plain) |

**Correction to section 68.** The addition failure (T4) is NOT an information limit: 600 true facts decide 97-98% of the
unseen sums. The jar is far below what its facts allow on addition; that is a fault of the dynamics, OPEN P1.

**(d) mod 17:**
- The 67 correct facts that do not wrap decide 100% of the unseen non-wrapping questions and 0% of the wrapping ones. Their
  solutions θ_k = kθ_1 hold for any θ_1, and 17θ_1 = 0 is not implied.
- The 3 correct wrapping facts (out of ~60 wrong wrapping facts) would decide all the wrapping questions. The information was
  present, but it was outvoted.

## II. Parity

### Theorem 4 (the parity lattice). PROVEN; Checked for n = 3-6 (exhaustive)

**Encoding.** Bit i with value v is symbol 2i+v; the wholes are 2n (even) and 2n+1 (odd). The fact for string x is
f_x = Σ_i e_{2i+x_i} − e_{2n+par x}.

**Definitions.** Δ_i = e_{2i+1} − e_{2i} − e_{2n+1} + e_{2n} ("flipping bit i flips the answer"), and δ = e_{2n+1} − e_{2n}.

**Statement.** The full table spans
  L_full = ℤf_0 ⊕ ℤΔ_1 ⊕ … ⊕ ℤΔ_n ⊕ ℤ·2δ   (rank n+2), and δ ∉ L_full.

At every exact solution, d := θ_{2n+1} − θ_{2n} ∈ {0, π} in each coordinate. Every coordinate with d = π computes parity on
every string. All m coordinates have d = 0 with Haar probability 2^-m.

*Proof.*
- Direct computation gives f_x − f_0 = Σ_{i: x_i=1} Δ_i + 2⌊|x|/2⌋·δ. Hence L_full ⊆ span{f_0, Δ, 2δ}.
- Conversely, Δ_i = f_{e_i} − f_0 and 2δ = f_{e_i+e_j} − f_0 − Δ_i − Δ_j.
- The Δ_i use disjoint symbol pairs, so the rank is n+2.
- δ ∉ L_full because the true solution (θ_{2i+v} = πv, θ_{2n+y} = πy) satisfies every fact while δ = π there.
- At any exact solution, 2δ gives 2d = 0, and Δ_i gives θ_{2i+1} − θ_{2i} = d. So the composition of string x is
  θ_{2n} + |x|·d = θ_{2n} + par(x)·d = θ_{2n+par x}, exactly the true whole. The other whole is d away. ∎

**Corollary 4a (how many strings decide 20-bit parity; Checked, seeds 120-122).** The unseen strings are decided iff
L_train = L_full: this needs N ≥ 22 strings and lattice index 1.

| strings N | 15 | 20 | 21 | 22 | 23 | 25 | 30 | 40 | 1,000 |
|---|---|---|---|---|---|---|---|---|---|
| rank (full = 22) | 15 | 20 | 21 | 22 | 22 | 22 | 22 | 22 | 22 |
| unseen decided | 0% | 0% | 0% | 0-0.1% | 100 / 12 / 50% | 48 / 100 / 100% | 100% | **100%** | 100% |

At N = 22 the rank is full but the index is above 1: the answers are fixed only up to a finite ambiguity (Thm 1, the
{2πj/k} case).

**Correction to sections 63 and 69 and to the v2 prompt (Y2).**
- *What was claimed:* 40 strings "leave 20-bit parity open", so abstaining was the right answer.
- *What is true:* that is false. 40 strings decide every unseen string.
- *What this means for v2:* its 100% abstention there is incompleteness: within its ±1 and room rules, the combination law did
  not find the elimination.
- *What this means for v1:* its ~4% wrong answers were made at approximate, not exact, solutions. By Thm 4 an exact solution
  would have been right; Thm 7 shows how an approximation goes wrong.
- *Y2:* the measured pass (≤ 2% wrong) stands. Its stated reason does not.

### Theorem 6 (the averaging barrier). PROVEN (population and variance identities); Checked

**Setting.** Take the cell (bit i, value v) at a uniformly random start. Each original fact f_x with x_i = v gives that cell a
target. In the population (all strings, uniform), the mean of e^{i·target} is
  M_{i,v} = A ∏_{j≠i} a_j + (−1)^v · B ∏_{j≠i} b_j,
where:
- A = (e^{iθ_{2n}} + e^{iθ_{2n+1}})/2 and B = (e^{iθ_{2n}} − e^{iθ_{2n+1}})/2;
- a_j = (e^{−iθ_{2j}} + e^{−iθ_{2j+1}})/2 and b_j = (e^{−iθ_{2j}} − e^{−iθ_{2j+1}})/2.

**Statement.**
1. Only the second term differs between v = 0 and v = 1. It is the only term that carries anything about parity.
2. At a uniform random start, E|∏_{j≠i} b_j|² = 2^-(n-1).
3. With N_s facts at the cell, the empirical mean Ẑ satisfies E|Ẑ − M|² = (1 − |M|²)/N_s ≈ 1/N_s.
4. So the parity signal stands out from sampling noise only if N_s ≳ 2^(n-1).

*Proof.*
- The target is θ_{W(x)} − Σ_{j≠i} θ_{2j+x_j}.
- Write e^{iθ_{2n+p}} = A + B(−1)^p and e^{−iθ_{2j+x}} = a_j + b_j(−1)^x, and use (−1)^{par x} = (−1)^v ∏_{j≠i} (−1)^{x_j}.
- Average over independent uniform bits: E[a_j + b_j χ_j] = a_j and E[χ_j(a_j + b_j χ_j)] = b_j. This gives M_{i,v}.
- The b_j are independent with E|b_j|² = E sin²(U/2) = 1/2, which gives claim 2.
- The mean of N_s i.i.d. unit complex numbers with mean M has variance (1 − |M|²)/N_s, which gives claim 3. ∎

**Checked.**
- Monte Carlo E|∏b|² matches 2^-(n-1) for n = 4-20. At n = 30, 200,000 samples are too few to estimate it.
- The whole parity term also has the factor B, with E|B|² = 1/2, so its expected square is 2^-n. The ratios below leave out
  that factor of √2.
- Signal-to-noise with the jar's data (50n strings, N_s = 25n):

| n | 8 | 10 | 14 | 20 | 30 |
|---|---|---|---|---|---|
| signal / noise | 1.25 | 0.71 | 0.21 | 0.031 | 0.0009 |

- This matches the record:
  - the structure law alone learned 10-bit parity (4 of 5 seeds, section 56) and never 14+ bits;
  - 14 bits worked with 25-50% of the strings (section 61), i.e. N_s of about 2^11-2^12 against a threshold of 2^13;
  - "a half head start" worked because |b_j| ≈ 1 once the other bits are already split by π.

**The cure, combination.** The flip fact Δ_i has 4 cells. Its target for the cell (i, 1) is θ_{2i} + θ_{2n+1} − θ_{2n}, with
no product over the other bits, so its signal is O(1). Combining facts lowers the order of the interaction from n to 3. This
is why the combination law breaks the barrier (sections 63, 69).

This is the known statistical-query barrier for parity (Blum et al. 1994; Kearns 1998): parity is uncorrelated with every
function of fewer than n of its bits, and averaged moves are statistical queries. Here it is made exact for the jar's own
move.

## III. The dynamics

### Theorem 5 (MOVE is a damped Jacobi–Newton step; when it is stable). PROVEN for coefficients ±1; Checked

**The move.** For cell s:
- g_s = ∂E/∂θ_s = Σ_{f∋s} c_{f,s} sin f(θ);
- h_s = ∂²E/∂θ_s² = Σ_{f∋s} cos f(θ).

The structure law's consensus is arg Σ_{f∋s} e^{i(θ_s − c_{f,s} f(θ))}, which for c = ±1 equals θ_s − atan2(g_s, h_s). So
  MOVE:  θ_s ← θ_s − η_s · atan2(g_s, h_s)  ≈  θ_s − η_s g_s / h_s   (near a solution, h_s > 0).
This is a damped diagonal-Newton (Jacobi) step on the jar's own residual, with the arctangent as a trust region.

**Stability.**
- **Linearization.** At an exact solution θ\*, write C for the fact matrix and D = diag(facts per cell). For a perturbation ε,
  one round gives ε ← (I − H D⁻¹CᵀC) ε, with H = diag(η_s).
- **The spectrum.** The eigenvalues of H D⁻¹CᵀC are real and lie in [0, max_s η_s·n̄_s], where n̄_s is the mean length of the
  facts at s.
  - The matrix is a positive diagonal times a positive semidefinite matrix, so it is similar to a positive semidefinite matrix.
  - Gershgorin: row s of |D⁻¹CᵀC| sums to at most (1/D_s) Σ_{f∋s} L_f = n̄_s.
- **The bound is reached.** It equals L when every symbol keeps one sign in all its facts (parity: parts +, wholes −); the
  eigenvector is that sign pattern.
- **The kernel.** Directions with eigenvalue 0 are tangent to Sol, so the dynamics stops somewhere on the solution set. This is
  why twins end at different, equivalent points.

**Corollary 5a.** The body's step η_s = ETA / n̄_s makes every round a contraction transverse to Sol for any facts with ±1
coefficients, whenever ETA < 2 (the jar uses 0.5). This includes locked cells held fixed, since a principal submatrix keeps
the bound. A constant step η is unstable as soon as η·L > 2. For η = 0.5 that means facts with more than 4 cells, i.e. parity
with 4 or more bits.

**Checked.** Start from an exact parity solution plus 0.05 rad of noise and apply 60 MOVEs.

| facts | λ_max | η = 0.5 | η = 2.5/L | η = 0.5/L |
|---|---|---|---|---|
| parity 10 (L = 11) | 11.00 | residual 0.013 → 0.75 (ηλ = 5.5, diverges) | → 1.73 (ηλ = 2.5, diverges) | → 2.8e-5 (ηλ = 0.5, converges) |
| parity 4 (L = 5) | 5.00 | → 1.75 (ηλ = 2.5, diverges) | not run | → 1e-8 (converges) |

Section 55 found "11 cells overshoot" by experiment and fixed it with MOVE 0.5 / cells per fact. That fix is exactly this
stability condition.

Remarks:
- With a repeated symbol (a + a, c = 2), the step is no longer exactly Newton. The linearization holds with D counting facts.
- v2's 1/(n−1) weights replace D by weighted degrees, and the same bound holds.

### Theorem 7 (errors grow along derivations). PROVEN

If r = Σ_j a_j f_j with a_j ∈ ℤ, then |r(θ)|_T ≤ Σ_j |a_j| · |f_j(θ)|_T in every coordinate.

*Proof.* In T, |x + y|_T ≤ |x|_T + |y|_T and |a·x|_T ≤ |a|·|x|_T. ∎

**Consequence.** Suppose a jar fits every fact to within phase error η. Then it answers question q within ‖a(q)‖₁·η, where
a(q) is the cheapest integer derivation of r_{q,w\*}.
- Locking within the fit margin is safe when derivations are short (mod p) and unsafe when they are long (parity from few
  strings needs about n facts per derivation).
- This is why v2 feeds the cells only SHORT derived facts: the cells must fit short facts directly, so derivations become short.
- It is also the likely reason for v1's ~4% wrong answers at 40 strings. That explanation fits the data, but the derivation
  lengths were not measured.

### Theorem 8 (landing certificate: when a wrong answer is impossible). PROVEN

For a question q at a state θ:
- let ρ = 1 − s(w\*) be the true whole's score deficit;
- for another whole w′, let D(w′) = (1/m) Σ_k (1 − cos(θ^(k)_{w′} − θ^(k)_{w\*})) be their separation.

If √D(w′) > √(1 − λ_L) + √ρ, then w′ cannot land.

*Proof.*
- In ℂ^m, take u_k = e^{i(comp_k − θ^(k)_{w\*})} and v_k = e^{i(θ^(k)_{w′} − θ^(k)_{w\*})}.
- Then ‖u − 1‖² = 2mρ, ‖u − v‖² = 2m(1 − s(w′)) and ‖v − 1‖² = 2mD.
- The triangle inequality gives √D ≤ √(1 − s(w′)) + √ρ.
- Landing needs s(w′) ≥ λ_L. ∎

**With Thm 7.** Since ρ ≤ (‖a(q)‖₁ η)²/2, no wrong answer is possible once √D > √(1 − λ_L) + ‖a(q)‖₁η/√2. This is a
computable certificate for the jar's "0% wrong".

## IV. Guards and memory

### Theorem 9 (never forgetting is a property of the law tables). PROVEN; Checked on all 256 words

On every word with PROTECTED set:
- structure v3, combination v1, combination v2 and lifetime act only FOLLOW or HOLD/KEEP;
- routing acts KEEP on every owned cell.

The bodies write phases only through MOVE and RESEED, and never combine or replace protected facts. So a protected cell is
invariant for all future data, by construction rather than by observation. This matches the bit-for-bit checks of sections
60, 66 and 69.

### Theorem 10 (the twin guard squares the error from luck). PROVEN (if the twins' random streams are independent)

**Setting.** Given the facts, each twin's answer A is a function of its own seed (start and reseeds) alone. So the two answers
A₁, A₂ are i.i.d. Let p(w) = P(A = w) and ε_q = Σ_{w≠w\*} p(w).

**Statement.** For the guarded jar:
- P(guarded wrong) = Σ_{w≠w\*} p(w)² ≤ ε_q · max_{w≠w\*} p(w) ≤ ε_q²;
- P(guarded right) = p(w\*)²;
- with k twins required to agree, the wrong rate is ≤ ε_q^k;
- over all questions, the wrong rate is E_q Σ p_q(w)² ≤ (max_q ε_q)·E_q ε_q.

*Proof.* Independence, and Σ x_w^k ≤ (Σ x_w)^k for x ≥ 0. ∎

**Limit.** The twins share the facts. An error that comes from the facts (a wrong fact both twins trust: ε_q ≈ 1) is not
reduced. Twins protect against bad luck in the start and the path, not against bad data.

The cost is that right answers drop from p(w\*) to p(w\*)². The guard is a Monte Carlo test that the answer does not depend on
randomness. Its power on undecided questions depends on how widely the twins scatter over Sol (Thm 1's 1/k or 0).

### Proposition 12 (the robust body locks at the truth only where most facts are right). PROVEN (fixed-point part); Checked

**Setting.** Let θ\* be the truth and suppose cell s has more than half of its facts correct.

**Statement.**
1. At θ\*, the cell's median residual is 0, so FITS holds.
2. If more than half of all facts are correct, the global median is 0. Every wrong fact with residual above its fit margin is
   then set aside, and the consensus of the kept facts is θ\*_s, apart from wrong facts that land within the margin.
3. So θ\* is a fixed point of the robust MOVE up to those near-miss facts.
4. If more than half of a cell's facts are wrong (and miss at θ\*), its median residual at the truth is positive, so it cannot
   fit there.

**Checked (mod 17, seed 130, two twins).**
- Symbols the teacher got mostly right locked in 16 of 18 twin-slots.
- Symbols it got mostly wrong (5, 10-16) locked in 2 of 16.
- So the jar answered where its teacher was mostly right, and abstained elsewhere.

## V. PART 2: the open problems worked out (2026-10-12)

The scripts and logs are in `theory2/`. Each result says whether it is proven, measured, or a conjecture.

### P1. Why the jar learns mod p but not addition from 6%: SOLVED (mechanism, scaling law, a confirmed prediction)

**Theorem 11 (the Fourier form of the move; the inverse theorem). PROVEN for the complete ℤ_p table.**

Write z_a = e^{iθ_a} (one coordinate) and ẑ(ξ) = Σ_a z_a e^{−2πiaξ/p}.

**(a)** The energy is E = p² − F, with
  F = Re Σ_{a,b} z_a z_b z̄_{a+b} = (1/p) Re Σ_ξ |ẑ(ξ)|² ẑ(ξ).

**(b)** The consensus that MOVE steers cell c to is arg h_c, where h_c = 2 Σ_b z̄_b z_{b+c} + Σ_a z_a z_{c−a}, i.e.
  ĥ(ξ) = 2|ẑ(ξ)|² + ẑ(ξ)².
So MOVE is a phase-only power iteration of a quadratic map in Fourier space. A character z = χ_{ξ0} gives ĥ = 3p² δ_{ξ0},
so it is a fixed point.

**(c) Inverse theorem.** The mean residual r̄ = E/p² satisfies
  r̄ ≥ 1 − max_ξ |ẑ(ξ)| / p.
So a low residual forces a strong correlation with one character: max_ξ |(1/p) Σ_a e^{i(θ_a − 2πaξ/p)}| ≥ 1 − r̄.

*Proof.*
- (a): Σ_{a,b} z_a z_b z̄_{a+b} = Σ_c z̄_c (z∗z)_c = ⟨z∗z, z⟩. By Parseval this is (1/p) Σ_ξ ẑ(ξ)² · conj(ẑ(ξ)).
- (b): Cell c is a part in the facts (c, b) and (a, c), and the whole in (a, c−a). Its targets are θ_{c+b} − θ_b,
  θ_{a+c} − θ_a and θ_a + θ_{c−a}. Summing e^{i·target} gives h_c. The autocorrelation has Fourier transform |ẑ|², and the
  convolution has ẑ².
- (c): F ≤ (1/p) Σ|ẑ|³ ≤ (1/p) max|ẑ| Σ|ẑ|² = p · max|ẑ|, by Parseval Σ|ẑ|² = p². ∎

**Measured 1: the move dynamics on its own** (no locks, independent coordinates, from random starts; `p1_landscape.py`).

| facts | coordinates reaching an exact solution |
|---|---|
| mod 97 from 30p facts | 100% (all at characters) |
| mod 97, full table | 100% |
| mod 17 from 145 facts | 100% |
| addition 0..99 from 600 facts (6%) | 95% |
| addition from 2,000 facts | 100% |
| addition, full table | 100% |

The 5% that fail at 600 facts are global wrong states: about 500 of the 600 facts are unsatisfied, and the coordinate is not
close to any line kφ. They are not slow to converge, they are stuck: at 300 facts, 85% of coordinates are stuck at 3,000
rounds and still 85% at 20,000; at 600 facts, 5.5% at both; at 1,000 facts, 0% (`p1_longer.py`). Some cells in
the stuck states flip by half a turn every round, so the states are cycles, not resting points.

**Measured 2: the information limit and the dynamics limit as the facts grow.** Mean degree d = facts per symbol × 3.
`p1_density.py`, `p1_scaling.py`.

| p | ln p | facts decide ≥ 99% at degree | dynamics exact: 50% of coordinates at degree | 100% at degree | 100% degree / √p |
|---|---|---|---|---|---|
| 31 | 3.4 | 4.5 | ≈ 6 | 9 | 1.6 |
| 97 | 4.6 | 6 | ≈ 7.5 | 15 | 1.5 |
| 307 | 5.7 | 4.5-6 | ≈ 14.5 | 30 | 1.7 |
| 997 | 6.9 | not computed (the exact lattice is too slow) | ≈ 30 | 50 | 1.6 |

- The full rows for p = 997: degree 9: 0%, 15: 0%, 24: 9%, 30: 47%, 40: 97%, 50: 100%.
- The threshold is not caused by the round cap: p = 307 at degree 18 is 75% exact at both 4,000 and 16,000 rounds.

- **The information limit.** The facts decide everything once every symbol is seen and connected, at d ≈ ln p. This is a
  coverage bound: a symbol in no fact has a free phase, so by Thm 1 every question involving it is undecided. With random
  facts, a symbol is missed with probability e^{−d}, so d ≳ ln p is NECESSARY for any learner.
- **The dynamics limit.** The move dynamics needs far more facts: about **1.6 √p** of degree for every coordinate to come
  out exact. That is degree 9, 15, 30 and 50 for p = 31, 97, 307 and 997. Its growth is √p, not ln p: the log-log slope
  between p = 97 and 997 is about 0.6. So the gap between what the facts allow and what the dynamics finds GROWS with p,
  from 2× at p = 31 to more than 7× at p = 997.
- **This explains an old failure.** mod 9,973 at 30p facts has degree 90, while the law predicts about 1.6 · √9,973 ≈ 160
  is needed. That is why it was 0% (sections 57-58).
- **Addition follows the same density law as mod p.** At 600 facts (d ≈ 10) the dynamics is exact in 91% of coordinates; at
  1,000 facts (d ≈ 16), 100%. So the difficulty is not about addition being an interval rather than a group; it is about
  data density.

**Measured 3: what goes wrong in the real jar** (`p1_jarcoords.py`, `p1_amplify.py`, addition from 600, seeds 130/131).
1. One or two of the 16 coordinates are stuck (residual 0.35-0.36). Every other coordinate sits at residual ≈ 0.03, NOT 0.
   Only 3-5% of the facts fit in all 16 coordinates.
2. **The cause.** A cell's residual is the MEAN over its m coordinates, so a fully wrong coordinate costs it only 1/m. One
   stuck coordinate (≈ 0.35/16 = 0.022) keeps the mean below the fit margin 0.05 but stops it from improving. STALLED then
   fires, and the law LOCKS the cell (LOCK = fits ∧ agree ∧ stalled) at approximate positions in all 16 coordinates.
3. Locked approximations grow on unseen questions (Thm 7): the phase error is 0.34 rad on training facts and 0.55 rad on
   unseen ones (1.6×). On mod 97 at 30p it is 0.029 → 0.031 rad (1.0×). So the unseen questions do not land, and the jar
   abstains.

**Prediction from this mechanism, tested.** Give the real jar (plain twins) addition at a density above the threshold.

| addition facts | degree | right | wrong | time |
|---|---|---|---|---|
| 600 | 9 | 0.3% | 0% | |
| **2,000** | **30** | **99.4%** | **0%** | 2 s |

**P1 answer.**
- Addition failed in section 68 because 600 facts (degree ≈ 9) are below the dynamics threshold (~15 at this size), even
  though they are above the information threshold.
- Then a stuck coordinate stalls the coupled residual, the law locks approximate positions, and the approximation errors
  grow on unseen questions.
- mod 97 at 30p has degree 90, far above the threshold.

**Conjecture C1, corrected: the √p law.** I first conjectured d ≈ c · ln p; the data refute it. The measured law is d\* ≈ 1.6 √p.

**Why √p is plausible.** Each fact is a random three-variable linear equation θ_a + θ_b − θ_c = 0 on the circle. The truth is
a planted solution (a character). For random equations of this kind (planted 3-LIN / 3-XOR, order-3 tensor completion), two
facts are known:
- exact algebra (Gaussian elimination) recovers the solution from about n log n equations;
- local and spectral methods need about n^{3/2} equations (Barak & Moitra 2016; Allen, O'Donnell & Witmer 2015), i.e.
  degree ≈ √n.

The jar's MOVE is a local method, and it needs degree ≈ √p. **Conjecture C1′:** this is the same threshold. Unproven: those
results are for noisy or refutation settings and Boolean variables, not this exact dynamics.

**The prediction that followed, and it FAILED** (`p1_combination_rescue.py`). If MOVE is the local method, then combination
(elimination) should learn mod p below √p. It does not:

| task | structure law only | + combination v1 | + combination v2 |
|---|---|---|---|
| mod 97, degree 9 | 0% right | 0% (10 derived facts) | 0.4% (16) |
| mod 307, degree 12 | 0% | 0% (21) | 0% (24) |

None of them answered anything wrong. One more detail: at mod 97, degree 9, the real jar gets 0% while the move dynamics alone
reaches the exact solution in 84% of coordinates. The early locking of Measured 3 makes the jar worse than its bare dynamics.

**Proposition 16 (why combination cannot eliminate 3-term facts). PROVEN.**
- **Statement.** From facts with 3 cells, v1 (shorter than both parents) and v2 (shorter than the longer parent, or no longer
  than the shorter) can only combine two facts that share TWO symbols with consistent signs.
- *Proof.* By Lemma 13, the result has |f| + |g| − 2|overlap| = 6 − 2|overlap| cells. It is ≤ 3 only if the overlap is ≥ 2,
  since an overlap of 1 gives 4 cells. A 2-cell fact meeting a 3-cell fact on one symbol gives 3 cells, which neither rule
  allows. ∎
- **Count.** For random facts of ℤ_p at degree d, the pairs sharing two symbols are (a, b, a+b) with (a+b, −b, a) or
  (a+b, −a, b). Each appears with probability about 2N/p², so there are about 2d²/9 such pairs. They give only facts like
  θ_b + θ_{−b} = 0. Prediction: 18 at d = 9 and 32 at d = 12. Measured: 10-24 derived facts, the same order, and far too few
  to eliminate p unknowns.
- **Conclusion.** The combination law can only do elimination where the original facts are LONG and their differences short
  (parity, digit sums: sections 63, 69). On group tables it has to pass through longer facts first, and its length rules
  forbid that.

**So on group tables nothing in the jar spans the range from degree ≈ ln p (the information limit) to ≈ 1.6 √p (the dynamics
limit).** A law that let a derivation grow temporarily (longer intermediate facts, within a budget) would be the missing piece,
and exact elimination (`lattice_tools.py`) shows the facts allow it.

### P2. Can ±1 combination reach what the facts imply? Mostly yes; the limits are the length rule and the room

**Lemma 13 (combination is elimination over GF(2), gated by signs). PROVEN.** If f, g ∈ {−1,0,1}^S and r = f + εg (ε = ±1)
is again in {−1,0,1}^S, then supp r = supp f △ supp g, and on the overlap f_s = −ε g_s. Conversely, a sign-consistent overlap
always gives a ternary r.

*Proof.* On the overlap f_s + εg_s ∈ {−2, 0, 2}, so it must be 0. Off the overlap, one term is 0. ∎

So the combination law does Gaussian elimination on the SUPPORTS, but only between sign-consistent pairs. An overlap of one
symbol is always consistent.

**Lemma 14 (patch substitution, parity). PROVEN.**
- **Setting.** Let x, y be strings, S = {i : x_i ≠ y_i}, and let z agree with x on S. Suppose par z = par x or par x = par y.
- **Statement.** f_z − (f_x − f_y) = f_{z′}, where z′ is z with y's values on S. This is a correct fact about a new string,
  and its coefficients stay ±1.
- **Consequence.** Once two derived strings differ in only bit i, their difference is ±Δ_i.

*Proof.*
- On S, z's symbol cancels x's and y's symbol remains.
- Off S, x and y cancel each other.
- The wholes: if par x = par y they cancel and par z′ = par z. Otherwise W(z) = W(x) cancels and par z′ = par y. ∎

**Conjecture C2 (±1 combination is complete for parity).** If the facts decide n-bit parity, then closing them under
±1-preserving combination reaches every flip fact Δ_i.

**Evidence: exhaustive closures** (`p2_ternary.py`, random instances with N = n+3 strings that decide parity).

| rule | n = 5 | n = 6 | n = 7 | n = 8 |
|---|---|---|---|---|
| any ±1 combination (FULL) | 30/30 | 30/30 | 30/30 | 20/20 |
| v2's length rule (shorter than the longer parent, or no longer than the shorter) | 30/30 | 23/30 | 30/30 | 20/20 |
| v1's rule (shorter than both parents) | 0/30 | 0/30 | 0/30 | 0/20 |

- The ±1 restriction itself lost nothing in any instance.
- v2's length rule can block (7 of 30 at n = 6).
- v1's rule almost never completes from few strings. That is why v1 stalled at 20 bits.
- The FULL closure has about 0.8 · 3^n facts. Search without a plan needs room exponential in n.

**The section 69 case, settled** (`p2_closure.py`: 20-bit parity from 40 strings, v2's own rules, structure dynamics off).

| room | flip facts found |
|---|---|
| 4× the originals (the law's cap) | 1 of 20 |
| 20× | 4 of 20 (60 rounds) |
| **100×** | **20 of 20 in 18 derivation rounds** (3,686 derived facts) |

So v2's abstention there is the ROOM cap. It is not a gap in the law, and not the facts leaving the answers open.

**Design consequence** (not tested in the jar). Room should scale with what elimination needs, not with the number of
originals. A pivoted partner rule (systematic elimination) would need only room O(N).

### P3. The robust body: when it helps, and why it hurts clean data. PROVEN (fixed points) + measured

**Proposition 12b (fit what you keep: false fixed points). PROVEN.**
- **Setting.** Let K be a set of more than half the facts, and let θ satisfy every fact in K exactly. Suppose every other fact
  has residual above its fit margin, and every cell touches a fact of K.
- **Statement.** Then θ is a fixed point of the robust MOVE, whether θ is the truth or not.

*Proof.*
- The median fact residual is 0, so a fact is kept iff its residual is within its margin. The kept set is exactly K.
- Each cell's kept targets all equal its current phase, so nothing moves. ∎

**Proposition 12c (local convergence under a noisy teacher). PROVEN.**
- **Setting.** Let K\* be the correct facts, a majority, and let θ\* solve them. Let U be the region where every fact of K\* is
  within its margin, every wrong fact is above its margin, and the median residual is ≤ margin/2.
- **Statement.** In U the robust MOVE equals the clean MOVE on K\*, so it contracts toward Sol(K\*) by Thm 5.

*Proof.* In U the set-aside threshold is the margin, so the kept set is K\*. ∎

**Measured (`p3_trim.py`, clean addition from 600 facts, 12 jars × 16 coordinates).** Setting facts aside freezes wrong
states:
- exact coordinates fall from 94.8% to 62.5%;
- jars with all 16 coordinates exact fall from 5 of 12 to 0 of 12.

That is Prop 12b at work: while the dynamics is still settling, a majority of facts fits a wrong state, and the rest are set
aside. This is why the robust body scored 0% on clean addition in section 68. **Rule that follows:** the set-aside rule should
switch on only once the cells' own fits show conflicting facts, not from the start (not tested).

### P4. How much the twin guard catches. PROVEN (under Haar) + measured

**Proposition 15. PROVEN (if the exact solution is Haar-random with independent coordinates).** For a question the facts do not
decide, the composition lands on any given whole in all m coordinates with probability:
- 0, if the image is T;
- k^−m, if the image is the cyclic group of order k (Thm 1).

So a jar at an exact solution essentially never answers an undecided question. *Proof:* Cor 1b, applied independently in each
coordinate. ∎

**Measured (`p4_twins.py`, mod 31 / 97 with too few facts, 40 jars from random starts, landing rule only).**
- On undecided questions, single jars were 0% right and 0% wrong: they never landed.
- On decided questions they were never wrong.
- Twins agreeing were never wrong either.
- The jars reach characters nearly uniformly: the trivial character showed up in 2% of mod-97 coordinates (1/97 = 1%) and 8%
  of mod-17 coordinates (1/17 = 6%). That is close to the Haar assumption.

**P4 answer.** At exact solutions, the m coordinates and the landing rule already prevent wrong answers to undecided
questions. The twin guard earns its keep only against approximate, locked states, the "luck" errors of Thm 10 such as v1's 4%.
Its power there is Thm 10's ε².

### P5. Rates. Measured; the bound holds

The local rate is set by the gap μ, the smallest positive eigenvalue of (ETA/L)·D⁻¹CᵀC (Thm 5). The rounds needed to cut the
residual by 10⁴ are at most ln(10⁴) / (−2 ln(1 − μ)). On mod 97 (`p5_gap.py`):

| degree d | gap μ | measured rounds | bound |
|---|---|---|---|
| 9 | 0.033 | 61 | 136 |
| 15 | 0.044 | 44 | 102 |
| 30 | 0.050 | 37 | 89 |
| 90 | 0.054 | 32 | 83 |

The measured rounds stay under the bound at about 0.4 of it. More facts give a larger gap and faster convergence, and the gap
saturates at ETA/L scale.

### Still OPEN after part 2

- **C1′:** a proof of the √p dynamics threshold for three-body phase facts, and whether it is the known n^{3/2} threshold.
- A combination law that lets derivations grow temporarily, to close the ln p to √p gap on group tables.
- **C2:** a proof that ±1 combination is complete for parity (and beyond parity).
- A pivoted partner rule with O(N) room.
- A switch-on rule for the robust body.
- A per-coordinate fit (a cell fits only if EVERY coordinate fits) plus per-coordinate restarts. P1's mechanism predicts this
  removes the stuck-coordinate locks.
