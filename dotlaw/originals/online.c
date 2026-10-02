/* ===========================================================================
   THE ONLINE LAW.  For ONE feature-cell SLOT at ONE checkpoint.
   One byte of measured facts in;  one act out, 0..4.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (12 lanes, 12 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF   (((x & (x + 2)) >> 2) + ((x + x) & (x - (x >> 1))))
                                        ladder 4, 2,378,804 evals
     SIG_AND    (x & (x >> 1))              minimal in D&I     29
     SIG_ANDNOT ((x & 1) - (x & (x >> 1)))  forced - join      30
     NOT1       (1 - x)                     forced - join       1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   Whole law: 2,378,927 evaluations -- THE MOST EXPENSIVE LANE IN THE WHOLE
   FAMILY OF LAWS, past the feature law's 969,201.  Eight rows mapping to five
   acts with four of them collapsing onto PASS is the hardest permutation posed
   so far.  No disjunction appears in any term, so SIG_OR was never posed.

   THE PRIORITY LADDER (lowest set bit wins)                              act
     0  PASS   ~SLOT                                                       0  N1
     1  PASS   READ                                                        0  N2
     2  PASS   LOCKED                                                      0  N3
     3  FORK   ~BORN & NEXT & DRIFT                                        2  N4
     4  GROW   ~BORN & NEXT & NOVEL                                        1  N5
     5  PRUNE  BORN & STARVED                                              3  N7
     6  PASS   BORN                                                        0  N8
     7  EMPTY  FLOOR                                                       4  N6
   EIGHT RUNGS, FIVE ACTS.  PASS takes four of them.  EMPTY IS THE FLOOR, which
   makes N6 free: a free slot that nothing needs does nothing, because nothing
   above the floor claimed it.  Every rung carries a term, so the range holds BY
   CONSTRUCTION.

   *** ~BORN IS WRITTEN INTO RUNGS 3 AND 4 ON PURPOSE.  The body guarantees NEXT
   implies ~BORN, so it could have been omitted -- but then N4 and N5 would hold
   only on reachable words, and on the impossible BORN & NEXT words the law would
   FORK or GROW a slot that already holds a cell.  Two conjuncts buy N4 and N5
   holding over ALL 256 words.  Same call as the feature law's ~RIVAL, and the
   opposite of what the tenure law could do, where no term could remove the
   dependency because the rules themselves disagreed. ***

   RUNGS 5 AND 6 DROP ~LOCKED AND ~READ, which N7 and N8 both require: rungs 1
   and 2 have already claimed every READ and every LOCKED word.  Rung 4 drops
   ~DRIFT, which N5 requires: rung 3 took those.  Five conjuncts removed.

   N10, THE ORDER AND WHY.
     N2 OVER EVERYTHING THAT CHANGES A SLOT, at rung 1 directly under the gate.
       This is the whole law: a read cell is never pruned, overwritten or moved.
       K1 is then a property of the ladder, not of the schedule, and the
       self-check proves no READ word reaches FORK, GROW or PRUNE.
     N3 NEXT, at rung 2: a locked cell is the tenure law's business, handed
       straight back.
     FORK OVER GROW, rungs 3 and 4.  Exclusive as the spec writes them (N5
       carries ~DRIFT), so the order cannot change an act -- and putting FORK
       first lets N5 drop that conjunct.  It is also right on meaning: a feature
       that has DRIFTED already encodes something the new data contains, so it
       is a better starting point than a raw patch, which starts from nothing.
     N7 vs N8 -- a shared condition (BORN & ~LOCKED & ~READ) times STARVED and
       ~STARVED: the same identity merge v2, replay, feature, development,
       tenure and reopen rest on.  PRUNE first, so the PASS rung needs no
       ~STARVED.

   CONSISTENCY, CHECKED THE WAY THE TENURE LAW FAILED IT.  For every word the
   self-check lists every act the RULES demand and verifies they agree.  32 of
   256 words have two rules wanting different acts, and EVERY ONE IS
   UNREACHABLE; on the reachable words the spec is total and consistent, and the
   law obeys every applicable rule.  The one residual gap is N6, which is
   written without ~LOCKED, so on the impossible LOCKED & ~BORN words it asks
   for EMPTY while rung 2 gives PASS -- and the check proves the disagreement is
   confined to exactly those words.

   WHY SO LITTLE HAPPENS, WHICH IS THE POINT.  GROW is 2 of 256 words (1
   reachable), FORK 4 (2), PRUNE 8 (4).  PASS is 232 of 256.  K4 asks that more
   passes of OLD data give zero GROW and zero FORK, and that is structural here:
   both need NEXT, and NEXT needs DRIFT or NOVEL, and both of those are
   statistical tests against the frozen moment which stay off when nothing is
   new.  A law that created more readily would fail K4.

   NO BIT IS INERT.  Flip counts over all 256 words:
     SLOT 48  BORN 32  LOCKED 48  READ 48  NEXT 12  DRIFT 8  NOVEL 4  STARVED 16
   SLOT, LOCKED and READ each move 48 -- the three guards, each an independent
   way of saying "not this law's business".  NOVEL moves only 4 because GROW
   needs NEXT and ~DRIFT as well, the narrowest reach in the law.

   IMPOSSIBLE WORDS.  176 of 256 cannot occur: READ, LOCKED and STARVED each
   imply BORN, and NEXT implies ~BORN.  The law is total on all of them.

   THE BODY owns every number and decides nothing:
     PASS   the development and tenure laws decide as before
     GROW   born as the most recent poorly explained experience (w = that patch,
            s_c = s_0, b = the layer's median b, statistics reset)
     FORK   a copy of the most-drifted read cell not yet forked (w and b copied,
            s_c = s_0 / 2, statistics reset); the PARENT IS NOT TOUCHED and is
            marked forked, so each read cell is forked at most once
     PRUNE  the cell is removed and the slot is free again
     EMPTY  the slot stays free; nothing happens
   At most one new cell per layer per checkpoint (the lowest free slot is NEXT).

   BUILD  cc -O2 -Wall -Wextra -Werror -o online online.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_SLOT   (int32_t x){ return (x & 1); }
static inline int32_t L_BORN   (int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_LOCKED (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_READ   (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_NEXT   (int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_DRIFT  (int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_NOVEL  (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_STARVED(int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF  (int32_t x)
{ return (((x & (x + 2)) >> 2) + ((x + x) & (x - (x >> 1)))); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 128                           /* priority 7: EMPTY, ALWAYS set */
#define AND(a,b)    SIG_AND(SIG((a),(b)))
#define ANDNOT(a,b) SIG_ANDNOT(SIG((a),(b)))

static inline int32_t T_NOTSLOT(int32_t x){ return NOT1(L_SLOT(x)); }
static inline int32_t T_READ   (int32_t x){ return L_READ(x); }
static inline int32_t T_LOCKED (int32_t x){ return L_LOCKED(x); }
static inline int32_t T_FORK   (int32_t x)
{   return ANDNOT(AND(L_NEXT(x), L_DRIFT(x)), L_BORN(x)); }
static inline int32_t T_GROW   (int32_t x)
{   return ANDNOT(AND(L_NEXT(x), L_NOVEL(x)), L_BORN(x)); }
static inline int32_t T_PRUNE  (int32_t x){ return AND(L_BORN(x), L_STARVED(x)); }
static inline int32_t T_BORN   (int32_t x){ return L_BORN(x); }

static inline int32_t ACTMASK(int32_t x)
{   return T_NOTSLOT(x) | (T_READ(x)<<1) | (T_LOCKED(x)<<2) | (T_FORK(x)<<3)
         | (T_GROW(x)<<4) | (T_PRUNE(x)<<5) | (T_BORN(x)<<6) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_STARVED is (x >> 7). */
int32_t online_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t online_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }
/* the body's own guarantees, as a predicate -- used only by the checks */
static inline int REACHABLE(int32_t x)
{   int bo=(x>>1)&1, lo=(x>>2)&1, rd=(x>>3)&1, nx=(x>>4)&1, sv=(x>>7)&1;
    return !(rd && !bo) && !(lo && !bo) && !(nx && bo) && !(sv && !bo); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int sl=x&1, bo=(x>>1)&1, lo=(x>>2)&1, rd=(x>>3)&1;
    int nx=(x>>4)&1, dr=(x>>5)&1, nv=(x>>6)&1, sv=(x>>7)&1;
    if (!sl)                        return 0;  /* N1 PASS  */
    if (rd)                         return 0;  /* N2 PASS  */
    if (lo)                         return 0;  /* N3 PASS  */
    if (!bo && nx && dr)            return 2;  /* N4 FORK  */
    if (!bo && nx && nv)            return 1;  /* N5 GROW  */
    if (bo && sv)                   return 3;  /* N7 PRUNE */
    if (bo)                         return 0;  /* N8 PASS  */
    return 4; }                                /* N6 EMPTY */

/* every act the RULES demand on this word, as a bitset.  PASS is act 0, so this
   is built explicitly -- a filter() on truthiness would silently drop it. */
static int demands(int32_t x)
{   int sl=x&1, bo=(x>>1)&1, lo=(x>>2)&1, rd=(x>>3)&1;
    int nx=(x>>4)&1, dr=(x>>5)&1, nv=(x>>6)&1, sv=(x>>7)&1;
    int d=0;
    if (!sl)                                            d |= 1<<0;   /* N1 */
    if (rd)                                             d |= 1<<0;   /* N2 */
    if (bo && lo)                                       d |= 1<<0;   /* N3 */
    if (!sl) return d;        /* N4..N8 are scoped to SLOT by the N1 gate */
    if (!bo && nx && dr)                                d |= 1<<2;   /* N4 */
    if (!bo && nx && nv && !dr)                         d |= 1<<1;   /* N5 */
    if (!bo && !(nx && (dr || nv)))                     d |= 1<<4;   /* N6 */
    if (bo && !lo && !rd &&  sv)                        d |= 1<<3;   /* N7 */
    if (bo && !lo && !rd && !sv)                        d |= 1<<0;   /* N8 */
    return d; }
static int popc(int v){ int n=0; while(v){ n+=v&1; v>>=1; } return n; }

static int fails=0;
static void chk(const char*n,int b){ printf("    %-76s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) online_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE ONLINE LAW  --  self-check\n");
    for(x=0;x<256;x++) if(online_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    chk("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION  (no free rung)");
    {   int bad=0,p;
        for(p=0;p<8;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>4) bad++;
        chk("L_ACT_OF(p) lies in 0..4 for EVERY p in 0..7",bad);
        bad=0; for(x=0;x<256;x++) if(online_prio(x)>7) bad++;
        chk("the priority never exceeds 7 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        chk("the FLOOR bit is set on every one of the 256 words",bad);
        bad=0; for(p=0;p<8;p++){ int seen=0;
                for(x=0;x<256;x++) if(online_prio(x)==p) seen=1; if(!seen) bad++; }
        chk("every rung is reached by some word, so none is free",bad); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int n1=0,n2=0,n3=0,n4=0,n5=0,n6=0,n7=0,n8=0;
        int n9a=0,n9b=0,n9c=0,n9d=0,n9e=0,idt=0;
        for(x=0;x<256;x++){
            int sl=x&1, bo=(x>>1)&1, lo=(x>>2)&1, rd=(x>>3)&1;
            int nx=(x>>4)&1, dr=(x>>5)&1, nv=(x>>6)&1, sv=(x>>7)&1;
            int a=online_act(x);
            if(!sl && a!=0)                                              n1++;
            if(rd && a!=0)                                               n2++;
            if(sl && bo && lo && a!=0)                                    n3++;
            if(sl && !bo && nx && dr && !rd && !lo && a!=2)               n4++;
            if(sl && !bo && nx && nv && !dr && !rd && !lo && a!=1)        n5++;
            if(sl && !bo && !(nx&&(dr||nv)) && !rd && !lo && a!=4)        n6++;
            if(sl && bo && !lo && !rd &&  sv && a!=3)                     n7++;
            if(sl && bo && !lo && !rd && !sv && a!=0)                     n8++;
            if(rd && (a==1||a==2||a==3))                                  n9a++;
            if(lo && (a==1||a==2||a==3))                                  n9b++;
            if((a==1||a==2) && !(!bo && nx))                              n9c++;
            if(a==3 && !bo)                                               n9d++;
            if((a==1||a==2) && !(dr||nv))                                 n9e++;
            if(sl && bo && !lo && !rd && !((a==3)^(a==0)))                 idt++; }
        chk("N1  ~SLOT gives PASS on every word",n1);
        chk("N2  READ gives PASS on every word (exact stability, K1)",n2);
        chk("N3  BORN & LOCKED gives PASS (the tenure law decides)",n3);
        chk("N4  ~BORN & NEXT & DRIFT gives FORK (the parent is untouched)",n4);
        chk("N5  ~BORN & NEXT & NOVEL & ~DRIFT gives GROW",n5);
        chk("N6  a free slot nothing needs is EMPTY (the floor)",n6);
        chk("N7  BORN & ~LOCKED & ~READ & STARVED gives PRUNE",n7);
        chk("N8  BORN & ~LOCKED & ~READ & ~STARVED gives PASS (it learns)",n8);
        chk("N9a no READ word gives GROW, FORK or PRUNE",n9a);
        chk("N9b no LOCKED word gives GROW, FORK or PRUNE",n9b);
        chk("N9c GROW and FORK happen only on ~BORN & NEXT",n9c);
        chk("N9d PRUNE happens only on BORN",n9d);
        chk("N9e nothing is CREATED without DRIFT or NOVEL (K4: quiet when old)",n9e);
        chk("ID  N7/N8 are ONE condition times STARVED / ~STARVED",idt); }

    puts("\n  CONSISTENCY, checked the way the tenure law failed it");
    {   int conf=0,confR=0,disob=0,outside=0;
        for(x=0;x<256;x++){
            int d=demands(x);
            if(popc(d)>1){ conf++; if(REACHABLE(x)) confR++; }
            if(d && !(d & (1<<online_act(x)))){ disob++;
                if(!(((x>>2)&1) && !((x>>1)&1))) outside++; } }
        printf("      words with two rules wanting different acts: %d of 256\n",conf);
        chk("EVERY conflicting word is UNREACHABLE: the spec is consistent on"
            " real inputs",confR);
        chk("on the reachable words the law obeys every applicable rule",
            (int)(disob && outside));
        chk("the only disobedience is N6 on the impossible LOCKED & ~BORN words",
            outside); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int h1=0,h2=0,h3=0,g1=0,g2=0,g3=0,g4=0,g5=0;
        for(x=0;x<256;x++){
            int a=online_act(x);
            if(!((x>>3)&1) && FLIP(x,3)!=0)                              h1++;
            if(!((x>>2)&1) && FLIP(x,2)!=0)                              h2++;
            if(!((x>>1)&1) && (a==1||a==2||a==4)
               && (FLIP(x,1)==1||FLIP(x,1)==2||FLIP(x,1)==4))             h3++;
            if(!((x>>4)&1) && (a==1||a==2)
               && FLIP(x,4)!=1 && FLIP(x,4)!=2)                          g1++;
            if(!((x>>5)&1) && a==2 && FLIP(x,5)!=2)                      g2++;
            if(!((x>>5)&1) && (a==1||a==4)
               && FLIP(x,5)!=2 && FLIP(x,5)!=1 && FLIP(x,5)!=4)           g3++;
            if(!((x>>6)&1) && a==1 && FLIP(x,6)!=1)                      g4++;
            if(!((x>>7)&1) && a==3 && FLIP(x,7)!=3)                      g5++; }
        chk("hazard READ  : turning it on always gives PASS",h1);
        chk("hazard LOCKED: turning it on always gives PASS",h2);
        chk("hazard BORN  : turning it on never leaves a free-slot act",h3);
        chk("gate NEXT    : turning it on never leaves FORK or GROW",g1);
        chk("gate DRIFT   : turning it on never leaves FORK",g2);
        chk("gate DRIFT   : it only moves GROW or EMPTY toward FORK",g3);
        chk("gate NOVEL   : turning it on never leaves GROW",g4);
        chk("gate STARVED : turning it on never leaves PRUNE",g5); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  (none is called inert, so none may be)");
    {   const char*BN[8]={"SLOT","BORN","LOCKED","READ","NEXT","DRIFT","NOVEL","STARVED"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=online_act(x)) n++;
            printf("      bit %d %-10s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        chk("no bit is inert, so no bit is proposed for replacement",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<8;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION");
    {   int c[5]={0,0,0,0,0}, cr[5]={0,0,0,0,0}, n=0;
        const char*AN[5]={"PASS","GROW","FORK","PRUNE","EMPTY"};
        for(x=0;x<256;x++){ c[online_act(x)]++;
            if(REACHABLE(x)){ cr[online_act(x)]++; n++; } }
        for(i=0;i<5;i++) printf("      act %d  %-6s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible: READ/LOCKED/STARVED imply BORN,"
               " NEXT implies ~BORN\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)online_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=online_act((int32_t)u);
            if(a<0||a>4)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        chk("every one of 2^32 inputs gives an act in 0..4",(int)(br!=0));
        chk("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
