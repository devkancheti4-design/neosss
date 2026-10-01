/* ===========================================================================
   THE FEATURE LAW.  For ONE cell at ONE replayed experience.
   One byte of measured facts in;  one act out, 0..6.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (12 lanes, 12 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF   ((3 ^ ((x | (x + 1)) >> 1)) ^ (4 - ((x | (5 - x)) >> 2)))
                                              ladder 4, 969,201 evals
     SIG_AND    (x & (x >> 1))                minimal in D&I     29
     SIG_ANDNOT ((x & 1) - (x & (x >> 1)))    forced - join      30
     NOT1       (1 - x)                       forced - join       1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   Whole law: 969,324 evaluations.  The permutation is EIGHT rows and not
   monotone, which makes it the most expensive lane in this family of laws --
   the other eight permutations cost 526 to 90,097.  Eight rows is the price of
   seven acts plus REST appearing twice.  No disjunction appears in any term, so
   SIG_OR was never posed.

   THE PRIORITY LADDER (lowest set bit wins)                              act
     0  FOLLOW   ~FEATURE                                                  0  F1
     1  REST     MATURE                                                    1  F2
     2  REBIRTH  NEXTBORN & UNEXPLAINED & ~WINNER                          6  F6
     3  QUIET    WINNER & ~RIVAL & BUSY                                    4  F4
     4  GROW     WINNER & ~RIVAL & ~BUSY                                   2  F3
     5  INHIBIT  RIVAL                                                     3  F5
     6  EAGER    IDLE & ~WINNER & ~RIVAL                                   5  F7
     7  REST     FLOOR                                                     1  F8
   EIGHT RUNGS, SEVEN ACTS: REST takes both the critical-period rung and the
   floor.  Every rung carries a term, so the range is BY CONSTRUCTION.

   *** WHAT THE LADDER REMOVES FROM THE TERMS.  Not one term below rung 1
   mentions ~MATURE, and F7's term does not carry "not REBIRTH".  The ladder
   does both: MATURE is claimed at rung 1 and REBIRTH at rung 2, so every term
   below is read only on words those rungs left.  Writing ~MATURE into five
   terms would be five chances to get it wrong. ***

   F9, THE ORDER.
     F2 OVER EVERYTHING BUT F1.  The critical period is the promise the concept,
       relate and rule laws are built on -- a matured feature never changes, so
       nothing above it can drift (G4).  Only the F1 gate outranks it.
     F4 vs F3 -- EXCLUSIVE, so the order is free.  They are ONE shared condition
       (WINNER & ~RIVAL) times BUSY and ~BUSY: the same source identity merge v2
       and replay rest on, and the self-check proves it.  QUIET is placed first
       for the fault case: if BUSY ever misread, a cell that wins too much
       should stop absorbing rather than absorb more, because one cell taking
       over is the exact failure F4 exists to prevent.
     F6 vs F7 -- a real overlap, and the SPEC resolves it: F7 says "and not
       REBIRTH".  NEXTBORN & UNEXPLAINED & IDLE & ~WINNER & ~RIVAL satisfies
       both, so REBIRTH outranks EAGER.
     F6 vs F5 -- AN OVERLAP THE SPEC DOES NOT NAME, so I resolved it and say so.
       RIVAL & NEXTBORN & UNEXPLAINED & ~WINNER satisfies both F5 and F6.
       REBIRTH wins.  UNEXPLAINED means NOTHING explains x (the winner's cosine
       is below 0.5), so a rank-2..7 rival is not explaining it either, and
       INHIBIT would push that cell FURTHER from x -- the opposite of what an
       unexplained input needs.  If INHIBIT won, the most idle cell could be
       inhibited away from x on every presentation and x would stay unexplained
       for ever, which defeats F6's purpose and G5's "no dead cells".  NEXTBORN
       is unique, so at most one cell per experience is affected either way.

   *** ONE PLACE I STRENGTHENED THE LAW RATHER THAN LEAN ON THE BODY.  F3 and F4
   as specified are WINNER & (~)BUSY, with no mention of RIVAL, because the body
   guarantees WINNER and RIVAL are exclusive.  Written that way, F5 held only on
   the REACHABLE words: on the impossible WINNER & RIVAL words the ladder gave
   GROW or QUIET, a MOVING act.  Adding ~RIVAL to both terms makes F5 hold over
   all 256 words with no caveat, at the cost of two conjuncts, and changes
   NOTHING on reachable words -- GROW 8, QUIET 8, INHIBIT 12 before and after.
   One fewer guarantee resting on a body promise the law cannot check. ***

   NO BIT IS INERT, so no replacement is proposed.  Flip counts over 256 words:
     FEATURE 256  WINNER 40  RIVAL 56  BUSY 16  IDLE 12
     UNEXPLAINED 16  NEXTBORN 16  MATURE 116
   MATURE moves the act on 116 words, second only to the FEATURE gate, which is
   what F2's dominance means arithmetically.

   IMPOSSIBLE WORDS.  The body guarantees WINNER and RIVAL are exclusive, so 64
   of 256 words cannot occur.  The law is total on them and the partition is
   printed both ways.

   THE BODY owns every number and decides nothing:
     a_i = w_i . x - b_i;  the representation is the top-k code (k = 20)
     GROW     w_i += 0.02 (x - (w_i . x) w_i); renormalize      (Oja)
     INHIBIT  w_i -= 0.005 (x - (w_i . x) w_i); renormalize
     QUIET    b_i += 0.01        EAGER  b_i -= 0.01
     REBIRTH  w_i = x; b_i = 0; win rate and age reset

   BUILD  cc -O2 -Wall -Wextra -Werror -o feature feature.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_FEATURE    (int32_t x){ return (x & 1); }
static inline int32_t L_WINNER     (int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_RIVAL      (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_BUSY       (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_IDLE       (int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_UNEXPLAINED(int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_NEXTBORN   (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_MATURE     (int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF  (int32_t x)
{ return ((3 ^ ((x | (x + 1)) >> 1)) ^ (4 - ((x | (5 - x)) >> 2))); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 128                           /* priority 7: REST, ALWAYS set */
#define AND(a,b)    SIG_AND(SIG((a),(b)))
#define ANDNOT(a,b) SIG_ANDNOT(SIG((a),(b)))

/* the condition GROW and QUIET share, written ONCE */
static inline int32_t T_WINOK(int32_t x){ return ANDNOT(L_WINNER(x), L_RIVAL(x)); }
static inline int32_t T_FOLLOW (int32_t x){ return NOT1(L_FEATURE(x)); }
static inline int32_t T_MAT    (int32_t x){ return L_MATURE(x); }
static inline int32_t T_REBIRTH(int32_t x)
{   return ANDNOT(AND(L_NEXTBORN(x), L_UNEXPLAINED(x)), L_WINNER(x)); }
static inline int32_t T_QUIET  (int32_t x){ return AND   (T_WINOK(x), L_BUSY(x)); }
static inline int32_t T_GROW   (int32_t x){ return ANDNOT(T_WINOK(x), L_BUSY(x)); }
static inline int32_t T_INHIBIT(int32_t x){ return L_RIVAL(x); }
static inline int32_t T_EAGER  (int32_t x)
{   return ANDNOT(ANDNOT(L_IDLE(x), L_WINNER(x)), L_RIVAL(x)); }

static inline int32_t ACTMASK(int32_t x)
{   return T_FOLLOW(x) | (T_MAT(x)<<1) | (T_REBIRTH(x)<<2) | (T_QUIET(x)<<3)
         | (T_GROW(x)<<4) | (T_INHIBIT(x)<<5) | (T_EAGER(x)<<6) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_MATURE is (x >> 7). */
int32_t feature_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t feature_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int fe=x&1, wi=(x>>1)&1, rv=(x>>2)&1, bu=(x>>3)&1;
    int id=(x>>4)&1, ux=(x>>5)&1, nb=(x>>6)&1, ma=(x>>7)&1;
    if (!fe)                             return 0;  /* F1 FOLLOW  */
    if (ma)                              return 1;  /* F2 REST    */
    if (nb && ux && !wi)                 return 6;  /* F6 REBIRTH */
    if (wi && !rv &&  bu)                return 4;  /* F4 QUIET   */
    if (wi && !rv && !bu)                return 2;  /* F3 GROW    */
    if (rv)                              return 3;  /* F5 INHIBIT */
    if (id && !wi && !rv)                return 5;  /* F7 EAGER   */
    return 1; }                                     /* F8 REST    */

static int fails=0;
static void chk(const char*n,int b){ printf("    %-72s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) feature_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE FEATURE LAW  --  self-check\n");
    for(x=0;x<256;x++) if(feature_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    chk("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION  (no free rung)");
    {   int bad=0,p;
        for(p=0;p<8;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>6) bad++;
        chk("L_ACT_OF(p) lies in 0..6 for EVERY p in 0..7",bad);
        bad=0; for(x=0;x<256;x++) if(feature_prio(x)>7) bad++;
        chk("the priority never exceeds 7 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        chk("the FLOOR bit is set on every one of the 256 words",bad);
        bad=0; for(p=0;p<8;p++){ int seen=0;
                for(x=0;x<256;x++) if(feature_prio(x)==p) seen=1; if(!seen) bad++; }
        chk("every rung is reached by some word, so none is free",bad); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int f1=0,f2=0,f3=0,f4=0,f5=0,f5a=0,f6=0,f6b=0,f7=0,f8=0,id=0,ex=0,dom=0;
        for(x=0;x<256;x++){
            int fe=x&1, wi=(x>>1)&1, rv=(x>>2)&1, bu=(x>>3)&1;
            int idl=(x>>4)&1, ux=(x>>5)&1, nb=(x>>6)&1, ma=(x>>7)&1;
            int a=feature_act(x), reb = nb&&ux&&!wi;
            if(!fe && a!=0)                                              f1++;
            if(fe && ma && a!=1)                                         f2++;
            if(fe && wi && !rv && !bu && !ma && a!=2)                     f3++;
            if(fe && wi && !rv &&  bu && !ma && a!=4)                     f4++;
            if(fe && rv && !ma && !reb && a!=3)                           f5++;
            if(fe && rv && !ma && !reb && a!=3)                           f5a++;
            if(fe && nb && ux && !wi && !ma && a!=6)                      f6++;
            if(a==6 && !nb)                                               f6b++;
            if(fe && idl && !wi && !rv && !ma && !reb && a!=5)            f7++;
            if(fe && a!=2 && a!=3 && a!=4 && a!=5 && a!=6 && a!=1)        f8++;
            if(fe && wi && !rv && !ma && ((a==2)!=(FLIP(x,3)==4)))         id++;
            if(ma && (a==2||a==3||a==4||a==5||a==6))                      dom++;
            { int n=0; if(a==2)n++; if(a==3)n++; if(a==4)n++; if(a==5)n++; if(a==6)n++;
              if(n>1) ex++; } }
        chk("F1  ~FEATURE gives FOLLOW on every word",f1);
        chk("F2  MATURE gives REST on every FEATURE word",f2);
        chk("F3  Hebb: WINNER & ~RIVAL & ~BUSY & ~MATURE gives GROW",f3);
        chk("F4  Homeostasis down: WINNER & ~RIVAL & BUSY & ~MATURE gives QUIET",f4);
        chk("F5  Lateral inhibition: RIVAL & ~MATURE gives INHIBIT unless REBIRTH",f5);
        chk("F5a and it holds on ALL 256 words, not only the reachable ones",f5a);
        chk("F6  Birth: NEXTBORN & UNEXPLAINED & ~WINNER & ~MATURE gives REBIRTH",f6);
        chk("F6b at most one birth per experience (REBIRTH needs NEXTBORN)",f6b);
        chk("F7  Homeostasis up: IDLE & ~WINNER & ~RIVAL & ~MATURE, no REBIRTH -> EAGER",f7);
        chk("F8  every other FEATURE word is REST",f8);
        chk("F3/F4 are ONE condition (WINNER & ~RIVAL) times ~BUSY / BUSY",id);
        chk("F2 dominance: MATURE outranks every moving act",dom);
        chk("the five moving acts are pairwise exclusive",ex); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int p=0,w=0,r=0,idl=0,nb=0,ux=0,h1=0,h2=0;
        for(x=0;x<256;x++){
            int a=feature_act(x);
            if(!(x&1) && feature_act(x|1)==0)                             p++;
            if(!((x>>1)&1) && (a==2||a==4) && FLIP(x,1)!=2 && FLIP(x,1)!=4) w++;
            if(!((x>>2)&1) && a==3 && FLIP(x,2)!=3)                       r++;
            if(!((x>>4)&1) && a==5 && FLIP(x,4)!=5)                       idl++;
            if(!((x>>6)&1) && a==6 && FLIP(x,6)!=6)                       nb++;
            if(!((x>>5)&1) && a==6 && FLIP(x,5)!=6)                       ux++;
            if(!((x>>7)&1) && FLIP(x,7)!=0 && FLIP(x,7)!=1)               h1++;
            if(!((x>>3)&1) && a==2 && FLIP(x,3)!=4)                       h2++; }
        chk("gate FEATURE    : turning it on never yields FOLLOW",p);
        chk("gate WINNER     : turning it on never leaves GROW/QUIET",w);
        chk("gate RIVAL      : turning it on never leaves INHIBIT",r);
        chk("gate IDLE       : turning it on never leaves EAGER",idl);
        chk("gate NEXTBORN   : turning it on never leaves REBIRTH",nb);
        chk("gate UNEXPLAINED: turning it on never leaves REBIRTH",ux);
        chk("hazard MATURE   : turning it on always gives REST or FOLLOW",h1);
        chk("hazard BUSY     : turning it on only moves GROW -> QUIET",h2); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  (none is called inert, so none may be)");
    {   const char*BN[8]={"FEATURE","WINNER","RIVAL","BUSY","IDLE","UNEXPLAINED",
                          "NEXTBORN","MATURE"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=feature_act(x)) n++;
            printf("      bit %d %-13s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        chk("no bit is inert, so no bit is proposed for replacement",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<8;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION");
    {   int c[7]={0,0,0,0,0,0,0}, cr[7]={0,0,0,0,0,0,0}, n=0;
        const char*AN[7]={"FOLLOW","REST","GROW","INHIBIT","QUIET","EAGER","REBIRTH"};
        for(x=0;x<256;x++){ int wi=(x>>1)&1, rv=(x>>2)&1;
            c[feature_act(x)]++;
            if(!(wi&&rv)){ cr[feature_act(x)]++; n++; } }
        for(i=0;i<7;i++) printf("      act %d  %-8s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible: WINNER and RIVAL are exclusive\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)feature_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=feature_act((int32_t)u);
            if(a<0||a>6)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);} 
            u++; }while(u);
        printf("      100%%\n");
        chk("every one of 2^32 inputs gives an act in 0..6",(int)(br!=0));
        chk("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
