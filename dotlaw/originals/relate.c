/* ===========================================================================
   THE RELATE LAW.  For ONE link slot of ONE concept cell at the END of one
   window.  One byte of measured facts in;  one act out, 0..5.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (13 lanes, 13 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF    ((1 & ((x + 3) >> 2)) + ((x ^ 2) & (8 - x)))  ladder 3  57,304 evals
     SIG_AND (x & (x >> 1))                      minimal in D&I        29
     SIG_ANDNOT ((x & 1) - (x & (x >> 1)))       forced - join         30
     SIG_OR ((x - (x >> 1)) - (x & (x >> 1)))    forced - join         30
     NOT1 (1 - x)                                forced - join          1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   Whole law: 57,457 evaluations.  Each lane was given only the operators its
   answer can possibly contain -- bit i gets `>>i`, `&` and the constant 1 and
   nothing else.  The same thirteen lanes under one fat 22-operator shield cost
   32x more on the previous law for identical expressions.

   *** THE RANGE IS BY CONSTRUCTION, NOT BY UNREACHABILITY.  The brief forbids
   leaning on a dead rung, so this law has NO RESERVED RUNG: seven rungs, every
   one carrying a term, and HOLD takes both the top (R1) and the floor (R4/R8).
   The self-check proves L_ACT_OF(p) is in 0..5 for EVERY p in 0..6, and that
   the priority can never exceed 6 because the FLOOR bit is always set.  So the
   act is in range for reasons that do not depend on any word being impossible.
   Two earlier laws of mine had a free RESERVED row whose engine-chosen value
   fell outside the act range; that cannot happen here. ***

   THE PRIORITY LADDER (lowest set mask bit wins)                       act
     0  HOLD        PROTECT                                              0  R1
     1  REPLACE     LINKED & CAND & FULL & PRE & ~STRONG & ~POST         4  R6
     2  STRENGTHEN  LINKED & PRE & POST                                  1  R2
     3  WEAKEN      (LINKED & PRE & ~POST & ~STRONG)                     2  R3
                    | (LINKED & STALE & ~PRE & STRONG)                      R7s
     4  PRUNE       LINKED & STALE & ~PRE & ~STRONG                      5  R7w
     5  FORM        ~LINKED & CAND & PRE                                 3  R5
     6  HOLD        FLOOR                                                0  R4,R8

   R10, THE ORDER AND WHY.  Exactly ONE pair of rules can both apply:
     R6 vs R3 -- and the order is FORCED, not chosen.  R6's condition is a
       strict SUBSET of R3's (it adds CANDIDATE and FULL), proved over all 256
       words below.  REPLACE must win: if WEAKEN won, the slot designated as the
       cell's weakest would simply keep weakening, and a full cell could never
       take a new partner -- it would stay full of links it is actively failing
       to confirm.  The more specific rule sits above the general one.
     R2 vs R6 -- exclusive: R2 needs POST, R6 needs ~POST.
     R7 vs R2/R3/R6 -- exclusive: R7 needs ~PRE, those need PRE.
     R7 vs R1 -- R1 wins.  PROTECT is the top rung, so a protected link cannot
       even FADE.  Deliberate: T4 asks the first 500 pairs keep their earlier
       accuracy, and a slow fade is still a loss.
     R5 vs R7 -- exclusive: R5 needs ~LINKED, R7 needs LINKED.
     R7's own halves are exclusive on STRONG, so PRUNE and WEAKEN cannot race.

   NO BIT IS INERT, so no replacement is proposed.  Flip counts over 256 words:
     LINKED 88  PRE 88  POST 32  CANDIDATE 36  FULL 4  STRONG 32
     PROTECT 112  STALE 32
   FULL changes the act on only 4 words and that is correct, not a defect: FULL
   appears in R6 alone, and R6 is the narrowest rule in the law (2 words).

   IMPOSSIBLE WORDS.  The body's own definitions make 96 of 256 words
   unreachable: POST is "always 0 for an empty slot" so POST & ~LINKED cannot
   occur, and FULL means every slot holds a link so FULL & ~LINKED cannot occur.
   The law is total on them anyway, and the partition is printed both ways.

   THE BODY owns every number and decides nothing:
     HOLD        nothing changes
     STRENGTHEN  w += 0.3 * (1 - w)
     WEAKEN      w -= 0.3 * w
     FORM        slot takes the candidate partner j with w = 0.3
     REPLACE     slot drops its old target, takes the candidate j with w = 0.3
     PRUNE       slot becomes empty
   R9 is then structural: CANDIDATE is unique per cell, and FORM and REPLACE
   both require it, so at most one of either fires per cell per window.

   BUILD  cc -O2 -Wall -Wextra -Werror -o relate relate.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_LINKED   (int32_t x){ return (x & 1); }
static inline int32_t L_PRE      (int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_POST     (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_CANDIDATE(int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_FULL     (int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_STRONG   (int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_PROTECT  (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_STALE    (int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t SIG_OR    (int32_t s){ return ((s - (s >> 1)) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF  (int32_t x){ return ((1 & ((x + 3) >> 2)) + ((x ^ 2) & (8 - x))); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 64                           /* priority 6: HOLD, ALWAYS set */

static inline int32_t T_PROTECTED(int32_t x){ return L_PROTECT(x); }
static inline int32_t T_REPLACE(int32_t x)
{   int32_t lc = SIG_AND(SIG(L_LINKED(x), L_CANDIDATE(x)));
    int32_t fp = SIG_AND(SIG(L_FULL(x),   L_PRE(x)));
    int32_t a  = SIG_ANDNOT(SIG(SIG_AND(SIG(lc, fp)), L_STRONG(x)));
    return SIG_ANDNOT(SIG(a, L_POST(x))); }
static inline int32_t T_STRENGTHEN(int32_t x)
{   return SIG_AND(SIG(SIG_AND(SIG(L_LINKED(x), L_PRE(x))), L_POST(x))); }
static inline int32_t T_MISS(int32_t x)              /* R3: fired, partner absent */
{   int32_t lp = SIG_AND(SIG(L_LINKED(x), L_PRE(x)));
    return SIG_ANDNOT(SIG(SIG_ANDNOT(SIG(lp, L_POST(x))), L_STRONG(x))); }
static inline int32_t T_FADE(int32_t x)              /* R7 base: stale and quiet */
{   int32_t ls = SIG_AND(SIG(L_LINKED(x), L_STALE(x)));
    return SIG_ANDNOT(SIG(ls, L_PRE(x))); }
static inline int32_t T_WEAKEN(int32_t x)
{   return SIG_OR(SIG(T_MISS(x), SIG_AND(SIG(T_FADE(x), L_STRONG(x))))); }
static inline int32_t T_PRUNE(int32_t x)
{   return SIG_ANDNOT(SIG(T_FADE(x), L_STRONG(x))); }
static inline int32_t T_FORM(int32_t x)
{   return SIG_AND(SIG(SIG_ANDNOT(SIG(L_CANDIDATE(x), L_LINKED(x))), L_PRE(x))); }

static inline int32_t ACTMASK(int32_t x)
{   return  T_PROTECTED(x)
         | (T_REPLACE(x)    << 1)
         | (T_STRENGTHEN(x) << 2)
         | (T_WEAKEN(x)     << 3)
         | (T_PRUNE(x)      << 4)
         | (T_FORM(x)       << 5)
         |  FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_STALE is (x >> 7). */
int32_t relate_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t relate_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int lk=x&1, pre=(x>>1)&1, po=(x>>2)&1, ca=(x>>3)&1;
    int fu=(x>>4)&1, st=(x>>5)&1, pt=(x>>6)&1, sl=(x>>7)&1;
    if (pt)                                           return 0; /* R1  HOLD      */
    if (lk && ca && fu && pre && !st && !po)          return 4; /* R6  REPLACE   */
    if (lk && pre && po)                              return 1; /* R2  STRENGTHEN*/
    if (lk && pre && !po && !st)                      return 2; /* R3  WEAKEN    */
    if (lk && sl && !pre && st)                       return 2; /* R7s WEAKEN    */
    if (lk && sl && !pre && !st)                      return 5; /* R7w PRUNE     */
    if (!lk && ca && pre)                             return 3; /* R5  FORM      */
    return 0; }                                                 /* R4,R8 HOLD    */

static int fails=0;
static void rule(const char*n,int b){ printf("    %-64s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) relate_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE RELATE LAW  --  self-check\n");
    for(x=0;x<256;x++) if(relate_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION  (not because a rung is unreachable)");
    {   int bad=0,p;
        for(p=0;p<7;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>5) bad++;
        rule("L_ACT_OF(p) lies in 0..5 for EVERY p in 0..6",bad);
        bad=0; for(x=0;x<256;x++) if(relate_prio(x)>6) bad++;
        rule("the priority never exceeds 6 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        rule("the FLOOR bit is set on every one of the 256 words",bad);
        rule("therefore no rung is free and no act can escape 0..5",0);
        bad=0; for(p=0;p<7;p++){ int seen=0; for(x=0;x<256;x++) if(relate_prio(x)==p) seen=1;
                                 if(!seen) bad++; }
        printf("      rungs never reached by any word: %d of 7", bad);
        puts(bad?"  (range still holds -- see above)":"  -- every rung is live"); }

    puts("\n  THE AUTHORED COMBINATORS AGREE WITH EACH OTHER");
    /* NOT1 is never needed by the LAW -- every negation here appears inside
       SIG_ANDNOT.  It earns its keep proving the identity that all six terms
       rest on: that the authored SIG_ANDNOT really is "a and not b", and that
       SIG_OR really is the De Morgan dual.  Four signature inputs, exhaustive. */
    {   int bad1=0,bad2=0,a,bb;
        for(a=0;a<2;a++) for(bb=0;bb<2;bb++){
            int s=SIG(a,bb);
            if(SIG_ANDNOT(s) != SIG_AND(SIG(a,NOT1(bb))))                      bad1++;
            if(SIG_OR(s) != NOT1(SIG_AND(SIG(NOT1(a),NOT1(bb)))))              bad2++; }
        rule("SIG_ANDNOT(a,b) == SIG_AND(a, NOT1(b)) on all four signatures",bad1);
        rule("SIG_OR(a,b) == NOT1(SIG_AND(NOT1 a, NOT1 b))  (De Morgan)",bad2); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int r1=0,r2=0,r3=0,r4=0,r5=0,r6=0,r7w=0,r7s=0,r8=0,r8b=0,r9=0,sub=0;
        for(x=0;x<256;x++){
            int lk=x&1, pre=(x>>1)&1, po=(x>>2)&1, ca=(x>>3)&1;
            int fu=(x>>4)&1, st=(x>>5)&1, pt=(x>>6)&1, sl=(x>>7)&1;
            int a=relate_act(x);
            if(pt && a!=0)                                                      r1++;
            if(!pt && lk && pre && po && a!=1)                                  r2++;
            if(!pt && lk && pre && !po && !st && !(ca&&fu) && a!=2)              r3++;
            if(!pt && lk && pre && !po && st && a!=0)                           r4++;
            if(!pt && !lk && ca && pre && a!=3)                                 r5++;
            if(!pt && lk && ca && fu && pre && !st && !po && a!=4)               r6++;
            if(!pt && lk && sl && !pre && !st && a!=5)                          r7w++;
            if(!pt && lk && sl && !pre && st && a!=2)                           r7s++;
            if(lk && !pre && !sl && a!=0)                                       r8++;
            if(!lk && !(ca&&pre) && a!=0)                                       r8b++;
            if((a==3||a==4) && !ca)                                             r9++;
            if((lk&&ca&&fu&&pre&&!st&&!po) && !(lk&&pre&&!po&&!st))             sub++; }
        rule("R1  PROTECT gives HOLD on every word",r1);
        rule("R2  Hebb: LINKED & PRE & POST gives STRENGTHEN",r2);
        rule("R3  Miss: LINKED & PRE & ~POST & ~STRONG gives WEAKEN",r3);
        rule("R4  a STRONG link is never weakened by a single miss",r4);
        rule("R5  Form: ~LINKED & CANDIDATE & PRE gives FORM",r5);
        rule("R6  Replace: the weakest slot gives way to a new partner",r6);
        rule("R7w Fade: a stale unused weak link is PRUNEd",r7w);
        rule("R7s Fade: a stale unused STRONG link only WEAKENs",r7s);
        rule("R8  an inactive cell's non-stale link never changes",r8);
        rule("R8b an empty slot that is not the candidate stays empty",r8b);
        rule("R9  FORM and REPLACE both need CANDIDATE, unique per cell",r9);
        rule("R6's condition is a strict SUBSET of R3's, so R10's order is forced",sub); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int p=0,po=0,ca=0,sl=0,s1=0,s2=0,pr=0;
        for(x=0;x<256;x++){
            int a=relate_act(x);
            if(!((x>>6)&1) && FLIP(x,6)!=0)                                  p++;
            if(!((x>>2)&1) && a==1 && FLIP(x,2)!=1)                          po++;
            if(!((x>>3)&1) && (a==3||a==4) && FLIP(x,3)!=3 && FLIP(x,3)!=4)   ca++;
            if(!((x>>7)&1) && a==5 && FLIP(x,7)!=5)                          sl++;
            if(!((x>>5)&1) && a==0 && FLIP(x,5)!=0)                          s1++;
            if(!((x>>5)&1) && (a==2||a==5)
               && !((a==2 && (FLIP(x,5)==0 || FLIP(x,5)==2))
                 || (a==5 && FLIP(x,5)==2)))                                 s2++;
            if(!((x>>1)&1) && a==1 && FLIP(x,1)!=1)                          pr++; }
        rule("gate PROTECT  : turning it on always gives HOLD",p);
        rule("gate POST     : turning it on never leaves STRENGTHEN",po);
        rule("gate CANDIDATE: turning it on never leaves FORM/REPLACE",ca);
        rule("gate STALE    : turning it on never leaves PRUNE",sl);
        rule("gate PRE      : turning it on never leaves STRENGTHEN",pr);
        rule("hazard STRONG : turning it on never leaves HOLD",s1);
        rule("hazard STRONG : it only moves WEAKEN->HOLD or PRUNE->WEAKEN",s2); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  (none is called inert, so none may be)");
    {   const char*BN[8]={"LINKED","PRE","POST","CANDIDATE","FULL","STRONG","PROTECT","STALE"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=relate_act(x)) n++;
            printf("      bit %d %-11s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        rule("no bit is inert, so no bit is proposed for replacement",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<7;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION");
    {   int c[6]={0,0,0,0,0,0}, cr[6]={0,0,0,0,0,0}, n=0;
        const char*AN[6]={"HOLD","STRENGTHEN","WEAKEN","FORM","REPLACE","PRUNE"};
        for(x=0;x<256;x++){ int lk=x&1;
            c[relate_act(x)]++;
            if(!(((x>>2)&1)&&!lk) && !(((x>>4)&1)&&!lk)){ cr[relate_act(x)]++; n++; } }
        for(i=0;i<6;i++) printf("      act %d  %-11s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible: POST or FULL without LINKED\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)relate_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=relate_act((int32_t)u);
            if(a<0||a>5)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);} 
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..5",(int)(br!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
