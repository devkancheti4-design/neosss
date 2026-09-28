/* dot.c - THE DOT LAW.  GENERATED; every lane authored by search.
 *
 * How ONE dot in the jar behaves.  Decided for one dot at one step, from
 * eight measured facts and nothing else, before the dot moves.
 *
 *   act 4 PROMOTE   it becomes the free dot; the jar keeps its weights
 *   act 3 RESERVED  no lane today.  The gap.  Returning 3 is a violation.
 *   act 2 PREDICT   chase: re-aim at the free dot and its lead
 *   act 1 DRIFT     coast under friction; take no new aim
 *   act 0 RESTART   reseed near the free dot with a fresh velocity
 *
 * ==================== THE BODY MEASURES, THE LAW RULES ====================
 *
 * The jar's body owns the continuous half - positions, velocities, friction,
 * the speed cap, the loss evaluations.  It owns none of the decisions.  Its
 * whole job here is to turn what is known about one dot into a byte, and
 * every bit of it is measured from PER-DOT LOSSES AND CATCH COUNTS ONLY:
 * nothing traces who tagged whom, and no bit reads the jar's own answer.
 *
 *   bit 0 BEAT       this dot's loss beat the free dot's this step
 *   bit 1 DEAD       stale k steps and not improving its own best
 *   bit 2 KEEPALIVE  it has caught before, sits near the pack's best, or the
 *                    run budget is late
 *   bit 3 CONVERGED  the pack's loss spread is below tolerance
 *   bit 4 CAPPED     its speed is at the cap
 *   bit 5 NEARFREE   it is inside the capture radius of the free dot
 *   bit 6 CROWDED    three or more dots are inside that radius
 *   bit 7 RESEEDED   it was reseeded within the last k steps
 *
 * THIS LAW HAS THREE GATES, AND IT MUST.  Every other law in this family is a
 * pure cost axis where hazards only narrow.  Here PROMOTION REQUIRES POSITIVE
 * EVIDENCE - a dot that actually beat the free dot - not the absence of
 * hazards.  BEAT is that gate.  KEEPALIVE is the second, sparing a dot that
 * has earned its place.  RESEEDED is the THIRD, and the harness is what found
 * it: I wrote the header calling it a hazard, and the monotonicity check
 * reported 16 words where turning it ON RAISES the act - 0x02 rules RESTART,
 * 0x82 rules PREDICT.  It removes the restart term, so it widens.  That is
 * what R3 asks of it; it was my classification that was wrong, not the lane.
 *
 *   mask bit 0 RESTART = DEAD & ~KEEPALIVE & ~RESEEDED
 *   mask bit 1 DRIFT   = CONVERGED | CAPPED | NEARFREE | CROWDED
 *   mask bit 2 PREDICT = always - the floor of the hunting part
 *   mask bit 3 RESERVED  no term - and reachable only from a BEAT word, since
 *                        PREDICT below it fires on every other word
 *   mask bit 4 PROMOTE = FLOOR, and BEAT clears bits 0..2 so it is reached
 *
 * ============================ WHY ============================
 *
 * R1 (a dot that beat the free dot promotes, whatever else is true) is the
 * GATE: BEAT clears the three lower mask bits, leaving only the FLOOR, so no
 * hazard can outrank a real improvement.  That is the jar's whole premise -
 * the weights we keep are the best weights anyone has shown - and it is
 * discharged by construction, not by a test.  R2 (a dot going nowhere is
 * reseeded) is POSITION at mask bit 0: nothing sits below bit 0, so a DEAD
 * dot restarts however crowded or capped it also is.  R3 (a dot that has
 * earned its place is never reseeded) is the second GATE: KEEPALIVE removes
 * the restart term, so a dot that has caught before, or sits near the best,
 * or is running out of budget to recover, keeps its position.  R4 (a pack
 * that has collapsed stops re-aiming) is POSITION at mask bit 1, above
 * restart and below predict: converged, capped, near or crowded all DRIFT,
 * which lets friction decorrelate the pack instead of re-aiming it at a
 * point it is already sitting on.  R5 (chasing is the default) is the FLOOR
 * of the hunting part: PREDICT is what is LEFT OVER when the dot is alive,
 * the pack is spread, and nothing was beaten.  R6 is the form: one EMIT, one
 * ctz, no branch.
 *
 * RESEEDED EXISTS TO STOP A LOOP.  Without it a dot reseeded into a bad
 * region is DEAD again a few steps later and reseeds forever, which is a
 * dot that never hunts.  It is a measured immunity, not a policy.
 *
 * THE FOLD.  Dots group - a sub-pack, a region, a restart cohort.  MASK
 * folds by OR, so the weakest dot rules its group: a group containing a
 * dot that needs reseeding is a group that needs reseeding, and the walk may
 * stop at the first one.  The fold does NOT count - "this pack is large" is
 * CROWDED, a measured bit on the dot, never an emergent property of a walk.
 *
 * No position, velocity, learning rate, friction, radius, tolerance, k or
 * loss value appears below.  What counts as beaten, dead, kept alive,
 * converged, capped, near, crowded or reseeded lives in the MEASUREMENT.
 * The law reads the SITUATION, never a coordinate.
 *
 * WHAT IT DOES NOT DECIDE.  How far the dot moves.  The step size.  The
 * perturbation scale.  Which direction the pack samples.  How many dots
 * there are.  Whether the jar beats anything - that is measured separately,
 * and on the fine-tuning task it was measured to lose to a plain two-sample
 * estimator at equal RUNS and to win at equal ENERGY.
 */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_BEAT     (int32_t x) { return (x & 1); }
static inline int32_t L_DEAD     (int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_KEEPALIVE(int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_CONVERGED(int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_CAPPED   (int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_NEARFREE (int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_CROWDED  (int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_RESEEDED (int32_t x) { return (x >> 7); }

static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR    16
#define RESERVED  8

static inline int32_t RESTART(int32_t x)
{ return L_DEAD(x) & (1 - L_KEEPALIVE(x)) & (1 - L_RESEEDED(x)); }
static inline int32_t DRIFT(int32_t x)
{ return (L_CONVERGED(x) | L_CAPPED(x) | L_NEARFREE(x) | L_CROWDED(x)) & 1; }
static inline int32_t MASK(int32_t x)
{   x &= 0xFF;
    return (((RESTART(x) | (DRIFT(x) << 1) | 4) & ~(0 - L_BEAT(x))) | FLOOR); }
int32_t dot(int32_t x) { return __builtin_ctz(EMIT(MASK(x))); }

static inline int32_t fold(int32_t a, int32_t b) { return a | b; }
typedef struct node { int32_t obs; int nkids; struct node **kids; } node;
static int32_t walk(const node *n)
{   int32_t m = MASK(n->obs);
    if (m & 1) return m;               /* a dot needing reseed rules its group */
    for (int i = 0; i < n->nkids; i++) {
        m = fold(m, walk(n->kids[i]));
        if (m & 1) return m; }
    return m; }

/* ===== INDEPENDENT ORACLE: branchy, shares no expression with a lane ==== */
static int oracle(int x)
{   int beat=(x>>0)&1, dead=(x>>1)&1, keep=(x>>2)&1, conv=(x>>3)&1;
    int cap=(x>>4)&1, near=(x>>5)&1, crowd=(x>>6)&1, rese=(x>>7)&1;
    if (beat) return 4;
    if (dead && !keep && !rese) return 0;
    if (conv || cap || near || crowd) return 1;
    return 2; }
static int32_t dot2(int32_t x)
{   int32_t extra = (x & 0x100) ? RESERVED : 0;
    return __builtin_ctz(EMIT(MASK(x) | extra)); }

int main(void)
{
    long tab=0,r1=0,r2=0,r3=0,r4=0,r5=0,rng=0,anc=0,cert=0,l2=0,g1=0,g1b=0;
    long f1=0,f2=0,f4=0,f5=0,f6=0,t1=0,t2=0,tree=0;
    long n[5]={0,0,0,0,0};
    int x,i,j;
    for (x=0;x<256;x++) {
        int a=dot(x), o=oracle(x);
        int beat=(x>>0)&1, dead=(x>>1)&1, keep=(x>>2)&1;
        int drift=((x>>3)&1)||((x>>4)&1)||((x>>5)&1)||((x>>6)&1);
        int rese=(x>>7)&1;
        if (a!=o) tab++;
        if (a<0||a>4) rng++; else n[a]++;
        if (beat && a!=4) r1++;
        if (!beat && dead && !keep && !rese && a!=0) r2++;
        if (!beat && dead && keep && a==0) r3++;
        if (!beat && rese && a==0) r3++;
        if (!beat && !(dead&&!keep&&!rese) && drift && a!=1) r4++;
        if (!beat && !(dead&&!keep&&!rese) && !drift && a!=2) r5++; }
    printf("  against the table, all 256                 %ld\n", tab);
    printf("  R1 BEAT promotes, whatever else is true    %ld   <- the gate\n", r1);
    printf("  R2 a dot going nowhere is reseeded         %ld\n", r2);
    printf("  R3 a dot that earned its place is spared   %ld   <- the 2nd gate\n", r3);
    printf("  R4 a collapsed pack drifts                %ld\n", r4);
    printf("  R5 chasing is what is left over           %ld\n", r5);
    printf("  R6 total: every act in 0..4               %ld\n", rng);
    printf("  RESERVED is never returned                 %ld\n", n[3]);
    { long cnt=(n[4]!=128)+(n[3]!=0)+(n[2]!=7)+(n[1]!=105)+(n[0]!=16);
      printf("  the partition counts                       %s"
             "  (PROMOTE %ld RESV %ld PREDICT %ld DRIFT %ld RESTART %ld)\n",
             cnt?"MISMATCH":"exact", n[4],n[3],n[2],n[1],n[0]);
      tab += cnt; }
    /* monotone: a hazard never raises the act; a gate never lowers it */
    /* hazards are bits 1,3,4,5,6 - DEAD and the four drift bits.  The GATES
       are 0 BEAT, 2 KEEPALIVE and 7 RESEEDED: all three widen, none narrows. */
    for (x=0;x<256;x++) {
        for (i=1;i<7;i++) if (i!=2)
            if (!(x&(1<<i)) && dot(x|(1<<i)) > dot(x)) r4++;
        if (!(x&1)   && dot(x|1)   < dot(x)) r1++;
        if (!(x&4)   && dot(x|4)   < dot(x)) r3++;
        if (!(x&128) && dot(x|128) < dot(x)) r3++; }
    printf("  hazards never raise                        %ld\n", r4);
    printf("  all three gates never lower                %ld\n", r1+r3);
    /* the c * bit_i certificate */
    {   int32_t (*LF[8])(int32_t) = {L_BEAT,L_DEAD,L_KEEPALIVE,L_CONVERGED,
            L_CAPPED,L_NEARFREE,L_CROWDED,L_RESEEDED};
        const char *LN[8]={"BEAT", "DEAD", "KEEPALIVE", "CONVERGED", "CAPPED", "NEARFREE", "CROWDED", "RESEEDED"};
        printf("\n  THE CERTIFICATE  every lane is c * bit_i on 0..255\n");
        for (i=0;i<8;i++) { int ci=-1,cc=0;
            for (j=0;j<8 && ci<0;j++) { int c=LF[i](1<<j), ok=(c!=0);
                for (x=0;x<256 && ok;x++) if (LF[i](x)!=c*((x>>j)&1)) ok=0;
                if (ok) { ci=j; cc=c; } }
            if (ci<0) { cert++; printf("    %-10s NO CERTIFICATE\n", LN[i]); }
            else printf("    %-10s = %d * bit_%d\n", LN[i], cc, ci); }
        printf("    lanes without a certificate               %ld\n", cert); }
    /* the gap */
    /* PREDICT (mask bit 2) fires on EVERY non-BEAT word, so mask bit 3 can
       never be the lowest set bit there: the gap is reachable ONLY from the
       BEAT words, where MASK is the FLOOR alone.  My first check tested the 7
       PREDICT words and reported 7 failures for a set that cannot reach it. */
    for (x=0;x<256;x++) { if (dot2(x)!=dot(x)) g1++;
        if ((x&1) && dot2(x|0x100)!=3) g1b++; }
    printf("\n  G1 the gap UNUSED disturbs nothing         %ld\n", g1);
    printf("  G1b the gap OCCUPIED returns act 3         %ld\n", g1b);
    /* the fold */
    {   int M[300], nm=0;
        for (x=0;x<256;x++) { int m=MASK(x), seen=0;
            for (i=0;i<nm;i++) if (M[i]==m) seen=1;
            if (!seen) M[nm++]=m; }
        for (i=0;i<nm;i++) { if (fold(M[i],M[i])!=M[i]) f2++;
                            if (fold(M[i],FLOOR)!=M[i]) f4++; }
        for (i=0;i<nm;i++) for (j=0;j<nm;j++) {
            int a=M[i], b=M[j];
            int aa=__builtin_ctz(EMIT(a)), bb=__builtin_ctz(EMIT(b));
            int ab=__builtin_ctz(EMIT(fold(a,b)));
            if (ab != (aa<bb?aa:bb)) f1++;
            if ((a&1) && ab!=0) f5++;
            if (ab>aa) f6++; }
        printf("  F1 homomorphism ACT(a|b)==min              %ld\n", f1);
        printf("  F2 idempotent                              %ld\n", f2);
        printf("  F4 identity fold(m,FLOOR)==m               %ld\n", f4);
        printf("  F5 a reseed anywhere rules the group       %ld\n", f5);
        printf("  F6 depth monotone ACT(a|b)<=ACT(a)         %ld\n", f6); }
    {   node bad={0x02,0,0}; node *k1[1]={&bad};
        node mid={0x00,1,k1}; node *k2[1]={&mid};
        node top={0x00,1,k2};
        int ba=__builtin_ctz(EMIT(walk(&top)));
        tree=(ba==0)?0:1;
        printf("  GROUP one dead dot reseeds the group       %ld   "
               "(group alone %d, with the dot %d)\n", tree, dot(0x00), ba); }
    printf("\n  TOTALITY OVER ALL 2^32\n");
    {   uint32_t u=0;
        for (;;) { int32_t xx=(int32_t)u; int a=dot(xx);
            if (a<0||a>4||a==3) t1++;
            if (a!=dot(xx & 0xFF)) t2++;
            if (u==0xFFFFFFFFu) break; u++; } }
    printf("    acts outside {0,1,2,4} anywhere           %ld\n", t1);
    printf("    disagreeing with their own low byte       %ld\n", t2);
    {   const int AX[6]={0x01,0x02,0x06,0x82,0x08,0x00};
        const int AW[6]={4,   0,   2,   2,   1,   2};
        const char *AN[6]={
          "BEAT              it caught the free dot",
          "DEAD              stale, unspared, not reseeded",
          "DEAD+KEEPALIVE    it has earned its place",
          "DEAD+RESEEDED     just reseeded, immune",
          "CONVERGED         the pack has collapsed",
          "nothing           alive, spread, beat nobody"};
        const char *VN[5]={"RESTART","DRIFT","PREDICT","RESV","PROMOTE"};
        printf("\n  THE SITUATIONS\n");
        for (i=0;i<6;i++) { int a=dot(AX[i]);
            if (a!=AW[i]) anc++;
            printf("    x=0x%02X %-42s -> %-7s (want %s)\n",
                   AX[i], AN[i], VN[a], VN[AW[i]]); } }
    printf("\n  TOTAL  %ld violations\n",
           tab+r1+r2+r3+r4+r5+rng+n[3]+cert+g1+g1b+f1+f2+f4+f5+f6+t1+t2+tree+anc+l2);
    return (tab+r1+r2+r3+r4+r5+rng+n[3]+cert+g1+g1b+f1+f2+f4+f5+f6+t1+t2+tree+anc+l2)!=0;
}
