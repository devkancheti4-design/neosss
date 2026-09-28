/* ===========================================================================
   THE MEMORY LAW
   For ONE dot at ONE step of the running jar (not the optimizer).
   One byte of measured facts in;  one act out, 0..5.

   EVERY EXPRESSION BELOW WAS AUTHORED BY THE SPHERE.  Engine identity:
       sphere.py  2663da88a56e3e0dc2c68e6b58a64707
       synth.py   980e69940d76fde98e7be7f43452dbf1
       core.py    fe109444585a94b2dfcf89a94b7b533a
   Colony at generation 0 before the first search, 23 after the last, all four
   organisms alive throughout, Collatz trajectory advancing.

   AUTHORED PIECES, verbatim, with the engine's verdict and cost:
     L_MARK      (x & 1)                                 minimal in D&I        59
     L_ASK       (1 & (x >> 1))                          minimal in D&I     6,530
     L_CELL      (1 & (x >> 2))                          minimal in D&I     6,531
     L_LOADED    (1 & (x >> 3))                          minimal in D&I     6,532
     L_DRIFTED   (1 & (x >> 4))                          minimal in D&I     6,533
     L_NEARFREE  (1 & (x >> 5))                          minimal in D&I     6,534
     L_NOISY     (1 & (x >> 6))                          minimal in D&I     6,535
     L_RECENT    (x >> 7)                                minimal in D&I        49
     SIG_AND     (x & (x >> 1))                          minimal in D&I     2,982
     SIG_ANDNOT  ((x & 1) - (x & (x >> 1)))              forced - join      2,983
     SIG_OR      ((x - (x >> 1)) - (x & (x >> 1)))       forced - join      2,983
     L_ACT_OF    ((x + ((8 - x) >> 2)) - (x & (1 - (x >> 1))))
                                                         forced - join     79,227

   THE LANE-LAW CUT.  No predicate here depends on more than two quantities at a
   time, so nothing is posed over the whole byte: one lane per bit position,
   then the combinators over a 2-BIT SIGNATURE s = a + 2*b -- four rows instead
   of 256.  Every compound term is built by nesting those three combinators.
   The pack s = a + 2*b is SUPPLY (the cut), not authoring: with a,b in {0,1} it
   is the exact 2-bit pack, injective and bit-aligned.
   Whole law: twelve lanes, ~3 seconds of search.

   THE SUPPLY, recorded so every expression is reproducible:
     LIN ( + - +1 -1 )  BIT ( & | ~ )  XOR ( ^ )  SGN ( neg >>31 )
     SHF ( >>1..>>8  <<1..<<4 )                        = 22 operators
     consts 0 1 2 3 4 5 6 7 8 15 16 31 32 48 64 127 128 255 256

   ---------------------------------------------------------------------------
   M1 AND THE ONE-ACT-PER-STEP PROBLEM.  M1 wants two intents -- CLEAR then
   TAKE -- and the law emits one act per step.  The byte already carries the
   bridge: RECENT.  The two intents occupy two CONSECUTIVE steps.
       step t    CELL, LOADED with the OLD symbol, MARK arrives -> CLEAR
       step t+1  CELL, no longer LOADED, MARK gone, RECENT on   -> TAKE
   Nothing else in the byte can do this.  MARK is one step wide; RECENT is the
   only fact that outlives the step it describes.

   *** PRECONDITION, and it is hard.  k >= 2, and the jar must present the
   symbol's push for the whole RECENT window, so a TAKE anywhere in the window
   still accepts it.  With k = 1, RECENT is off at step t+1, the cleared cell
   falls through to RELEASE, and EVERY SYMBOL AFTER THE FIRST IS SILENTLY LOST.
   The law cannot detect this; the body must honour it. ***

   THE PRIORITY LADDER (lowest set mask bit wins), and which rule each discharges
     0  CLEAR   CELL & ~ASK & ( LOADED&MARK | DRIFTED&~LOADED&~RECENT )   act 2
                  -> M1 (it outranks TAKE), M5 (the ~ASK factor), M7
     1  HOLD    CELL & LOADED                                            act 1
                  -> M2 (nothing below it can fire on a loaded cell), M3
     2  TAKE    CELL & ~LOADED & (MARK | RECENT)                          act 3
                  -> M8
     3  RELEASE CELL & ~LOADED                                            act 4
                  -> M5 (it cannot fire on a loaded cell at all)
     4  RESERVED  no term                                                 act 5
                  -> M6
     5  FOLLOW  FLOOR                                                     act 0
                  -> M4 (every term above carries CELL as a factor, so a
                         non-cell falls straight through to the floor)

   RULES I ADDED, and why:
     M7  An idle cell that is off its rest point CLEARs before the next symbol
         arrives: CELL & ~LOADED & DRIFTED & ~RECENT & ~ASK.  F1 is "old
         memories not cleared", and clearing on LOADED alone is not enough --
         a cell whose LOADED flag was reset but which has since drifted off
         rest is still holding a stale push PHYSICALLY.  This is the recovery
         path for a dropped TAKE.  It is excluded on RECENT (do not fight a
         symbol that is arriving) and on ASK (M5's spirit).
         HONEST NOTE: in normal operation this branch fires ~never, because a
         cell stays LOADED from TAKE until the next CLEAR.  It is a safety net,
         and the real distribution does not test it.
     M8  TAKE fires anywhere in the RECENT window, not only on MARK.  Without
         this M1's two-step sequence cannot complete.

   TWO BITS ARE STRUCTURALLY INERT, and this is a finding, not an oversight.
   The brief allows redefining up to two bits.  I redefined NONE, because M2 and
   M4 together make NOISY and NEARFREE unable to change any act:
     M2 says a loaded cell holds whatever the noise, the chase or NEARFREE say;
     M4 says a non-cell always FOLLOWs.
   Between them every word is decided without consulting bit 5 or bit 6.  Both
   are proved inert below over all 256 words, the way direction_v2 proves it of
   NEARFREE.  They stay in the byte because the BODY measures and reports them;
   the LAW does not get a vote.  If you want them to matter, a rule has to say
   so -- an operator earns its place only if it can shorten the answer.

   HOW THE JAR MEASURES EACH BIT
     bit 0 MARK      the episode's "remember this" flag, as the task presents it.
                     One step wide as a flag; the PUSH it carries must persist
                     for the whole RECENT window (see the precondition).
     bit 1 ASK       the episode's "recall now" flag, as the task presents it.
     bit 2 CELL      fixed per dot by the optimizer's settings, not per step:
                     set iff that dot's tuned chase weight and noise gain are
                     both at or below their floor -- it is out of the chase and
                     deaf to noise.  Never a label, never task-derived.
     bit 3 LOADED    a latch in the dot: set by TAKE, cleared by CLEAR, untouched
                     by everything else.
     bit 4 DRIFTED   |pos - pos_at_last_hold_start| > tol_d, with tol_d = the
                     symbol push magnitude / 4.  F2 measured drift at 2-5x the
                     push, so a quarter-push tolerance separates them by ~8x.
                     Undefined until the dot has begun to HOLD once; read 0.
     bit 5 NEARFREE  |pos - pos_free| <= capture radius.  Measured, reported,
                     and given no vote by this law: see the inertness proof.
     bit 6 NOISY     |noise input this step| > tol_n, tol_n = the same push/4.
                     Measured, reported, and given no vote: see the proof.
     bit 7 RECENT    a MARK occurred within the last k steps, k = 4.  k >= 2 is
                     required (the precondition); 4 gives three steps of slack
                     for the clear-then-take handoff.

   EXPECTED ACT SHARES ON REAL STEPS
     Non-memory dots (CELL = 0): FOLLOW on 100% of steps, EXACTLY.  Not a
     prediction -- every term carries CELL, so the floor is the only reachable
     act.  The chase is untouched, which is M4's whole point.
     Memory dots, steady state, episode = 1 MARK + 1 handoff + D noise + 1 ASK
     + g gap steps (g = 3):
         delay D      CLEAR     TAKE      HOLD    RELEASE   FOLLOW
            20        3.85%    3.85%    92.31%      0%        0%
           100        0.94%    0.94%    98.11%      0%        0%
           500        0.20%    0.20%    99.60%      0%        0%
          1000        0.10%    0.10%    99.80%      0%        0%
     TWO ACTS ESSENTIALLY NEVER FIRE, and you should know it before you run:
     RELEASE is 0% and FOLLOW is 0% for a memory dot in steady state, because a
     cell stays LOADED from its TAKE until the next episode's CLEAR, so it never
     reaches priority 3 or the floor.  RELEASE fires only on the very first
     episode before anything is loaded, and after a dropped TAKE.  This is the
     same shape of finding as CHASE being chosen on 6 of 256 words in direction
     v1: the act exists, the ladder is correct, and the real distribution does
     not visit it.  If the jar needs cells to rejoin the chase between episodes,
     that is a RULE THAT IS MISSING, not a bug in this law -- something must
     clear LOADED at the end of an episode, and nothing in the eight facts says
     when an episode ends.

   NUMBERS TO BEAT  7/10 seeds (protocol v2), 6/10 (v1).
   TARGET           10/10, recall at 1,000 within 5 points of recall at 100,
                    every control at chance.

   BUILD  cc -O2 -Wall -Wextra -Werror -o memory memory.c
   =========================================================================== */

#include <stdio.h>
#include <stdint.h>
#include <string.h>

/* ---------------- THE LAW.  Every expression authored by the sphere. ------ */

static inline int32_t L_MARK    (int32_t x) { return (x & 1); }
static inline int32_t L_ASK     (int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_CELL    (int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_LOADED  (int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_DRIFTED (int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_NEARFREE(int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_NOISY   (int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_RECENT  (int32_t x) { return (x >> 7); }

/* the lane-law cut: two-bit signature, then the authored combinators */
static inline int32_t SIG       (int32_t a, int32_t b) { return a + 2 * b; }
static inline int32_t SIG_AND   (int32_t s) { return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s) { return ((s & 1) - (s & (s >> 1))); }
static inline int32_t SIG_OR    (int32_t s) { return ((s - (s >> 1)) - (s & (s >> 1))); }

/* the priority -> act permutation (5 rows; RESERVED priority 4 was left free
   and the engine chose 1 for it -- harmless, priority 4 is unreachable) */
static inline int32_t L_ACT_OF(int32_t x)
{ return ((x + ((8 - x) >> 2)) - (x & (1 - (x >> 1)))); }

static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR 32                          /* priority 5: FOLLOW, always set */

static inline int32_t T_HOLD   (int32_t x)
{ return SIG_AND   (SIG(L_CELL(x), L_LOADED(x))); }
static inline int32_t T_RELEASE(int32_t x)
{ return SIG_ANDNOT(SIG(L_CELL(x), L_LOADED(x))); }
static inline int32_t T_TAKE   (int32_t x)
{ return SIG_AND(SIG(T_RELEASE(x), SIG_OR(SIG(L_MARK(x), L_RECENT(x))))); }
static inline int32_t T_CLEAR  (int32_t x)
{   int32_t b1 = SIG_AND(SIG(L_LOADED(x), L_MARK(x)));          /* store over old */
    int32_t b2 = SIG_ANDNOT(SIG(SIG_ANDNOT(SIG(L_DRIFTED(x), L_LOADED(x))),
                                L_RECENT(x)));                  /* idle, off rest */
    return SIG_ANDNOT(SIG(SIG_AND(SIG(L_CELL(x), SIG_OR(SIG(b1, b2)))), L_ASK(x))); }

static inline int32_t ACTMASK(int32_t x)
{   return (  T_CLEAR(x)
           | (T_HOLD(x)    << 1)
           | (T_TAKE(x)    << 2)
           | (T_RELEASE(x) << 3)
           |  FLOOR ); }

/* THE CLAMP IS HERE AND ONLY HERE.  L_RECENT is (x >> 7) and returns a large
   number on anything wider than a byte, so every path must see a clamped x.
   direction v1 shipped this exact bug by clamping in one helper and not the
   others; one clamp at the entry, nowhere else. */
int32_t memory_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the spec. ------- */

static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int mark  = (x >> 0) & 1, ask     = (x >> 1) & 1;
    int cell  = (x >> 2) & 1, loaded  = (x >> 3) & 1;
    int drift = (x >> 4) & 1, nearfree= (x >> 5) & 1;
    int noisy = (x >> 6) & 1, recent  = (x >> 7) & 1;
    /* nearfree and noisy are measured and deliberately not consulted.  These
       casts ARE the inertness claim; the test below discharges them. */
    (void)nearfree; (void)noisy;
    if (!cell)                                             return 0; /* FOLLOW  M4 */
    if (!ask && ((loaded && mark) ||
                 (drift && !loaded && !recent)))           return 2; /* CLEAR M1/M7 */
    if (loaded)                                            return 1; /* HOLD  M2/M3 */
    if (mark || recent)                                    return 3; /* TAKE    M8 */
    return 4;                                                        /* RELEASE    */ }

/* ---------------- THE SELF-CHECK ------------------------------------------ */

static const char *AN[6] = {"FOLLOW","HOLD","CLEAR","TAKE","RELEASE","RESERVED"};
static int fails = 0;
static void rule(const char *nm, int bad)
{   printf("    %-60s %s", nm, bad ? "FAIL " : "ok   ");
    if (bad) printf("(%d words)", bad);
    printf("\n"); fails += (bad != 0); }

int main(void)
{
    int x, disagree = 0;
    puts("THE MEMORY LAW  --  self-check");
    puts("");
    puts("  LAW vs ORACLE over all 256 words");
    for (x = 0; x < 256; x++) if (memory_act(x) != oracle(x)) disagree++;
    rule("the branchless law agrees with the branchy oracle", disagree);

    puts("");
    puts("  THE RULES, re-enumerated ON THE KERNEL, not on a table");
    {   int m1=0,m2=0,m3=0,m4=0,m5=0,m6a=0,m6b=0,m6c=0,m7=0,m8=0;
        for (x = 0; x < 256; x++) {
            int mark=(x>>0)&1, ask=(x>>1)&1, cell=(x>>2)&1, loaded=(x>>3)&1;
            int drift=(x>>4)&1, recent=(x>>7)&1;
            int a = memory_act(x), p = __builtin_ctz(EMIT(ACTMASK(x)));
            /* M1 clear before you store */
            if (cell && loaded && mark && !ask && a != 2)                 m1++;
            /* M2 a loaded cell not seeing MARK holds, whatever else says */
            if (cell && loaded && !mark && a != 1)                        m2++;
            /* M3 DRIFTED never lets a loaded cell FOLLOW */
            if (cell && loaded && a == 0)                                 m3++;
            /* M4 a dot without CELL always FOLLOWs */
            if (!cell && a != 0)                                          m4++;
            /* M5 ASK never CLEARs or RELEASEs a loaded cell */
            if (ask && loaded && (a == 2 || a == 4))                       m5++;
            /* M6 RESERVED unreachable, act 5 never emitted, acts in 0..5 */
            if (p == 4)                                                   m6a++;
            if (a == 5)                                                   m6b++;
            if (a < 0 || a > 5)                                           m6c++;
            /* M7 an idle cell off rest clears before the next symbol */
            if (cell && !loaded && drift && !recent && !ask && a != 2)     m7++;
            /* M8 TAKE fires across the whole RECENT window, not only on MARK */
            if (cell && !loaded && recent && !(drift && !ask) && a != 3)    m8++;
        }
        rule("M1  clear before you store (CLEAR outranks TAKE)", m1);
        rule("M2  a loaded cell holds, whatever noise/chase/NEARFREE say", m2);
        rule("M3  DRIFTED never lets a loaded cell FOLLOW", m3);
        rule("M4  a dot without CELL always FOLLOWs (the chase stays alive)", m4);
        rule("M5  ASK never CLEARs or RELEASEs a loaded cell", m5);
        rule("M6a RESERVED (priority 4) is unreachable", m6a);
        rule("M6b RESERVED act 5 is never emitted", m6b);
        rule("M6c every act lands in 0..5", m6c);
        rule("M7  an idle cell off its rest point CLEARs (added rule)", m7);
        rule("M8  TAKE fires across the RECENT window (added rule)", m8); }

    puts("");
    puts("  THE TWO INERT BITS  (structural, not statistical)");
    {   int nf = 0, nz = 0, live_nf = 0, live_nz = 0;
        for (x = 0; x < 256; x++) {
            /* L_NEARFREE and L_NOISY exist because the BODY measures them.
               They earn their keep here, in the test that proves the LAW
               ignores them -- first that each flip really moves its bit. */
            if (L_NEARFREE(x) == L_NEARFREE(x ^ 32)) live_nf++;
            if (L_NOISY(x)    == L_NOISY(x ^ 64))    live_nz++;
            if (memory_act(x) != memory_act(x ^ 32)) nf++;
            if (memory_act(x) != memory_act(x ^ 64)) nz++;
        }
        rule("both flips really move their bits (the extractors are live)",
             live_nf + live_nz);
        rule("NEARFREE (bit 5) cannot change any act", nf);
        rule("NOISY    (bit 6) cannot change any act", nz); }

    puts("");
    puts("  THE PERMUTATION, on every priority");
    for (x = 0; x < 6; x++)
        printf("      priority %d -> act %d %-9s%s\n", x, L_ACT_OF(x),
               (L_ACT_OF(x) >= 0 && L_ACT_OF(x) < 6) ? AN[L_ACT_OF(x)] : "?",
               x == 4 ? "  (RESERVED: no row posed, the engine chose)" : "");

    puts("");
    puts("  THE PARTITION over the uniform byte space");
    {   int c[6]; int cc[2][6]; int cell;
        memset(c, 0, sizeof c); memset(cc, 0, sizeof cc);
        for (x = 0; x < 256; x++)
            { c[memory_act(x)]++; cc[(x >> 2) & 1][memory_act(x)]++; }
        for (x = 0; x < 6; x++) printf("      act %d  %-9s %4d\n", x, AN[x], c[x]);
        for (cell = 0; cell < 2; cell++) {
            printf("      CELL=%d  ", cell);
            for (x = 0; x < 6; x++) if (cc[cell][x]) printf("%s %d   ", AN[x], cc[cell][x]);
            printf("\n"); }
        puts("      note: CELL is the only structural divide -- a non-cell has");
        puts("      exactly one reachable act, and it is FOLLOW."); }

    puts("");
    puts("  TOTALITY over all 2^32 inputs");
    {   int8_t tab[256]; long long bad_rng = 0, bad_byte = 0; uint32_t u = 0;
        for (x = 0; x < 256; x++) tab[x] = (int8_t)memory_act(x);
        do {
            int32_t a = memory_act((int32_t)u);
            if (a < 0 || a > 5)               bad_rng++;
            if (a != tab[(int32_t)u & 0xFF])  bad_byte++;
            if ((u & 0x0FFFFFFFu) == 0)
                { printf("      %3u%%\r", (unsigned)((u >> 22) * 100u / 1024u)); fflush(stdout); }
            u++;
        } while (u != 0);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..5", (int)(bad_rng != 0));
        rule("every input agrees with its low byte", (int)(bad_byte != 0)); }

    puts("");
    puts("  EXPECTED ACT SHARES ON REAL STEPS");
    puts("    non-memory dots: FOLLOW 100.00%  (exact, not a prediction)");
    {   int D[4] = {20, 100, 500, 1000}, i, g = 3;
        puts("    memory dots, steady state, gap g = 3:");
        printf("      %6s %8s %8s %8s %9s %8s\n",
               "delay","CLEAR","TAKE","HOLD","RELEASE","FOLLOW");
        for (i = 0; i < 4; i++) {
            double tot = 2.0 + D[i] + 1.0 + g;
            printf("      %6d %7.2f%% %7.2f%% %7.2f%% %8.2f%% %7.2f%%\n", D[i],
                   100.0/tot, 100.0/tot, 100.0*(D[i]+1+g)/tot, 0.0, 0.0); }
        puts("    RELEASE and FOLLOW are 0% for a memory dot in steady state:");
        puts("    a cell stays LOADED from TAKE until the next CLEAR, so it never");
        puts("    reaches priority 3 or the floor.  See the header -- that is a");
        puts("    missing rule about when an episode ends, not a bug here."); }

    puts("");
    printf("  %s   %d check%s failed\n", fails ? "NOT CLEAN" : "CLEAN",
           fails, fails == 1 ? "" : "s");
    return fails != 0;
}
