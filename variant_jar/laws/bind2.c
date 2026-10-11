/* ===========================================================================
   THE BIND LAW v2.  For ONE link slot of ONE concept cell at the end of ONE
   window, run BEFORE the relate law.  One byte of measured facts in;  one
   act out, 0..4.
       0 PASS    the relate law decides for this slot as before
       1 BIND    set the BOUND latch
       2 DROP    empty the slot (counts reset)
       3 HOLD    nothing about the slot changes in this window
       4 UNBIND  clear the BOUND latch (the link stays and must prove itself again)
   x = LINKED | RECURRED<<1 | BEYOND<<2 | EXCESS2<<3 | PERSIST<<4
     | MATURE<<5 | BOUND<<6 | BELOW<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (7 lanes, 7 resets + 1 re-pose), every organism of every
   colony ticked and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_GATE    ((x + 1) - (x + x))                                4 evals
     R_UNBIND  ((2 & (2 - (x >> 6))) - (2 & ((x - 2) >> 7)))    625 evals
     R_HOLD    (x >> 4)                                           8 evals
     R_DROP    (x >> 4)                                           8 evals
     R_BIND    ((x & 16) - (x & (16 & (x + 2))))                885 evals
     ACT_OF    ((5 & (x | (x + 3))) - (x | ((5 - x) >> 2)))  18,438 evals
     EMIT      (x & (-x))                                         7 evals
   R_GATE was first answered by (1 - x) in ONE evaluation with no organism
   ticking; with the constant 1 withheld, the colony composed it and every
   organism turned.  The four-bit BIND term was posed whole and did NOT
   starve.  The sphere read the four bits through one carry: x + 2 reaches
   bit 4 only when bits 1-3 are all set.

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to
   the bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
     rung 0  PASS    ~LINKED                               R_GATE  (x & 0x01) -> 1 / 0
     rung 1  UNBIND  BOUND & BELOW                         R_UNBIND(x & 0xC0) -> 2 / 0
     rung 2  HOLD    BOUND                                 R_HOLD  (x & 0x40) -> 4 / 0
     rung 3  DROP    BELOW                                 R_DROP  (x & 0x80) -> 8 / 0
     rung 4  BIND    RECURRED & BEYOND & EXCESS2 & PERSIST R_BIND  (x & 0x1E) -> 16 / 0
     rung 5  PASS    the floor, always set                                       32
   act = ACT_OF(ctz(EMIT(mask))).  LINKED, ~BELOW and ~BOUND are not written
   into the lower terms: the rungs above take every word without them.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 32..63, so
   EMIT gives one of 1,2,...,32 and the rung is 0..5.  ACT_OF was posed on ALL
   SIX rungs (0,4,3,2,1,0), and each lane's contract is checked on its whole
   masked domain.

   C8, THE ORDER AND WHY.
     THE GATE (C1) FIRST.  Every other rule names LINKED, so the gate outranks
     them on no word where they apply, and C1 holds on all 256 words.  The body
     keeps the latch honest: emptying a slot (DROP, or the relate law's PRUNE)
     clears its latch, so a set latch never sits on an empty slot.
     UNBIND (C2) OVER HOLD (C3).  The two are exclusive (BELOW vs ~BELOW), and
     the HOLD term is written as BOUND alone so that the order carries the
     rule.  A bound link must ALWAYS be re-testable.  HOLD may protect a
     verified link from the relate law's fading, but never from the chance
     test; v1's "bound for ever" is what let 48% cross-class links stand.
     DROP (C4) OVER BIND (C5).  They are exclusive on reachable words (BEYOND
     and BELOW are exclusive); on a faulty word the reversible act wins.
     PASS IS THE FLOOR (C6).  A link still gathering evidence goes to the
     relate law.
   EACH BIND CONDITION, AND WHAT FAILS WITHOUT IT:
     RECURRED  For a rare pair E_ij -> 0, so z_M sqrt(E) and 2E both fall below
               1.  ONE co-occurrence then passes BEYOND and EXCESS2, and holds
               them at the next evaluation too (PERSIST).  Without RECURRED a
               single coincidence binds.
     BEYOND    (corrected) Without it, RECURRED & EXCESS2 & PERSIST bind n_ij = 3
               against E = 1.4: twice chance, but z = 1.35, which is ordinary
               chance.  Over thousands of slots that is the control's 9.6%.
               z_M = Phi^-1(1 - 0.001/M) holds the window's false-BEYOND rate
               at 0.1% across all M slots tested in it.
     EXCESS2   Without it, a FREQUENT concept (E = 400, M ~ 10^3, z_M ~ 4.4)
               binds on n_ij = 488, a 22% excess.  That is significant but
               small, the size a shared quarter or a layout regularity
               produces, and it fused v1's giant groups.  EXCESS2 asks for a
               large effect, not only a significant one.
     PERSIST   Without it, one evaluation's crossing binds.  With it, nothing
               binds on a single evaluation's evidence (C7): this window AND
               the previous evaluation must both be BEYOND.  NOTE: it does not
               correct for the number of windows; consecutive evaluations of
               one pair are strongly correlated.  The remaining multiple-look
               risk for K4 is named in the V-proposal.

   NO CONFLICT ON ANY REACHABLE WORD, WITH ONLY THE SPEC'S BODY FACTS.
   C4 vs C5 needs BEYOND & BELOW (exclusive).  C1 vs the rest is impossible
   (they all need LINKED), and so are C2/C3 vs C4/C5 (BOUND vs ~BOUND) and C2
   vs C3 (BELOW vs ~BELOW).

   INERT BITS.  MATURE is inert on all 256 words.  No rule reads it, and
   BELOW already requires it.  LINKED is inert on reachable pairs, because
   every other bit implies it.  It stays as the gate.  MATURE is the bit I
   would replace (the V-proposal printed by main).  The law keeps the spec's
   eight bits, because K1-K5 were fixed before any run.

   THE BODY owns every number and decides nothing:
     PASS    the relate law runs on this slot as before
     BIND    bound := 1                (macro-concepts use bound links only)
     DROP    slot := empty;  n_ij, n_i, n_j, N := 0;  bound := 0;  prev_beyond := 0
     HOLD    every count and the weight unchanged (the relate law also leaves it)
     UNBIND  bound := 0;  counts kept;  the link must pass C5 again
     every evaluation, whatever the act:  prev_beyond := BEYOND (unless DROP)

   BUILD  cc -O2 -Wall -Wextra -Werror -o bind2 bind2.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_GATE  (int32_t x){ return ((x + 1) - (x + x)); }
static inline int32_t R_UNBIND(int32_t x){ return ((2 & (2 - (x >> 6))) - (2 & ((x - 2) >> 7))); }
static inline int32_t R_HOLD  (int32_t x){ return (x >> 4); }
static inline int32_t R_DROP  (int32_t x){ return (x >> 4); }
static inline int32_t R_BIND  (int32_t x){ return ((x & 16) - (x & (16 & (x + 2)))); }
static inline int32_t ACT_OF  (int32_t x){ return ((5 & (x | (x + 3))) - (x | ((5 - x) >> 2))); }
static inline int32_t EMIT    (int32_t x){ return (x & (-x)); }
#define FLOOR 32                                /* rung 5: PASS, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_GATE(x & 0x01) | R_UNBIND(x & 0xC0) | R_HOLD(x & 0x40)
         | R_DROP(x & 0x80) | R_BIND(x & 0x1E) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t bind2_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t bind2_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int l=x&1, rec=(x>>1)&1, bey=(x>>2)&1, ex2=(x>>3)&1, per=(x>>4)&1;
    int bound=(x>>6)&1, below=(x>>7)&1;
    if (!l)                              return 0;   /* C1 */
    if (bound && below)                  return 4;   /* C2 */
    if (bound)                           return 3;   /* C3 */
    if (below)                           return 2;   /* C4 */
    if (rec && bey && ex2 && per)        return 1;   /* C5 */
    return 0; }                                      /* C6 */

#define B(x,i) (((x)>>(i))&1)
enum { LINKED=0, REC=1, BEY=2, EX2=3, PER=4, MAT=5, BOUND=6, BELOW=7 };
static int reach(int x)                          /* exactly the spec's body facts */
{   return (B(x,LINKED) || (x & 0xFE) == 0) && !(B(x,BEY) && B(x,BELOW)) && (!B(x,BELOW) || B(x,MAT)); }

static int fails=0;
static void rule(const char*n,int b){ printf("    %-68s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    bind2_act(x)
#define FLIP(x,i) bind2_act((x) ^ (1<<(i)))

static void demands(int x, int d[7])
{   int l=B(x,LINKED), rec=B(x,REC), bey=B(x,BEY), ex2=B(x,EX2), per=B(x,PER), bd=B(x,BOUND), bl=B(x,BELOW), j, any=0;
    d[1] = !l                                          ? 0 : -1;   /* C1 */
    d[2] = (l && bd && bl)                             ? 4 : -1;   /* C2 */
    d[3] = (l && bd && !bl)                            ? 3 : -1;   /* C3 */
    d[4] = (l && !bd && bl)                            ? 2 : -1;   /* C4 */
    d[5] = (l && !bd && rec && bey && ex2 && per)      ? 1 : -1;   /* C5 */
    for(j=1;j<=5;j++) if(d[j]>=0) any=1;
    d[6] = any ? -1 : 0;                                           /* C6 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE BIND LAW v2  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole masked domain");
    {   int c[7]={0},v;
        for(x=0;x<256;x++){
            v=R_GATE(x&0x01);   if(v!=0&&v!=1)  c[0]++;
            v=R_UNBIND(x&0xC0); if(v!=0&&v!=2)  c[1]++;
            v=R_HOLD(x&0x40);   if(v!=0&&v!=4)  c[2]++;
            v=R_DROP(x&0x80);   if(v!=0&&v!=8)  c[3]++;
            v=R_BIND(x&0x1E);   if(v!=0&&v!=16) c[4]++;
            v=ACTMASK(x);       if(v<32||v>63)  c[5]++; }
        for(x=32;x<64;x++){ v=EMIT(x); if(v<=0||v>32||(v&(v-1))||!(x&v)||(x&(v-1))) c[6]++; }
        rule("R_GATE  (x&0x01) in {0,1}",c[0]);
        rule("R_UNBIND(x&0xC0) in {0,2}",c[1]);
        rule("R_HOLD  (x&0x40) in {0,4}",c[2]);
        rule("R_DROP  (x&0x80) in {0,8}",c[3]);
        rule("R_BIND  (x&0x1E) in {0,16}",c[4]);
        rule("the mask lies in 32..63 on every word (floor set)",c[5]);
        rule("EMIT on 32..63 is the lowest set bit, a power of two <= 32",c[6]);
        { int h=0; for(x=0;x<6;x++){ v=ACT_OF(x); if(v<0||v>4) h++; }
          rule("ACT_OF on ALL six rungs lands in 0..4 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<6;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int c1=0,c2=0,c3=0,c4=0,c5=0,c5r=0,c6=0,ex=0,s1=0,s2=0,s3=0,s4=0;
        for(x=0;x<256;x++){
            int l=B(x,LINKED), rec=B(x,REC), bey=B(x,BEY), ex2=B(x,EX2), per=B(x,PER), bd=B(x,BOUND), bl=B(x,BELOW);
            int a=ACT(x), cov;
            if(!l && a!=0)                                         c1++;
            if(l && bd && bl && a!=4)                              c2++;
            if(l && bd && !bl && a!=3)                             c3++;
            if(l && !bd && bl && a!=2)                             c4++;
            if(l && !bd && rec&&bey&&ex2&&per && !bl && a!=1)      c5++;
            if(l && !bd && rec&&bey&&ex2&&per && reach(x) && a!=1) c5r++;
            cov = !l || bd || bl || (rec&&bey&&ex2&&per);
            if(!cov && a!=0)                                       c6++;
            if((a==1) != (l&&!bd&&!bl&&rec&&bey&&ex2&&per))        ex++;
            if(a==1 && !(rec&&bey&&ex2&&per))                      s1++;
            if((a==2||a==4) && !bl)                                s2++;
            if(a==2 && bd)                                         s3++;
            if(a==1 && !(per&&bey))                                s4++; }
        rule("C1  ~LINKED -> PASS, every one of the 256 words",c1);
        rule("C2  LINKED & BOUND & BELOW -> UNBIND, every word",c2);
        rule("C3  LINKED & BOUND & ~BELOW -> HOLD, every word",c3);
        rule("C4  LINKED & ~BOUND & BELOW -> DROP, every word",c4);
        rule("C5  LINKED&~BOUND&RECURRED&BEYOND&EXCESS2&PERSIST -> BIND, every reachable word",c5r);
        rule("C5  ... and on every word without BELOW",c5);
        rule("C6  every word no rule covers -> PASS",c6);
        rule("BIND iff LINKED&~BOUND&~BELOW&RECURRED&BEYOND&EXCESS2&PERSIST, all 256",ex);
        rule("C7a no BIND without all four of RECURRED, BEYOND, EXCESS2, PERSIST",s1);
        rule("C7b no DROP or UNBIND without BELOW",s2);
        rule("C7c never DROP a BOUND link (it is first UNBOUND)",s3);
        rule("C7d nothing binds on one evaluation (needs BEYOND now AND PERSIST)",s4); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int ca=0,cr=0; int d[7],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=6;j++) for(k=j+1;k<=6;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) conflict=1;
            if(conflict) ca++;
            if(conflict && reach(x)) cr++; }
        printf("      conflicts over all 256 words: %d (all C4 vs C5, BEYOND & BELOW)\n",ca);
        rule("with the spec's body facts only: no conflict on any reachable word",cr); }

    puts("\n  THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0,g=0,pairs=0;
        for(x=0;x<256;x++){
            if(FLIP(x,MAT)!=ACT(x)) a++;
            if(!B(x,LINKED)) for(i=1;i<8;i++) if(FLIP(x,i)!=ACT(x)) b++;
            if(B(x,BOUND))   for(i=REC;i<=MAT;i++) if(FLIP(x,i)!=ACT(x)) c++;
            if(B(x,BELOW)&&!B(x,BOUND)) for(i=REC;i<=MAT;i++) if(FLIP(x,i)!=ACT(x)) d++;
            for(i=REC;i<=PER;i++){
                int others = ((x & 0x1E) | (1<<i)) == 0x1E;      /* the other three set */
                if(!others && FLIP(x,i)!=ACT(x)) e++; }
            if(reach(x) && reach(x^1)){ pairs++; if(FLIP(x,LINKED)!=ACT(x)) g++; } }
        rule("I1 MATURE is inert on all 256 words  -> the bit to replace",a);
        rule("I2 on an empty slot every other bit is inert",b);
        rule("I3 on a BOUND link RECURRED..MATURE are inert (only BELOW votes)",c);
        rule("I4 on an unbound BELOW link RECURRED..MATURE are inert (DROP stands)",d);
        rule("I5 each bind condition is inert unless the other three hold",e);
        printf("      I6 LINKED over its %d reachable pairs:\n",pairs/2);
        rule("I6 LINKED is inert on every reachable pair (the other facts imply it)",g); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GB[5]={LINKED,REC,BEY,EX2,PER}; const char*NB[5]={"LINKED","RECURRED","BEYOND","EXCESS2","PERSIST"};
        const int GU[3]={LINKED,BOUND,BELOW};     const char*NU[3]={"LINKED","BOUND","BELOW"};
        const int GD[2]={LINKED,BELOW};           const char*ND[2]={"LINKED","BELOW"};
        int h1=0,h2=0,h3=0,h4=0;
        for(i=0;i<5;i++){ int on=0,off=0; char nm[90];
            for(x=0;x<256;x++){
                if(ACT(x)==1 && ACT(x|(1<<GB[i]))!=1)                 on++;
                if(B(x,GB[i]) && ACT(x)!=1 && ACT(x&~(1<<GB[i]))==1)  off++; }
            snprintf(nm,sizeof nm,"gate of BIND   %-8s: on never leaves it, off never enters",NB[i]);
            rule(nm,on+off); }
        for(i=0;i<3;i++){ int on=0,off=0; char nm[90];
            for(x=0;x<256;x++){
                if(ACT(x)==4 && ACT(x|(1<<GU[i]))!=4)                 on++;
                if(B(x,GU[i]) && ACT(x)!=4 && ACT(x&~(1<<GU[i]))==4)  off++; }
            snprintf(nm,sizeof nm,"gate of UNBIND %-8s: on never leaves it, off never enters",NU[i]);
            rule(nm,on+off); }
        for(i=0;i<2;i++){ int on=0,off=0; char nm[90];
            for(x=0;x<256;x++){
                if(ACT(x)==2 && !B(x,BOUND) && ACT(x|(1<<GD[i]))!=2)  on++;
                if(B(x,GD[i]) && ACT(x)!=2 && ACT(x&~(1<<GD[i]))==2)  off++; }
            snprintf(nm,sizeof nm,"gate of DROP   %-8s: on never leaves it, off never enters",ND[i]);
            rule(nm,on+off); }
        for(x=0;x<256;x++){
            if(ACT(x)!=1 && ACT(x|(1<<BOUND))==1)                      h1++;
            if(ACT(x|(1<<BOUND))==2)                                   h2++;
            if(ACT(x)!=1 && ACT(x|(1<<BELOW))==1)                      h3++;
            if(B(x,LINKED)&&B(x,BOUND)&&!B(x,BELOW) && ACT(x|(1<<BELOW))!=4) h4++; }
        rule("hazard BOUND: turning it on never creates a BIND",h1);
        rule("hazard BOUND: a bound word is never DROPped",h2);
        rule("hazard BELOW: turning it on never creates a BIND",h3);
        rule("hazard BELOW: on a bound link it moves HOLD -> UNBIND, nothing else",h4); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"LINKED","RECURRED","BEYOND","EXCESS2","PERSIST","MATURE","BOUND","BELOW"};
        for(i=0;i<8;i++){ int n=0,nr=0;
            for(x=0;x<256;x++){
                if(FLIP(x,i)!=ACT(x)) n++;
                if(reach(x) && reach(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
            printf("      bit %d %-9s changes the act on %3d of 256 words, on %3d reachable words\n",i,BN[i],n,nr); } }

    puts("\n  THE ACT PARTITION");
    {   int c[5]={0},cr[5]={0},n=0;
        const char*AN[5]={"PASS","BIND","DROP","HOLD","UNBIND"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
        for(i=0;i<5;i++) printf("      act %d  %-7s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
        printf("      reachable words: %d of 256\n",n);
        rule("partition: PASS 158, BIND 2, DROP 32, HOLD 32, UNBIND 32 over all 256",
             !(c[0]==158 && c[1]==2 && c[2]==32 && c[3]==32 && c[4]==32)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=bind2_act((int32_t)u), r=bind2_rung((int32_t)u);
            if(a<0||a>4)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>5)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..4",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..5",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    puts("\n  V-PROPOSAL (not applied; K1-K5 were fixed first)");
    puts("      MATURE is inert here (I1): BELOW already requires it.  Its slot could carry");
    puts("      BEYOND_T: n_ij >= E_ij + z sqrt(E_ij) with z corrected for M slots AND the");
    puts("      windows the slot has been tested (z = Phi^-1(1 - 0.001/(M T))), or an anytime");
    puts("      boundary.  z_M corrects across slots within a window; PERSIST only removes");
    puts("      one-evaluation crossings; neither corrects across windows (K4's remaining risk).");

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
