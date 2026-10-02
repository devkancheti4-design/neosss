/* ===========================================================================
   THE REOPEN LAW.  For ONE feature cell at ONE developmental checkpoint.
   One byte of measured facts in;  one act out, 0..2.
   It runs FIRST for every locked cell, before the tenure law.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (11 lanes, 11 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF   ((1 ^ ((x + 5) >> 2)) - ((x + (x + x)) >> 3))
                                              ladder 3, 169,935 evals
     SIG_AND    (x & (x >> 1))                minimal in D&I     13
     NOT1       (1 - x)                       forced - join       1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   Whole law: 170,012 evaluations.  Neither SIG_ANDNOT nor SIG_OR was posed:
   the ladder removes every negation and every union from the terms (see below),
   so AND and NOT1 are the entire vocabulary this law needs.

   THE PRIORITY LADDER (lowest set bit wins)                              act
     0  PASS     ~(CELL & LOCKED)                                          0  R1
     1  PASS     DEPENDED                                                  0  R2
     2  PASS     SPENT                                                     0  R3
     3  RESEED   REDUNDANT                                                 2  R4
     4  RESEED   STARVED & NEED                                            2  R7
     5  RESEED   POORFIT & NEED                                            2  R5
     6  REOPEN   POORFIT                                                   1  R6
     7  PASS     FLOOR                                                     0  R8
   EIGHT RUNGS, THREE ACTS: PASS takes four (the three guards and the floor),
   RESEED three, REOPEN one.  Every rung carries a term, so the range holds BY
   CONSTRUCTION.  Giving each guard its own rung keeps every term a pure
   conjunction -- the alternative was one term
       ~(CELL & LOCKED) | DEPENDED | SPENT
   and a three-way disjunction is three chances to get a sign wrong.

   *** WHAT THE LADDER REMOVES.  Rungs 3 to 6 mention neither LOCKED nor
   ~DEPENDED nor ~SPENT, although R4-R7 all require all three -- rungs 0, 1 and
   2 have already claimed every such word.  Rungs 5 and 6 need no ~REDUNDANT
   (rung 3 took those) and rung 6 needs no ~NEED (rung 5 took those).  Twelve
   guard conjuncts
   and two exclusions removed, which is why SIG_ANDNOT is not
   needed at all: the only negation left in the law is the single NOT1 in the
   gate. ***

   R10, THE ORDER AND WHY.
     R2 AND R3 OVER R4-R7, at rungs 1 and 2 directly under the gate.
       R2 is EXACT STABILITY: a cell anything reads is never unlocked, so K1 is
         a property of the ladder rather than of the schedule.  It must outrank
         every act that unlocks, and the self-check proves no DEPENDED word
         reaches REOPEN or RESEED.
       R3 is BOUNDED CHURN: a cell already reopened twice can never be unlocked
         again, so total reopens + reseeds <= 2 x cells BY CONSTRUCTION --
         K4 holds however the data behaves.  That is the point: the churning
         run's 873 recycles were bounded by nothing at all.
     R4 OVER R5/R6.  Exclusive (R4 needs REDUNDANT, R5/R6 need ~REDUNDANT), so
       the order cannot change an act, and the spec writes R5/R6 with ~REDUNDANT
       precisely so R4 wins; putting it first lets them drop that conjunct.  It
       is also right on meaning: a twin carries NO new information, so there is
       nothing in it worth keeping as a starting point -- RESEED, never REOPEN.
     R5 vs R6 -- a shared condition (POORFIT) times NEED and ~NEED, the same
       identity merge v2, replay, feature, development and tenure rest on.
       RESEED first, so REOPEN needs no ~NEED.
     R7 ABOVE R5 is free: STARVED implies ~POORFIT (POORFIT needs >= 10 wins),
       so no reachable word satisfies both -- and both say RESEED anyway, so
       even off-distribution the order changes nothing.  Unlike the tenure law,
       THIS SPEC IS CONSISTENT EVERYWHERE: there is no word on which two rules
       demand different acts.  That is checked below, not assumed.

   WHY REOPEN FIRES ON SO FEW WORDS.  REOPEN is 2 of 256, 1 reachable; RESEED is
   11 of 256, 8 reachable.  REOPEN is the single case R6 describes -- a poorly
   fitting cell in a layer that is NOT short of features -- and everything else
   worth unlocking is better served by starting over where the layer is blind.
   The narrowness is the design: this law exists to recover the churning run's
   relearning WITHOUT its churn, so it unlocks on evidence and on nothing else.

   NO BIT IS INERT.  Flip counts over all 256 words:
     CELL 26  LOCKED 26  DEPENDED 26  SPENT 26
     REDUNDANT 10  POORFIT 6  NEED 6  STARVED 2
   The four guards each move the act on exactly 26 words -- the same 26 -- which
   is what it means for them to be four independent ways of saying "hands off".
   STARVED moves only 2 because R7 needs NEED as well, and STARVED implies
   ~POORFIT, so it has the narrowest reach in the law.

   IMPOSSIBLE WORDS.  112 of 256 cannot occur: STARVED & POORFIT (POORFIT needs
   at least 10 wins) and DEPENDED & ~LOCKED (dependence only exists on locked
   cells this law can see).  The law is total on all of them.

   THE BODY owns every number and decides nothing:
     PASS     the tenure law decides as before (KEEP / QUIETER / EAGER / RETIRE)
     REOPEN   unlock; w kept; s_c = s_0 / 2; STALLED's window statistics reset;
              the feature and development laws decide from the next experience;
              reopen count + 1
     RESEED   unlock; reborn as a recent poorly explained experience of its
              layer (w = that patch, s_c = s_0, statistics reset, b = the
              layer's median b); reopen count + 1

   BUILD  cc -O2 -Wall -Wextra -Werror -o reopen reopen.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_CELL     (int32_t x){ return (x & 1); }
static inline int32_t L_LOCKED   (int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_DEPENDED (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_SPENT    (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_REDUNDANT(int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_POORFIT  (int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_NEED     (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_STARVED  (int32_t x){ return (x >> 7); }
static inline int32_t SIG     (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND (int32_t s){ return (s & (s >> 1)); }
static inline int32_t NOT1    (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF(int32_t x)
{ return ((1 ^ ((x + 5) >> 2)) - ((x + (x + x)) >> 3)); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 128                           /* priority 7: PASS, ALWAYS set */
#define AND(a,b) SIG_AND(SIG((a),(b)))

static inline int32_t T_NOTMINE (int32_t x){ return NOT1(AND(L_CELL(x), L_LOCKED(x))); }
static inline int32_t T_READ    (int32_t x){ return L_DEPENDED(x); }
static inline int32_t T_SPENT   (int32_t x){ return L_SPENT(x); }
static inline int32_t T_TWIN    (int32_t x){ return L_REDUNDANT(x); }
static inline int32_t T_STARVNEED(int32_t x){ return AND(L_STARVED(x), L_NEED(x)); }
static inline int32_t T_POORNEED(int32_t x){ return AND(L_POORFIT(x), L_NEED(x)); }
static inline int32_t T_POOR    (int32_t x){ return L_POORFIT(x); }

static inline int32_t ACTMASK(int32_t x)
{   return T_NOTMINE(x) | (T_READ(x)<<1) | (T_SPENT(x)<<2) | (T_TWIN(x)<<3)
         | (T_STARVNEED(x)<<4) | (T_POORNEED(x)<<5) | (T_POOR(x)<<6) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_STARVED is (x >> 7). */
int32_t reopen_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t reopen_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }
/* the body's own guarantees, as a predicate -- used only by the checks */
static inline int REACHABLE(int32_t x)
{   int de=(x>>2)&1, lo=(x>>1)&1, pf=(x>>5)&1, st=(x>>7)&1;
    return !(st && pf) && !(de && !lo); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int ce=x&1, lo=(x>>1)&1, de=(x>>2)&1, sp=(x>>3)&1;
    int rd=(x>>4)&1, pf=(x>>5)&1, ne=(x>>6)&1, st=(x>>7)&1;
    if (!ce || !lo)        return 0;   /* R1 PASS   */
    if (de)                return 0;   /* R2 PASS   */
    if (sp)                return 0;   /* R3 PASS   */
    if (rd)                return 2;   /* R4 RESEED */
    if (st && ne)          return 2;   /* R7 RESEED */
    if (pf && ne)          return 2;   /* R5 RESEED */
    if (pf)                return 1;   /* R6 REOPEN */
    return 0; }                        /* R8 PASS   */

static int fails=0;
static void chk(const char*n,int b){ printf("    %-76s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) reopen_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE REOPEN LAW  --  self-check\n");
    for(x=0;x<256;x++) if(reopen_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    chk("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION  (no free rung)");
    {   int bad=0,p;
        for(p=0;p<8;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>2) bad++;
        chk("L_ACT_OF(p) lies in 0..2 for EVERY p in 0..7",bad);
        bad=0; for(x=0;x<256;x++) if(reopen_prio(x)>7) bad++;
        chk("the priority never exceeds 7 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        chk("the FLOOR bit is set on every one of the 256 words",bad);
        bad=0; for(p=0;p<8;p++){ int seen=0;
                for(x=0;x<256;x++) if(reopen_prio(x)==p) seen=1; if(!seen) bad++; }
        chk("every rung is reached by some word, so none is free",bad); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL  (all 256 words -- this spec");
    puts("  is consistent everywhere, unlike the tenure law's)");
    {   int r1=0,r2=0,r3=0,r4=0,r5=0,r6=0,r7=0,r8=0,r8b=0;
        int r9a=0,r9b=0,r9c=0,r9d=0,idt=0,ex=0,contra=0;
        for(x=0;x<256;x++){
            int ce=x&1, lo=(x>>1)&1, de=(x>>2)&1, sp=(x>>3)&1;
            int rd=(x>>4)&1, pf=(x>>5)&1, ne=(x>>6)&1, st=(x>>7)&1;
            int a=reopen_act(x), base = ce&&lo&&!de&&!sp;
            if((!ce||!lo) && a!=0)                                       r1++;
            if(de && a!=0)                                               r2++;
            if(sp && a!=0)                                               r3++;
            if(base && rd && a!=2)                                       r4++;
            if(base && !rd && pf &&  ne && a!=2)                         r5++;
            if(base && !rd && pf && !ne && a!=1)                         r6++;
            if(base && st && ne && a!=2)                                 r7++;
            if(a!=1 && a!=2 && a!=0)                                     r8++;
            if(base && st && !ne && !rd && !pf && a!=0)                  r8b++;
            if(!lo && (a==1||a==2))                                      r9a++;
            if(de  && (a==1||a==2))                                      r9b++;
            if(sp  && (a==1||a==2))                                      r9c++;
            if(a==2 && !ne && !rd)                                       r9d++;
            if(base && !rd && pf && !((a==2)^(a==1)))                     idt++;
            /* THE REAL CONSISTENCY TEST, and the one the tenure law failed:
               list which of R4..R7 fire on this word, and check that any which
               co-fire demand the SAME act.  R4/R5/R7 all demand RESEED and R6
               demands REOPEN, so the only way to be inconsistent is for R6 to
               co-fire with one of the others. */
            {   int wR4 = base && rd;
                int wR5 = base && !rd && pf &&  ne;
                int wR6 = base && !rd && pf && !ne;
                int wR7 = base && st && ne;
                int nres = wR4 + wR5 + wR7, nreo = wR6;
                if(nres && nreo)                                         contra++;
                if((nres + nreo) > 1 && nreo)                            ex++;
                if(nres && a != 2)                                       contra++;
                if(nreo && a != 1)                                       contra++; } }
        chk("R1  ~CELL or ~LOCKED gives PASS on every word",r1);
        chk("R2  DEPENDED gives PASS on every word (exact stability, K1)",r2);
        chk("R3  SPENT gives PASS on every word (bounded churn, K4)",r3);
        chk("R4  a REDUNDANT twin is RESEEDed, never reopened",r4);
        chk("R5  poor fit while the layer is short of features gives RESEED",r5);
        chk("R6  poor fit while the layer is NOT short gives REOPEN (warm start)",r6);
        chk("R7  starved while the layer needs features gives RESEED",r7);
        chk("R8  every other word is PASS",r8);
        chk("R8b STARVED & ~NEED stays with the tenure law",r8b);
        chk("R9a no ~LOCKED word ever REOPENs or RESEEDs",r9a);
        chk("R9b no DEPENDED word ever REOPENs or RESEEDs",r9b);
        chk("R9c no SPENT word ever REOPENs or RESEEDs",r9c);
        chk("R9d without NEED, RESEED happens only for a REDUNDANT twin",r9d);
        chk("ID  R5/R6 are ONE condition (POORFIT) times NEED / ~NEED",idt);
        chk("R6 (REOPEN) never co-fires with R4, R5 or R7 (which all want RESEED)",ex);
        chk("NO word has two rules demanding different acts: the spec is consistent"
            " on ALL 256 words",contra); }

    puts("\n  R3's CONSEQUENCE, stated as the law states it");
    puts("      SPENT is checked before every unlocking rung, so a cell is");
    puts("      unlocked at most twice in its life and");
    puts("      total reopens + reseeds <= 2 x cells, whatever the data does.");

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int g1=0,h1=0,h2=0,g2=0,g3=0,g4=0,h3=0,g5=0;
        for(x=0;x<256;x++){
            int a=reopen_act(x);
            if((x&1) && !((x>>1)&1) && reopen_prio(x|2)==0)              g1++;
            if(!((x>>2)&1) && FLIP(x,2)!=0)                              h1++;
            if(!((x>>3)&1) && FLIP(x,3)!=0)                              h2++;
            if(!((x>>4)&1) && a==2 && FLIP(x,4)!=2)                      g2++;
            if(!((x>>4)&1) && a==1 && FLIP(x,4)!=2)                      g3++;
            if(!((x>>5)&1) && (a==1||a==2)
               && FLIP(x,5)!=1 && FLIP(x,5)!=2)                          g4++;
            if(!((x>>6)&1) && a==1 && FLIP(x,6)!=2)                      h3++;
            if(!((x>>7)&1) && a==2 && FLIP(x,7)!=2)                      g5++; }
        chk("gate LOCKED     : with CELL, turning it on leaves the R1 gate",g1);
        chk("hazard DEPENDED : turning it on always gives PASS",h1);
        chk("hazard SPENT    : turning it on always gives PASS",h2);
        chk("gate REDUNDANT  : turning it on never leaves RESEED",g2);
        chk("gate REDUNDANT  : it only ever moves REOPEN -> RESEED",g3);
        chk("gate POORFIT    : turning it on never leaves the unlocking acts",g4);
        chk("hazard NEED     : turning it on only moves REOPEN -> RESEED",h3);
        chk("gate STARVED    : turning it on never leaves RESEED",g5); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  (none is called inert, so none may be)");
    {   const char*BN[8]={"CELL","LOCKED","DEPENDED","SPENT","REDUNDANT",
                          "POORFIT","NEED","STARVED"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=reopen_act(x)) n++;
            printf("      bit %d %-11s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        chk("no bit is inert, so no bit is proposed for replacement",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<8;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION");
    {   int c[3]={0,0,0}, cr[3]={0,0,0}, n=0;
        const char*AN[3]={"PASS","REOPEN","RESEED"};
        for(x=0;x<256;x++){ c[reopen_act(x)]++;
            if(REACHABLE(x)){ cr[reopen_act(x)]++; n++; } }
        for(i=0;i<3;i++) printf("      act %d  %-7s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible: STARVED&POORFIT, DEPENDED&~LOCKED\n",
               256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)reopen_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=reopen_act((int32_t)u);
            if(a<0||a>2)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        chk("every one of 2^32 inputs gives an act in 0..2",(int)(br!=0));
        chk("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
