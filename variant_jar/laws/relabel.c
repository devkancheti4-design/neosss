/* ===========================================================================
   THE RELABEL LAW.  For ONE concept cell at ONE taught example, run BEFORE
   the concept law.  One byte of measured facts in;  one act out, 0..2.
       0 PASS      the concept law decides as before
       1 RELABEL   label := teacher's label; 4-win evidence cleared;
                   prototype kept; the cell then LEARNs this example
       2 HOLD      nothing about this cell changes on this example
   x = CELL | COMMITTED<<1 | WINNER<<2 | WRONG<<3 | EVIDENCE<<4
     | NEIGHBOUR<<5 | PROTECTED<<6 | COOLING<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (7 lanes, 7 resets), every organism of every colony ticked
   and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_HOLD   (x >> 6)                                        8 evals
     R_GATE   (2 - (x & (x + x)))                           134 evals
     R_COOL   (x >> 5)                                        7 evals
     R_EVID   (8 & ((x + 4) >> 2))                        1,598 evals
     R_NEIGH  ((16 & (x >> 1)) - (16 & (x - (x >> 2))))   1,858 evals
     ACT_OF   (((x | (x + 3)) >> 2) - (1 ^ ((x - 1) >> 1)))   32,953 evals
     EMIT     (x & (-x))                                      7 evals

   THE CUT (lane law).  No bit is extracted and recombined.  Each rung's term
   is ONE lane on the byte masked to the bits it reads, and it returns its
   rung bit IN PLACE, so the mask is a plain OR:
     rung 0  HOLD     PROTECTED                     R_HOLD (x & 0x40)  -> 1 / 0
     rung 1  PASS     ~CELL | ~COMMITTED            R_GATE (x & 0x03)  -> 2 / 0
     rung 2  PASS     COOLING                       R_COOL (x & 0x80)  -> 4 / 0
     rung 3  RELABEL  WINNER & WRONG & EVIDENCE     R_EVID (x & 0x1C)  -> 8 / 0
     rung 4  RELABEL  WINNER & WRONG & NEIGHBOUR    R_NEIGH(x & 0x2C)  -> 16 / 0
     rung 5  PASS     the floor, always set                                32
   act = ACT_OF(ctz(EMIT(mask))).

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 32..63
   (the floor is set; no lane reaches above bit 4), so EMIT gives one of
   1,2,4,...,32 and the rung is 0..5.  ACT_OF was posed on ALL SIX rungs, and
   on each it returns 2,0,0,1,1,0.  There is no reserved rung for the engine
   to fill freely (the concept law's priority 4 was such a rung, and its range
   rested on unreachability); here the act range follows from the lanes'
   contracts alone, and the self-check verifies each contract on its whole
   masked domain.

   L8, THE ORDER AND WHY.
     HOLD (L2) FIRST, over everything.  Exact stability is a promise to a
     frozen reader, so it must not depend on any OTHER measurement being right.
     If a fault ever sets WINNER and WRONG on a protected cell, or clears its
     COMMITTED or CELL bit, the cell still does not change.  Placed first,
     L2 holds on all 256 words unconditionally, not just on reachable ones.
     THE GATE (L1) NEXT.  A non-cell or an uncommitted dot is never relabelled.
     On reachable words it is redundant for L4/L5 (WINNER => COMMITTED =>
     CELL), and keeping it high makes "never touch an ordinary dot" structural
     against faulty measurements, as in the concept law.
     COOLING (L3) OVER L4 AND L5.  A cell relabelled in the last 50 examples
     cannot be relabelled again, so the concept law decides (REPEL / RECRUIT).
     This bounds every cell to one relabel per 50 examples.  It is what stops
     flapping, and it caps the damage a faulty NEIGHBOUR cascade can do.
     EVIDENCE (L4) AND CONTAGION (L5) give the same act, so their order cannot
     change any act; evidence sits above as the stronger reason.
     PASS IS THE FLOOR (L6).  Without EVIDENCE or NEIGHBOUR the concept law
     decides, so a single contradiction is ordinary noise handling (REPEL or
     RECRUIT), never a relabel.  That makes L7's safety a property of the
     ladder's shape.

   *** L1 AND L2 BOTH SAY "ON EVERY WORD", AND THEY DISAGREE on the 96 words
   PROTECTED & (~CELL | ~COMMITTED).  So do L1 and L4/L5, on the 4 words
   ~CELL & COMMITTED & WINNER & WRONG & (EVIDENCE|NEIGHBOUR) & ~PROTECTED &
   ~COOLING.  No law can satisfy both rules of a pair there.  The ladder
   resolves both pairs by priority (L2 > L1 > L4/L5), and two body facts,
   measurable from the flags the body already keeps, make all of these words
   unreachable:
     B5  COMMITTED => CELL        only a concept cell holds a concept
     B6  PROTECTED => COMMITTED   a frozen reader reads a cell's concept
   With the spec's four facts plus B5 and B6, no two rules demand different
   acts on any reachable word.  The self-check counts the conflicts under
   both definitions of "reachable". ***

   THREE BITS ARE INERT ON REACHABLE WORDS: CELL, COMMITTED, WINNER.  The
   chain WRONG => WINNER => COMMITTED => CELL (the spec's facts and B5) means
   that wherever one of them could change the act, WRONG already settles it.
   So on reachable words the act is a function of WRONG, EVIDENCE, NEIGHBOUR,
   PROTECTED and COOLING alone.  The flip test proves this below: each of the
   three changes no act on any pair of reachable words.  They stay in the
   ladder as FAULT GUARDS (on the unreachable words a faulty measurement can
   produce, they keep every safety rule), and they cost nothing.  Two of the
   three slots are the ones I would give new facts (see the V-proposal at the
   end of main's report).  The law keeps the spec's eight bits, because
   K1-K5 were fixed before any run.

   THE BODY owns every number and decides nothing:
     PASS     the concept law runs as before
     RELABEL  label := y;  the 4-win evidence := empty;  prototype kept;
              record (cell, old, new, t);  last_relabel := t;  then LEARN
     HOLD     prototype, label, counts unchanged

   BUILD  cc -O2 -Wall -Wextra -Werror -o relabel relabel.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_HOLD (int32_t x){ return (x >> 6); }
static inline int32_t R_GATE (int32_t x){ return (2 - (x & (x + x))); }
static inline int32_t R_COOL (int32_t x){ return (x >> 5); }
static inline int32_t R_EVID (int32_t x){ return (8 & ((x + 4) >> 2)); }
static inline int32_t R_NEIGH(int32_t x){ return ((16 & (x >> 1)) - (16 & (x - (x >> 2)))); }
static inline int32_t ACT_OF (int32_t x){ return (((x | (x + 3)) >> 2) - (1 ^ ((x - 1) >> 1))); }
static inline int32_t EMIT   (int32_t x){ return (x & (-x)); }
#define FLOOR 32                                /* rung 5: PASS, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_HOLD(x & 0x40) | R_GATE(x & 0x03) | R_COOL(x & 0x80)
         | R_EVID(x & 0x1C) | R_NEIGH(x & 0x2C) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t relabel_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t relabel_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int cell=x&1, com=(x>>1)&1, win=(x>>2)&1, wrong=(x>>3)&1;
    int evid=(x>>4)&1, nb=(x>>5)&1, prot=(x>>6)&1, cool=(x>>7)&1;
    if (prot)                               return 2;   /* L2 */
    if (!cell || !com)                      return 0;   /* L1 */
    if (cool)                               return 0;   /* L3 */
    if (win && wrong && evid)               return 1;   /* L4 */
    if (win && wrong && nb)                 return 1;   /* L5 */
    return 0; }                                         /* L6 */

#define B(x,i) (((x)>>(i))&1)
enum { CELL=0, COM=1, WIN=2, WRONG=3, EVID=4, NB=5, PROT=6, COOL=7 };
/* reachability: the spec's four body facts, and with B5, B6 added */
static int reach4(int x)
{   return (!B(x,WIN)||B(x,COM)) && (!B(x,WRONG)||B(x,WIN))
        && (!B(x,EVID)||B(x,WRONG)) && (!B(x,COOL)||B(x,COM)); }
static int reach6(int x)
{   return reach4(x) && (!B(x,COM)||B(x,CELL)) && (!B(x,PROT)||B(x,COM)); }

static int fails=0;
static void rule(const char*n,int b){ printf("    %-66s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    relabel_act(x)
#define FLIP(x,i) relabel_act((x) ^ (1<<(i)))

/* every rule's demand on a word: -1 if its premise does not hold */
static void demands(int x, int d[7])
{   int cell=B(x,CELL), com=B(x,COM), win=B(x,WIN), wrong=B(x,WRONG);
    int evid=B(x,EVID), nb=B(x,NB), prot=B(x,PROT), cool=B(x,COOL);
    int any;
    d[1] = (!cell || !com)                                   ? 0 : -1;  /* L1 */
    d[2] = prot                                              ? 2 : -1;  /* L2 */
    d[3] = (cool && !prot)                                   ? 0 : -1;  /* L3 */
    d[4] = (win && wrong && evid && !prot && !cool)          ? 1 : -1;  /* L4 */
    d[5] = (win && wrong && nb   && !prot && !cool)          ? 1 : -1;  /* L5 */
    any = d[1]>=0 || d[2]>=0 || d[3]>=0 || d[4]>=0 || d[5]>=0;
    d[6] = any ? -1 : 0;                                                /* L6 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE RELABEL LAW  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole masked domain");
    {   int a=0,b=0,c=0,d=0,e=0,f=0,g=0,h=0,v;
        for(x=0;x<256;x++){
            v=R_HOLD(x&0x40);  if(v!=0&&v!=1)  a++;
            v=R_GATE(x&0x03);  if(v!=0&&v!=2)  b++;
            v=R_COOL(x&0x80);  if(v!=0&&v!=4)  c++;
            v=R_EVID(x&0x1C);  if(v!=0&&v!=8)  d++;
            v=R_NEIGH(x&0x2C); if(v!=0&&v!=16) e++;
            v=ACTMASK(x);      if(v<32||v>63)  f++; }
        for(x=32;x<64;x++){ v=EMIT(x); if(v<=0||v>32||(v&(v-1))||!(x&v)||(x&(v-1))) g++; }
        for(x=0;x<6;x++){ v=ACT_OF(x); if(v<0||v>2) h++; }
        rule("R_HOLD (x&0x40) in {0,1}",a);
        rule("R_GATE (x&0x03) in {0,2}",b);
        rule("R_COOL (x&0x80) in {0,4}",c);
        rule("R_EVID (x&0x1C) in {0,8}",d);
        rule("R_NEIGH(x&0x2C) in {0,16}",e);
        rule("the mask lies in 32..63 on every word (floor set, nothing above bit 5)",f);
        rule("EMIT on 32..63 is the lowest set bit, a power of two <= 32",g);
        rule("ACT_OF on ALL six rungs lands in 0..2 (no free rung)",h);
        printf("      rung -> act:");
        for(x=0;x<6;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int l1=0,l1r=0,l1p=0,l2=0,l3=0,l4=0,l5=0,l6=0,ex=0,s1=0,s2=0,s3=0,s4=0,hp=0;
        for(x=0;x<256;x++){
            int cell=B(x,CELL), com=B(x,COM), win=B(x,WIN), wrong=B(x,WRONG);
            int evid=B(x,EVID), nb=B(x,NB), prot=B(x,PROT), cool=B(x,COOL);
            int a=ACT(x), cov;
            if((!cell||!com) && !prot && a!=0)                       l1++;
            if((!cell||!com) && reach6(x) && a!=0)                   l1r++;
            if((!cell||!com) && prot)                                l1p++;
            if(prot && a!=2)                                         l2++;
            if(cool && !prot && a!=0)                                l3++;
            if(win&&wrong&&evid&&!prot&&!cool && reach6(x) && a!=1)  l4++;
            if(win&&wrong&&nb  &&!prot&&!cool && reach6(x) && a!=1)  l5++;
            cov = (!cell||!com) || prot || (cool&&!prot)
               || (win&&wrong&&(evid||nb)&&!prot&&!cool);
            if(!cov && a!=0)                                         l6++;
            if((a==1) != (cell&&com&&win&&wrong&&(evid||nb)&&!prot&&!cool)) ex++;
            if(a==1 && !(win&&wrong))                                s1++;
            if(prot && a!=2)                                         s2++;
            if(a==1 && cool)                                         s3++;
            if(a==1 && !(evid||nb))                                  s4++;
            if((a==2) != prot)                                       hp++; }
        rule("L1  ~CELL|~COMMITTED -> PASS, every word not PROTECTED",l1);
        rule("L1  ~CELL|~COMMITTED -> PASS, every reachable word",l1r);
        printf("      (the %d words PROTECTED & (~CELL|~COMMITTED) go to L2: HOLD -- unreachable by B6)\n",l1p);
        rule("L2  PROTECTED -> HOLD, every one of the 256 words",l2);
        rule("L3  COOLING & ~PROTECTED -> PASS, every word",l3);
        rule("L4  WINNER&WRONG&EVIDENCE&~PROT&~COOL -> RELABEL, every reachable word",l4);
        rule("L5  WINNER&WRONG&NEIGHBOUR&~PROT&~COOL -> RELABEL, every reachable word",l5);
        rule("L6  every word no rule covers -> PASS",l6);
        rule("RELABEL iff CELL&COM&WINNER&WRONG&(EVID|NEIGH)&~PROT&~COOL, all 256",ex);
        rule("L7a no RELABEL without WINNER and WRONG, all 256",s1);
        rule("L7b PROTECTED words: no RELABEL and no change at all (HOLD), all 256",s2);
        rule("L7c no RELABEL while COOLING, all 256",s3);
        rule("L7d without EVIDENCE or NEIGHBOUR nothing relabels, all 256",s4);
        rule("HOLD exactly on PROTECTED words (an unprotected cell always PASSes or RELABELs)",hp); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int c4=0,c6=0,c12_4=0,c14_4=0; int d[7],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=6;j++) for(k=j+1;k<=6;k++)
                if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]){
                    conflict=1;
                    if(reach4(x) && j==1 && k==2) c12_4++;
                    if(reach4(x) && j==1 && (k==4||k==5)) c14_4++; }
            if(conflict && reach4(x)) c4++;
            if(conflict && reach6(x)) c6++; }
        printf("      under the spec's four body facts: %d reachable words carry a conflict\n",c4);
        printf("        L1 vs L2 on %d of them, L1 vs L4/L5 on %d (resolved by priority L2 > L1 > L4/L5)\n",c12_4,c14_4);
        rule("with B5 (COMMITTED=>CELL), B6 (PROTECTED=>COMMITTED): no conflict on any reachable word",c6); }

    puts("\n  THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0,f=0,g=0,pairs=0;
        for(x=0;x<256;x++){
            for(i=0;i<8;i++) if(i!=PROT && B(x,PROT) && FLIP(x,i)!=ACT(x)) a++;
            for(i=WIN;i<=NB;i++) if(B(x,COOL)&&!B(x,PROT) && FLIP(x,i)!=ACT(x)) b++;
            if(B(x,EVID) && FLIP(x,NB)!=ACT(x))  c++;
            if(B(x,NB)   && FLIP(x,EVID)!=ACT(x)) d++;
            if(!(B(x,WIN)&&B(x,WRONG)) && (FLIP(x,EVID)!=ACT(x) || FLIP(x,NB)!=ACT(x))) e++;
            if((!B(x,CELL)||!B(x,COM)))
                for(i=WIN;i<8;i++) if(i!=PROT && FLIP(x,i)!=ACT(x)) f++;
            for(i=CELL;i<=WIN;i++) if(reach6(x) && reach6(x^(1<<i))){ pairs++; if(FLIP(x,i)!=ACT(x)) g++; } }
        rule("I1 on PROTECTED words every other bit is inert, all 256",a);
        rule("I2 on COOLING & ~PROTECTED words WINNER,WRONG,EVIDENCE,NEIGHBOUR are inert",b);
        rule("I3 NEIGHBOUR is inert when EVIDENCE is set",c);
        rule("I4 EVIDENCE is inert when NEIGHBOUR is set",d);
        rule("I5 EVIDENCE and NEIGHBOUR are inert without WINNER & WRONG",e);
        rule("I6 past a closed gate (~CELL|~COMMITTED) WINNER..COOLING are inert",f);
        printf("      I7 CELL, COMMITTED, WINNER over their %d reachable pairs (x, x^bit both reachable):\n",pairs/2);
        rule("I7 CELL, COMMITTED, WINNER inert on every reachable pair (WRONG implies them)",g); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int G[6]={CELL,COM,WIN,WRONG,EVID,NB}; const char*GN[6]={"CELL","COMMITTED","WINNER","WRONG","EVIDENCE","NEIGHBOUR"};
        int p=0,c1=0,c2=0;
        for(i=0;i<6;i++){ int on=0,off=0; char nm[80];
            for(x=0;x<256;x++){
                if(ACT(x)==1 && ACT(x|(1<<G[i]))!=1)                           on++;
                if(B(x,G[i]) && ACT(x)!=1 && ACT(x&~(1<<G[i]))==1)             off++; }
            snprintf(nm,sizeof nm,"gate %-9s: on never leaves RELABEL, off never enters it",GN[i]);
            rule(nm,on+off); }
        for(x=0;x<256;x++){
            if(ACT(x|(1<<PROT))!=2)                                            p++;
            if(ACT(x|(1<<COOL))==1)                                            c1++;
            if(ACT(x)!=1 && ACT(x|(1<<COOL))!=ACT(x))                          c2++; }
        rule("hazard PROTECTED: turning it on always gives HOLD",p);
        rule("hazard COOLING  : turning it on never gives RELABEL",c1);
        rule("hazard COOLING  : it changes nothing but a RELABEL (-> PASS)",c2); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"CELL","COMMITTED","WINNER","WRONG","EVIDENCE","NEIGHBOUR","PROTECTED","COOLING"};
        for(i=0;i<8;i++){ int n=0,nr=0;
            for(x=0;x<256;x++){
                if(FLIP(x,i)!=ACT(x)) n++;
                if(reach6(x) && reach6(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
            printf("      bit %d %-10s changes the act on %3d of 256 words, on %2d reachable words\n",i,BN[i],n,nr); } }

    puts("\n  THE ACT PARTITION");
    {   int c[3]={0,0,0},c4[3]={0,0,0},c6[3]={0,0,0},n4=0,n6=0;
        const char*AN[3]={"PASS","RELABEL","HOLD"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++;
            if(reach4(x)){ c4[a]++; n4++; }
            if(reach6(x)){ c6[a]++; n6++; } }
        for(i=0;i<3;i++) printf("      act %d  %-8s all 256: %3d   reachable (4 facts): %3d   (6 facts): %3d\n",
                                i,AN[i],c[i],c4[i],c6[i]);
        printf("      reachable words: %d under the spec's four facts, %d with B5 and B6\n",n4,n6);
        rule("partition: PASS 125, RELABEL 3, HOLD 128 over all 256",
             !(c[0]==125 && c[1]==3 && c[2]==128)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=relabel_act((int32_t)u), r=relabel_rung((int32_t)u);
            if(a<0||a>2)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>5)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..2",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..5",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    puts("\n  V-PROPOSAL (not applied; K1-K5 were fixed first)");
    puts("      CELL, COMMITTED, WINNER are inert on reachable words (I7); two slots could");
    puts("      carry new facts.  The first, REGIME:");
    puts("      >= 3 relabels FROM this cell's label TO the label taught now, anywhere,");
    puts("      in the last 50 examples (read from the relabel record).  With it a");
    puts("      contradicted winner in a region no relabelled neighbour resonates with");
    puts("      would relabel on its first contradiction, once the flip is global.");

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
