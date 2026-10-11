/* ===========================================================================
   THE ULTIMATE LAW v2.  For ONE committed concept cell at the end of ONE
   episode.  One byte of measured facts in;  one act out, 0..6.
       0 PASS       no change to prototype or action; counters update
       1 REINFORCE  credit += 1; failed set cleared; prototype toward the close
                    readings it answered (cosine >= 0.9)
       2 HOLD       nothing changes, counters included
       3 SWITCH     action := next action not in the failed set; it gains the old one
       4 SHELVE     DORMANT := 1; kept bit for bit; stops answering
       5 WAKE       DORMANT := 0; answers again exactly as shelved
       6 RELEASE    the cell is emptied; its readings go unanswered, so the jar
                    explores there and can recruit anew
   x = ELIGIBLE | CREDIT<<1 | FAILED<<2 | STREAK<<3 | EXHAUSTED<<4
     | VERIFIED<<5 | DORMANT<<6 | PROTECTED<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (13 lanes), every organism of every colony ticked and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_PROT     (x >> 7)                                                        8 evals
     R_WAKE     ((x & ((x + (x >> 2)) >> 5)) + (x & ((x + (x >> 2)) >> 5)))  4,574 evals
     R_SHELF    (4 & (x - ((x >> 4) >> 1)))                                13,629 evals
     R_IDLE     ((8 + (8 & (x + 1))) - (8 & (x << 3)))                      1,652 evals
     R_REINF    ((x << 2) + (x << 2))                                           6 evals
     R_SHELVE   ((x - (x & (x + x))) - (x & (x + (x + x))))                   683 evals
     R_PROVEN   (x - (-x))                                                      3 evals
     R_RELEASE  ((128 - (128 & (x - 1))) - (128 & (x - (x << 3))))         1,218 evals
     R_SWITCH   ((x << 5) + (x << 5))                                           6 evals
     A_B0       (((x + 6) >> 3) ^ (1 & (x | (x >> 1))))                    23,050 evals
     A_B1       ((1 | ((x + 1) >> 2)) + (1 | ((2 - (x | 2)) >> 2)))       565,270 evals
     A_B2       ((3 | (1 + (x | 2))) - (3 | (x + (1 ^ (x >> 2)))))        890,735 evals
     EMIT       (x & (-x))                                                      7 evals

   THE LANE LAW, APPLIED TO THE ACT MAP.  Posed whole, the 10-rung map onto 7
   acts starved: more than 9 CPU-minutes with no expression.  Cut at its own
   lines, it fell at once.  The act is 3 bits, and each bit is a yes/no on the
   10 rungs:
       bit 0 on rungs 1,4,8     bit 1 on rungs 0,2,7,8     bit 2 on rungs 1,5,7
   Each bit lane returns its bit IN PLACE, and the act is A_B0 | A_B1 | A_B2,
   the same plain-OR composition as the rung mask.  Together the three took
   1.48 million evaluations and 5.6 seconds.  R_PROVEN was first answered by
   (x + x) in ONE evaluation with no organism ticking; with '+' withheld the
   colony composed (x - (-x)) and every organism turned.

   THE CUT OF THE TERMS (lane law).  Each rung's term is ONE lane on the byte
   masked to the bits it reads, returning its rung bit IN PLACE:
     rung 0  HOLD       PROTECTED                            R_PROT   (x & 0x80) ->   1
     rung 1  WAKE       DORMANT & ELIGIBLE & FAILED & STREAK R_WAKE   (x & 0x4D) ->   2
     rung 2  HOLD       DORMANT | (VERIFIED & ~ELIGIBLE)      R_SHELF  (x & 0x61) ->   4
     rung 3  PASS       ~ELIGIBLE | (CREDIT & FAILED)         R_IDLE   (x & 0x07) ->   8
     rung 4  REINFORCE  CREDIT                               R_REINF  (x & 0x02) ->  16
     rung 5  SHELVE     FAILED & STREAK & VERIFIED           R_SHELVE (x & 0x2C) ->  32
     rung 6  PASS       VERIFIED                             R_PROVEN (x & 0x20) ->  64
     rung 7  RELEASE    FAILED & EXHAUSTED                   R_RELEASE(x & 0x14) -> 128
     rung 8  SWITCH     FAILED                               R_SWITCH (x & 0x04) -> 256
     rung 9  PASS       the floor, always set                                       512
   act = A_B0(r) | A_B1(r) | A_B2(r),  r = ctz(EMIT(mask)).

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 512..1023,
   so the rung is 0..9.  Each bit lane was posed on ALL TEN rungs, and its
   contract ({0, its bit} on 0..9) is checked on that whole domain.  The act
   is therefore exactly the posed table (2,5,2,0,1,4,0,6,3,0), and no rung
   sets all three bits, so 7 never occurs.

   W14, THE ORDER AND WHY.
     W1 FIRST.  A frozen reader's promise may not rest on any other
     measurement; it holds on all 256 words.
     W2 OVER W3.  They are exclusive.  The HOLD term is DORMANT itself, so the
     order carries the rule: a shelved cell is kept, and its one way out is
     its world returning, which is when the cells now answering its readings
     fail three episodes running.  So a dormant cell's only acts are HOLD and
     WAKE.  This WAKE needs no drop in the stream's returns, so Day 5's -200
     after Day 4's -200 wakes it (v1's failure (3)).
     W4 BEFORE W6-W11 (rung 2 before rungs 3-8).  A proven cell that did not
     answer is not judged by the episode, good or bad, so another world's
     episode cannot touch it.
     W6 OVER W7-W11 (rung 3).  CREDIT & FAILED is mixed evidence: the episode
     beat the baseline AND the cell answered in the failing tail.  Neither
     verdict may act on it, so it passes before REINFORCE and before every
     failure act.  Because of this rung, no failure act fires with CREDIT,
     and REINFORCE never fires with FAILED.
     REINFORCE (rung 4) BEFORE THE FAILURE RUNGS.  On the words left it has
     ~FAILED, so it is disjoint from them; the order changes no act.
     SHELVE (rung 5), THEN "PROVEN PASSES" (rung 6), THEN RELEASE AND SWITCH.
     After rung 6 no VERIFIED word remains, so a VERIFIED cell is NEVER
     released or switched.  The order carries that guarantee; the RELEASE and
     SWITCH terms do not mention VERIFIED.  Rung 6 is W9: one failure never
     touches proven knowledge.
     RELEASE (rung 7) OVER SWITCH (rung 8).  When every action has failed at a
     cell, SWITCH has nothing left to try.  Releasing the cell frees its
     readings for exploration (v1's failure (2)).
     PASS IS THE FLOOR (W12).
   WHY PROVEN AND UNPROVEN KNOWLEDGE NEED DIFFERENT EVIDENCE.  Weigh the
   expected cost of acting on one failure.  Blame is now ABSOLUTE and LOCAL:
   the episode really failed, and the cell answered in the last 20 moves.  So
   the chance that one failure is a wrong verdict on a given cell is small,
   but not zero.
     An UNPROVEN cell has earned nothing.  A wrong SWITCH costs one action
       that a later credit restores, and a right one is the only way out of a
       dead end.  One failure is enough (W11).
     A PROVEN cell carries at least 5 credits.  A wrong change destroys a
       world's knowledge, which is v1 seed 0, 3 of 4 Day-1 cells switched.  So
       it needs three failures running (STREAK), and even then it is SHELVED,
       reversible by WAKE, and never overwritten (W8, W9).
   The same asymmetry runs through the ladder: REINFORCE, the only act that
   consolidates, needs clean CREDIT, and v1's relative WORSE no longer exists.

   EVERY BIT VOTES ON REACHABLE WORDS (ELIGIBLE 2, CREDIT 20, FAILED 12,
   STREAK 8, EXHAUSTED 4, VERIFIED 10, DORMANT 14, PROTECTED 54), so no bit is
   inert and none is proposed for replacement.

   NO TWO RULES DEMAND DIFFERENT ACTS ON ANY WORD AT ALL, reachable or not.
   W1-W12 partition the 256 words (each pair is separated by PROTECTED,
   DORMANT, ELIGIBLE, CREDIT, FAILED, STREAK, EXHAUSTED or VERIFIED), so no
   body fact is needed for consistency.

   THE BODY owns every number and decides nothing; the acts are as listed at
   the top.  HOLD leaves even the counters, so a protected or dormant cell is
   bit for bit unchanged.  VERIFIED is a latch: it is set at credit 5 with at
   most 1 failure per 4 credits, and never cleared.

   BUILD  cc -O2 -Wall -Wextra -Werror -o ultimate2 ultimate2.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_PROT   (int32_t x){ return (x >> 7); }
static inline int32_t R_WAKE   (int32_t x){ return ((x & ((x + (x >> 2)) >> 5)) + (x & ((x + (x >> 2)) >> 5))); }
static inline int32_t R_SHELF  (int32_t x){ return (4 & (x - ((x >> 4) >> 1))); }
static inline int32_t R_IDLE   (int32_t x){ return ((8 + (8 & (x + 1))) - (8 & (x << 3))); }
static inline int32_t R_REINF  (int32_t x){ return ((x << 2) + (x << 2)); }
static inline int32_t R_SHELVE (int32_t x){ return ((x - (x & (x + x))) - (x & (x + (x + x)))); }
static inline int32_t R_PROVEN (int32_t x){ return (x - (-x)); }
static inline int32_t R_RELEASE(int32_t x){ return ((128 - (128 & (x - 1))) - (128 & (x - (x << 3)))); }
static inline int32_t R_SWITCH (int32_t x){ return ((x << 5) + (x << 5)); }
static inline int32_t A_B0     (int32_t x){ return (((x + 6) >> 3) ^ (1 & (x | (x >> 1)))); }
static inline int32_t A_B1     (int32_t x){ return ((1 | ((x + 1) >> 2)) + (1 | ((2 - (x | 2)) >> 2))); }
static inline int32_t A_B2     (int32_t x){ return ((3 | (1 + (x | 2))) - (3 | (x + (1 ^ (x >> 2))))); }
static inline int32_t EMIT     (int32_t x){ return (x & (-x)); }
#define FLOOR 512                               /* rung 9: PASS, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_PROT(x & 0x80) | R_WAKE(x & 0x4D) | R_SHELF(x & 0x61) | R_IDLE(x & 0x07)
         | R_REINF(x & 0x02) | R_SHELVE(x & 0x2C) | R_PROVEN(x & 0x20) | R_RELEASE(x & 0x14)
         | R_SWITCH(x & 0x04) | FLOOR; }
static inline int32_t ACT_OF(int32_t r){ return A_B0(r) | A_B1(r) | A_B2(r); }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t ultimate2_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t ultimate2_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int el=x&1, cr=(x>>1)&1, fa=(x>>2)&1, st=(x>>3)&1, ex=(x>>4)&1, ve=(x>>5)&1, dm=(x>>6)&1, pr=(x>>7)&1;
    if (pr)                                  return 2;   /* W1  */
    if (dm && el && fa && st)                return 5;   /* W2  */
    if (dm)                                  return 2;   /* W3  */
    if (!el && ve)                           return 2;   /* W4  */
    if (!el)                                 return 0;   /* W5  */
    if (cr && fa)                            return 0;   /* W6  */
    if (cr)                                  return 1;   /* W7  */
    if (fa && st && ve)                      return 4;   /* W8  */
    if (fa && ve)                            return 0;   /* W9  */
    if (fa && ex)                            return 6;   /* W10 */
    if (fa)                                  return 3;   /* W11 */
    return 0; }                                          /* W12 */

#define B(x,i) (((x)>>(i))&1)
enum { EL=0, CR=1, FA=2, ST=3, EX=4, VE=5, DM=6, PR=7 };
static int reach(int x)                         /* exactly the spec's body facts */
{   int el=B(x,EL);
    return (!(B(x,CR)||B(x,FA)||B(x,ST)||B(x,EX)) || el) && (!B(x,ST) || B(x,FA))
        && !(B(x,DM) && (B(x,CR) || B(x,EX))); }

static int fails=0;
static void rule(const char*n,int b){ printf("    %-72s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    ultimate2_act(x)
#define FLIP(x,i) ultimate2_act((x) ^ (1<<(i)))

static void demands(int x, int d[13])
{   int el=B(x,EL), cr=B(x,CR), fa=B(x,FA), st=B(x,ST), ex=B(x,EX), ve=B(x,VE), dm=B(x,DM), pr=B(x,PR), j, any=0;
    int aw = !dm && !pr;
    d[1]  = pr                                         ? 2 : -1;   /* W1  */
    d[2]  = (dm && el && fa && st && !pr)              ? 5 : -1;   /* W2  */
    d[3]  = (dm && !(el && fa && st) && !pr)           ? 2 : -1;   /* W3  */
    d[4]  = (!el && ve && aw)                          ? 2 : -1;   /* W4  */
    d[5]  = (!el && !ve && aw)                         ? 0 : -1;   /* W5  */
    d[6]  = (el && cr && fa && aw)                     ? 0 : -1;   /* W6  */
    d[7]  = (el && cr && !fa && aw)                    ? 1 : -1;   /* W7  */
    d[8]  = (el && fa && !cr && st && ve && aw)        ? 4 : -1;   /* W8  */
    d[9]  = (el && fa && !cr && !st && ve && aw)       ? 0 : -1;   /* W9  */
    d[10] = (el && fa && !cr && ex && !ve && aw)       ? 6 : -1;   /* W10 */
    d[11] = (el && fa && !cr && !ex && !ve && aw)      ? 3 : -1;   /* W11 */
    for(j=1;j<=11;j++) if(d[j]>=0) any=1;
    d[12] = any ? -1 : 0;                                          /* W12 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE ULTIMATE LAW v2  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole domain");
    {   int c[14]={0},v;
        for(x=0;x<256;x++){
            v=R_PROT(x&0x80);    if(v!=0&&v!=1)     c[0]++;
            v=R_WAKE(x&0x4D);    if(v!=0&&v!=2)     c[1]++;
            v=R_SHELF(x&0x61);   if(v!=0&&v!=4)     c[2]++;
            v=R_IDLE(x&0x07);    if(v!=0&&v!=8)     c[3]++;
            v=R_REINF(x&0x02);   if(v!=0&&v!=16)    c[4]++;
            v=R_SHELVE(x&0x2C);  if(v!=0&&v!=32)    c[5]++;
            v=R_PROVEN(x&0x20);  if(v!=0&&v!=64)    c[6]++;
            v=R_RELEASE(x&0x14); if(v!=0&&v!=128)   c[7]++;
            v=R_SWITCH(x&0x04);  if(v!=0&&v!=256)   c[8]++;
            v=ACTMASK(x);        if(v<512||v>1023)  c[9]++; }
        for(x=512;x<1024;x++){ v=EMIT(x); if(v<=0||v>512||(v&(v-1))||!(x&v)||(x&(v-1))) c[10]++; }
        for(x=0;x<10;x++){ if(A_B0(x)!=0&&A_B0(x)!=1) c[11]++; if(A_B1(x)!=0&&A_B1(x)!=2) c[12]++;
                           if(A_B2(x)!=0&&A_B2(x)!=4) c[13]++; }
        rule("R_PROT   (x&0x80) in {0,1}",c[0]);
        rule("R_WAKE   (x&0x4D) in {0,2}",c[1]);
        rule("R_SHELF  (x&0x61) in {0,4}",c[2]);
        rule("R_IDLE   (x&0x07) in {0,8}",c[3]);
        rule("R_REINF  (x&0x02) in {0,16}",c[4]);
        rule("R_SHELVE (x&0x2C) in {0,32}",c[5]);
        rule("R_PROVEN (x&0x20) in {0,64}",c[6]);
        rule("R_RELEASE(x&0x14) in {0,128}",c[7]);
        rule("R_SWITCH (x&0x04) in {0,256}",c[8]);
        rule("the mask lies in 512..1023 on every word (floor set)",c[9]);
        rule("EMIT on 512..1023 is the lowest set bit, a power of two <= 512",c[10]);
        rule("A_B0 on ALL ten rungs in {0,1}",c[11]);
        rule("A_B1 on ALL ten rungs in {0,2}",c[12]);
        rule("A_B2 on ALL ten rungs in {0,4}",c[13]);
        { const int T[10]={2,5,2,0,1,4,0,6,3,0}; int h=0;
          for(x=0;x<10;x++) if(ACT_OF(x)!=T[x] || ACT_OF(x)<0 || ACT_OF(x)>6) h++;
          rule("act = A_B0|A_B1|A_B2 is the posed table on every rung, in 0..6 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<10;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL (every one on all 256 words)");
    {   int w[13]={0}, s[8]={0}, d[13], j;
        const char*WN[13]={"","W1  PROTECTED -> HOLD","W2  DORMANT&ELIGIBLE&FAILED&STREAK&~PROT -> WAKE",
            "W3  DORMANT&~(ELIGIBLE&FAILED&STREAK)&~PROT -> HOLD","W4  ~ELIGIBLE&VERIFIED&~DORM&~PROT -> HOLD",
            "W5  ~ELIGIBLE&~VERIFIED&~DORM&~PROT -> PASS","W6  ELIG&CREDIT&FAILED&~DORM&~PROT -> PASS (mixed)",
            "W7  ELIG&CREDIT&~FAILED&~DORM&~PROT -> REINFORCE","W8  ELIG&FAILED&~CREDIT&STREAK&VERIFIED.. -> SHELVE",
            "W9  ELIG&FAILED&~CREDIT&~STREAK&VERIFIED.. -> PASS","W10 ELIG&FAILED&~CREDIT&EXHAUSTED&~VERIFIED.. -> RELEASE",
            "W11 ELIG&FAILED&~CREDIT&~EXHAUSTED&~VERIFIED.. -> SWITCH","W12 every word no rule covers -> PASS"};
        for(x=0;x<256;x++){
            int el=B(x,EL), cr=B(x,CR), fa=B(x,FA), st=B(x,ST), ve=B(x,VE), dm=B(x,DM), pr=B(x,PR);
            int a=ACT(x);
            demands(x,d);
            for(j=1;j<=12;j++) if(d[j]>=0 && a!=d[j]) w[j]++;
            if(pr && a!=2)                                      s[0]++;
            if(ve && (a==3||a==6))                              s[1]++;
            if((a==3||a==4||a==6) && (!fa || cr))               s[2]++;
            if((a==4||a==5) && !st)                             s[3]++;
            if(dm && a!=2 && a!=5)                              s[4]++;
            if(a==1 && (!cr || fa))                             s[5]++;
            if(!el && !dm && a!=0 && a!=2)                      s[6]++; }
        for(j=1;j<=12;j++) rule(WN[j],w[j]);
        rule("W13 nothing changes on PROTECTED words (HOLD)",s[0]);
        rule("W13 a VERIFIED cell is never SWITCHed or RELEASEd",s[1]);
        rule("W13 no SWITCH, SHELVE or RELEASE without FAILED, and none with CREDIT",s[2]);
        rule("W13 no SHELVE and no WAKE without STREAK",s[3]);
        rule("W13 a DORMANT cell's only acts are HOLD and WAKE",s[4]);
        rule("W13 no REINFORCE without CREDIT, and none with FAILED",s[5]);
        rule("W13 a cell that did not answer is never changed (PASS or HOLD)",s[6]); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int ca=0,cr=0; int d[13],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=12;j++) for(k=j+1;k<=12;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) conflict=1;
            if(conflict) ca++;
            if(conflict && reach(x)) cr++; }
        rule("no conflict on ANY of the 256 words (the rules partition them)",ca);
        rule("hence none on a reachable word",cr); }

    puts("\n  THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0,f=0,g=0;
        for(x=0;x<256;x++){
            for(i=0;i<8;i++) if(i!=PR && B(x,PR) && FLIP(x,i)!=ACT(x)) a++;
            if(B(x,DM)&&!B(x,PR)) for(i=CR;i<=VE;i++) if(i!=FA && i!=ST && FLIP(x,i)!=ACT(x)) b++;
            if(!B(x,EL)&&!B(x,DM)&&!B(x,PR)) for(i=CR;i<=EX;i++) if(FLIP(x,i)!=ACT(x)) c++;
            if(B(x,EL)&&!B(x,DM)&&!B(x,PR)&&B(x,CR)) for(i=ST;i<=VE;i++) if(FLIP(x,i)!=ACT(x)) d++;
            if(B(x,EL)&&!B(x,DM)&&!B(x,PR)&&!B(x,FA)&&!B(x,CR)) for(i=ST;i<=VE;i++) if(FLIP(x,i)!=ACT(x)) e++;
            if(B(x,VE)&&!B(x,DM) && FLIP(x,EX)!=ACT(x)) f++;
            if(!B(x,VE)&&!B(x,DM) && FLIP(x,ST)!=ACT(x)) g++; }
        rule("I1 on PROTECTED words every other bit is inert",a);
        rule("I2 on a DORMANT cell CREDIT, EXHAUSTED, VERIFIED are inert",b);
        rule("I3 on an awake cell that did not answer CREDIT..EXHAUSTED are inert",c);
        rule("I4 with CREDIT, STREAK, EXHAUSTED, VERIFIED are inert (REINFORCE or mixed PASS)",d);
        rule("I5 with neither CREDIT nor FAILED, STREAK, EXHAUSTED, VERIFIED are inert",e);
        rule("I6 EXHAUSTED is inert on a proven awake cell (it is never released)",f);
        rule("I7 STREAK is inert on an unproven awake cell (one failure is enough)",g); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GW[4]={DM,EL,FA,ST};     const int GS[4]={EL,FA,ST,VE};
        const int GR[3]={EL,FA,EX};        const int GC[2]={EL,CR};
        int gw=0,gs=0,gr=0,gc=0,gp=0,h1=0,h2=0,h3=0,h4=0,h5=0;
        for(x=0;x<256;x++){
            int a=ACT(x);
            for(i=0;i<4;i++){ if(a==5 && ACT(x|(1<<GW[i]))!=5) gw++;
                              if(B(x,GW[i]) && a!=5 && ACT(x&~(1<<GW[i]))==5) gw++; }
            for(i=0;i<4;i++){ if(a==4 && ACT(x|(1<<GS[i]))!=4) gs++;
                              if(B(x,GS[i]) && a!=4 && ACT(x&~(1<<GS[i]))==4) gs++; }
            for(i=0;i<3;i++){ if(a==6 && ACT(x|(1<<GR[i]))!=6) gr++;
                              if(B(x,GR[i]) && a!=6 && ACT(x&~(1<<GR[i]))==6) gr++; }
            for(i=0;i<2;i++){ if(a==1 && ACT(x|(1<<GC[i]))!=1) gc++;
                              if(B(x,GC[i]) && a!=1 && ACT(x&~(1<<GC[i]))==1) gc++; }
            if(ACT(x|(1<<PR))!=2)                                        gp++;
            if(a!=3 && a!=6 && (ACT(x|(1<<VE))==3 || ACT(x|(1<<VE))==6)) h1++;  /* VERIFIED never creates SWITCH/RELEASE */
            if(ACT(x|(1<<DM))!=2 && ACT(x|(1<<DM))!=5)                   h2++;  /* DORMANT: only HOLD/WAKE */
            if(a!=1 && ACT(x|(1<<FA))==1)                                h3++;  /* FAILED never creates REINFORCE */
            if(ACT(x|(1<<CR))==3 || ACT(x|(1<<CR))==4 || ACT(x|(1<<CR))==6) h4++; /* CREDIT blocks every failure act */
            if(a!=4 && a!=5 && (ACT(x|(1<<ST))==4 || ACT(x|(1<<ST))==5) && !B(x,FA)) h5++; }
        rule("gate of WAKE    DORMANT, ELIGIBLE, FAILED, STREAK: on never leaves, off never enters",gw);
        rule("gate of SHELVE  ELIGIBLE, FAILED, STREAK, VERIFIED: monotone",gs);
        rule("gate of RELEASE ELIGIBLE, FAILED, EXHAUSTED: monotone",gr);
        rule("gate of REINFORCE ELIGIBLE, CREDIT: on never leaves, off never enters",gc);
        rule("hazard PROTECTED: turning it on always gives HOLD",gp);
        rule("hazard VERIFIED : turning it on never creates a SWITCH or RELEASE",h1);
        rule("hazard DORMANT  : turning it on leaves only HOLD or WAKE",h2);
        rule("hazard FAILED   : turning it on never creates a REINFORCE",h3);
        rule("hazard CREDIT   : with it on, no SWITCH, SHELVE or RELEASE",h4);
        rule("hazard STREAK   : without FAILED it never creates SHELVE or WAKE",h5); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"ELIGIBLE","CREDIT","FAILED","STREAK","EXHAUSTED","VERIFIED","DORMANT","PROTECTED"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0,nr=0;
            for(x=0;x<256;x++){
                if(FLIP(x,i)!=ACT(x)) n++;
                if(reach(x) && reach(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
            printf("      bit %d %-9s changes the act on %3d of 256 words, on %3d reachable words\n",i,BN[i],n,nr);
            if(!nr) zero++; }
        rule("no bit is inert on reachable words",zero); }

    puts("\n  THE ACT PARTITION");
    {   int c[7]={0},cr[7]={0},n=0;
        const char*AN[7]={"PASS","REINFORCE","HOLD","SWITCH","SHELVE","WAKE","RELEASE"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
        for(i=0;i<7;i++) printf("      act %d  %-9s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
        printf("      reachable words: %d of 256\n",n);
        rule("partition: PASS 34, REINFORCE 8, HOLD 200, SWITCH 2, SHELVE 2, WAKE 8, RELEASE 2",
             !(c[0]==34 && c[1]==8 && c[2]==200 && c[3]==2 && c[4]==2 && c[5]==8 && c[6]==2)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=ultimate2_act((int32_t)u), r=ultimate2_rung((int32_t)u);
            if(a<0||a>6)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>9)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..6",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..9",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
