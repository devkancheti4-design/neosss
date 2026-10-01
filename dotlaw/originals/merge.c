/* ===========================================================================
   THE MERGE LAW.  For ONE rule cell at ONE consolidation round.
   One byte of measured facts in;  one act out, 0..3.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (12 lanes, 12 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF    ((x ^ (x + x)) - (x + (x >> 1)))   ladder 2, 526 evals
     SIG_AND     (x & (x >> 1))              minimal in D&I     29
     SIG_ANDNOT  ((x & 1) - (x & (x >> 1)))  forced - join      30
     NOT1        (1 - x)                     forced - join       1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   WHOLE LAW: 649 EVALUATIONS.  No disjunction appears in any term, so SIG_OR
   was never posed.  Each lane was given only the operators its answer can
   contain -- bit i gets `>>i`, `&` and the constant 1, nothing else.

   *** THE RANGE IS BY CONSTRUCTION.  Four acts, FOUR rungs, every one carrying
   a term -- no free rung whose engine-chosen value could leave the range.  The
   self-check proves L_ACT_OF(p) is in 0..3 for EVERY p in 0..3, that the
   priority never exceeds 3 because the FLOOR bit is always set, and that every
   rung is reached by some word. ***

   C4 IS A SOURCE IDENTITY, NOT A TEST.  The shared condition is written once:
       MERGE = POOL & COMMITTED & PARTNER & CLOSE & MUTUAL & AGREE & ~PROTECT
       ABSORB   = MERGE & ~SMALLER
       DISSOLVE = MERGE &  SMALLER
   The two terms are THE SAME EXPRESSION times SMALLER and ~SMALLER, so they
   cannot differ in anything else -- there is no second copy of the condition to
   drift.  The check `ABSORB(x) == DISSOLVE(x ^ SMALLER)` on all 256 words then
   confirms what the source already guarantees.

   WHAT C4 ACTUALLY RESTS ON, STATED PLAINLY.  Given the body's promise that
   CLOSE, MUTUAL, AGREE and PROTECT are SYMMETRIC across a pair and SMALLER is
   ANTISYMMETRIC, the identity above gives exactly one absorber and one
   dissolver per merging pair -- no rule lost, none double-counted.  The law
   cannot check that promise: it sees ONE cell and cannot observe its partner's
   byte.  If SMALLER ever faulted it would fault the SAME way on both cells, and
   no priority order inside one cell could repair it.  So the whole no-loss /
   no-double-count guarantee reduces to a SINGLE property the body must hold:
   SMALLER is antisymmetric.  That is worth more than spreading the obligation
   across the law, because it is one thing to test in the body.

   THE PRIORITY LADDER (lowest set mask bit wins)                        act
     0  FOLLOW    ~POOL                                                  0  C1
     1  ABSORB    MERGE & ~SMALLER                                       2  C2
     2  DISSOLVE  MERGE &  SMALLER                                       3  C3
     3  HOLD      FLOOR                                                  1  C5,C6

   C8, THE ORDER AND WHY.  ABSORB and DISSOLVE are PROVABLY EXCLUSIVE (they
   differ in SMALLER), proved over all 256 words, so the order cannot change a
   single act.  ABSORB is placed above DISSOLVE for the one case the order could
   ever matter: if a single cell's byte somehow satisfied both terms, ABSORB
   keeps the rule and its partner's examples, while DISSOLVE frees the cell.
   Losing a rule is irrecoverable; double-counting inflates n and biases a mean
   but keeps the information.  So the recoverable fault is the one that wins.
   HOLD IS THE FLOOR, which makes C5 and C6 structural: a protected cell, an
   uncommitted cell and a cell with no agreeing partner cannot be reached by any
   term above the floor, so M4 (PROTECT cells bit-for-bit unchanged) is a
   property of the ladder's shape rather than something the body arranges.

   WHY ABSORB AND DISSOLVE EACH FIRE ON EXACTLY ONE WORD.  MERGE is a seven-way
   conjunction, so of 256 words exactly one has all of it with ~SMALLER and one
   with SMALLER.  That is the point, not a defect: M3 asks that two rules at
   cosine 0.7 stay separate, and a law that merged more readily would be the
   wrong law.  The narrowness is the no-false-merge guarantee.

   NO BIT IS INERT, so no replacement is proposed.  Flip counts over 256 words:
     POOL 256  COMMITTED 4  PARTNER 4  CLOSE 4  MUTUAL 4  AGREE 4
     SMALLER 2  PROTECT 4
   Every bit except POOL moves the act on only 2 to 4 words, and that follows
   directly from MERGE being a seven-way conjunction: each conjunct can only
   matter where all the others already hold.

   IMPOSSIBLE WORDS.  CLOSE, MUTUAL, AGREE and SMALLER are only DEFINED when a
   partner exists, so 120 of 256 words cannot occur.  The law is total on them.

   THE BODY owns every number and decides nothing:
     FOLLOW    ordinary jar physics
     HOLD      nothing changes
     ABSORB    r_i = (n_i r_i + n_j r_j)/(n_i + n_j);  n_i = n_i + n_j
     DISSOLVE  committed = 0;  r_i = 0;  n_i = 0
   Only MUTUAL pairs merge, so merging pairs are disjoint and a whole round's
   acts can be applied together.

   BUILD  cc -O2 -Wall -Wextra -Werror -o merge merge.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_POOL     (int32_t x){ return (x & 1); }
static inline int32_t L_COMMITTED(int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_PARTNER  (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_CLOSE    (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_MUTUAL   (int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_AGREE    (int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_SMALLER  (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_PROTECT  (int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF  (int32_t x){ return ((x ^ (x + x)) - (x + (x >> 1))); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 8                              /* priority 3: HOLD, ALWAYS set */
#define AND(a,b)    SIG_AND(SIG((a),(b)))
#define ANDNOT(a,b) SIG_ANDNOT(SIG((a),(b)))

/* THE SHARED CONDITION, written ONCE.  C4 is an identity because both acts
   below are this expression times SMALLER and ~SMALLER. */
static inline int32_t T_MERGE(int32_t x)
{   int32_t a = AND(L_POOL(x),    L_COMMITTED(x));
    int32_t b = AND(L_PARTNER(x), L_CLOSE(x));
    int32_t c = AND(L_MUTUAL(x),  L_AGREE(x));
    return ANDNOT(AND(AND(a, b), c), L_PROTECT(x)); }
static inline int32_t T_FOLLOW  (int32_t x){ return NOT1(L_POOL(x)); }
static inline int32_t T_ABSORB  (int32_t x){ return ANDNOT(T_MERGE(x), L_SMALLER(x)); }
static inline int32_t T_DISSOLVE(int32_t x){ return AND   (T_MERGE(x), L_SMALLER(x)); }

static inline int32_t ACTMASK(int32_t x)
{   return T_FOLLOW(x) | (T_ABSORB(x)<<1) | (T_DISSOLVE(x)<<2) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_PROTECT is (x >> 7). */
int32_t merge_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t merge_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int po=x&1, co=(x>>1)&1, pa=(x>>2)&1, cl=(x>>3)&1;
    int mu=(x>>4)&1, ag=(x>>5)&1, sm=(x>>6)&1, pr=(x>>7)&1;
    if (!po)                                               return 0; /* C1 */
    if (co && pa && cl && mu && ag && !pr && !sm)          return 2; /* C2 */
    if (co && pa && cl && mu && ag && !pr &&  sm)          return 3; /* C3 */
    return 1; }                                                      /* C5,C6 */

static int fails=0;
static void chk(const char*n,int b){ printf("    %-66s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) merge_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE MERGE LAW  --  self-check\n");
    for(x=0;x<256;x++) if(merge_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    chk("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION  (no free rung)");
    {   int bad=0,p;
        for(p=0;p<4;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>3) bad++;
        chk("L_ACT_OF(p) lies in 0..3 for EVERY p in 0..3",bad);
        bad=0; for(x=0;x<256;x++) if(merge_prio(x)>3) bad++;
        chk("the priority never exceeds 3 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        chk("the FLOOR bit is set on every one of the 256 words",bad);
        bad=0; for(p=0;p<4;p++){ int seen=0;
                for(x=0;x<256;x++) if(merge_prio(x)==p) seen=1; if(!seen) bad++; }
        chk("every rung is reached by some word, so none is free",bad); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int c1=0,c2=0,c3=0,c4=0,c4b=0,c5=0,c6=0,c6b=0,ex=0;
        for(x=0;x<256;x++){
            int po=x&1, co=(x>>1)&1, pa=(x>>2)&1, cl=(x>>3)&1;
            int mu=(x>>4)&1, ag=(x>>5)&1, sm=(x>>6)&1, pr=(x>>7)&1;
            int M = po&&co&&pa&&cl&&mu&&ag&&!pr;
            int a=merge_act(x);
            if(!po && a!=0)                                      c1++;
            if((a==2)!=(M && !sm))                               c2++;
            if((a==3)!=(M &&  sm))                               c3++;
            if((a==2)!=(merge_act(x^64)==3))                      c4++;
            if(M && !((a==2)^(a==3)))                            c4b++;
            if(pr && (a==2||a==3))                               c5++;
            if(po && a!=2 && a!=3 && a!=1)                       c6++;
            if(po && !co && a!=1)                                c6b++;
            if((M&&!sm) && (M&&sm))                              ex++; }
        chk("C1  ~POOL gives FOLLOW on every word",c1);
        chk("C2  ABSORB iff MERGE & ~SMALLER",c2);
        chk("C3  DISSOLVE iff MERGE & SMALLER",c3);
        chk("C4  ABSORB(x) == DISSOLVE(x ^ SMALLER): they differ ONLY in SMALLER",c4);
        chk("C4b every merging word is exactly one of absorber or dissolver",c4b);
        chk("C5  PROTECT never ABSORBs or DISSOLVEs",c5);
        chk("C6  every other POOL word is HOLD",c6);
        chk("C6b an uncommitted rule cell always HOLDs",c6b);
        chk("ABSORB and DISSOLVE cannot both apply, so C8's order is free",ex); }

    puts("\n  C7, THE INERT-FACT FLIP TESTS");
    {   const char*BN[8]={"POOL","COMMITTED","PARTNER","CLOSE","MUTUAL","AGREE",
                          "SMALLER","PROTECT"};
        int bad=0;
        for(i=2;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(!((x>>1)&1) && FLIP(x,i)!=merge_act(x)) n++;
            printf("      %-10s on an uncommitted cell: changes %d words\n",BN[i],n);
            bad+=n; }
        chk("C7a every bit but POOL is ignored on an uncommitted cell",bad);
        bad=0;
        for(i=3;i<7;i++){ int n=0;
            for(x=0;x<256;x++) if(!((x>>2)&1) && FLIP(x,i)!=merge_act(x)) n++;
            bad+=n; }
        chk("C7b CLOSE/MUTUAL/AGREE/SMALLER are ignored without a PARTNER",bad); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int p=0,g=0,h1=0,h2=0; const int GB[5]={1,2,3,4,5};
        for(x=0;x<256;x++){
            int a=merge_act(x);
            if(!(x&1) && merge_act(x|1)==0)                                p++;
            for(i=0;i<5;i++){ int bt=GB[i];
                if(!((x>>bt)&1) && (a==2||a==3)
                   && FLIP(x,bt)!=2 && FLIP(x,bt)!=3)                      g++; }
            if(!((x>>7)&1) && FLIP(x,7)!=0 && FLIP(x,7)!=1)                h1++;
            if(!((x>>6)&1) && a==2 && FLIP(x,6)!=3)                        h2++; }
        chk("gate POOL : turning it on never yields FOLLOW",p);
        chk("gates COMMITTED/PARTNER/CLOSE/MUTUAL/AGREE: never leave the merge acts",g);
        chk("hazard PROTECT: turning it on always gives HOLD or FOLLOW",h1);
        chk("hazard SMALLER: turning it on only moves ABSORB -> DISSOLVE",h2); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  (none is called inert, so none may be)");
    {   const char*BN[8]={"POOL","COMMITTED","PARTNER","CLOSE","MUTUAL","AGREE",
                          "SMALLER","PROTECT"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=merge_act(x)) n++;
            printf("      bit %d %-11s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        chk("no bit is inert, so no bit is proposed for replacement",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<4;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION");
    {   int c[4]={0,0,0,0}, cr[4]={0,0,0,0}, n=0;
        const char*AN[4]={"FOLLOW","HOLD","ABSORB","DISSOLVE"};
        for(x=0;x<256;x++){ int pa=(x>>2)&1;
            c[merge_act(x)]++;
            if(pa || !(((x>>3)&1)||((x>>4)&1)||((x>>5)&1)||((x>>6)&1)))
                { cr[merge_act(x)]++; n++; } }
        for(i=0;i<4;i++) printf("      act %d  %-9s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible: CLOSE/MUTUAL/AGREE/SMALLER need"
               " a PARTNER\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)merge_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=merge_act((int32_t)u);
            if(a<0||a>3)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);} 
            u++; }while(u);
        printf("      100%%\n");
        chk("every one of 2^32 inputs gives an act in 0..3",(int)(br!=0));
        chk("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
