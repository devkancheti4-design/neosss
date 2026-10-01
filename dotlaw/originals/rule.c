/* ===========================================================================
   THE RULE LAW.  For ONE rule cell at ONE presentation.
   One byte of measured facts in;  one act out, 0..4.

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (12 lanes, 12 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_ACT_OF    ((5 & (8 - x)) - (x + ((2 - x) >> 2)))  ladder 3, 6,850 evals
     SIG_AND     (x & (x >> 1))                 minimal in D&I        29
     SIG_ANDNOT  ((x & 1) - (x & (x >> 1)))     forced - join         30
     NOT1        (1 - x)                        forced - join          1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   Whole law: 6,973 evaluations.  No disjunction appears in any of the four
   terms, so SIG_OR was never posed -- AND, ANDNOT and NOT1 are the entire
   vocabulary this law needs.  Each lane got only the operators its answer can
   contain: bit i gets `>>i`, `&` and the constant 1 and nothing else.

   *** THE RANGE IS BY CONSTRUCTION.  Five acts, FIVE rungs, every one carrying
   a term -- there is no free rung whose engine-chosen value could leave the
   range.  The self-check proves L_ACT_OF(p) is in 0..4 for EVERY p in 0..4, and
   that the priority can never exceed 4 because the FLOOR bit is always set. ***

   THE PRIORITY LADDER (lowest set mask bit wins)                        act
     0  FOLLOW   ~POOL                                                   0  Q1
     1  APPLY    POOL&COMMITTED&QUERY&WIN&RESONATE&CONFIRMED&LANDS       4  Q4
     2  LEARN    POOL&COMMITTED&~QUERY&WIN&RESONATE                      2  Q2
     3  RECRUIT  POOL&~COMMITTED&~QUERY&NEWRULE                          3  Q3
     4  HOLD     FLOOR                                                   1  Q5,Q6

   Q8, THE ORDER AND WHY.  The three action rules are PROVABLY EXCLUSIVE and the
   self-check proves it over all 256 words: APPLY needs QUERY while LEARN and
   RECRUIT need ~QUERY, and LEARN needs COMMITTED where RECRUIT needs
   ~COMMITTED.  No two can ever both apply, so the order cannot change a single
   act.  It is chosen for what happens if a measurement ever faulted:
     FOLLOW FIRST because Q1 is an absolute gate -- the law never touches an
       ordinary dot, so nothing may outrank it.
     THEN BY DESCENDING STRICTNESS: APPLY has seven conjuncts, LEARN five,
       RECRUIT four.  If exclusivity ever failed, the act demanding the most
       evidence can only win when all of that evidence is present, and no laxer
       act can pre-empt it.  Ordering the other way would let a four-conjunct
       RECRUIT shadow a seven-conjunct APPLY.
     HOLD IS THE FLOOR, and that makes two things structural rather than
       arranged.  Q6: a committed rule that did not win cannot be reached by any
       term above the floor, so it cannot change.  And U2: SILENCE IS THE
       DEFAULT for a query -- the jar abstains unless all seven of APPLY's
       conjuncts hold.  "No confident wrong answers" is then a property of the
       ladder's shape, not a threshold anyone has to tune.

   WHY APPLY IS THE NARROWEST ACT IN THE LAW.  It fires on 2 of 256 words, and
   1 of the 112 reachable ones.  That is the purpose, not a defect: Q4 asks for
   seven simultaneous conditions before a rule may speak, and U1/U2 ask for at
   most 2% wrong with 95% abstention on unlearnable contexts.  A law that
   answered more often would be the wrong law.

   NO BIT IS INERT, so no replacement is proposed.  Flip counts over 256 words:
     POOL 256  COMMITTED 44  QUERY 48  WIN 20  RESONATE 20
     CONFIRMED 4  LANDS 4  NEWRULE 32
   CONFIRMED and LANDS move the act on only 4 words each, and that is correct:
   each appears in APPLY alone, and APPLY is the narrowest rule in the law.

   IMPOSSIBLE WORDS.  The body's definitions make 144 of 256 words unreachable:
   LANDS is "always 0 in the learn phase", NEWRULE is "always 0 in the query
   phase", and NEWRULE means "the lowest-index UNCOMMITTED cell" so it cannot
   co-occur with COMMITTED.  The law is total on them anyway.

   THE BODY owns every number and decides nothing:
     FOLLOW   ordinary jar physics
     HOLD     nothing changes
     LEARN    n_i += 1;  r_i += (d - r_i) / n_i   -- r_i is exactly the mean
     RECRUIT  r_i = d;  n_i = 1;  committed = 1
     APPLY    answer with the concept nearest x + r_i
   If no cell APPLYs the jar abstains.  Note the body asks the cue's own relate
   links FIRST, so U4 (specific beats general) is settled before this law is
   consulted at all -- it is not this law's job and this law cannot break it.

   BUILD  cc -O2 -Wall -Wextra -Werror -o rule rule.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_POOL     (int32_t x){ return (x & 1); }
static inline int32_t L_COMMITTED(int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_QUERY    (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_WIN      (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_RESONATE (int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_CONFIRMED(int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_LANDS    (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_NEWRULE  (int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_ACT_OF  (int32_t x){ return ((5 & (8 - x)) - (x + ((2 - x) >> 2))); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 16                             /* priority 4: HOLD, ALWAYS set */
#define AND(a,b)    SIG_AND(SIG((a),(b)))
#define ANDNOT(a,b) SIG_ANDNOT(SIG((a),(b)))

static inline int32_t T_FOLLOW(int32_t x){ return NOT1(L_POOL(x)); }
static inline int32_t T_APPLY(int32_t x)
{   return AND(AND(AND(L_POOL(x), L_COMMITTED(x)), AND(L_QUERY(x), L_WIN(x))),
               AND(AND(L_RESONATE(x), L_CONFIRMED(x)), L_LANDS(x))); }
static inline int32_t T_LEARN(int32_t x)
{   return AND(ANDNOT(AND(L_POOL(x), L_COMMITTED(x)), L_QUERY(x)),
               AND(L_WIN(x), L_RESONATE(x))); }
static inline int32_t T_RECRUIT(int32_t x)
{   return AND(ANDNOT(ANDNOT(L_POOL(x), L_COMMITTED(x)), L_QUERY(x)), L_NEWRULE(x)); }

static inline int32_t ACTMASK(int32_t x)
{   return T_FOLLOW(x) | (T_APPLY(x)<<1) | (T_LEARN(x)<<2) | (T_RECRUIT(x)<<3) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_NEWRULE is (x >> 7). */
int32_t rule_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t rule_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int po=x&1, co=(x>>1)&1, qu=(x>>2)&1, wi=(x>>3)&1;
    int re=(x>>4)&1, cf=(x>>5)&1, la=(x>>6)&1, nr=(x>>7)&1;
    if (!po)                                            return 0; /* Q1 FOLLOW  */
    if (co && qu && wi && re && cf && la)               return 4; /* Q4 APPLY   */
    if (co && !qu && wi && re)                          return 2; /* Q2 LEARN   */
    if (!co && !qu && nr)                               return 3; /* Q3 RECRUIT */
    return 1; }                                                   /* Q5,Q6 HOLD */

static int fails=0;
static void rule_(const char*n,int b){ printf("    %-66s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) rule_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE RULE LAW  --  self-check\n");
    for(x=0;x<256;x++) if(rule_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule_("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION  (no free rung)");
    {   int bad=0,p;
        for(p=0;p<5;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>4) bad++;
        rule_("L_ACT_OF(p) lies in 0..4 for EVERY p in 0..4",bad);
        bad=0; for(x=0;x<256;x++) if(rule_prio(x)>4) bad++;
        rule_("the priority never exceeds 4 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        rule_("the FLOOR bit is set on every one of the 256 words",bad);
        bad=0; for(p=0;p<5;p++){ int seen=0;
                for(x=0;x<256;x++) if(rule_prio(x)==p) seen=1; if(!seen) bad++; }
        rule_("every rung is reached by some word, so none is free",bad); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int q1=0,q2=0,q3=0,q4=0,q4b=0,q4c=0,q5=0,q6=0,q6b=0,ex=0;
        for(x=0;x<256;x++){
            int po=x&1, co=(x>>1)&1, qu=(x>>2)&1, wi=(x>>3)&1;
            int re=(x>>4)&1, cf=(x>>5)&1, la=(x>>6)&1, nr=(x>>7)&1;
            int a=rule_act(x);
            if(!po && a!=0)                                                     q1++;
            if((a==2)!=(po&&co&&!qu&&wi&&re))                                   q2++;
            if((a==3)!=(po&&!co&&!qu&&nr))                                      q3++;
            if((a==4)!=(po&&co&&qu&&wi&&re&&cf&&la))                            q4++;
            if(a==4 && !cf)                                                     q4b++;
            if(a==4 && !la)                                                     q4c++;
            if(qu && a!=4 && a!=1 && a!=0)                                      q5++;
            if(po && a!=2 && a!=3 && a!=4 && a!=1)                              q6++;
            if(po && co && !wi && a!=1)                                         q6b++;
            if((!!(co&&qu&&wi&&re&&cf&&la)) + (!!(co&&!qu&&wi&&re))
               + (!!(!co&&!qu&&nr)) > 1)                                        ex++; }
        rule_("Q1  ~POOL gives FOLLOW on every word",q1);
        rule_("Q2  LEARN iff POOL&COMMITTED&~QUERY&WIN&RESONATE",q2);
        rule_("Q3  RECRUIT iff POOL&~COMMITTED&~QUERY&NEWRULE",q3);
        rule_("Q4  APPLY iff all seven conjuncts hold",q4);
        rule_("Q4b a rule with fewer than three examples never answers",q4b);
        rule_("Q4c a rule that would land in empty space never answers",q4c);
        rule_("Q5  in the QUERY phase every act is APPLY, HOLD or FOLLOW",q5);
        rule_("Q6  every other POOL word is HOLD",q6);
        rule_("Q6b a committed rule that does not win never changes",q6b);
        rule_("no two action rules can both apply, so Q8's order is free",ex); }

    puts("\n  Q7, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0,f=0;
        for(x=0;x<256;x++){
            if(!((x>>2)&1) && FLIP(x,5)!=rule_act(x)) a++;   /* CONFIRMED, learn  */
            if(!((x>>2)&1) && FLIP(x,6)!=rule_act(x)) b++;   /* LANDS, learn      */
            if(((x>>1)&1)  && FLIP(x,7)!=rule_act(x)) c++;   /* NEWRULE, committed*/
            if(((x>>2)&1)  && FLIP(x,7)!=rule_act(x)) d++;   /* NEWRULE, query    */
            if(!((x>>1)&1) && FLIP(x,4)!=rule_act(x)) e++;   /* RESONATE, uncom   */
            if(!((x>>1)&1) && FLIP(x,3)!=rule_act(x)) f++; } /* WIN, uncommitted  */
        rule_("Q7a CONFIRMED is ignored in the learn phase",a);
        rule_("Q7b LANDS is ignored in the learn phase",b);
        rule_("Q7c NEWRULE is ignored on committed cells",c);
        rule_("Q7d NEWRULE is ignored in the query phase",d);
        rule_("Q7e RESONATE is ignored on uncommitted cells",e);
        rule_("Q7f WIN is ignored on uncommitted cells",f); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int p=0,w=0,r=0,cf=0,la=0,nr=0,h1=0,h2=0;
        for(x=0;x<256;x++){
            int a=rule_act(x);
            if(!(x&1)       && rule_act(x|1)==0)                            p++;
            if(!((x>>3)&1) && (a==2||a==4) && FLIP(x,3)!=2 && FLIP(x,3)!=4)  w++;
            if(!((x>>4)&1) && (a==2||a==4) && FLIP(x,4)!=2 && FLIP(x,4)!=4)  r++;
            if(!((x>>5)&1) && a==4 && FLIP(x,5)!=4)                         cf++;
            if(!((x>>6)&1) && a==4 && FLIP(x,6)!=4)                         la++;
            if(!((x>>7)&1) && a==3 && FLIP(x,7)!=3)                         nr++;
            if(!((x>>2)&1) && a==4 && FLIP(x,2)!=4)                         h1++;
            if(!((x>>2)&1) && (a==2||a==3) && FLIP(x,2)!=1 && FLIP(x,2)!=4)  h2++; }
        rule_("gate POOL      : turning it on never yields FOLLOW",p);
        rule_("gate WIN       : turning it on never leaves LEARN/APPLY",w);
        rule_("gate RESONATE  : turning it on never leaves LEARN/APPLY",r);
        rule_("gate CONFIRMED : turning it on never leaves APPLY",cf);
        rule_("gate LANDS     : turning it on never leaves APPLY",la);
        rule_("gate NEWRULE   : turning it on never leaves RECRUIT",nr);
        rule_("hazard QUERY   : turning it on never leaves APPLY",h1);
        rule_("hazard QUERY   : it only moves LEARN/RECRUIT -> HOLD or APPLY",h2); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  (none is called inert, so none may be)");
    {   const char*BN[8]={"POOL","COMMITTED","QUERY","WIN","RESONATE","CONFIRMED",
                          "LANDS","NEWRULE"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=rule_act(x)) n++;
            printf("      bit %d %-11s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        rule_("no bit is inert, so no bit is proposed for replacement",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<5;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION");
    {   int c[5]={0,0,0,0,0}, cr[5]={0,0,0,0,0}, n=0;
        const char*AN[5]={"FOLLOW","HOLD","LEARN","RECRUIT","APPLY"};
        for(x=0;x<256;x++){ int co=(x>>1)&1, qu=(x>>2)&1, la=(x>>6)&1, nr=(x>>7)&1;
            c[rule_act(x)]++;
            if(!(la && !qu) && !(nr && qu) && !(nr && co)){ cr[rule_act(x)]++; n++; } }
        for(i=0;i<5;i++) printf("      act %d  %-8s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible (LANDS in learn, NEWRULE in query"
               " or committed)\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)rule_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=rule_act((int32_t)u);
            if(a<0||a>4)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);} 
            u++; }while(u);
        printf("      100%%\n");
        rule_("every one of 2^32 inputs gives an act in 0..4",(int)(br!=0));
        rule_("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
