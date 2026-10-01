/* ===========================================================================
   THE CONCEPT LAW.  For ONE dot at ONE input presentation.
   One byte of measured facts in;  one act out, 0..4.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (13 lanes, 13 resets).
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF   ((x + (2 ^ (x >> 1))) - (x ^ ((16 - x) >> 3)))  ladder 3   4,156 evals
     SIG_AND (x & (x >> 1))                       minimal in D&I        29
     SIG_ANDNOT ((x & 1) - (x & (x >> 1)))        forced - join         30
     SIG_OR ((x - (x >> 1)) - (x & (x >> 1)))     forced - join         30
     NOT1 (1 - x)                                 forced - join          1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.

   THE LANE LAW APPLIED TO THE SHIELD, NOT ONLY TO THE ROW SET.  I first posed
   all thirteen lanes with the SAME 22-operator, 19-constant shield, and that
   cost 138,349 evaluations.  But ask of each lane which operators its answer
   can POSSIBLY contain:
     bit i          >>i and & and the constant 1.  Nothing else.
     the 2-bit       >>1, &, - and 0/1
     combinators
     L_ACT_OF        + - & ^ and >>1..>>3 over the constants 1,2,3,4,16
   At a fixed ladder the cost IS the branching factor, so every operator I
   supply that the lane cannot use multiplies the search at every level for
   nothing.  Re-posed with those per-lane shields: 4,309 evaluations, 32.1x
   cheaper, and ALL THIRTEEN LANES RETURNED THE IDENTICAL EXPRESSION -- up to
   653x on a single bit extractor (6,530 -> 10) and 21.7x on the permutation
   (90,097 -> 4,156).  The law below is unchanged; only my supply was wasteful.

   THE PRIORITY LADDER (lowest set mask bit wins)                        act
     0  FOLLOW   ~POOL                                                    0
     1  REPEL    POOL & COMMITTED & WIN & TEACH & ~RIGHT                  3
     2  LEARN    POOL & COMMITTED & WIN & RESONATE & (~TEACH | RIGHT)     2
     3  RECRUIT  POOL & ~COMMITTED & NEXTFREE & NEED                      4
     4  RESERVED no term                                                  -
     5  HOLD     FLOOR                                                    1

   G8, THE ORDER AND WHY.
     FOLLOW FIRST because G1 is an absolute gate: the law must never touch an
     ordinary dot, so nothing may outrank it.
     REPEL ABOVE LEARN.  The two are PROVABLY exclusive -- REPEL needs
     TEACH & ~RIGHT, LEARN needs ~TEACH | RIGHT -- so the order cannot change
     any act, and the self-check proves the exclusion over all 256 words.  The
     order is chosen for what happens if a measurement ever faults: REPEL moves
     a prototype AWAY from one input and is undone by the next LEARN, while
     LEARN folds a wrongly-labelled input into the mean PERMANENTLY.  Putting
     the corrective act above the assimilating one makes a fault degrade to
     caution rather than to a corrupted concept.
     RECRUIT below both: it needs ~COMMITTED, so it is disjoint from both.
     HOLD IS THE FLOOR, and that is what makes G6 structural.  A committed dot
     that did not win cannot be reached by any term above the floor, so it
     cannot change -- no drift, no forgetting.  S3 is then a property of the
     ladder's shape, not something the body has to arrange.

   *** ACTS STAY IN 0..4 ONLY BECAUSE PRIORITY 4 IS UNREACHABLE.  No row was
   posed for the RESERVED rung, so the engine was free, and it chose
   L_ACT_OF(4) = -1 -- outside the act range.  Nothing is wrong, but the range
   guarantee RESTS on unreachability, so the self-check tests the two facts
   SEPARATELY, over the 256 words and again over all 2^32.  This is the same
   class of dependency that shipped a bug in an earlier law of mine. ***

   NO BIT IS INERT, so I propose replacing none.  Every one of the eight changes
   the act somewhere, which is the first time that has held for a law in this
   family:
     POOL 256 of 256 words   COMMITTED 62   WIN 40   RESONATE 24
     TEACH 16   RIGHT 16   NEXTFREE 32   NEED 32
   Counted below, not asserted.

   UNREACHABLE WORDS.  RIGHT is defined "always 0 when TEACH is 0", so the 64
   words with RIGHT & ~TEACH cannot occur.  The law is still total there (it
   gives HOLD or FOLLOW), and the partition is printed both ways.

   THE BODY owns every number and decides nothing:
     FOLLOW   ordinary jar physics
     HOLD     p_i, l_i, n_i unchanged
     LEARN    n_i += 1;  p_i += (x - p_i) / n_i      -- p_i is exactly the mean
     REPEL    p_i -= 0.1 * (x - p_i) / n_i
     RECRUIT  p_i = x;  l_i = y;  n_i = 1;  committed = 1

   BUILD  cc -O2 -Wall -Wextra -Werror -o concept concept.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_POOL     (int32_t x){ return (x & 1); }
static inline int32_t L_COMMITTED(int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_WIN      (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_RESONATE (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_TEACH    (int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_RIGHT    (int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_NEXTFREE (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_NEED     (int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t SIG_OR    (int32_t s){ return ((s - (s >> 1)) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF  (int32_t x){ return ((x + (2 ^ (x >> 1))) - (x ^ ((16 - x) >> 3))); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 32                            /* priority 5: HOLD, always set */

static inline int32_t T_FOLLOW(int32_t x){ return NOT1(L_POOL(x)); }
static inline int32_t T_REPEL(int32_t x)
{   int32_t pc = SIG_AND(SIG(L_POOL(x), L_COMMITTED(x)));
    int32_t wt = SIG_AND(SIG(L_WIN(x),  L_TEACH(x)));
    return SIG_ANDNOT(SIG(SIG_AND(SIG(pc, wt)), L_RIGHT(x))); }
static inline int32_t T_LEARN(int32_t x)
{   int32_t pc = SIG_AND(SIG(L_POOL(x), L_COMMITTED(x)));
    int32_t wr = SIG_AND(SIG(L_WIN(x),  L_RESONATE(x)));
    int32_t ok = SIG_OR (SIG(NOT1(L_TEACH(x)), L_RIGHT(x)));   /* ~TEACH | RIGHT */
    return SIG_AND(SIG(SIG_AND(SIG(pc, wr)), ok)); }
static inline int32_t T_RECRUIT(int32_t x)
{   int32_t pf = SIG_ANDNOT(SIG(L_POOL(x), L_COMMITTED(x)));
    int32_t fn = SIG_AND(SIG(L_NEXTFREE(x), L_NEED(x)));
    return SIG_AND(SIG(pf, fn)); }

static inline int32_t ACTMASK(int32_t x)
{   return T_FOLLOW(x) | (T_REPEL(x)<<1) | (T_LEARN(x)<<2) | (T_RECRUIT(x)<<3) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_NEED is (x >> 7). */
int32_t concept_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t concept_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int pool=x&1, com=(x>>1)&1, win=(x>>2)&1, res=(x>>3)&1;
    int teach=(x>>4)&1, right=(x>>5)&1, nf=(x>>6)&1, need=(x>>7)&1;
    if (!pool)                                                return 0; /* G1 */
    if (com && win && teach && !right)                        return 3; /* G4 */
    if (com && win && res && (!teach || right))               return 2; /* G3 */
    if (!com && nf && need)                                   return 4; /* G5 */
    return 1; }                                                         /* G6 */

static int fails=0;
static void rule(const char*n,int b){ printf("    %-62s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) concept_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE CONCEPT LAW  --  self-check\n");
    for(x=0;x<256;x++) if(concept_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int g1=0,g2=0,g3=0,g4=0,g5=0,g6=0,g6b=0,ex=0,r4=0,a5=0,rg=0;
        for(x=0;x<256;x++){
            int pool=x&1, com=(x>>1)&1, win=(x>>2)&1, res=(x>>3)&1;
            int teach=(x>>4)&1, right=(x>>5)&1, nf=(x>>6)&1, need=(x>>7)&1;
            int a=concept_act(x);
            if(!pool && a!=0)                                              g1++;
            if((a==2||a==3) && !win)                                       g2++;
            if((a==2)!=(pool&&com&&win&&res&&(!teach||right)))             g3++;
            if((a==3)!=(pool&&com&&win&&teach&&!right))                    g4++;
            if((a==4)!=(pool&&!com&&nf&&need))                             g5++;
            if(pool && a!=2 && a!=3 && a!=4 && a!=1)                       g6++;
            if(pool && com && !win && a!=1)                                g6b++;
            if((res&&(!teach||right)) && (teach&&!right))                  ex++;
            if(concept_prio(x)==4)                                         r4++;
            if(a==5)                                                       a5++;
            if(a<0||a>4)                                                   rg++; }
        rule("G1  ~POOL gives FOLLOW on every word",g1);
        rule("G2  LEARN and REPEL fire only on words with WIN",g2);
        rule("G3  LEARN iff POOL&COMMITTED&WIN&RESONATE&(~TEACH|RIGHT)",g3);
        rule("G4  REPEL iff POOL&COMMITTED&WIN&TEACH&~RIGHT",g4);
        rule("G5  RECRUIT iff POOL&~COMMITTED&NEXTFREE&NEED",g5);
        rule("G6  every other POOL word is HOLD",g6);
        rule("G6b a committed dot that did not win never changes (no forgetting)",g6b);
        rule("LEARN and REPEL are mutually exclusive, so G8's order is free",ex);
        rule("RESERVED (priority 4) is unreachable",r4);
        rule("act 5 (RESERVED) is never emitted",a5);
        rule("every act lands in 0..4  (RESTS on priority 4 being unreachable)",rg); }

    puts("\n  G7, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0,f=0,g=0;
        for(x=0;x<256;x++){
            if(!((x>>4)&1) && FLIP(x,5)!=concept_act(x)) a++;   /* RIGHT, TEACH=0  */
            if(((x>>1)&1)  && FLIP(x,6)!=concept_act(x)) b++;   /* NEXTFREE, com   */
            if(((x>>1)&1)  && FLIP(x,7)!=concept_act(x)) c++;   /* NEED, com       */
            if(!((x>>1)&1) && FLIP(x,2)!=concept_act(x)) d++;   /* WIN, uncom      */
            if(!((x>>1)&1) && FLIP(x,3)!=concept_act(x)) e++;   /* RESONATE, uncom */
            if(!((x>>1)&1) && FLIP(x,4)!=concept_act(x)) f++;   /* TEACH, uncom    */
            if(!((x>>1)&1) && FLIP(x,5)!=concept_act(x)) g++; } /* RIGHT, uncom    */
        rule("G7a RIGHT is ignored when TEACH = 0",a);
        rule("G7b NEXTFREE is ignored on committed dots",b);
        rule("G7c NEED is ignored on committed dots",c);
        rule("G7d WIN is ignored on uncommitted dots",d);
        rule("G7e RESONATE is ignored on uncommitted dots",e);
        rule("G7f TEACH is ignored on uncommitted dots",f);
        rule("G7g RIGHT is ignored on uncommitted dots",g); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int p=0,w=0,r=0,gr=0,nf=0,nd=0,h1=0,h2=0;
        for(x=0;x<256;x++){
            int a=concept_act(x);
            if(!(x&1)      && concept_act(x|1)==0)                      p++;
            if(!((x>>2)&1) && (a==2||a==3) && !(FLIP(x,2)==2||FLIP(x,2)==3)) w++;
            if(!((x>>3)&1) && a==2 && FLIP(x,3)!=2)                      r++;
            if(!((x>>5)&1) && a==2 && FLIP(x,5)!=2)                      gr++;
            if(!((x>>6)&1) && a==4 && FLIP(x,6)!=4)                      nf++;
            if(!((x>>7)&1) && a==4 && FLIP(x,7)!=4)                      nd++;
            if(!((x>>4)&1) && a==3 && FLIP(x,4)!=3)                      h1++;
            if(!((x>>4)&1) && a==2 && FLIP(x,4)!=2 && FLIP(x,4)!=3
                                   && FLIP(x,4)!=1)                      h2++; }
        rule("gate POOL     : turning it on never yields FOLLOW",p);
        rule("gate WIN      : turning it on never leaves LEARN/REPEL",w);
        rule("gate RESONATE : turning it on never leaves LEARN",r);
        rule("gate RIGHT    : turning it on never leaves LEARN",gr);
        rule("gate NEXTFREE : turning it on never leaves RECRUIT",nf);
        rule("gate NEED     : turning it on never leaves RECRUIT",nd);
        rule("hazard TEACH  : turning it on never leaves REPEL",h1);
        rule("hazard TEACH  : it can only move LEARN -> REPEL or HOLD",h2); }

    puts("\n  EVERY BIT VOTES -- no inert bit, so no bit is proposed for replacement");
    {   const char*BN[8]={"POOL","COMMITTED","WIN","RESONATE","TEACH","RIGHT","NEXTFREE","NEED"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=concept_act(x)) n++;
            printf("      bit %d %-10s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        rule("no bit is inert",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<6;i++) printf("      priority %d -> act %d%s\n",i,L_ACT_OF(i),
        i==4?"   (RESERVED: no row posed, the engine chose -1, and it is unreachable)":"");

    puts("\n  THE ACT PARTITION");
    {   int c[6]={0,0,0,0,0,0}, cr[6]={0,0,0,0,0,0}, n=0;
        const char*AN[6]={"FOLLOW","HOLD","LEARN","REPEL","RECRUIT","RESERVED"};
        for(x=0;x<256;x++){ c[concept_act(x)]++;
            if(!(((x>>5)&1) && !((x>>4)&1))){ cr[concept_act(x)]++; n++; } }
        for(i=0;i<6;i++) printf("      act %d  %-9s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      RIGHT&~TEACH cannot occur, so %d of 256 words are unreachable\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,bp=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)concept_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=concept_act((int32_t)u);
            if(a<0||a>4)                      br++;
            if(a!=t[xx])                      bb++;
            if(concept_prio(xx)==4)           bp++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);} 
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..4",(int)(br!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0));
        rule("priority 4 unreachable from every one of 2^32 inputs",(int)(bp!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
