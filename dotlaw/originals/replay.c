/* ===========================================================================
   THE REPLAY LAW.  For ONE rule cell and ONE replayed example.
   One byte of measured facts in;  one act out, 0..4.

   WHY.  Rules fragment for two reasons neither merge law could reach:
     ORDER  early rules are noisy, so early examples fail to match a half-formed
            rule and split off; later the rules are good but nobody re-checks.
     SELF   a fragment matches its own example perfectly -- it IS that example --
            so nothing can pull the example away, and the same self-match makes
            a small cell's spread look too small, which stalled merge v1
            (statistical) and v2.
   Replay fixes both by comparing every stored example against every rule's
   average WITHOUT that example.  Leave-one-out removes the self-match, so a
   fragment's own example can leave, and a spread measured leave-one-out is no
   longer biased by it.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (12 lanes, 12 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF    ((x & 3) + ((x + 3) >> 2))   ladder 2,  3,330 evals
     SIG_AND     (x & (x >> 1))               minimal in D&I     29
     SIG_ANDNOT  ((x & 1) - (x & (x >> 1)))   forced - join      30
     NOT1        (1 - x)                      forced - join       1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   Whole law: 3,453 evaluations.  No disjunction appears in any term, so SIG_OR
   was never posed.  Each bit lane was given only `>>i`, `&` and the constant 1.

   *** THE FACTORING IS THE WHOLE OF Y5, AND IT REUSES MERGE v2's IDENTITY.
       BASE     = POOL & COMMITTED & MOVES & ~PROTECT
       GIVE     = BASE & OWNER                    <- the giver's shared condition
       RELEASE  = GIVE & ~LAST
       DISSOLVE = GIVE &  LAST
       TAKE     = BASE & ~OWNER & BEST & RESONATE
   Three things follow from the SOURCE, not from a test:
     - RELEASE and DISSOLVE are ONE condition times ~LAST and LAST, so they
       cannot differ in anything else: exactly one giver per giving cell.
     - TAKE lives on ~OWNER and GIVE on OWNER, so no cell can both take and give
       the same example.  That is one bit, not an argument.
     - all three need MOVES, so a sweep that moves nothing is a FIXED POINT by
       construction -- Y7 and the convergence test P4 rest on the same fact. ***

   THE PRIORITY LADDER (lowest set bit wins)                              act
     0  FOLLOW    ~POOL                                                    0  Y1
     1  TAKE      BASE & ~OWNER & BEST & RESONATE                          2  Y2
     2  RELEASE   GIVE & ~LAST                                             3  Y3
     3  DISSOLVE  GIVE &  LAST                                             4  Y4
     4  KEEP      FLOOR                                                    1  Y6,Y7
   Five acts, FIVE rungs, every one carrying a term, so the range holds BY
   CONSTRUCTION -- no free rung whose value could leave 0..4.

   Y9, THE ORDER AND WHAT THE BODY MUST GUARANTEE.
     The three moving acts are PAIRWISE EXCLUSIVE and the self-check proves it:
     TAKE against both givers on OWNER, RELEASE against DISSOLVE on LAST.  So
     the order cannot change a single act.  It is chosen for what happens if a
     measurement faulted:
       TAKE FIRST, by descending strictness -- TAKE has seven conjuncts, the
         givers six.  If exclusivity ever failed, the act demanding the most
         evidence cannot be shadowed by a laxer one.
       RELEASE ABOVE DISSOLVE for the same reason it is in merge v2: if LAST
         faulted and both fired, RELEASE leaves the cell committed, which the
         next sweep can still repair, while DISSOLVE frees it and the rule is
         gone.  The recoverable fault wins.
       KEEP IS THE FLOOR, which makes Y6, Y7 and P6 structural: a protected
         cell, an uncommitted cell, and every cell in a sweep with ~MOVES cannot
         be reached by any term above the floor, so they cannot change.
     FOR Y5 TO MEAN "EXACTLY ONE TAKER AND EXACTLY ONE GIVER PER MOVING
     EXAMPLE", THE BODY MUST GUARANTEE FOUR THINGS:
       (a) BEST is UNIQUE per example -- exactly one cell can be the taker;
       (b) the OWNER is UNIQUE -- exactly one cell can be the giver;
       (c) MOVES is SHARED by every cell -- taker and giver agree a move happens,
           so a taker cannot appear without its giver;
       (d) OWNER & BEST implies ~MOVES -- if the best home is already the current
           one, nothing moves, so the owner is never asked to give to itself.
     The law cannot check any of them: it sees ONE cell and ONE example and
     cannot observe another cell's byte.  Conservation (P5) therefore reduces to
     these four properties of the body, which is four things to test there
     rather than an obligation spread across the law.

   NO BIT IS INERT, so no replacement is proposed.  Flip counts over 256 words:
     POOL 256  COMMITTED 20  OWNER 16  BEST 4  RESONATE 4  MOVES 20
     LAST 8  PROTECT 20
   BEST and RESONATE move the act on only 4 words each, and that is correct:
   both appear in TAKE alone, and TAKE is the strictest rule in the law.

   IMPOSSIBLE WORDS.  The body's guarantees make 128 of 256 words unreachable:
   an uncommitted cell owns nothing and cannot be BEST; OWNER & BEST implies
   ~MOVES; and OWNER & LAST means n_c = 1, so the leave-one-out mean is
   UNDEFINED and both BEST and RESONATE must be 0.  The law is total on them.

   THE BODY owns every number and decides nothing:
     m_c(e) = r_c                        if c does not own e
     m_c(e) = (n_c r_c - d_e)/(n_c - 1)  if c owns e and n_c >= 2
     TAKE      n_c += 1;  r_c += (d_e - r_c)/n_c;  sum += |d_e|^2;  c owns e
     RELEASE   r_c = (n_c r_c - d_e)/(n_c - 1);  n_c -= 1;  sum -= |d_e|^2
     DISSOLVE  committed = 0;  r_c = 0;  n_c = 0;  sum = 0
   Sweeps repeat until one moves nothing, or 20 pass (reported not converged).

   BUILD  cc -O2 -Wall -Wextra -Werror -o replay replay.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_POOL     (int32_t x){ return (x & 1); }
static inline int32_t L_COMMITTED(int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_OWNER    (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_BEST     (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_RESONATE (int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_MOVES    (int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_LAST     (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_PROTECT  (int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF  (int32_t x){ return ((x & 3) + ((x + 3) >> 2)); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 16                            /* priority 4: KEEP, ALWAYS set */
#define AND(a,b)    SIG_AND(SIG((a),(b)))
#define ANDNOT(a,b) SIG_ANDNOT(SIG((a),(b)))

/* the base every moving act shares -- MOVES and ~PROTECT live here, once */
static inline int32_t T_BASE(int32_t x)
{   return ANDNOT(AND(AND(L_POOL(x), L_COMMITTED(x)), L_MOVES(x)), L_PROTECT(x)); }
/* the giver's shared condition, written ONCE */
static inline int32_t T_GIVE(int32_t x){ return AND(T_BASE(x), L_OWNER(x)); }
static inline int32_t T_FOLLOW  (int32_t x){ return NOT1(L_POOL(x)); }
static inline int32_t T_TAKE    (int32_t x)
{   return AND(ANDNOT(T_BASE(x), L_OWNER(x)), AND(L_BEST(x), L_RESONATE(x))); }
static inline int32_t T_RELEASE (int32_t x){ return ANDNOT(T_GIVE(x), L_LAST(x)); }
static inline int32_t T_DISSOLVE(int32_t x){ return AND   (T_GIVE(x), L_LAST(x)); }

static inline int32_t ACTMASK(int32_t x)
{   return T_FOLLOW(x) | (T_TAKE(x)<<1) | (T_RELEASE(x)<<2) | (T_DISSOLVE(x)<<3) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_PROTECT is (x >> 7). */
int32_t replay_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t replay_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int po=x&1, co=(x>>1)&1, ow=(x>>2)&1, be=(x>>3)&1;
    int rs=(x>>4)&1, mv=(x>>5)&1, la=(x>>6)&1, pr=(x>>7)&1;
    if (!po)                                            return 0; /* Y1 */
    if (co && !ow && be && rs && mv && !pr)             return 2; /* Y2 TAKE     */
    if (co &&  ow && mv && !la && !pr)                  return 3; /* Y3 RELEASE  */
    if (co &&  ow && mv &&  la && !pr)                  return 4; /* Y4 DISSOLVE */
    return 1; }                                                   /* Y6,Y7 KEEP  */

static int fails=0;
static void chk(const char*n,int b){ printf("    %-70s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) replay_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE REPLAY LAW  --  self-check\n");
    for(x=0;x<256;x++) if(replay_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    chk("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION  (no free rung)");
    {   int bad=0,p;
        for(p=0;p<5;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>4) bad++;
        chk("L_ACT_OF(p) lies in 0..4 for EVERY p in 0..4",bad);
        bad=0; for(x=0;x<256;x++) if(replay_prio(x)>4) bad++;
        chk("the priority never exceeds 4 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        chk("the FLOOR bit is set on every one of the 256 words",bad);
        bad=0; for(p=0;p<5;p++){ int seen=0;
                for(x=0;x<256;x++) if(replay_prio(x)==p) seen=1; if(!seen) bad++; }
        chk("every rung is reached by some word, so none is free",bad); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int y1=0,y2=0,y3=0,y4=0,y5a=0,y5b=0,y5c=0,y5d=0,y5e=0,y6=0,y7a=0,y7b=0,y7c=0,ex=0;
        for(x=0;x<256;x++){
            int po=x&1, co=(x>>1)&1, ow=(x>>2)&1, be=(x>>3)&1;
            int rs=(x>>4)&1, mv=(x>>5)&1, la=(x>>6)&1, pr=(x>>7)&1;
            int base = po&&co&&mv&&!pr, give = base&&ow;
            int take = base&&!ow&&be&&rs;
            int a=replay_act(x);
            if(!po && a!=0)                                       y1++;
            if((a==2)!=take)                                      y2++;
            if((a==3)!=(give&&!la))                               y3++;
            if((a==4)!=(give&& la))                               y4++;
            if((a==3)!=(replay_act(x^64)==4))                      y5a++;
            if((a==2&&ow)||((a==3||a==4)&&!ow))                    y5b++;
            if(take && give)                                       y5c++;
            if(give && !((a==3)^(a==4)))                           y5d++;
            if((a==2||a==3||a==4) && !mv)                          y5e++;
            if(pr && (a==2||a==3||a==4))                           y6++;
            if(po && a!=2 && a!=3 && a!=4 && a!=1)                 y7a++;
            if(po && !co && a!=1)                                  y7b++;
            if(!mv && po && a!=1)                                  y7c++;
            if(take + (give&&!la) + (give&&la) > 1)                ex++; }
        chk("Y1  ~POOL gives FOLLOW on every word",y1);
        chk("Y2  TAKE iff POOL&COMMITTED&~OWNER&BEST&RESONATE&MOVES&~PROTECT",y2);
        chk("Y3  RELEASE iff POOL&COMMITTED&OWNER&MOVES&~LAST&~PROTECT",y3);
        chk("Y4  DISSOLVE iff the same with LAST (it gave up its last example)",y4);
        chk("Y5a RELEASE(x) == DISSOLVE(x ^ LAST): the givers differ ONLY in LAST",y5a);
        chk("Y5b TAKE needs ~OWNER and both givers need OWNER: disjoint by one bit",y5b);
        chk("Y5c no cell both takes and gives the same example",y5c);
        chk("Y5d every giving word is exactly one of RELEASE or DISSOLVE",y5d);
        chk("Y5e all three moving acts need MOVES",y5e);
        chk("Y6  PROTECT never TAKEs, RELEASEs or DISSOLVEs",y6);
        chk("Y7a every other POOL word is KEEP",y7a);
        chk("Y7b an uncommitted cell always KEEPs",y7b);
        chk("Y7c without MOVES nothing changes: a still sweep is a FIXED POINT",y7c);
        chk("the three moving acts are pairwise exclusive, so Y9's order is free",ex); }

    puts("\n  Y8, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0;
        const char*BN[8]={"POOL","COMMITTED","OWNER","BEST","RESONATE","MOVES",
                          "LAST","PROTECT"};
        for(x=0;x<256;x++){
            if(!((x>>2)&1) && FLIP(x,6)!=replay_act(x)) a++;   /* LAST, non-owner */
            if(((x>>2)&1)  && FLIP(x,3)!=replay_act(x)) b++;   /* BEST, owner     */
            if(((x>>2)&1)  && FLIP(x,4)!=replay_act(x)) c++; } /* RESONATE, owner */
        chk("Y8a LAST is ignored on non-owners",a);
        chk("Y8b BEST is ignored on owners",b);
        chk("Y8c RESONATE is ignored on owners",c);
        /* bit 5 IS MOVES -- flipping it turns MOVES ON, which of course changes
           the act.  The claim is about the OTHER bits, so bit 5 is skipped. */
        for(i=2;i<8;i++){ int n=0;
            if(i==5) continue;
            for(x=0;x<256;x++) if(!((x>>5)&1) && FLIP(x,i)!=replay_act(x)) n++;
            printf("      %-11s without MOVES: changes %d words\n",BN[i],n); d+=n; }
        chk("Y8d OWNER/BEST/RESONATE/LAST/PROTECT are all ignored without MOVES",d); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int p=0,g=0,h1=0,h2=0,h3=0; const int GB[4]={1,5,3,4};
        for(x=0;x<256;x++){
            int a=replay_act(x);
            if(!(x&1) && replay_act(x|1)==0)                              p++;
            for(i=0;i<4;i++){ int bt=GB[i];
                if(!((x>>bt)&1) && (a==2||a==3||a==4)
                   && FLIP(x,bt)!=2 && FLIP(x,bt)!=3 && FLIP(x,bt)!=4)     g++; }
            if(!((x>>7)&1) && FLIP(x,7)!=0 && FLIP(x,7)!=1)               h1++;
            if(!((x>>6)&1) && a==3 && FLIP(x,6)!=4)                       h2++;
            if(!((x>>2)&1) && a==2
               && FLIP(x,2)!=1 && FLIP(x,2)!=3 && FLIP(x,2)!=4)           h3++; }
        chk("gate POOL : turning it on never yields FOLLOW",p);
        chk("gates COMMITTED/MOVES/BEST/RESONATE: never leave the moving acts",g);
        chk("hazard PROTECT: turning it on always gives KEEP or FOLLOW",h1);
        chk("hazard LAST   : turning it on only moves RELEASE -> DISSOLVE",h2);
        chk("hazard OWNER  : turning it on only moves TAKE -> a giver or KEEP",h3); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  (none is called inert, so none may be)");
    {   const char*BN[8]={"POOL","COMMITTED","OWNER","BEST","RESONATE","MOVES",
                          "LAST","PROTECT"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=replay_act(x)) n++;
            printf("      bit %d %-11s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        chk("no bit is inert, so no bit is proposed for replacement",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<5;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION");
    {   int c[5]={0,0,0,0,0}, cr[5]={0,0,0,0,0}, n=0;
        const char*AN[5]={"FOLLOW","KEEP","TAKE","RELEASE","DISSOLVE"};
        for(x=0;x<256;x++){
            int co=(x>>1)&1, ow=(x>>2)&1, be=(x>>3)&1, rs=(x>>4)&1;
            int mv=(x>>5)&1, la=(x>>6)&1;
            c[replay_act(x)]++;
            if(!(ow&&!co) && !(be&&!co) && !(ow&&be&&mv) && !(ow&&la&&(be||rs)))
                { cr[replay_act(x)]++; n++; } }
        for(i=0;i<5;i++) printf("      act %d  %-9s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible (the body's own guarantees)\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)replay_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=replay_act((int32_t)u);
            if(a<0||a>4)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);} 
            u++; }while(u);
        printf("      100%%\n");
        chk("every one of 2^32 inputs gives an act in 0..4",(int)(br!=0));
        chk("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
