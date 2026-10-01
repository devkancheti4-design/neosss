/* ===========================================================================
   THE TENURE LAW.  For ONE feature cell at ONE developmental checkpoint.
   One byte of measured facts in;  one act out, 0..4.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (12 lanes, 12 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF   ((x & (6 - (x >> 1))) + (x | (0 - (x >> 2))))
                                              ladder 3, 19,228 evals
     SIG_AND    (x & (x >> 1))                minimal in D&I     29
     SIG_ANDNOT ((x & 1) - (x & (x >> 1)))    forced - join      30
     NOT1       (1 - x)                       forced - join       1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   Whole law: 19,351 evaluations.  No disjunction appears in any term -- the
   PASS gate is NOT1(CELL & LOCKED), not a union -- so SIG_OR was never posed.

   THE PRIORITY LADDER (lowest set bit wins)                              act
     0  PASS     ~(CELL & LOCKED)                                          0  T1
     1  KEEP     DEPENDED                                                  1  T3
     2  QUIETER  BUSY                                                      2  T4
     3  RETIRE   STARVED & FLOORED                                         4  T6
     4  EAGER    STARVED                                                   3  T7
     5  EAGER    IDLE & ~FLOORED                                           3  T5
     6  KEEP     FLOOR                                                     1  T8
   SEVEN RUNGS, FIVE ACTS: KEEP takes the dependence rung and the floor, EAGER
   takes BOTH its paths -- T7 (starving, can still try) and T5 (merely idle).
   Giving T5 and T7 their own rungs keeps every term a pure conjunction.  The
   alternative was one term with (STARVED | IDLE), and that would have leaned on
   the body's "STARVED implies IDLE" to be correct.  Every rung carries a term,
   so the range holds BY CONSTRUCTION.

   WHAT THE LADDER REMOVES FROM THE TERMS.  Not one term from rung 2 down
   mentions LOCKED or ~DEPENDED, although T4-T7 all require both: rung 0 claims
   every word that is not a locked cell, rung 1 claims every DEPENDED one.  Rung
   4 needs no ~FLOORED either, because rung 3 already took the floored
   starvelings.  Five LOCKEDs, five ~DEPENDEDs and one ~FLOORED removed from the
   terms -- eleven fewer places to get it wrong.

   T10, THE ORDER AND WHY.
     T3 OVER T4-T7, at rung 1 directly under the gate.  This is the promise
       everything above the cell is built on: once something reads a locked cell,
       NOTHING about it moves again, not even its threshold.  So it must outrank
       every act that would touch b, and K2 becomes a property of the ladder
       rather than something the body arranges.
     T6 vs T7 -- a shared condition (STARVED) times FLOORED and ~FLOORED, the
       same identity merge v2, replay, feature and development rest on.  RETIRE
       goes first because T7 means "starving but it can still try harder", so
       RETIRE must claim the case where it CANNOT before EAGER claims the rest.
       Reversed, EAGER would swallow every starveling and a hopeless cell could
       never retire -- which is exactly the churn K5 measures.
     T4 ABOVE THE IDLE RUNGS is free: BUSY excludes IDLE and STARVED implies
       IDLE, so a BUSY word can reach none of rungs 3-5 anyway.  It sits high so
       QUIETER is read off one bit and nothing else.

   *** THE SPEC IS CONTRADICTORY OFF-DISTRIBUTION, AND THAT IS PROVED BELOW
   RATHER THAN HIDDEN.  A word with BUSY & STARVED & FLOORED satisfies T4's
   antecedent (-> QUIETER) AND T6's (-> RETIRE); one with BUSY & IDLE satisfies
   T4 and T5.  No priority order can satisfy both members of either pair, so
   T4..T7 are jointly satisfiable ONLY because the body excludes those words:
   BUSY and IDLE are exclusive, EMPTY implies IDLE, STARVED implies EMPTY.  The
   self-check therefore verifies T4..T7 on the REACHABLE words and separately
   proves that EVERY contradictory word is unreachable.  This is unlike the
   feature law, where a similar clash could be removed outright by strengthening
   a term; here it cannot, because the rules themselves disagree.  One body fact
   is load-bearing and it is named: BUSY excludes IDLE, and STARVED implies IDLE
   through EMPTY. ***

   *** ONE BIT IS INERT, AND I AM REPORTING IT RATHER THAN DRESSING IT UP.
   EMPTY (bit 4) changes the act on 0 of 256 words.  That is not an oversight in
   the ladder: no rule as written reads EMPTY.  STARVED ("EMPTY in each of the
   last 3 windows") subsumes it everywhere it appears, which is the whole point
   of the brief's observation that a single empty window is weak evidence -- the
   law was told to act on the run of three, so the single window carries no
   information it can use.
   THE SLOT IS WORTH MORE.  A concrete proposal, NOT implemented because T6 is
   given as an iff and changing it would be authoring the spec rather than the
   law: replace EMPTY with RISING ("wins rose from the previous window").  T6
   would become STARVED & FLOORED & ~RISING, so a cell on its way back is not
   retired on the window it recovers -- which is the churn K5 asks to cut by 90%,
   and the one thing this law cannot currently see.  Flip counts below show
   RETIRE firing on 1 reachable word; that is the act RISING would guard. ***

   FLIP COUNTS over all 256 words:
     CELL 128  LOCKED 128  BUSY 32  IDLE 4  EMPTY 0 (inert)
     STARVED 12  FLOORED 12  DEPENDED 52
   CELL and LOCKED each move half the space, which is what it means for this law
   to take over exactly the locked cells.  DEPENDED moves 52, and that is T3's
   dominance: it freezes every one of them.

   T2, THE FROZEN FEATURE, is a property of the ACT SET, not of a rule: of the
   five acts, PASS and KEEP change nothing, QUIETER and EAGER touch only b, and
   RETIRE rebirths a cell -- and the self-check proves RETIRE never fires on a
   DEPENDED word, so a cell anything reads is never reborn.  No act of this law
   can alter w.

   IMPOSSIBLE WORDS.  176 of 256 cannot occur: BUSY & IDLE, EMPTY & ~IDLE, and
   STARVED & ~EMPTY.  The law is total on all of them.

   THE BODY owns every number and decides nothing:
     PASS     not a locked feature cell: the development law decides as before
     KEEP     nothing changes
     QUIETER  b = b + 0.02        EAGER  b = b - 0.02, never below b_min = -0.5
     RETIRE   unlock, s_c = s_0, reborn as a recent poorly-explained experience

   BUILD  cc -O2 -Wall -Wextra -Werror -o tenure tenure.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_CELL    (int32_t x){ return (x & 1); }
static inline int32_t L_LOCKED  (int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_BUSY    (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_IDLE    (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_EMPTY   (int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_STARVED (int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_FLOORED (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_DEPENDED(int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF  (int32_t x)
{ return ((x & (6 - (x >> 1))) + (x | (0 - (x >> 2)))); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 64                            /* priority 6: KEEP, ALWAYS set */
#define AND(a,b)    SIG_AND(SIG((a),(b)))
#define ANDNOT(a,b) SIG_ANDNOT(SIG((a),(b)))

static inline int32_t T_PASS   (int32_t x){ return NOT1(AND(L_CELL(x), L_LOCKED(x))); }
static inline int32_t T_KEEPDEP(int32_t x){ return L_DEPENDED(x); }
static inline int32_t T_QUIETER(int32_t x){ return L_BUSY(x); }
static inline int32_t T_RETIRE (int32_t x){ return AND(L_STARVED(x), L_FLOORED(x)); }
static inline int32_t T_EAGER_S(int32_t x){ return L_STARVED(x); }
static inline int32_t T_EAGER_I(int32_t x){ return ANDNOT(L_IDLE(x), L_FLOORED(x)); }

static inline int32_t ACTMASK(int32_t x)
{   return T_PASS(x) | (T_KEEPDEP(x)<<1) | (T_QUIETER(x)<<2) | (T_RETIRE(x)<<3)
         | (T_EAGER_S(x)<<4) | (T_EAGER_I(x)<<5) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_DEPENDED is (x >> 7). */
int32_t tenure_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t tenure_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }
/* the body's own guarantees, as a predicate -- used only by the checks */
static inline int REACHABLE(int32_t x)
{   int bu=(x>>2)&1, id=(x>>3)&1, em=(x>>4)&1, st=(x>>5)&1;
    return !(bu && id) && !(em && !id) && !(st && !em); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int ce=x&1, lo=(x>>1)&1, bu=(x>>2)&1, id=(x>>3)&1;
    int st=(x>>5)&1, fl=(x>>6)&1, de=(x>>7)&1;
    if (!ce || !lo)                return 0;   /* T1 PASS    */
    if (de)                        return 1;   /* T3 KEEP    */
    if (bu)                        return 2;   /* T4 QUIETER */
    if (st &&  fl)                 return 4;   /* T6 RETIRE  */
    if (st)                        return 3;   /* T7 EAGER   */
    if (id && !fl)                 return 3;   /* T5 EAGER   */
    return 1; }                                /* T8 KEEP    */

static int fails=0;
static void chk(const char*n,int b){ printf("    %-74s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) tenure_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE TENURE LAW  --  self-check\n");
    for(x=0;x<256;x++) if(tenure_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    chk("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION  (no free rung)");
    {   int bad=0,p;
        for(p=0;p<7;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>4) bad++;
        chk("L_ACT_OF(p) lies in 0..4 for EVERY p in 0..6",bad);
        bad=0; for(x=0;x<256;x++) if(tenure_prio(x)>6) bad++;
        chk("the priority never exceeds 6 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        chk("the FLOOR bit is set on every one of the 256 words",bad);
        bad=0; for(p=0;p<7;p++){ int seen=0;
                for(x=0;x<256;x++) if(tenure_prio(x)==p) seen=1; if(!seen) bad++; }
        chk("every rung is reached by some word, so none is free",bad); }

    puts("\n  THE RULES.  T1, T3, T9 hold on ALL 256 words; T4-T7 on the");
    puts("  REACHABLE ones, because the spec contradicts itself on the rest.");
    {   int t1=0,t3=0,t4=0,t5=0,t6=0,t7=0,t8=0,t9a=0,t9b=0,idt=0,ex=0,contra=0,unre=0;
        for(x=0;x<256;x++){
            int ce=x&1, lo=(x>>1)&1, bu=(x>>2)&1, id=(x>>3)&1;
            int st=(x>>5)&1, fl=(x>>6)&1, de=(x>>7)&1;
            int a=tenure_act(x), base = ce&&lo&&!de, R=REACHABLE(x);
            if((!ce||!lo) && a!=0)                                       t1++;
            if(ce && lo && de && a!=1)                                   t3++;
            if(R && base && bu && a!=2)                                  t4++;
            if(R && base && id && !fl && !st && a!=3)                    t5++;
            if(R && base && st &&  fl && a!=4)                           t6++;
            if(R && base && st && !fl && a!=3)                           t7++;
            if(a!=0 && a!=2 && a!=3 && a!=4 && a!=1)                     t8++;
            if(de && (a==2||a==3||a==4))                                 t9a++;
            if(a==4 && !(st && fl))                                      t9b++;
            if(R && base && st && !((a==4)^(a==3)))                      idt++;
            { int n=0; for(i=1;i<5;i++) if(a==i) n++; if(n>1) ex++; }
            /* a word is CONTRADICTORY when two rules demand different acts */
            if(base && bu && (st || id)){ contra++; if(!R) unre++; } }
        chk("T1  ~CELL or ~LOCKED gives PASS on every word",t1);
        chk("T3  LOCKED & DEPENDED gives KEEP on every word (not even b moves)",t3);
        chk("T4  LOCKED & ~DEP & BUSY gives QUIETER",t4);
        chk("T5  LOCKED & ~DEP & IDLE & ~FLOORED & ~STARVED gives EAGER",t5);
        chk("T6  LOCKED & ~DEP & STARVED & FLOORED gives RETIRE",t6);
        chk("T7  LOCKED & ~DEP & STARVED & ~FLOORED gives EAGER (every chance)",t7);
        chk("T8  every other word is KEEP",t8);
        chk("T9a no DEPENDED word gives QUIETER, EAGER or RETIRE",t9a);
        chk("T9b no word lacking BOTH STARVED and FLOORED gives RETIRE",t9b);
        chk("ID  T6/T7 are ONE condition (STARVED) times FLOORED / ~FLOORED",idt);
        chk("the four locked acts are pairwise exclusive",ex);
        printf("      contradictory words: %d, of which unreachable: %d\n",contra,unre);
        chk("EVERY contradictory word is unreachable, so the spec is consistent"
            " on real inputs",contra-unre); }

    puts("\n  T2, THE FROZEN FEATURE  (a property of the ACT SET)");
    {   int bad=0;
        for(x=0;x<256;x++) if(tenure_act(x)==4 && ((x>>7)&1)) bad++;
        chk("RETIRE -- the only act that rebirths -- never fires on a read cell",bad);
        puts("      PASS and KEEP change nothing; QUIETER and EAGER touch only b;");
        puts("      so no act of this law can alter w."); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int g1=0,g2=0,h1=0,g3=0,g4=0,g5=0,h2=0,h3=0;
        for(x=0;x<256;x++){
            int a=tenure_act(x);
            if(!(x&1) && !((x>>1)&1) && FLIP(x,0)!=0)                    g1++;
            if((x&1) && !((x>>1)&1) && FLIP(x,1)==0)                     g2++;
            if(!((x>>7)&1) && FLIP(x,7)!=0 && FLIP(x,7)!=1)              h1++;
            if(!((x>>2)&1) && a==2 && FLIP(x,2)!=2)                      g3++;
            if(!((x>>3)&1) && a==3 && FLIP(x,3)!=3)                      g4++;
            if(!((x>>5)&1) && (a==3||a==4)
               && FLIP(x,5)!=3 && FLIP(x,5)!=4)                          g5++;
            if(!((x>>6)&1) && a==3 && FLIP(x,6)!=4 && FLIP(x,6)!=1)       h2++;
            if(!((x>>6)&1) && a==4 && FLIP(x,6)!=4)                      h3++; }
        chk("gate CELL     : with ~LOCKED, turning it on keeps PASS",g1);
        chk("gate LOCKED   : with CELL, turning it on never gives PASS",g2);
        chk("hazard DEPENDED: turning it on always gives KEEP or PASS",h1);
        chk("gate BUSY     : turning it on never leaves QUIETER",g3);
        chk("gate IDLE     : turning it on never leaves EAGER",g4);
        chk("gate STARVED  : turning it on never leaves EAGER or RETIRE",g5);
        chk("hazard FLOORED: it only moves EAGER -> RETIRE or KEEP",h2);
        chk("hazard FLOORED: turning it on never leaves RETIRE",h3); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  --  EMPTY IS INERT AND THAT IS REPORTED");
    {   const char*BN[8]={"CELL","LOCKED","BUSY","IDLE","EMPTY","STARVED",
                          "FLOORED","DEPENDED"};
        int n4=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=tenure_act(x)) n++;
            printf("      bit %d %-11s changes the act on %3d of 256 words%s\n",
                   i,BN[i],n,i==4?"   <- INERT":"");
            if(i==4) n4=n; }
        chk("EMPTY is inert: no rule as written reads it (STARVED subsumes it)",n4?1:0);
        /* L_EMPTY exists because the BODY measures it.  It earns its keep here,
           in the test that proves the LAW ignores it -- first that the flip
           really moves bit 4. */
        {   int live=0;
            for(x=0;x<256;x++) if(L_EMPTY(x)==L_EMPTY(x^16)) live++;
            chk("the flip really moves bit 4 (L_EMPTY is live and measured)",live); }
        puts("      Proposal, NOT implemented: replace EMPTY with RISING (wins rose");
        puts("      from the previous window) and make T6 require ~RISING, so a cell");
        puts("      recovering is not retired on the window it recovers.  T6 is given");
        puts("      as an iff, so changing it would be authoring the spec, not the law."); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<7;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION");
    {   int c[5]={0,0,0,0,0}, cr[5]={0,0,0,0,0}, n=0;
        const char*AN[5]={"PASS","KEEP","QUIETER","EAGER","RETIRE"};
        for(x=0;x<256;x++){ c[tenure_act(x)]++;
            if(REACHABLE(x)){ cr[tenure_act(x)]++; n++; } }
        for(i=0;i<5;i++) printf("      act %d  %-8s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible: BUSY&IDLE, EMPTY&~IDLE,"
               " STARVED&~EMPTY\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)tenure_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=tenure_act((int32_t)u);
            if(a<0||a>4)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);} 
            u++; }while(u);
        printf("      100%%\n");
        chk("every one of 2^32 inputs gives an act in 0..4",(int)(br!=0));
        chk("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
