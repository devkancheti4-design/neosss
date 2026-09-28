/* ===========================================================================
   THE DIRECTION LAW  --  v2
   For ONE hunter dot at one step, before it moves.
   One byte of measured facts in;  act = 3 * lane + step  out.

   EVERY EXPRESSION BELOW WAS AUTHORED BY THE SPHERE.  Nothing here was
   hand-written.  Engine identity at authoring time:
       sphere.py  2663da88a56e3e0dc2c68e6b58a64707
       synth.py   980e69940d76fde98e7be7f43452dbf1
       core.py    fe109444585a94b2dfcf89a94b7b533a
   Colony was at generation 0 before the first search and generation 24 after
   the last; the Collatz trajectory advanced throughout (see the log).

   THE LANE-LAW CUT.  v1 posed whole-byte predicates and the permutation cost
   1,407,418 evaluations at ladder 4 -- the hardest lane of the session.  v2
   cuts along the byte's own regime lines instead: one lane per bit position,
   then the combinators over a 2-BIT SIGNATURE s = a + 2*b, because no
   predicate in this table depends on more than two bits.  Four rows instead of
   256.  The whole law then authored in ~5 seconds of search, and the
   permutation fell at ladder 3 for 125,349 evaluations -- 11x cheaper than v1.
   The signature pack s = a + 2*b is SUPPLY (the cut), not authoring: with
   a,b in {0,1} it is the exact 2-bit pack, injective and bit-aligned.

   AUTHORED PIECES, verbatim, with the engine's verdict and cost:
     L_IMPROVED   (x & 1)                                   minimal in D&I        59
     L_WINNING    (1 & (x >> 1))                            minimal in D&I     6,530
     L_ESTIMATE   (1 & (x >> 2))                            minimal in D&I     6,531
     L_SPREAD     (1 & (x >> 3))                            minimal in D&I     6,532
     L_STALE      (1 & (x >> 4))                            minimal in D&I     6,533
     L_NEARFREE   (1 & (x >> 5))                            minimal in D&I     6,534
     L_CONFIRMED  (1 & (x >> 6))                            minimal in D&I     6,535
     L_LATE       (x >> 7)                                  minimal in D&I        49
     SIG_AND      (x & (x >> 1))                            minimal in D&I     2,982
     SIG_ANDNOT   ((x & 1) - (x & (x >> 1)))                forced - join      2,983
     SIG_OR       ((x - (x >> 1)) - (x & (x >> 1)))         forced - join      2,983
     NOT1         (1 - x)                                   forced - join          1
     L_LANE_OF    ((x ^ (7 & (4 - x))) + (1 & ((x + 2) >> 2)))
                                                            forced + join    125,349

   ---------------------------------------------------------------------------
   WHY v2 EXISTS.  v1 made real runs WORSE: 84.7% -> 82.1% (setting a, 645
   weights, 30,000 runs, 3 seeds).  v1's own measured lane shares say why, and
   the arithmetic closes:
       EXPLORE 52.9%   v1's EXPLORE term was (STALE | NEARFREE).  NEARFREE is
                       the NORMAL state, not a hazard, so EXPLORE ate half of
                       all steps and half the run moved in random directions.
       CONTRAST 29.0%  priority 3, above everything that carried evidence, so
                       it claimed every collapsed pack.
       PAIRED   9.0%   the bit was only available to the two probe dots.
       WINNER    0.5%  AGREE was "this dot's move within 45 degrees of a win".
                       In 645 dimensions two vectors are orthogonal almost
                       surely, so the bit essentially never fired.
   82% of steps went to the two lanes carrying no evidence, and 0.5% to the one
   lane that knew a win had happened.

   That also explains the brief's other symptom -- validation picked the smallest
   base step on every seed, at the edge of the grid.  It is NOT the shrink rate:
   a law that shrinks constantly would argue for a LARGER base to compensate.
   It is the directions.  With 82% of steps aimed on no evidence, and a direction
   chosen without evidence almost surely raising the loss in 645 dimensions, the
   only defence is a short step -- so the grid walked to its edge looking for one.
   v1 SHRANK on 94% of real steps (calibration below) because NEARFREE sat in the
   SHRINK term too; that is a SECOND, separate pathology, and it removes the
   law's ability to lengthen a step when the direction IS good.

   THREE BITS REDEFINED (the allowance is three):
     bit 1  WINFRESH -> WINNING    a RATE, not an event: promotions in >= 20%
                                   of the last k steps.  It IMPLIES WINFRESH,
                                   so one redefinition serves both V2's "fresh
                                   win" and V5's GROW signal -- which is how
                                   three redefinitions suffice for five fixes.
     bit 2  PAIRED   -> ESTIMATE   a pack estimate from THIS step exists and
                                   its pairs mostly agree in sign.  Available
                                   to every aiming dot, not only the probes. F3
     bit 6  AGREE    -> CONFIRMED  the last two WINNING JUMPS agree, cos > 0.
                                   Two wins agreeing is measurable in 645
                                   dimensions; a 45-degree cone is not.     F2
   NEARFREE is KEPT, because V4 names it, and made STRUCTURALLY INERT instead:
   it appears in no lane term and in no step term.  V4a/V4b below are therefore
   identities over all 256 words, not claims.                             F1

   HOW THE BODY MEASURES EACH BIT (all eight, exactly):
     bit 0 IMPROVED   loss(this dot, after its last move) < loss(before it),
                      strictly, same batch both sides.
     bit 1 WINNING    count the steps in the last k (k = 8) on which ANY hunter
                      was promoted past the free dot; set iff count*5 >= k.
     bit 2 ESTIMATE   from the 4 probe pairs form d_i = L(f + r*z_i) - L(f -
                      r*z_i); the estimate is sum_i d_i * z_i / (8*r).  Set iff
                      at least 3 of the 4 d_i share a sign.  Every aiming dot
                      reads the same bit -- it is a property of the step, not of
                      the dot.
     bit 3 SPREAD     max_j loss_j - min_j loss_j  >  tol * |min_j loss_j|,
                      over the 16 dots, tol = 1e-3.
     bit 4 STALE      this dot's own best loss has not improved for k = 8 of its
                      own steps.
     bit 5 NEARFREE   |x_this - x_free| <= capture radius.  Measured, reported,
                      and deliberately unused by the law: see V4.
     bit 6 CONFIRMED  keep the last two jump vectors that ended in a promotion;
                      set iff their cosine is > 0.  Unset until two exist.
     bit 7 LATE       steps_taken * 5 > budget * 4.

   THE PRIORITY LADDER  (lowest set mask bit wins).  CONTRAST is DEMOTED below
   both evidence lanes, which is F4 and the whole point of v2:
     0  REPEAT   lane 4   IMPROVED & ~STALE        NEARFREE dropped        F1
     1  PAIRED   lane 2   ESTIMATE                                        V1
     2  WINNER   lane 1   WINNING & CONFIRMED                             V2
     3  CONTRAST lane 3   ~SPREAD                  was above both, now below F4
     4  EXPLORE  lane 5   STALE & ~IMPROVED                               V3
     5  RESERVED    --    no term                                         V7
     6  CHASE    lane 0   FLOOR                                           V6
   V1's ordering, stated and justified: ESTIMATE outranks everything EXCEPT a
   dot whose own last move improved.  A pack estimate is an average over the
   whole pack; it says where the loss falls in general but nothing about where
   THIS dot stands.  A dot that just improved has direct evidence about its own
   position, and direct evidence about yourself beats an average over others.
   Everything below PAIRED carries no evidence at all, so it ranks lower.

   THE STEP.  SHRINK = STALE | LATE;  GROW = WINNING & ~SHRINK;
   step = (1 - SHRINK) + GROW.  NEARFREE is gone from SHRINK.          F1/F5
   Uniform-byte step split moves from v1's 224/16/16 to 192/32/32.

   THE SUPPLY, recorded so every expression above is reproducible.  Changing it
   changes the outcome, which is the whole point of the shield:
     LIN ( + - +1 -1 )   BIT ( & | ~ )   XOR ( ^ )   SGN ( neg >>31 )
     SHF ( >>1..>>8  <<1..<<4 )                        = 22 operators
     consts 0 1 2 3 4 5 6 7 8 15 16 31 32 48 64 127 128 255 256
   Verified: a fresh process with identical supply reproduces L_LANE_OF, SIG_OR
   and SIG_ANDNOT byte-for-byte.  The SAME permutation under the engine's
   DEFAULT supply (16 operators) is NOT found at ladder 3 -- 1,556,711
   evaluations into a space that cannot hold it, with org4 born and starved
   twice on the way.  Same engine, different shield, different outcome.

   PREDICTED LANE SHARES ON REAL STEPS.  Not uniform bytes -- calibrated from
   v1's own six measured shares, whose ladder closes to a residue of 0.0010:
       P(~SPREAD) = 0.336, P(STALE u NEARFREE) = 0.925,
       P(IMPROVED | ~STALE) = 0.572,  P(WINFRESH & AGREE) = 0.005.
   Carrying NEARFREE in [0.85,0.92] (it is bounded above by 0.925), and the
   three new bits over ESTIMATE [.60,.80], WINNING [.35,.60], CONFIRMED [.55,.75]:
       lane        v1 real   v2 predicted   range over the corners
       PAIRED         9.0%        44.9%      27.7 - 57.1
       REPEAT         4.3%        35.8%      28.7 - 53.8
       WINNER         0.5%         5.6%       1.8 - 12.8
       CHASE          4.2%         5.4%       2.3 -  9.1
       CONTRAST      29.0%         4.6%       1.7 -  7.7
       EXPLORE       52.9%         3.7%       0.3 -  8.6
     the two EVIDENCE lanes  9.5% -> 50.5%;  the two BLIND lanes 81.9% -> 8.3%.
       step        v1 real   v2 predicted
       SHRINK        94.0%        49.9%      24.8 - 59.9
       HOLD             --        27.6%      16.0 - 48.9
       GROW             --        22.6%      14.0 - 45.1
   WHY: EXPLORE collapses because NEARFREE left its term, and NEARFREE is the
   normal state.  CONTRAST collapses because it now sits BELOW two lanes that
   fire often.  PAIRED rises from 9% to ~45% because ESTIMATE is a property of
   the STEP, readable by every aiming dot, where v1's PAIRED bit belonged to the
   two probe dots only (9.0% measured vs 12.5% availability -- it fired on ~76%
   of the steps where it existed).  WINNER rises off the floor because CONFIRMED
   compares two win directions instead of asking for a 45-degree cone that
   essentially never occurs in 645 dimensions.  These are PREDICTIONS from a
   calibrated model, not measurements; the run decides.

   TARGETS  tier 1: beat jar+dot law, 84.7% / 88.2%.
            tier 2: beat MeZO,        88.3% / 93.5%.

   BUILD    cc -O2 -Wall -Wextra -Werror -o direction_v2 direction_v2.c
   v2 needs no -fwrapv: after the single clamp every value is a small
   non-negative int, nothing negates a possible INT_MIN, and the self-check
   proves identical output with and without the flag.
   =========================================================================== */

#include <stdio.h>
#include <stdint.h>
#include <string.h>

/* ---------------- THE LAW.  Every expression authored by the sphere. ------ */

static inline int32_t L_IMPROVED (int32_t x) { return (x & 1); }
static inline int32_t L_WINNING  (int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_ESTIMATE (int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_SPREAD   (int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_STALE    (int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_NEARFREE (int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_CONFIRMED(int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_LATE     (int32_t x) { return (x >> 7); }

/* the lane-law cut: two-bit signature, then the authored combinators */
static inline int32_t SIG       (int32_t a, int32_t b) { return a + 2 * b; }
static inline int32_t SIG_AND   (int32_t s) { return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s) { return ((s & 1) - (s & (s >> 1))); }
static inline int32_t SIG_OR    (int32_t s) { return ((s - (s >> 1)) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b) { return (1 - b); }

/* the priority -> lane permutation, authored as arithmetic (6 rows; the
   RESERVED priority 5 was left free and the engine chose 3 for it) */
static inline int32_t L_LANE_OF(int32_t x)
{ return ((x ^ (7 & (4 - x))) + (1 & ((x + 2) >> 2))); }

static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR 64                          /* priority 6: CHASE, always set */

static inline int32_t T_REPEAT  (int32_t x) { return SIG_ANDNOT(SIG(L_IMPROVED(x), L_STALE(x))); }
static inline int32_t T_PAIRED  (int32_t x) { return L_ESTIMATE(x); }
static inline int32_t T_WINNER  (int32_t x) { return SIG_AND   (SIG(L_WINNING(x),  L_CONFIRMED(x))); }
static inline int32_t T_CONTRAST(int32_t x) { return NOT1      (L_SPREAD(x)); }
static inline int32_t T_EXPLORE (int32_t x) { return SIG_ANDNOT(SIG(L_STALE(x),    L_IMPROVED(x))); }

static inline int32_t LANEMASK(int32_t x)
{   return (  T_REPEAT(x)
           | (T_PAIRED(x)   << 1)
           | (T_WINNER(x)   << 2)
           | (T_CONTRAST(x) << 3)
           | (T_EXPLORE(x)  << 4)
           |  FLOOR ); }

static inline int32_t SHRINK(int32_t x) { return SIG_OR(SIG(L_STALE(x), L_LATE(x))); }
static inline int32_t GROW  (int32_t x) { return SIG_ANDNOT(SIG(L_WINNING(x), SHRINK(x))); }
static inline int32_t STEP  (int32_t x) { return (1 - SHRINK(x)) + GROW(x); }

/* THE CLAMP IS HERE AND ONLY HERE.  v1 shipped a totality bug because L_LATE
   is (x >> 7) and returns a large number on anything wider than a byte; the
   clamp was inside LANEMASK but not inside SHRINK/STEP, so 4,294,964,992
   inputs produced acts outside 0..17.  One clamp at the entry, nowhere else. */
static inline int32_t law_lane(int32_t x) { return L_LANE_OF(__builtin_ctz(EMIT(LANEMASK(x)))); }
static inline int32_t law_step(int32_t x) { return STEP(x); }

int32_t direction(int32_t obs)
{   int32_t x = obs & 0xFF;
    return 3 * law_lane(x) + law_step(x); }

/* ---------------- THE ORACLE.  Independent, branchy, from the spec. ------- */
/* Deliberately a separate code path: if/else ladder, no masks, no ctz, no
   permutation.  It must agree with the law on all 256 words. */

static int oracle_lane(int32_t obs)
{   int x = obs & 0xFF;
    int improved = (x >> 0) & 1, winning = (x >> 1) & 1;
    int estimate = (x >> 2) & 1, spread  = (x >> 3) & 1;
    int stale    = (x >> 4) & 1, nearfree= (x >> 5) & 1;
    int confirmed= (x >> 6) & 1;
    /* nearfree is measured and deliberately not consulted.  The cast IS the
       V4 claim; test V4 below discharges it by flipping the bit. */
    (void)nearfree;
    if (improved && !stale)        return 4;   /* REPEAT   */
    if (estimate)                  return 2;   /* PAIRED   */
    if (winning && confirmed)      return 1;   /* WINNER   */
    if (!spread)                   return 3;   /* CONTRAST */
    if (stale && !improved)        return 5;   /* EXPLORE  */
    return 0;                                  /* CHASE    */ }

static int oracle_step(int32_t obs)
{   int x = obs & 0xFF;
    int winning = (x >> 1) & 1, stale = (x >> 4) & 1, late = (x >> 7) & 1;
    if (stale || late)             return 0;   /* SHRINK */
    if (winning)                   return 2;   /* GROW   */
    return 1;                                  /* HOLD   */ }

static int oracle(int32_t obs) { return 3 * oracle_lane(obs) + oracle_step(obs); }

/* ---------------- THE SELF-CHECK ------------------------------------------ */

static const char *LN[6] = {"CHASE","WINNER","PAIRED","CONTRAST","REPEAT","EXPLORE"};
static const char *SN[3] = {"SHRINK","HOLD","GROW"};
static int fails = 0;
static void rule(const char *nm, int bad)
{   printf("    %-58s %s", nm, bad ? "FAIL " : "ok   ");
    if (bad) printf("(%d words)", bad);
    printf("\n"); fails += (bad != 0); }

int main(void)
{
    int x, lane_bad = 0, step_bad = 0, act_bad = 0;

    puts("THE DIRECTION LAW v2  --  self-check");
    puts("");
    puts("  LAW vs ORACLE over all 256 words  (lane and step checked SEPARATELY,");
    puts("  so a lane error and a step error cannot cancel in 3*lane+step)");
    for (x = 0; x < 256; x++) {
        if (law_lane(x) != oracle_lane(x)) lane_bad++;
        if (law_step(x) != oracle_step(x)) step_bad++;
        if (direction(x) != oracle(x))     act_bad++;
    }
    rule("lane agrees on all 256 words",  lane_bad);
    rule("step agrees on all 256 words",  step_bad);
    rule("act  agrees on all 256 words",  act_bad);

    puts("");
    puts("  THE RULES, re-enumerated ON THE KERNEL (law_lane/law_step), not on a table");
    {
        int v1 = 0, v2 = 0, v3 = 0, v4a = 0, v4b = 0;
        int v5a = 0, v5b = 0, v5c = 0, v6 = 0, v7 = 0, f4 = 0, rng = 0;
        for (x = 0; x < 256; x++) {
            int improved = (x >> 0) & 1, winning = (x >> 1) & 1;
            int estimate = (x >> 2) & 1, spread  = (x >> 3) & 1;
            int stale    = (x >> 4) & 1, confirmed = (x >> 6) & 1;
            int late     = (x >> 7) & 1;
            int lane = law_lane(x), step = law_step(x), a = direction(x);
            int fresh_win = winning && confirmed;

            /* V1  estimates first: ESTIMATE -> PAIRED, unless the dot's own
                   last move improved (and it is not stale) */
            if (estimate && !(improved && !stale) && lane != 2) v1++;
            /* V2  a fresh, confirmed win outranks CONTRAST, CHASE and EXPLORE */
            if (fresh_win && (lane == 3 || lane == 0 || lane == 5)) v2++;
            /* V3  EXPLORE only with no evidence at all, AND stale */
            if (lane == 5 && (estimate || fresh_win || improved || !stale)) v3++;
            /* V4  NEARFREE alone never changes the lane, never forces SHRINK */
            if (!((x >> 5) & 1)) {
                if (law_lane(x | 32) != lane) v4a++;
                if (law_step(x | 32) != step) v4b++;
            }
            /* V5  STALE never GROWs; LATE never GROWs; WINNING with no hazard GROWs */
            if (stale && step == 2)                               v5a++;
            if (late  && step == 2)                               v5b++;
            if (winning && !stale && !late && step != 2)           v5c++;
            /* V6  a collapsed pack must not all CHASE (v1's D6, kept) */
            if (!spread && lane == 0)                              v6++;
            /* V7  RESERVED stays unreachable */
            if (__builtin_ctz(EMIT(LANEMASK(x))) == 5)             v7++;
            /* F4  CONTRAST ranks below ESTIMATE and WINNER */
            if (lane == 3 && (estimate || fresh_win))              f4++;
            if (a < 0 || a > 17)                                   rng++;
        }
        rule("V1  ESTIMATE -> PAIRED unless its own last move improved", v1);
        rule("V2  a fresh confirmed win outranks CONTRAST, CHASE, EXPLORE", v2);
        rule("V3  EXPLORE only with no evidence at all and STALE", v3);
        rule("V4a NEARFREE alone never changes the lane", v4a);
        rule("V4b NEARFREE alone never forces SHRINK", v4b);
        rule("V5a STALE never GROWs", v5a);
        rule("V5b LATE never GROWs", v5b);
        rule("V5c WINNING with no hazard GROWs", v5c);
        rule("V6  a collapsed pack never all-CHASEs", v6);
        rule("V7  RESERVED (priority 5) unreachable", v7);
        rule("F4  CONTRAST ranks below ESTIMATE and WINNER", f4);
        rule("act lies in 0..17", rng);
    }

    puts("");
    puts("  F1  NEARFREE APPEARS IN NO TERM  (structural, not statistical)");
    {   int t = 0, flip = 0;
        for (x = 0; x < 256; x++) {
            int y = x ^ 32;
            /* L_NEARFREE exists because the BODY measures the bit; the LAW's
               terms ignore it.  It earns its keep here, in the very test that
               proves the ignoring -- first that the flip really moved bit 5. */
            if (L_NEARFREE(x) == L_NEARFREE(y)) flip++;
            if (T_REPEAT(x)   != T_REPEAT(y))   t++;
            if (T_PAIRED(x)   != T_PAIRED(y))   t++;
            if (T_WINNER(x)   != T_WINNER(y))   t++;
            if (T_CONTRAST(x) != T_CONTRAST(y)) t++;
            if (T_EXPLORE(x)  != T_EXPLORE(y))  t++;
            if (SHRINK(x)     != SHRINK(y))     t++;
            if (GROW(x)       != GROW(y))       t++;
        }
        rule("the flip really moves bit 5 (L_NEARFREE is live and measured)", flip);
        rule("every lane term and both step terms ignore bit 5", t); }

    puts("");
    puts("  THE PERMUTATION, on every priority");
    for (x = 0; x < 7; x++)
        printf("      priority %d -> lane %d%s\n", x, L_LANE_OF(x),
               x == 5 ? "   (RESERVED: no row was posed, the engine chose)" : "");

    puts("");
    puts("  THE PARTITION over the uniform byte space");
    {   int cl[6]; int cs[3]; int ca[18];
        memset(cl, 0, sizeof cl); memset(cs, 0, sizeof cs); memset(ca, 0, sizeof ca);
        for (x = 0; x < 256; x++) { cl[law_lane(x)]++; cs[law_step(x)]++; ca[direction(x)]++; }
        for (x = 0; x < 18; x++)
            if (ca[x]) printf("      act %2d   %-9s %-6s %4d\n", x, LN[x/3], SN[x%3], ca[x]);
        printf("      lanes  ");
        for (x = 0; x < 6; x++) printf("%s %d   ", LN[x], cl[x]);
        printf("\n      steps  ");
        for (x = 0; x < 3; x++) printf("%s %d   ", SN[x], cs[x]);
        printf("\n      v1 steps were SHRINK 224  HOLD 16  GROW 16"
               "  -- v2 doubles both HOLD and GROW\n"); }

    puts("");
    puts("  TOTALITY over all 2^32 inputs  (this is the check that caught v1's bug)");
    {   int8_t tab[256]; long long bad_rng = 0, bad_byte = 0; uint32_t u = 0;
        for (x = 0; x < 256; x++) tab[x] = (int8_t)direction(x);
        do {
            int32_t a = direction((int32_t)u);
            if (a < 0 || a > 17)               bad_rng++;
            if (a != tab[(int32_t)u & 0xFF])   bad_byte++;
            if ((u & 0x0FFFFFFFu) == 0)
                { printf("      %3u%%\r", (unsigned)((u >> 22) * 100u / 1024u)); fflush(stdout); }
            u++;
        } while (u != 0);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..17", (int)(bad_rng != 0));
        rule("every input agrees with its low byte (obs is read as a byte)",
             (int)(bad_byte != 0)); }

    puts("");
    printf("  %s   %d check%s failed\n", fails ? "NOT CLEAN" : "CLEAN",
           fails, fails == 1 ? "" : "s");
    return fails != 0;
}
