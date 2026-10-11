/* ===========================================================================
   THE RELABEL LAW v2.  For ONE concept cell at ONE taught example, run BEFORE
   the concept law.  One byte of measured facts in;  one act out, 0..3.
       0 PASS     the concept law decides as before
       1 RELABEL  previous label := label;  label := teacher's label;
                  evidence cleared;  prototype kept;  recorded (unconfirmed);
                  then LEARN
       2 HOLD     nothing about this cell changes on this example
       3 REVERT   label := previous label;  the relabel leaves the record;
                  cooling cleared;  then the concept law decides
   x = WINNER | WRONG<<1 | EVIDENCE<<2 | CONFIRMED_NB<<3 | REGIME<<4
     | PROTECTED<<5 | RECENT<<6 | UNDONE<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (9 lanes, 9 resets), every organism of every colony ticked
   and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_HOLD    (x >> 5)                                          8 evals
     R_GATE    (2 - (x + x))                                     2 evals
     R_REVERT  ((4 & (x - (x >> 6))) - (4 & (x - (x >> 5))))   675 evals
     R_COOL    (x >> 3)                                          8 evals
     R_EVID    (16 & (x + (x + x)))                            853 evals
     R_CNB     ((32 & (32 - (x << 2))) - (32 & (x - 1)))       885 evals
     R_REG     ((64 & (64 - (x << 2))) - (64 & (x - 1)))       885 evals
     ACT_OF    ((1 + ((4 - (x >> 1)) >> 2)) ^ ((4 - x) & (2 ^ (x >> 1))))  387,932 evals
     EMIT      (x & (-x))                                        7 evals

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to
   the bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
     rung 0  HOLD     PROTECTED              R_HOLD  (x & 0x20)  -> 1 / 0
     rung 1  PASS     ~WINNER                R_GATE  (x & 0x01)  -> 2 / 0
     rung 2  REVERT   RECENT & UNDONE        R_REVERT(x & 0xC0)  -> 4 / 0
     rung 3  PASS     RECENT  (cooling)      R_COOL  (x & 0x40)  -> 8 / 0
     rung 4  RELABEL  WRONG & EVIDENCE       R_EVID  (x & 0x06)  -> 16 / 0
     rung 5  RELABEL  WRONG & CONFIRMED_NB   R_CNB   (x & 0x0A)  -> 32 / 0
     rung 6  RELABEL  WRONG & REGIME         R_REG   (x & 0x12)  -> 64 / 0
     rung 7  PASS     the floor, always set                         128
   act = ACT_OF(ctz(EMIT(mask))).  The rungs below 1 need no WINNER term:
   rung 1 takes every word without it.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 128..255,
   so EMIT gives one of 1,2,...,128 and the rung is 0..7.  ACT_OF was posed
   on ALL EIGHT rungs (2,0,3,0,1,1,1,0).  Each lane's contract is checked on
   its whole masked domain, so the range follows from the contracts alone.

   V10, THE ORDER AND WHY.
     HOLD (V1) FIRST.  A frozen reader's promise may not depend on any other
     measurement being right.  V1 holds on all 256 words, faults included.
     ONLY THE WINNER (V2) NEXT.  A cell that did not win learns nothing new
     this example, so it changes nothing this example.  That includes REVERT:
     UNDONE can first become true only on a win (it counts the cell's own wins
     since its relabel), so a cell whose relabel was a mistake reverts at that
     very win.  If a fault ever reports UNDONE on a non-winner, the undo waits
     for the cell's next win, where UNDONE still holds.
     REVERT (V3) OVER COOLING (V4).  The two are exclusive (UNDONE vs
     ~UNDONE), so the order changes no act.  It is the shape the rule needs:
     cooling must never block an undo.  A mistaken relabel is the state that
     drove v1's cascade.  The cell is wrong for the true rule, every one of
     its wins is a contradiction, and v1 kept it 50 examples.
     COOLING (V4) OVER V5-V7.  No second relabel within 50 examples.
     V5, V6, V7 give the same act; their order changes nothing.
     PASS IS THE FLOOR (V8).  A single contradiction with no evidence, no
     confirmed neighbour and no regime goes to the concept law (REPEL /
     RECRUIT), so ordinary label noise never relabels.
   WHY CONTAGION AND REGIME COUNT ONLY CONFIRMED RELABELS.  A relabel is
   CONFIRMED once its cell has been right on 2 wins since.
     After a TRUE flip a relabelled cell agrees with the new rule, so it is
     confirmed with probability about 0.95^2 (0.90 under 5% noise).
     After a NOISE-triggered relabel the cell disagrees with the true rule.
     It is right only on mislabelled examples, so 2 rights before 2 wrongs
     has probability about 3(0.05)^2 = 0.0075, and UNDONE reverts it first.
   Confirmation is therefore a likelihood ratio of roughly 100:1 between
   "the rule flipped" and "noise".  v1 let an unconfirmed relabel trigger its
   neighbours, and that was the cascade.  Counting only confirmed relabels,
   one noise event spreads to nobody.  REGIME (3 confirmed in 50 examples)
   then fires almost only on a global flip, and there every contradicted
   winner relabels on its first contradiction, far from any relabelled
   neighbour.  That is v1's slow-region gap (K1, K2).

   *** ONE BODY FACT IS ADDED, because V2 and V3 disagree otherwise:
       B6  UNDONE => WINNER   (UNDONE is measured only for the winner, as
                               CONFIRMED_NB and REGIME already are)
   Under the spec's five facts the word ~WINNER & RECENT & UNDONE & ~PROTECTED
   is reachable: V2 demands PASS, V3 demands REVERT.  With B6, no two rules
   demand different acts on any reachable word.  The self-check counts both. ***

   WINNER IS INERT ON REACHABLE PAIRS (I7).  WRONG, CONFIRMED_NB, REGIME and
   (by B6) UNDONE all imply it, so wherever WINNER could change the act,
   another bit already settles it.  It stays as V2's gate, and it keeps
   every safety rule on the words a fault can produce.  Its slot is the one I
   would give a new fact; nothing is replaced, because K1-K5 were fixed first.

   THE BODY owns every number and decides nothing:
     PASS     the concept law runs as before
     RELABEL  prev := label;  label := y;  wins4 := empty;  record (cell,
              prev, y, t, unconfirmed);  last := t;  since := (0 right, 0
              wrong);  then LEARN
     HOLD     prototype, label, counts unchanged
     REVERT   label := prev;  remove the record;  last := -inf;  then the
              concept law decides

   BUILD  cc -O2 -Wall -Wextra -Werror -o relabel2 relabel2.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_HOLD  (int32_t x){ return (x >> 5); }
static inline int32_t R_GATE  (int32_t x){ return (2 - (x + x)); }
static inline int32_t R_REVERT(int32_t x){ return ((4 & (x - (x >> 6))) - (4 & (x - (x >> 5)))); }
static inline int32_t R_COOL  (int32_t x){ return (x >> 3); }
static inline int32_t R_EVID  (int32_t x){ return (16 & (x + (x + x))); }
static inline int32_t R_CNB   (int32_t x){ return ((32 & (32 - (x << 2))) - (32 & (x - 1))); }
static inline int32_t R_REG   (int32_t x){ return ((64 & (64 - (x << 2))) - (64 & (x - 1))); }
static inline int32_t ACT_OF  (int32_t x){ return ((1 + ((4 - (x >> 1)) >> 2)) ^ ((4 - x) & (2 ^ (x >> 1)))); }
static inline int32_t EMIT    (int32_t x){ return (x & (-x)); }
#define FLOOR 128                               /* rung 7: PASS, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_HOLD(x & 0x20) | R_GATE(x & 0x01) | R_REVERT(x & 0xC0) | R_COOL(x & 0x40)
         | R_EVID(x & 0x06) | R_CNB(x & 0x0A) | R_REG(x & 0x12) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t relabel2_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t relabel2_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int win=x&1, wrong=(x>>1)&1, evid=(x>>2)&1, cnb=(x>>3)&1, reg=(x>>4)&1;
    int prot=(x>>5)&1, recent=(x>>6)&1, undone=(x>>7)&1;
    if (prot)                        return 2;   /* V1 */
    if (!win)                        return 0;   /* V2 */
    if (recent && undone)            return 3;   /* V3 */
    if (recent)                      return 0;   /* V4 */
    if (wrong && evid)               return 1;   /* V5 */
    if (wrong && cnb)                return 1;   /* V6 */
    if (wrong && reg)                return 1;   /* V7 */
    return 0; }                                  /* V8 */

#define B(x,i) (((x)>>(i))&1)
enum { WIN=0, WRONG=1, EVID=2, CNB=3, REG=4, PROT=5, RECENT=6, UNDONE=7 };
static int reach5(int x)                         /* the spec's body facts */
{   return (!B(x,WRONG)||B(x,WIN)) && (!B(x,EVID)||B(x,WRONG)) && (!B(x,UNDONE)||B(x,RECENT))
        && (!B(x,CNB)||B(x,WIN)) && (!B(x,REG)||B(x,WIN)); }
static int reach6(int x){ return reach5(x) && (!B(x,UNDONE)||B(x,WIN)); }   /* + B6 */

static int fails=0;
static void rule(const char*n,int b){ printf("    %-68s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    relabel2_act(x)
#define FLIP(x,i) relabel2_act((x) ^ (1<<(i)))

static void demands(int x, int d[9])
{   int win=B(x,WIN), wrong=B(x,WRONG), evid=B(x,EVID), cnb=B(x,CNB), reg=B(x,REG);
    int prot=B(x,PROT), recent=B(x,RECENT), undone=B(x,UNDONE), j, any=0;
    d[1] = prot                                         ? 2 : -1;   /* V1 */
    d[2] = (!win && !prot)                              ? 0 : -1;   /* V2 */
    d[3] = (recent && undone && !prot)                  ? 3 : -1;   /* V3 */
    d[4] = (recent && !undone && !prot)                 ? 0 : -1;   /* V4 */
    d[5] = (win && wrong && evid && !prot && !recent)   ? 1 : -1;   /* V5 */
    d[6] = (win && wrong && cnb  && !prot && !recent)   ? 1 : -1;   /* V6 */
    d[7] = (win && wrong && reg  && !prot && !recent)   ? 1 : -1;   /* V7 */
    for(j=1;j<=7;j++) if(d[j]>=0) any=1;
    d[8] = any ? -1 : 0;                                            /* V8 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE RELABEL LAW v2  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole masked domain");
    {   int c[9]={0},v;
        for(x=0;x<256;x++){
            v=R_HOLD(x&0x20);   if(v!=0&&v!=1)   c[0]++;
            v=R_GATE(x&0x01);   if(v!=0&&v!=2)   c[1]++;
            v=R_REVERT(x&0xC0); if(v!=0&&v!=4)   c[2]++;
            v=R_COOL(x&0x40);   if(v!=0&&v!=8)   c[3]++;
            v=R_EVID(x&0x06);   if(v!=0&&v!=16)  c[4]++;
            v=R_CNB(x&0x0A);    if(v!=0&&v!=32)  c[5]++;
            v=R_REG(x&0x12);    if(v!=0&&v!=64)  c[6]++;
            v=ACTMASK(x);       if(v<128||v>255) c[7]++; }
        for(x=128;x<256;x++){ v=EMIT(x); if(v<=0||v>128||(v&(v-1))||!(x&v)||(x&(v-1))) c[8]++; }
        rule("R_HOLD  (x&0x20) in {0,1}",c[0]);
        rule("R_GATE  (x&0x01) in {0,2}",c[1]);
        rule("R_REVERT(x&0xC0) in {0,4}",c[2]);
        rule("R_COOL  (x&0x40) in {0,8}",c[3]);
        rule("R_EVID  (x&0x06) in {0,16}",c[4]);
        rule("R_CNB   (x&0x0A) in {0,32}",c[5]);
        rule("R_REG   (x&0x12) in {0,64}",c[6]);
        rule("the mask lies in 128..255 on every word (floor set)",c[7]);
        rule("EMIT on 128..255 is the lowest set bit, a power of two <= 128",c[8]);
        { int h=0; for(x=0;x<8;x++){ v=ACT_OF(x); if(v<0||v>3) h++; }
          rule("ACT_OF on ALL eight rungs lands in 0..3 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<8;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int v1=0,v2=0,v3=0,v3w=0,v3r=0,v4=0,v5=0,v6=0,v7=0,v8=0,exr=0,exv=0;
        int s1=0,s2=0,s3=0,s4=0,s5=0,hp=0;
        for(x=0;x<256;x++){
            int win=B(x,WIN), wrong=B(x,WRONG), evid=B(x,EVID), cnb=B(x,CNB), reg=B(x,REG);
            int prot=B(x,PROT), recent=B(x,RECENT), undone=B(x,UNDONE), a=ACT(x), cov;
            if(prot && a!=2)                                              v1++;
            if(!win && !prot && a!=0)                                     v2++;
            if(recent && undone && !prot && win && a!=3)                  v3w++;
            if(recent && undone && !prot && reach6(x) && a!=3)            v3r++;
            if(recent && undone && !prot && !win)                         v3++;
            if(recent && !undone && !prot && a!=0)                        v4++;
            if(win&&wrong&&evid&&!prot&&!recent && a!=1)                  v5++;
            if(win&&wrong&&cnb &&!prot&&!recent && a!=1)                  v6++;
            if(win&&wrong&&reg &&!prot&&!recent && a!=1)                  v7++;
            cov = prot || (!win&&!prot) || (recent&&!prot)
               || (win&&wrong&&(evid||cnb||reg)&&!prot&&!recent);
            if(!cov && a!=0)                                              v8++;
            if((a==1) != (win&&wrong&&(evid||cnb||reg)&&!prot&&!recent))  exr++;
            if((a==3) != (win&&recent&&undone&&!prot))                    exv++;
            if(a==1 && !(win&&wrong))                                     s1++;
            if(prot && a!=2)                                              s2++;
            if(a==1 && recent)                                            s3++;
            if(a==3 && !undone)                                           s4++;
            if(a==1 && !(evid||cnb||reg))                                 s5++;
            if((a==2) != prot)                                            hp++; }
        rule("V1  PROTECTED -> HOLD, every one of the 256 words",v1);
        rule("V2  ~WINNER & ~PROTECTED -> PASS, every word",v2);
        rule("V3  RECENT & UNDONE & ~PROTECTED -> REVERT, every word with WINNER",v3w);
        rule("V3  ... every reachable word (B6: UNDONE => WINNER)",v3r);
        printf("      (the %d words with UNDONE on a non-winner go to V2: PASS -- unreachable by B6)\n",v3);
        rule("V4  RECENT & ~UNDONE & ~PROTECTED -> PASS, every word",v4);
        rule("V5  WINNER&WRONG&EVIDENCE&~PROT&~RECENT -> RELABEL, every word",v5);
        rule("V6  WINNER&WRONG&CONFIRMED_NB&~PROT&~RECENT -> RELABEL, every word",v6);
        rule("V7  WINNER&WRONG&REGIME&~PROT&~RECENT -> RELABEL, every word",v7);
        rule("V8  every word no rule covers -> PASS",v8);
        rule("RELABEL iff WINNER&WRONG&(EVID|CNB|REGIME)&~PROT&~RECENT, all 256",exr);
        rule("REVERT  iff WINNER&RECENT&UNDONE&~PROT, all 256",exv);
        rule("V9a no RELABEL without WINNER & WRONG, all 256",s1);
        rule("V9b nothing changes on PROTECTED words (HOLD), all 256",s2);
        rule("V9c no RELABEL while RECENT, all 256",s3);
        rule("V9d REVERT only when UNDONE, all 256",s4);
        rule("V9e without EVIDENCE, CONFIRMED_NB or REGIME nothing relabels, all 256",s5);
        rule("HOLD exactly on PROTECTED words",hp); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int c5=0,c6=0,c23=0; int d[9],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=8;j++) for(k=j+1;k<=8;k++)
                if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]){ conflict=1; if(j==2&&k==3&&reach5(x)) c23++; }
            if(conflict && reach5(x)) c5++;
            if(conflict && reach6(x)) c6++; }
        printf("      under the spec's five body facts: %d reachable word(s) carry a conflict (V2 vs V3 on %d)\n",c5,c23);
        rule("with B6 (UNDONE => WINNER): no conflict on any reachable word",c6); }

    puts("\n  THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0,f=0,g=0,pairs=0;
        for(x=0;x<256;x++){
            for(i=0;i<8;i++) if(i!=PROT && B(x,PROT) && FLIP(x,i)!=ACT(x)) a++;
            if(!B(x,WIN) && !B(x,PROT))
                for(i=1;i<8;i++) if(i!=PROT && FLIP(x,i)!=ACT(x)) b++;
            if(B(x,RECENT)&&!B(x,UNDONE)&&!B(x,PROT))
                for(i=WRONG;i<=REG;i++) if(FLIP(x,i)!=ACT(x)) c++;
            if(!B(x,WRONG) && (FLIP(x,EVID)!=ACT(x)||FLIP(x,CNB)!=ACT(x)||FLIP(x,REG)!=ACT(x))) d++;
            if(B(x,EVID) && (FLIP(x,CNB)!=ACT(x)||FLIP(x,REG)!=ACT(x))) e++;
            if(B(x,CNB)  && (FLIP(x,EVID)!=ACT(x)||FLIP(x,REG)!=ACT(x))) e++;
            if(B(x,REG)  && (FLIP(x,EVID)!=ACT(x)||FLIP(x,CNB)!=ACT(x))) e++;
            if(!B(x,RECENT) && FLIP(x,UNDONE)!=ACT(x)) f++;
            if(reach6(x) && reach6(x^1)){ pairs++; if(FLIP(x,WIN)!=ACT(x)) g++; } }
        rule("I1 on PROTECTED words every other bit is inert",a);
        rule("I2 on a non-winner every bit but PROTECTED is inert",b);
        rule("I3 while cooling (RECENT & ~UNDONE) WRONG..REGIME are inert",c);
        rule("I4 EVIDENCE, CONFIRMED_NB, REGIME are inert without WRONG",d);
        rule("I5 each of EVIDENCE, CONFIRMED_NB, REGIME is inert when another is set",e);
        rule("I6 UNDONE is inert without RECENT (nothing to undo)",f);
        printf("      I7 WINNER over its %d reachable pairs:\n",pairs/2);
        rule("I7 WINNER is inert on every reachable pair (the other facts imply it)",g); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GR[5]={WIN,WRONG,EVID,CNB,REG}; const char*NR[5]={"WINNER","WRONG","EVIDENCE","CONF_NB","REGIME"};
        const int GV[3]={WIN,RECENT,UNDONE};      const char*NV[3]={"WINNER","RECENT","UNDONE"};
        int p=0,h1=0,h2=0,h3=0;
        for(i=0;i<5;i++){ int on=0,off=0; char nm[90];
            for(x=0;x<256;x++){
                if(ACT(x)==1 && ACT(x|(1<<GR[i]))!=1)                  on++;
                if(B(x,GR[i]) && ACT(x)!=1 && ACT(x&~(1<<GR[i]))==1)   off++; }
            snprintf(nm,sizeof nm,"gate of RELABEL %-8s: on never leaves it, off never enters",NR[i]);
            rule(nm,on+off); }
        for(i=0;i<3;i++){ int on=0,off=0; char nm[90];
            for(x=0;x<256;x++){
                if(ACT(x)==3 && ACT(x|(1<<GV[i]))!=3)                  on++;
                if(B(x,GV[i]) && ACT(x)!=3 && ACT(x&~(1<<GV[i]))==3)   off++; }
            snprintf(nm,sizeof nm,"gate of REVERT  %-8s: on never leaves it, off never enters",NV[i]);
            rule(nm,on+off); }
        for(x=0;x<256;x++){
            if(ACT(x|(1<<PROT))!=2)                                    p++;
            if(ACT(x)!=1 && ACT(x|(1<<RECENT))==1)                     h1++;
            if(ACT(x)!=1 && ACT(x|(1<<UNDONE))==1)                     h2++;
            if(ACT(x)!=3 && ACT(x)!=1 && ACT(x|(1<<RECENT))!=ACT(x) && ACT(x|(1<<RECENT))!=3) h3++; }
        rule("hazard PROTECTED: turning it on always gives HOLD",p);
        rule("hazard RECENT   : turning it on never creates a RELABEL",h1);
        rule("hazard UNDONE   : turning it on never creates a RELABEL",h2);
        rule("hazard RECENT   : it moves only RELABEL -> PASS/REVERT, or -> REVERT",h3); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"WINNER","WRONG","EVIDENCE","CONF_NB","REGIME","PROTECTED","RECENT","UNDONE"};
        for(i=0;i<8;i++){ int n=0,nr=0;
            for(x=0;x<256;x++){
                if(FLIP(x,i)!=ACT(x)) n++;
                if(reach6(x) && reach6(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
            printf("      bit %d %-9s changes the act on %3d of 256 words, on %3d reachable words\n",i,BN[i],n,nr); } }

    puts("\n  THE ACT PARTITION");
    {   int c[4]={0},c5[4]={0},c6[4]={0},n5=0,n6=0;
        const char*AN[4]={"PASS","RELABEL","HOLD","REVERT"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++;
            if(reach5(x)){ c5[a]++; n5++; }
            if(reach6(x)){ c6[a]++; n6++; } }
        for(i=0;i<4;i++) printf("      act %d  %-8s all 256: %3d   reachable (5 facts): %3d   (6 facts): %3d\n",
                                i,AN[i],c[i],c5[i],c6[i]);
        printf("      reachable words: %d under the spec's five facts, %d with B6\n",n5,n6);
        rule("partition: PASS 98, RELABEL 14, HOLD 128, REVERT 16 over all 256",
             !(c[0]==98 && c[1]==14 && c[2]==128 && c[3]==16)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=relabel2_act((int32_t)u), r=relabel2_rung((int32_t)u);
            if(a<0||a>3)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>7)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..3",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..7",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
