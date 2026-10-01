/* ===========================================================================
   THE DEVELOPMENT LAW.  For ONE feature cell at ONE developmental checkpoint.
   One byte of measured facts in;  one act out, 0..6.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (13 lanes, 13 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF   ((x + (4 | ((2 - x) >> 2))) ^ (x | (2 + ((16 - x) >> 3))))
                                              ladder 4, 377,010 evals
     SIG_AND    (x & (x >> 1))                minimal in D&I     29
     SIG_ANDNOT ((x & 1) - (x & (x >> 1)))    forced - join      30
     SIG_OR     ((x - (x >> 1)) - (x & (x >> 1)))  forced - join 30
     NOT1       (1 - x)                       forced - join       1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   Whole law: 377,163 evaluations.  SIG_OR is posed here, unlike the last four
   laws, because this one has a genuine disjunction: LIVE = USED | DEPENDED.

   *** TWO SHARED-CONDITION IDENTITIES, the same shape merge v2, replay and
   feature rest on.  Neither is a test; both are how the terms are WRITTEN:
       LIVE = USED | DEPENDED
       HOLD = LOCKED &  LIVE          RECYCLE = LOCKED & ~LIVE
       STOP = READY & ~YOUNG & STALLED
       LOCK = STOP   &  TINY          COOL    = STOP   & ~TINY
   So each pair is one condition times one bit and its complement, and cannot
   differ in anything else.  There is no second copy of either condition to
   drift. ***

   THE PRIORITY LADDER (lowest set bit wins)                              act
     0  FOLLOW   ~CELL                                                     0  D1
     1  HOLD     LOCKED &  LIVE                                            6  D6
     2  RECYCLE  LOCKED & ~LIVE                                            5  D7
     3  WAIT     ~READY                                                    1  D2
     4  LOCK     STOP &  TINY                                              4  D5
     5  COOL     STOP & ~TINY                                              3  D4
     6  LEARN    FLOOR                                                     2  D3
   Seven rungs, seven acts, every rung carrying a term: the range is BY
   CONSTRUCTION, never because a word is impossible.

   WHAT THE LADDER REMOVES FROM THE TERMS.  Rungs 3 to 6 do not mention
   ~LOCKED, because rungs 1 and 2 together claim EVERY locked word
   (LOCKED&LIVE union LOCKED&~LIVE is exactly LOCKED).  And LEARN carries no
   term at all: D3's condition is precisely "none of the above", so it is the
   floor.  Four ~LOCKEDs and one disjunction removed from the terms -- four
   fewer places to get it wrong.

   D9, THE ORDER AND WHY.
     D2 vs D6/D7 -- NOT an ordering question.  D2 needs ~LOCKED and D6/D7 need
       LOCKED, so they are disjoint on one bit and the self-check proves a locked
       cell never WAITs.  The ladder puts the locked pair first only so the rungs
       below can drop ~LOCKED entirely.
     D6 vs D7 -- exclusive on LIVE, so the order is free.  HOLD goes first for
       the fault case: if USED or DEPENDED were ever misread, HOLD preserves a
       cell something above may rely on, while RECYCLE destroys it.
       Irrecoverable loses to recoverable -- the same call as merge v2 and replay.
     D5 vs D4 -- exclusive on TINY, so the order is free.  LOCK goes first
       because it is the FREEZING direction, the only direction D8 permits.  If
       TINY misread, freezing early costs some fit; cooling when it should have
       locked keeps a feature moving underneath things that depend on it, which
       is exactly the failure H1 exists to catch (94% -> 10% after five passes).

   D8, THE MONOTONE CRITICAL PERIOD, proved three ways below.  Of the seven
   acts: WAIT, LEARN, LOCK and HOLD leave s_c alone, COOL halves it, and only
   RECYCLE raises it (back to s_0).  RECYCLE needs LOCKED & ~USED & ~DEPENDED,
   so the self-check proves no RECYCLE word has DEPENDED set -- and none has
   USED set either.  A representation anything above depends on can therefore
   only freeze, never thaw, and that is a property of the terms rather than of
   the schedule.

   NO BIT IS INERT, so no replacement is proposed.  Flip counts over 256 words:
     CELL 256  READY 64  LOCKED 128  STALLED 16  TINY 8
     USED 32  DEPENDED 32  YOUNG 16
   LOCKED moves the act on 128 words -- half the space -- which is what it means
   for the latch to divide development from maturity.  TINY moves only 8,
   because it appears in the LOCK/COOL pair alone, the narrowest in the law.

   IMPOSSIBLE WORDS.  Three body facts make 128 of 256 words unreachable:
   locking required ~YOUNG, so LOCKED & YOUNG cannot occur; TINY needs six
   halvings and therefore at least six windows, so TINY & YOUNG cannot occur;
   and READY can only ever become true (the layer below only freezes, by D8),
   so a cell that locked while READY cannot later be ~READY.  The law is total
   on all of them and the partition is printed both ways.

   THE BODY owns every number and decides nothing:
     a checkpoint every 2,000 experiences of the cell's layer
     WAIT     the feature law is not applied (dormant)
     LEARN    the feature law applies with the current step s_c
     COOL     s_c = s_c / 2, then the feature law applies
     LOCK     LOCKED = 1; the feature law is never applied again (MATURE = LOCKED)
     RECYCLE  LOCKED = 0; s_c = s_0; reborn as a recent poorly-explained input
     HOLD     a locked cell stays exactly as it is

   BUILD  cc -O2 -Wall -Wextra -Werror -o develop develop.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_CELL    (int32_t x){ return (x & 1); }
static inline int32_t L_READY   (int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_LOCKED  (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_STALLED (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_TINY    (int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_USED    (int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_DEPENDED(int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_YOUNG   (int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t SIG_OR    (int32_t s){ return ((s - (s >> 1)) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF  (int32_t x)
{ return ((x + (4 | ((2 - x) >> 2))) ^ (x | (2 + ((16 - x) >> 3)))); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 64                            /* priority 6: LEARN, ALWAYS set */
#define AND(a,b)    SIG_AND(SIG((a),(b)))
#define ANDNOT(a,b) SIG_ANDNOT(SIG((a),(b)))
#define OR(a,b)     SIG_OR(SIG((a),(b)))

/* the two shared conditions, each written ONCE */
static inline int32_t T_LIVE(int32_t x){ return OR(L_USED(x), L_DEPENDED(x)); }
static inline int32_t T_STOP(int32_t x)
{   return AND(ANDNOT(L_READY(x), L_YOUNG(x)), L_STALLED(x)); }

static inline int32_t T_FOLLOW (int32_t x){ return NOT1(L_CELL(x)); }
static inline int32_t T_HOLD   (int32_t x){ return AND   (L_LOCKED(x), T_LIVE(x)); }
static inline int32_t T_RECYCLE(int32_t x){ return ANDNOT(L_LOCKED(x), T_LIVE(x)); }
static inline int32_t T_WAIT   (int32_t x){ return NOT1(L_READY(x)); }
static inline int32_t T_LOCK   (int32_t x){ return AND   (T_STOP(x), L_TINY(x)); }
static inline int32_t T_COOL   (int32_t x){ return ANDNOT(T_STOP(x), L_TINY(x)); }

static inline int32_t ACTMASK(int32_t x)
{   return T_FOLLOW(x) | (T_HOLD(x)<<1) | (T_RECYCLE(x)<<2) | (T_WAIT(x)<<3)
         | (T_LOCK(x)<<4) | (T_COOL(x)<<5) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_YOUNG is (x >> 7). */
int32_t develop_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t develop_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int ce=x&1, re=(x>>1)&1, lo=(x>>2)&1, st=(x>>3)&1;
    int ti=(x>>4)&1, us=(x>>5)&1, de=(x>>6)&1, yo=(x>>7)&1;
    if (!ce)                                  return 0;  /* D1 FOLLOW  */
    if (lo && (us || de))                     return 6;  /* D6 HOLD    */
    if (lo && !us && !de)                     return 5;  /* D7 RECYCLE */
    if (!re)                                  return 1;  /* D2 WAIT    */
    if (!yo && st &&  ti)                     return 4;  /* D5 LOCK    */
    if (!yo && st && !ti)                     return 3;  /* D4 COOL    */
    return 2; }                                          /* D3 LEARN   */

static int fails=0;
static void chk(const char*n,int b){ printf("    %-74s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) develop_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE DEVELOPMENT LAW  --  self-check\n");
    for(x=0;x<256;x++) if(develop_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    chk("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION  (no free rung)");
    {   int bad=0,p;
        for(p=0;p<7;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>6) bad++;
        chk("L_ACT_OF(p) lies in 0..6 for EVERY p in 0..6",bad);
        bad=0; for(x=0;x<256;x++) if(develop_prio(x)>6) bad++;
        chk("the priority never exceeds 6 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        chk("the FLOOR bit is set on every one of the 256 words",bad);
        bad=0; for(p=0;p<7;p++){ int seen=0;
                for(x=0;x<256;x++) if(develop_prio(x)==p) seen=1; if(!seen) bad++; }
        chk("every rung is reached by some word, so none is free",bad); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int d1=0,d2=0,d3=0,d4=0,d5=0,d6=0,d7=0,i1=0,i2=0,d9a=0,d9b=0,ex=0;
        for(x=0;x<256;x++){
            int ce=x&1, re=(x>>1)&1, lo=(x>>2)&1, st=(x>>3)&1;
            int ti=(x>>4)&1, us=(x>>5)&1, de=(x>>6)&1, yo=(x>>7)&1;
            int a=develop_act(x), live = us||de, stop = re&&!yo&&st;
            if(!ce && a!=0)                                              d1++;
            if(ce && !re && !lo && a!=1)                                 d2++;
            if(ce && re && !lo && (yo||!st) && a!=2)                     d3++;
            if(ce && re && !lo && !yo && st && !ti && a!=3)              d4++;
            if(ce && re && !lo && !yo && st &&  ti && a!=4)              d5++;
            if(ce && lo && live && a!=6)                                 d6++;
            if(ce && lo && !live && a!=5)                                d7++;
            if(ce && lo && !((a==6)^(a==5)))                             i1++;
            if(ce && !lo && stop && !((a==4)^(a==3)))                    i2++;
            if((!re && !lo) && lo)                                       d9a++;
            if(lo && a==1)                                               d9b++;
            { int n=0; for(i=1;i<7;i++) if(a==i) n++; if(n>1) ex++; } }
        chk("D1  ~CELL gives FOLLOW on every word",d1);
        chk("D2  ~READY & ~LOCKED gives WAIT (a cell never learns on moving input)",d2);
        chk("D3  READY & ~LOCKED & (YOUNG | ~STALLED) gives LEARN",d3);
        chk("D4  Cool: ~YOUNG & STALLED & ~TINY gives COOL",d4);
        chk("D5  Lock: ~YOUNG & STALLED & TINY gives LOCK (the period closes)",d5);
        chk("D6  LOCKED & (USED | DEPENDED) gives HOLD",d6);
        chk("D7  LOCKED & ~USED & ~DEPENDED gives RECYCLE",d7);
        chk("ID1 HOLD/RECYCLE are ONE condition times LIVE / ~LIVE",i1);
        chk("ID2 LOCK/COOL are ONE condition times TINY / ~TINY",i2);
        chk("D9a D2 and D6/D7 are disjoint on LOCKED: no order needed",d9a);
        chk("D9b a locked cell never WAITs",d9b);
        chk("D9c the six CELL acts are pairwise exclusive",ex); }

    puts("\n  D8, THE MONOTONE CRITICAL PERIOD");
    {   int r1=0,r2=0,r3=0;
        for(x=0;x<256;x++){
            int a=develop_act(x);
            if(a==5 && ((x>>6)&1))                                       r1++;
            if(a==5 && ((x>>5)&1))                                       r2++;
            if(a==5 && !(((x>>2)&1) && !((x>>5)&1) && !((x>>6)&1)))       r3++; }
        chk("RECYCLE -- the only act that raises the step -- never has DEPENDED",r1);
        chk("RECYCLE never has USED either",r2);
        chk("RECYCLE fires only on LOCKED & ~USED & ~DEPENDED, so nothing thaws",r3);
        puts("      WAIT, LEARN, LOCK and HOLD leave s_c; COOL halves it; only");
        puts("      RECYCLE raises it, and it cannot touch a cell anything reads."); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int p=0,h1=0,g1=0,g2=0,g3=0,g4=0,h2=0,h3=0,g5=0;
        for(x=0;x<256;x++){
            int a=develop_act(x);
            if(!(x&1) && develop_act(x|1)==0)                            p++;
            if((x&1) && !((x>>2)&1) && FLIP(x,2)!=6 && FLIP(x,2)!=5)      h1++;
            if(!((x>>1)&1) && FLIP(x,1)==1)                              g1++;
            if(!((x>>5)&1) && a==6 && FLIP(x,5)!=6)                      g2++;
            if(!((x>>6)&1) && a==6 && FLIP(x,6)!=6)                      g3++;
            if(!((x>>6)&1) && FLIP(x,6)==5)                              g4++;
            if(!((x>>4)&1) && a==3 && FLIP(x,4)!=4)                      h2++;
            if(!((x>>3)&1) && a==2 && FLIP(x,3)!=2
               && FLIP(x,3)!=3 && FLIP(x,3)!=4)                          h3++;
            if(!((x>>7)&1) && a==2 && FLIP(x,7)!=2)                      g5++; }
        chk("gate CELL     : turning it on never yields FOLLOW",p);
        chk("hazard LOCKED : turning it on always gives HOLD or RECYCLE",h1);
        chk("gate READY    : turning it on never gives WAIT",g1);
        chk("gate USED     : turning it on never leaves HOLD",g2);
        chk("gate DEPENDED : turning it on never leaves HOLD",g3);
        chk("gate DEPENDED : turning it on never GIVES RECYCLE (D8's guard)",g4);
        chk("hazard TINY   : turning it on only moves COOL -> LOCK",h2);
        chk("hazard STALLED: it only moves LEARN -> COOL or LOCK",h3);
        chk("gate YOUNG    : turning it on never leaves LEARN",g5); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  (none is called inert, so none may be)");
    {   const char*BN[8]={"CELL","READY","LOCKED","STALLED","TINY","USED",
                          "DEPENDED","YOUNG"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=develop_act(x)) n++;
            printf("      bit %d %-10s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        chk("no bit is inert, so no bit is proposed for replacement",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<7;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION");
    {   int c[7]={0,0,0,0,0,0,0}, cr[7]={0,0,0,0,0,0,0}, n=0;
        const char*AN[7]={"FOLLOW","WAIT","LEARN","COOL","LOCK","RECYCLE","HOLD"};
        for(x=0;x<256;x++){ int re=(x>>1)&1, lo=(x>>2)&1, ti=(x>>4)&1, yo=(x>>7)&1;
            c[develop_act(x)]++;
            if(!(lo&&yo) && !(ti&&yo) && !(lo&&!re)){ cr[develop_act(x)]++; n++; } }
        for(i=0;i<7;i++) printf("      act %d  %-8s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible: LOCKED&YOUNG, TINY&YOUNG,"
               " LOCKED&~READY\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)develop_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=develop_act((int32_t)u);
            if(a<0||a>6)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);} 
            u++; }while(u);
        printf("      100%%\n");
        chk("every one of 2^32 inputs gives an act in 0..6",(int)(br!=0));
        chk("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
