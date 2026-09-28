/* ===========================================================================
   THE ROUTING LAW
   For ONE player at ONE training round of the jar optimizer.
   One byte of measured facts in;  one act out, 0..4.
   It decides which players the optimizer may change while a NEW skill is
   learned, so old skills can never be disturbed.

   EVERY EXPRESSION BELOW WAS AUTHORED BY THE SPHERE.  Engine identity:
       sphere.py  2663da88a56e3e0dc2c68e6b58a64707   16456 bytes
       synth.py   980e69940d76fde98e7be7f43452dbf1   11656 bytes
       core.py    fe109444585a94b2dfcf89a94b7b533a    6056 bytes
   Colony at generation 0 before the first search, 22 after the last, all four
   organisms alive throughout, Collatz advancing.

   AUTHORED PIECES, verbatim, with the engine's verdict and cost:
     L_OWNED       (x & 1)                              minimal in D&I        59
     L_CELL        (1 & (x >> 1))                       minimal in D&I     6,530
     L_HELPS_NOW   (1 & (x >> 2))                       minimal in D&I     6,531
     L_HELPS_OLD   (1 & (x >> 3))                       minimal in D&I     6,532
     L_CONSOLIDATE (1 & (x >> 4))                       minimal in D&I     6,533
     L_POOL_LOW    (1 & (x >> 5))                       minimal in D&I     6,534
     L_STALLED     (1 & (x >> 6))                       minimal in D&I     6,535
     L_CLAIMED     (x >> 7)                             minimal in D&I        49
     SIG_AND       (x & (x >> 1))                       minimal in D&I     2,982
     SIG_ANDNOT    ((x & 1) - (x & (x >> 1)))           forced - join      2,983
     SIG_OR        ((x - (x >> 1)) - (x & (x >> 1)))    forced - join      2,983
     L_ACT_OF      ((1 + (x & 3)) ^ ((x + 3) >> 2))     forced ^ join     33,836

   THE LANE-LAW CUT.  One lane per bit position, then the combinators over a
   2-BIT SIGNATURE s = a + 2*b -- four rows instead of 256 -- and every compound
   term built by nesting those three.  The pack s = a + 2*b is SUPPLY (the cut),
   not authoring: with a,b in {0,1} it is the exact 2-bit pack, injective and
   bit-aligned.  Twelve lanes, ~3 seconds of search.

   THE SUPPLY, recorded so every expression is reproducible:
     LIN ( + - +1 -1 )  BIT ( & | ~ )  XOR ( ^ )  SGN ( neg >>31 )
     SHF ( >>1..>>8  <<1..<<4 )                        = 22 operators
     consts 0 1 2 3 4 5 6 7 8 15 16 31 32 48 64 127 128 255 256

   ---------------------------------------------------------------------------
   THE PRIORITY LADDER (lowest set mask bit wins), and which rule each discharges
     0  KEEP   OWNED | HELPS_OLD                                        act 1
                 -> R1 (it is the TOP priority, so OWNED cannot be outvoted)
                 -> R5 (POOL_LOW and STALLED appear NOWHERE, so they cannot
                        reach an OWNED player even in principle)
                 -> R6 (the alarm's safe act; see below for why KEEP)
     1  FREE   ~OWNED & CLAIMED & ~HELPS_NOW                            act 3
                 -> R8 (added)
     2  CLAIM  ~OWNED & ~HELPS_OLD & CONSOLIDATE & CELL & HELPS_NOW     act 2
                 -> R3, R4 (the HELPS_NOW factor IS R4)
     3  RESERVED  no term                                               act 4
                 -> R7
     4  TUNE   FLOOR                                                    act 0
                 -> R2 (every OWNED player is caught at priority 0, so the
                        floor is reachable only by a free player)

   R6 VERSUS R3, and why KEEP wins.  R6 says HELPS_OLD on a non-owned player is
   an alarm: it should be impossible while R1 holds.  I put KEEP at priority 0
   with the term OWNED | HELPS_OLD, so the alarm outranks CLAIM, and R3 is
   therefore discharged conditioned on ~HELPS_OLD.  The reason for that order:
   an alarm means the MEASUREMENT is untrustworthy, and CLAIM binds a player to
   a skill FOREVER.  Freezing a player you did not need costs pool capacity and
   nothing else; claiming the wrong player on bad measurements costs an old
   skill, which is the one thing this law exists to prevent.  KEEP is the only
   act that can never damage an old skill, so the alarm takes it.

   RULE I ADDED
     R8  A claim that stopped helping returns to the pool:
         ~OWNED & CLAIMED & ~HELPS_NOW -> FREE.  Without it, act 3 has no term
         and the brief's FREE act is unreachable.  It is R4's principle ("keep
         the pool") applied one step later in time: R4 declines to claim a
         non-helper, R8 retracts a claim that has become a non-helper.  It sits
         ABOVE CLAIM so a retraction cannot be re-claimed in the same round.

   *** PRECONDITION ON R8, and it is the honest limit of this law.  CLAIM fires
   only at CONSOLIDATE, and the brief's flow converts a claim to OWNED
   immediately ("then KEEP afterwards").  If consolidation is a SINGLE round and
   converts at once, CLAIMED is never observed set on any later round, so FREE
   and act 3 are DEAD CODE in practice -- see the act shares below.  R8 becomes
   live only if the body keeps the CLAIMED latch for at least one round after
   CLAIM and before converting to OWNED, i.e. if consolidation spans more than
   one round.  I am not deciding that; the body does.  I am naming it because
   otherwise you would ship an act that can never fire. ***

   TWO BITS ARE STRUCTURALLY INERT, and here the REASON IS THE GUARANTEE.
   The brief allows redefining up to two bits.  I redefined NONE.  POOL_LOW and
   STALLED appear in no term and are proved unable to change any act over all
   256 words.  That is not an oversight -- it is exactly what R1 and R5 ask for.
   POOL_LOW and STALLED are the two CAPACITY PRESSURES, the two facts that would
   tempt an optimizer to reuse an owned player, and "zero forgetting" means
   precisely that capacity pressure gets no vote.  A law in which running out of
   room could change a routing decision would be a law that can forget.  So the
   inertness of these two bits is the theorem, not a gap.  They stay in the byte
   because the BODY measures and reports them -- to decide when to stop adding
   skills, which is a question for the body, not for this law.

   *** ACTS STAY IN 0..4 ONLY BECAUSE PRIORITY 3 IS UNREACHABLE.  The authored
   permutation gives L_ACT_OF(3) = 5, outside the act range.  Priority 3 is the
   RESERVED rung: no row was posed for it, so the engine was free, and it chose
   5.  Nothing is wrong -- but the range guarantee RESTS on unreachability, so
   the self-check tests the two facts SEPARATELY, over the 256 words and again
   over all 2^32.  This is the same class of dependency that shipped a bug in
   direction v1. ***

   HOW EACH BIT IS MEASURED  (tol, m, k)
     bit 0 OWNED       a RECORD, not a measurement: this player's id appears in
                       some earlier skill's owned set.
     bit 1 CELL        as in the memory law: set iff this player's tuned chase
                       weight AND noise gain are both at or below their floor.
     bit 2 HELPS_NOW   ablate the player (hold its settings at rest and drop it
                       from the current readout's inputs), re-evaluate the
                       current skill's practice loss on the SAME batch; set iff
                       the rise exceeds tol_n.
                       tol_n = 3 x the round-to-round sd of the practice loss
                       over the last k rounds.  A significance threshold, so it
                       tracks the run's own noise instead of being a constant.
     bit 3 HELPS_OLD   ablate the player, re-evaluate EVERY earlier skill's
                       validation recall with its ORIGINAL readout; set iff any
                       one drops by more than tol_o.
                       tol_o = max(2 percentage points, 3 x the seed sd of that
                       skill's recall).  Two points because the replication
                       target is "within 5 points"; the sd term so a noisy skill
                       does not raise the alarm on noise alone.
     bit 4 CONSOLIDATE round index == the last round of this skill's schedule.
     bit 5 POOL_LOW    count of unowned players < m, with m = the number of
                       players the PREVIOUS skill claimed.  So "low" means less
                       than one more skill's worth of room.  Measured, reported,
                       given no vote: see the inertness theorem.
     bit 6 STALLED     the current skill's best practice loss has not improved
                       by more than tol_n for k rounds;  k = 8.  Measured,
                       reported, given no vote: same.
     bit 7 CLAIMED     a latch on the player: set by CLAIM, cleared by FREE.

   EXPECTED ACT SHARES PER TRAINING ROUND
   Protocol v2 per skill = 40 rounds at delay 20 + 40 at delay 100 = 80 rounds,
   of which the last is CONSOLIDATE.  Let c = the fraction of free players that
   are CELL and HELPS_NOW on that last round.
     OWNED players     KEEP 100.00% on every round.  EXACT, not a prediction:
                       R1 puts them at priority 0 and no term below can fire.
                       This is the zero-forgetting guarantee, and it is why an
                       old skill's original readout still sees identical
                       features after any number of later skills.
     FREE players      TUNE   98.75%  (79 of 80 rounds)
                       + (1 - c)/80 on the consolidation round
                       CLAIM  c/80,  so between 0% and 1.25%
                       KEEP   ~0%: only if HELPS_OLD fires, which R6 calls
                              impossible while R1 holds.  A non-zero KEEP share
                              here is the alarm going off and should be reported,
                              not averaged away.
     CLAIMED players   0.00% of rounds under the brief's own flow, because a
                       claim converts to OWNED at once.  FREE (act 3) therefore
                       never fires.  If consolidation is widened so the latch
                       lives a round, a claimed player shows CLAIM while it
                       still helps and FREE on the round it stops.
   Uniform bytes give KEEP 192 / TUNE 40 / FREE 16 / CLAIM 8 / RESERVED 0, but
   that is the wrong distribution to reason from: it sets HELPS_OLD on half the
   space, and on real rounds HELPS_OLD should never be set at all.

   NUMBERS TO BEAT  memory jar without this law: A falls 100% -> 13%.
   TARGETS          every old skill stays at 100% with its ORIGINAL readout;
                    every new skill >= 90%; report players owned per skill and
                    how many skills fit before the pool runs out.

   BUILD  cc -O2 -Wall -Wextra -Werror -o routing routing.c
   =========================================================================== */

#include <stdio.h>
#include <stdint.h>
#include <string.h>

/* ---------------- THE LAW.  Every expression authored by the sphere. ------ */

static inline int32_t L_OWNED      (int32_t x) { return (x & 1); }
static inline int32_t L_CELL       (int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_HELPS_NOW  (int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_HELPS_OLD  (int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_CONSOLIDATE(int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_POOL_LOW   (int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_STALLED    (int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_CLAIMED    (int32_t x) { return (x >> 7); }

/* the lane-law cut: two-bit signature, then the authored combinators */
static inline int32_t SIG       (int32_t a, int32_t b) { return a + 2 * b; }
static inline int32_t SIG_AND   (int32_t s) { return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s) { return ((s & 1) - (s & (s >> 1))); }
static inline int32_t SIG_OR    (int32_t s) { return ((s - (s >> 1)) - (s & (s >> 1))); }

/* the priority -> act permutation (4 rows; RESERVED priority 3 was left free
   and the engine chose 5 -- out of range, and harmless ONLY because priority 3
   is unreachable.  Tested separately below.) */
static inline int32_t L_ACT_OF(int32_t x)
{ return ((1 + (x & 3)) ^ ((x + 3) >> 2)); }

static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR 16                          /* priority 4: TUNE, always set */

static inline int32_t T_KEEP (int32_t x)
{ return SIG_OR(SIG(L_OWNED(x), L_HELPS_OLD(x))); }
static inline int32_t T_FREE (int32_t x)
{ return SIG_ANDNOT(SIG(SIG_ANDNOT(SIG(L_CLAIMED(x), L_OWNED(x))), L_HELPS_NOW(x))); }
static inline int32_t T_CLAIM(int32_t x)
{   int32_t cc = SIG_AND(SIG(L_CONSOLIDATE(x), L_CELL(x)));   /* last round, a cell */
    int32_t ch = SIG_AND(SIG(cc, L_HELPS_NOW(x)));            /* and it helps   R4 */
    return SIG_ANDNOT(SIG(SIG_ANDNOT(SIG(ch, L_OWNED(x))), L_HELPS_OLD(x))); }

static inline int32_t ACTMASK(int32_t x)
{   return (  T_KEEP(x)
           | (T_FREE(x)  << 1)
           | (T_CLAIM(x) << 2)
           |  FLOOR ); }

/* THE CLAMP IS HERE AND ONLY HERE.  L_CLAIMED is (x >> 7) and returns a large
   number on anything wider than a byte.  direction v1 shipped exactly this bug
   by clamping in one helper and not the others. */
int32_t routing_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the spec. ------- */

static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int owned = (x >> 0) & 1, cell   = (x >> 1) & 1;
    int hnow  = (x >> 2) & 1, hold   = (x >> 3) & 1;
    int cons  = (x >> 4) & 1, poor   = (x >> 5) & 1;
    int stall = (x >> 6) & 1, claimed= (x >> 7) & 1;
    /* poor and stall are measured and deliberately not consulted.  These casts
       ARE the inertness theorem; the test below discharges them. */
    (void)poor; (void)stall;
    if (owned || hold)                            return 1;  /* KEEP  R1/R5/R6 */
    if (claimed && !hnow)                         return 3;  /* FREE      R8   */
    if (cons && cell && hnow)                     return 2;  /* CLAIM   R3/R4  */
    return 0;                                                /* TUNE      R2   */ }

/* ---------------- THE SELF-CHECK ------------------------------------------ */

static const char *AN[6] = {"TUNE","KEEP","CLAIM","FREE","RESERVED","OUT-OF-RANGE"};
static int fails = 0;
static void rule(const char *nm, int bad)
{   printf("    %-62s %s", nm, bad ? "FAIL " : "ok   ");
    if (bad) printf("(%d words)", bad);
    printf("\n"); fails += (bad != 0); }

int main(void)
{
    int x, disagree = 0;
    puts("THE ROUTING LAW  --  self-check");
    puts("");
    puts("  LAW vs ORACLE over all 256 words");
    for (x = 0; x < 256; x++) if (routing_act(x) != oracle(x)) disagree++;
    rule("the branchless law agrees with the branchy oracle", disagree);

    puts("");
    puts("  THE RULES, re-enumerated ON THE KERNEL, not on a table");
    {   int r1=0,r2=0,r3=0,r4=0,r5=0,r5b=0,r6=0,r7a=0,r7b=0,r7c=0,r8=0;
        for (x = 0; x < 256; x++) {
            int owned=(x>>0)&1, cell=(x>>1)&1, hnow=(x>>2)&1, hold=(x>>3)&1;
            int cons=(x>>4)&1, claimed=(x>>7)&1;
            int a = routing_act(x), p = __builtin_ctz(EMIT(ACTMASK(x)));
            if (owned && a != 1)                                        r1++;
            if (a == 0 && owned)                                        r2++;
            if (!owned && !hold && cons && cell && hnow && a != 2)      r3++;
            if (cons && !owned && !hnow && a == 2)                      r4++;
            if (owned && routing_act(x ^ 32) != 1)                      r5++;
            if (owned && routing_act(x ^ 64) != 1)                      r5b++;
            if (!owned && hold && a != 1)                               r6++;
            if (p == 3)                                                 r7a++;
            if (a == 4)                                                 r7b++;
            if (a < 0 || a > 4)                                         r7c++;
            if (!owned && !hold && claimed && !hnow && a != 3)          r8++;
        }
        rule("R1  OWNED always gives KEEP, whatever else is true", r1);
        rule("R2  TUNE requires ~OWNED", r2);
        rule("R3  at CONSOLIDATE a free CELL that HELPS_NOW is CLAIMed", r3);
        rule("R4  at CONSOLIDATE a non-helper is never claimed (keep the pool)", r4);
        rule("R5  POOL_LOW can never move an OWNED player off KEEP", r5);
        rule("R5b STALLED can never move an OWNED player off KEEP", r5b);
        rule("R6  HELPS_OLD on a non-owned player gets the safe act KEEP", r6);
        rule("R7a RESERVED (priority 3) is unreachable", r7a);
        rule("R7b RESERVED act 4 is never emitted", r7b);
        rule("R7c every act lands in 0..4  (RESTS on R7a -- see the header)", r7c);
        rule("R8  a claim that stopped helping returns to the pool (added)", r8); }

    puts("");
    puts("  THE INERTNESS THEOREM  --  capacity pressure gets no vote");
    {   int pl = 0, st = 0, live = 0;
        for (x = 0; x < 256; x++) {
            /* the two extractors exist because the BODY measures them.  They
               earn their keep here, in the test that proves the LAW ignores
               them -- first that each flip really moves its bit. */
            if (L_POOL_LOW(x) == L_POOL_LOW(x ^ 32)) live++;
            if (L_STALLED(x)  == L_STALLED(x ^ 64))  live++;
            if (routing_act(x) != routing_act(x ^ 32)) pl++;
            if (routing_act(x) != routing_act(x ^ 64)) st++;
        }
        rule("both flips really move their bits (the extractors are live)", live);
        rule("POOL_LOW (bit 5) cannot change any act", pl);
        rule("STALLED  (bit 6) cannot change any act", st);
        puts("    -> running out of room cannot change a routing decision.");
        puts("       That is what zero forgetting MEANS, so this is the theorem."); }

    puts("");
    puts("  THE PERMUTATION, on every priority");
    for (x = 0; x < 5; x++) {
        int a = L_ACT_OF(x);
        printf("      priority %d -> act %d %-12s%s\n", x, a,
               (a >= 0 && a < 6) ? AN[a] : "?",
               x == 3 ? "  (RESERVED: no row posed, the engine chose 5 --"
                        " out of range, and unreachable)" : ""); }

    puts("");
    puts("  THE PARTITION over the uniform byte space");
    {   int c[6]; int o, cl;
        memset(c, 0, sizeof c);
        for (x = 0; x < 256; x++) c[routing_act(x)]++;
        for (x = 0; x < 5; x++) printf("      act %d  %-9s %4d\n", x, AN[x], c[x]);
        puts("      by ownership state:");
        for (o = 0; o < 2; o++) for (cl = 0; cl < 2; cl++) {
            int cc[6]; memset(cc, 0, sizeof cc);
            for (x = 0; x < 256; x++)
                if (((x >> 0) & 1) == o && ((x >> 7) & 1) == cl) cc[routing_act(x)]++;
            printf("        OWNED=%d CLAIMED=%d  ", o, cl);
            for (x = 0; x < 5; x++) if (cc[x]) printf("%s %d   ", AN[x], cc[x]);
            printf("\n"); }
        puts("      an OWNED player has exactly ONE reachable act, and it is KEEP."); }

    puts("");
    puts("  TOTALITY over all 2^32 inputs");
    {   int8_t tab[256]; long long bad_rng = 0, bad_byte = 0, bad_p3 = 0; uint32_t u = 0;
        for (x = 0; x < 256; x++) tab[x] = (int8_t)routing_act(x);
        do {
            int32_t xx = (int32_t)u & 0xFF;
            int32_t a = routing_act((int32_t)u);
            if (a < 0 || a > 4)                          bad_rng++;
            if (a != tab[xx])                            bad_byte++;
            if (__builtin_ctz(EMIT(ACTMASK(xx))) == 3)   bad_p3++;
            if ((u & 0x0FFFFFFFu) == 0)
                { printf("      %3u%%\r", (unsigned)((u >> 22) * 100u / 1024u)); fflush(stdout); }
            u++;
        } while (u != 0);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..4", (int)(bad_rng != 0));
        rule("every input agrees with its low byte", (int)(bad_byte != 0));
        rule("priority 3 unreachable from every one of 2^32 inputs", (int)(bad_p3 != 0)); }

    puts("");
    puts("  EXPECTED ACT SHARES PER TRAINING ROUND  (protocol v2: 80 rounds,");
    puts("  the last one CONSOLIDATE;  c = fraction of free players that are");
    puts("  CELL and HELPS_NOW on that round)");
    puts("    OWNED    players  KEEP 100.00%  every round -- EXACT, by R1.");
    puts("                      This IS the zero-forgetting guarantee.");
    printf("    FREE     players  TUNE %6.2f%% + (1-c)/80 ,  CLAIM c/80 (0 to %.2f%%),\n",
           100.0 * 79.0 / 80.0, 100.0 / 80.0);
    puts("                      KEEP ~0%: non-zero means the R6 alarm fired and");
    puts("                      must be REPORTED, not averaged away.");
    puts("    CLAIMED  players  0.00% of rounds under the brief's own flow, so");
    puts("                      FREE (act 3) never fires.  See the precondition.");

    puts("");
    printf("  %s   %d check%s failed\n", fails ? "NOT CLEAN" : "CLEAN",
           fails, fails == 1 ? "" : "s");
    return fails != 0;
}
