/* direction.c - THE DIRECTION LAW.  GENERATED; every lane authored by search.
 *
 * For ONE hunter dot at one step, before it moves: WHICH direction it moves
 * and HOW FAR.  It sits beside the DOT LAW, which decides WHEN a dot acts
 * (promote / chase / drift / restart) and is unchanged.  This decides WHERE.
 *
 *   act = 3 * lane + step        18 acts, 0..17
 *
 *   lane 0 CHASE     toward where the free dot is heading
 *   lane 1 WINNER    along the last winning jump - the free dot's displacement
 *                    at the most recent promotion
 *   lane 2 PAIRED    the two-sample estimate sign(L- - L+) * z, from two
 *                    evaluations already paid for
 *   lane 3 CONTRAST  loss-weighted pull toward better nearby dots
 *   lane 4 REPEAT    its own last move, or its reverse if that move lost
 *   lane 5 EXPLORE   a fresh direction orthogonal to the pack's recent moves
 *   step 0 SHRINK x0.5    step 1 HOLD x1    step 2 GROW x1.5
 *
 * ==================== THE BODY MEASURES, THE LAW RULES ====================
 *
 * The body owns every number - the six candidate unit vectors, the radius,
 * the tolerances, k, the step multipliers - and decides nothing.  Its whole
 * job is to turn one dot's situation into a byte.  Every bit is measurable
 * from per-dot losses, catch counts and the dot's own motion history; nothing
 * traces who tagged whom, and no bit reads the kept weights' accuracy.
 *
 *   bit 0 IMPROVED  its last move lowered its own loss
 *   bit 1 WINFRESH  a promotion happened within the last k steps
 *   bit 2 PAIRED    its two-sample partner was evaluated this step
 *   bit 3 SPREAD    the pack's loss spread is ABOVE tolerance
 *   bit 4 STALE     no improvement to its own best for k steps
 *   bit 5 NEARFREE  inside the capture radius of the free dot
 *   bit 6 AGREE     its last move pointed within 45 degrees of the last win
 *   bit 7 LATE      more than 80%% of the run budget is spent
 *
 * ======================= THE PRIORITY IS NOT THE LANE ======================
 *
 * The lane NUMBERS are fixed by the act encoding, and the lane ORDER is fixed
 * by the rules - and they are different.  So the map from priority to lane is
 * a 6-element PERMUTATION, and a permutation is exactly what a lookup table
 * would be.  L_LANE_OF is that permutation authored as arithmetic instead:
 * it took ladder 4, 1,407,418 evaluations and a level 3 of 121,511 nodes -
 * the hardest lane in this family of laws - and it reads no table.
 *
 *   priority 0  REPEAT   lane 4   IMPROVED & ~NEARFREE & ~STALE
 *   priority 1  WINNER   lane 1   WINFRESH & AGREE
 *   priority 2  PAIRED   lane 2   PAIRED
 *   priority 3  CONTRAST lane 3   ~SPREAD
 *   priority 4  EXPLORE  lane 5   STALE | NEARFREE
 *   priority 5  RESERVED    -     no term.  The gap.
 *   priority 6  CHASE    lane 0   FLOOR, always set
 *
 * THE STEP IS ARITHMETIC, NOT A LADDER.  Three values do not need a ctz:
 *   SHRINK = STALE | LATE | NEARFREE
 *   step   = (1 - SHRINK) + (IMPROVED & ~SHRINK)
 * which is 0 when anything says slow down, 2 when the dot is improving and
 * nothing says slow down, and 1 otherwise.  No branch, no select.
 *
 * ============================ WHY ============================
 *
 * D1 (a dot whose last move improved keeps going, unless NEARFREE) is
 * POSITION at priority 0: nothing sits below it, so its own measured
 * improvement outranks every other kind of evidence.  D2 (success is shared:
 * WINFRESH and AGREE follow WINNER) is POSITION at priority 1, directly under
 * REPEAT.  D3 (estimates beat guesses) is POSITION at priority 2, above both
 * CHASE at the floor and EXPLORE at 4, so a paired dot can reach neither.
 * D4 (a stale dot never repeats itself) is discharged TWICE: ~STALE sits in
 * the REPEAT term so priority 0 is unreachable, and STALE sits in SHRINK so
 * the step cannot be GROW.  D5 (late in the budget, never GROW) is the same
 * mechanism - LATE in SHRINK.  D6 (a collapsed pack must not all CHASE) is
 * POSITION: ~SPREAD sets priority 3, and CHASE is the floor at 6, so a
 * collapsed pack cannot reach CHASE at all.
 *
 * D7, WHICH I ADDED AND MUST STATE.  D1 and D2 can both hold at once - a dot
 * that improved AND agrees with a fresh win - and the rules do not say which
 * wins.  REPEAT is placed above WINNER because a dot's own improvement is
 * DIRECT evidence about its own position, while AGREE only says its last move
 * pointed the same way as somebody else's win, which is evidence about a
 * direction and not about this dot.  If that is the wrong call it is a
 * one-line change - swap priorities 0 and 1 - and the permutation absorbs it.
 *
 * TWO FACTS ABOUT THE PARTITION, reported because they are findings.
 * CHASE - the move the jar is named for - is chosen on 6 words of 256: it is
 * the FLOOR, so it is what is left after every other lane declines, and
 * CONTRAST alone claims every collapsed pack.  And SHRINK takes 224 of 256,
 * because STALE | LATE | NEARFREE covers every word with bit 4, 5 or 7 set.
 * Both are over the UNIFORM byte space, not over real steps, where most dots
 * are neither stale nor late; but the first says this law rarely chases.
 *
 * No vector, radius, tolerance, k, angle, multiplier or loss value appears
 * below.  What counts as improved, fresh, paired, spread, stale, near,
 * agreeing or late lives in the MEASUREMENT.
 */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_IMPROVED(int32_t x) { return (x & 1); }
static inline int32_t L_WINFRESH(int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_PAIRED  (int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_SPREAD  (int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_STALE   (int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_NEARFREE(int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_AGREE   (int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_LATE    (int32_t x) { return (x >> 7); }
/* the priority -> lane permutation, authored as arithmetic */
static inline int32_t L_LANE_OF(int32_t x) { return ((x + ((4 - x) >> 3)) ^ (x + (4 | ((x >> 2) - x)))); }

static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR 64                 /* priority 6: CHASE, the constant bit */

static inline int32_t LANEMASK(int32_t x)
{   return ( (L_IMPROVED(x) & (1-L_NEARFREE(x)) & (1-L_STALE(x)))
         | ((L_WINFRESH(x) & L_AGREE(x))                    << 1)
         | ( L_PAIRED(x)                                    << 2)
         | ((1 - L_SPREAD(x))                               << 3)
         | ((L_STALE(x) | L_NEARFREE(x))                    << 4)
         | FLOOR ); }
static inline int32_t SHRINK(int32_t x)
{ return L_STALE(x) | L_LATE(x) | L_NEARFREE(x); }
static inline int32_t STEP(int32_t x)
{   int32_t s = SHRINK(x);
    return (1 - s) + (L_IMPROVED(x) & (1 - s)); }
/* THE CLAMP IS HERE AND ONLY HERE.  It was inside LANEMASK and not inside
   SHRINK/STEP, and the totality check found it: L_LATE is (x >> 7), which is a
   BIT on 0..255 and a large number beyond it, so STEP exploded and 4,294,964,992
   inputs returned an act outside 0..17.  route.c's L_BULK failed the same way
   on 0x100.  One clamp at the entry, so every lane downstream sees a byte. */
int32_t direction(int32_t obs)
{   int32_t x = obs & 0xFF;
    return 3 * L_LANE_OF(__builtin_ctz(EMIT(LANEMASK(x)))) + STEP(x); }

/* ===== INDEPENDENT ORACLE: branchy, shares no expression with a lane ==== */
static const int PERM[7] = {4,1,2,3,5,-1,0};
static int oracle(int x)
{   int im=(x>>0)&1, wf=(x>>1)&1, pr=(x>>2)&1, sp=(x>>3)&1;
    int st=(x>>4)&1, nf=(x>>5)&1, ag=(x>>6)&1, lt=(x>>7)&1;
    int lane, step;
    if      (im && !nf && !st) lane = 4;
    else if (wf && ag)         lane = 1;
    else if (pr)               lane = 2;
    else if (!sp)              lane = 3;
    else if (st || nf)         lane = 5;
    else                       lane = 0;
    if      (st || lt || nf)   step = 0;
    else if (im)               step = 2;
    else                       step = 1;
    return 3 * lane + step; }
static int o_lane(int x){ return oracle(x)/3; }
static int o_step(int x){ return oracle(x)%3; }
/* the act is one number but it carries two decisions; checking it whole would
   let a lane error and a step error cancel.  These check them apart. */

int main(void)
{
    long tab=0,d1=0,d2=0,d3=0,d4a=0,d4b=0,d5=0,d6=0,d7=0;
    long resv=0,rng=0,cert=0,m1=0,m2=0,m3=0,perm=0,t1=0,t2=0;
    long cnt[18]; int x,i,j;
    for (i=0;i<18;i++) cnt[i]=0;
    for (x=0;x<256;x++) {
        int a=direction(x), L=a/3, S=a%3;
        int im=(x>>0)&1, wf=(x>>1)&1, pr=(x>>2)&1, sp=(x>>3)&1;
        int st=(x>>4)&1, nf=(x>>5)&1, ag=(x>>6)&1, lt=(x>>7)&1;
        if (a!=oracle(x)) tab++;
        if (L!=o_lane(x)) tab++;          /* the lane, on its own */
        if (S!=o_step(x)) tab++;          /* the step, on its own */
        if (a<0||a>17) rng++; else cnt[a]++;
        if (__builtin_ctz(EMIT(LANEMASK(x & 0xFF)))==5) resv++;
        if (im && !nf && !st && L!=4) d1++;                         /* D1 */
        if (wf && ag && !(im && !nf && !st) && L!=1) d2++;           /* D2 */
        if (pr && (L==0 || L==5)) d3++;                              /* D3 */
        if (st && L==4) d4a++;                                       /* D4a */
        if (st && S==2) d4b++;                                       /* D4b */
        if (lt && S==2) d5++;                                        /* D5 */
        if (!sp && L==0) d6++;                                       /* D6 */
        if (im && !nf && !st && wf && ag && L!=4) d7++; }            /* D7 */
    printf("  against the oracle, all 256 - act, lane and\n");
    printf("  step each checked separately                %ld\n", tab);
    printf("  D1 an improving dot REPEATs                 %ld\n", d1);
    printf("  D2 WINFRESH and AGREE follow WINNER         %ld\n", d2);
    printf("  D3 a PAIRED dot never CHASEs or EXPLOREs    %ld\n", d3);
    printf("  D4a a stale dot never REPEATs               %ld\n", d4a);
    printf("  D4b a stale dot never GROWs                 %ld\n", d4b);
    printf("  D5 late in the budget, never GROW           %ld\n", d5);
    printf("  D6 a collapsed pack never CHASEs            %ld\n", d6);
    printf("  D7 REPEAT outranks WINNER (my rule)         %ld\n", d7);
    printf("  RESERVED priority never returned            %ld\n", resv);
    printf("  every act lands in 0..17                    %ld\n", rng);
    /* the permutation, on the six priorities that occur */
    for (i=0;i<7;i++) if (i!=5)
        if (L_LANE_OF(i) != PERM[i]) perm++;
    printf("  LANE_OF is the permutation on all six        %ld\n", perm);
    /* M1: evidence bits never RAISE the priority index */
    for (x=0;x<256;x++) {
        int p0=__builtin_ctz(EMIT(LANEMASK(x & 0xFF)));
        const int EV[4]={0,1,2,6};
        for (j=0;j<4;j++) if (!(x&(1<<EV[j])))
            if (__builtin_ctz(EMIT(LANEMASK((x|(1<<EV[j])) & 0xFF))) > p0) m1++; }
    printf("  M1 evidence never raises the priority       %ld\n", m1);
    /* M2: STALE, LATE, NEARFREE never produce GROW */
    for (x=0;x<256;x++)
        if ((((x>>4)&1)||((x>>7)&1)||((x>>5)&1)) && (direction(x)%3)==2) m2++;
    printf("  M2 slow-down bits never GROW                %ld\n", m2);
    /* M3: LATE appears only in SHRINK, so it cannot change the lane */
    for (x=0;x<256;x++) if (!((x>>7)&1))
        if (direction(x|128)/3 != direction(x)/3) m3++;
    printf("  M3 LATE never changes the lane              %ld"
           "   <- it only shortens the step\n", m3);
    /* the c * bit_i certificate on the eight measured lanes */
    {   int32_t (*LF[8])(int32_t) = {L_IMPROVED,L_WINFRESH,L_PAIRED,L_SPREAD,
            L_STALE,L_NEARFREE,L_AGREE,L_LATE};
        const char *LN[8]={"IMPROVED", "WINFRESH", "PAIRED", "SPREAD", "STALE", "NEARFREE", "AGREE", "LATE"};
        printf("\n  THE CERTIFICATE  every measured lane is c * bit_i\n");
        for (i=0;i<8;i++) { int ci=-1,cc=0;
            for (j=0;j<8 && ci<0;j++) { int c=LF[i](1<<j), ok=(c!=0);
                for (x=0;x<256 && ok;x++) if (LF[i](x)!=c*((x>>j)&1)) ok=0;
                if (ok) { ci=j; cc=c; } }
            if (ci<0) { cert++; printf("    %-9s NO CERTIFICATE\n", LN[i]); }
            else printf("    %-9s = %d * bit_%d\n", LN[i], cc, ci); }
        printf("    lanes without a certificate               %ld\n", cert);
        printf("    (LANE_OF is a permutation, not c * bit_i - it is the one\n");
        printf("     lane that must read more than one bit, which is why it\n");
        printf("     cost 1.4M evaluations to author)\n"); }
    printf("\n  TOTALITY OVER ALL 2^32\n");
    {   uint32_t u=0;
        for (;;) { int32_t xx=(int32_t)u; int a=direction(xx);
            if (a<0||a>17) t1++;
            if (a!=direction(xx & 0xFF)) t2++;
            if (u==0xFFFFFFFFu) break; u++; } }
    printf("    acts outside 0..17 anywhere               %ld\n", t1);
    printf("    disagreeing with their own low byte       %ld\n", t2);
    {   const char *LN2[6]={"CHASE","WINNER","PAIRED","CONTRAST","REPEAT","EXPLORE"};
        const char *SN[3]={"SHRINK","HOLD","GROW"};
        long ls[6]={0,0,0,0,0,0}, ss[3]={0,0,0};
        printf("\n  THE ACT PARTITION   act = 3*lane + step\n");
        for (i=0;i<18;i++) if (cnt[i])
            printf("    act %2d  %-9s %-6s %4ld\n", i, LN2[i/3], SN[i%3], cnt[i]);
        for (i=0;i<18;i++) { ls[i/3]+=cnt[i]; ss[i%3]+=cnt[i]; }
        printf("    lanes:");
        for (i=0;i<6;i++) printf("  %s %ld", LN2[i], ls[i]);
        printf("\n    steps:");
        for (i=0;i<3;i++) printf("  %s %ld", SN[i], ss[i]);
        printf("\n"); }
    {   const int AX[6]={0x01,0x42,0x04,0x10,0x00,0x81};
        printf("\n  THE SITUATIONS\n");
        const char *LN3[6]={"CHASE","WINNER","PAIRED","CONTRAST","REPEAT","EXPLORE"};
        const char *SN3[3]={"SHRINK","HOLD","GROW"};
        const char *AN[6]={
          "IMPROVED           its own move worked",
          "WINFRESH+AGREE     it points where the win went",
          "PAIRED             an estimate is in hand",
          "STALE              nothing has worked for k steps",
          "nothing            collapsed pack, no evidence",
          "IMPROVED+LATE      working, but the budget is spent"};
        for (i=0;i<6;i++) { int a=direction(AX[i]);
            printf("    x=0x%02X %-44s -> %-8s %s\n",
                   AX[i], AN[i], LN3[a/3], SN3[a%3]); } }
    printf("\n  TOTAL  %ld violations\n",
           tab+d1+d2+d3+d4a+d4b+d5+d6+d7+resv+rng+cert+m1+m2+m3+perm+t1+t2);
    return (tab+d1+d2+d3+d4a+d4b+d5+d6+d7+resv+rng+cert+m1+m2+m3+perm+t1+t2)!=0;
}
