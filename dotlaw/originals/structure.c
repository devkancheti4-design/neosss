/* ===========================================================================
   THE STRUCTURE LAW.  For ONE symbol cell at ONE consolidation round.
   One byte of measured facts in;  one act out, 0..4.
       0 FOLLOW  ordinary jar physics (not a symbol cell)
       1 HOLD    nothing changes
       2 MOVE    theta += 0.5 * wrap(consensus - theta), per coordinate
       3 RESEED  fresh random phases; residual record restarts; reseeds += 1
       4 LOCK    LOCKED = 1: the position is structure, never moves again
   x = SYMBOL | INVOLVED<<1 | FITS<<2 | AGREE<<3 | IMPROVING<<4
     | STUCK<<5 | LOCKED<<6 | PROTECTED<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (9 lanes), every organism of every colony ticked and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_GATE    ((x + 1) - (x + x))                                       4 evals
     R_KEEP    ((2 - x) + (x & ((2 - x) >> 7)))                        807 evals
     R_REFINE  (x & (x >> 2))                                           64 evals
     R_LOCK    (x & (x + x))                                            47 evals
     R_FITS    ((x + x) + (x + x))                                       2 evals
     R_AGREE   ((x + x) + (x + x))                                       2 evals
     R_STUCK   (x - (-x))                                                3 evals
     ACT_OF    ((1 & ((x + 1) >> 2)) + (x & (2 - ((x - 6) >> 3))))   130,733 evals
     EMIT      (x & (-x))                                                7 evals
   R_FITS and R_AGREE are two lanes, posed apart, and the sphere returned the
   same text for both: each scales its masked bit by 4 into its rung.
   R_STUCK was first answered by (x + x) in ONE evaluation with no organism
   ticking; re-posed with '+' withheld, the colony composed (x - (-x)) and
   every organism turned.  THE PROOF is in structure_proof/: author_lanes.py
   and repose_stuck.py (the poses), authoring.log (the sphere's live output),
   lanes.json (every record), verify_proof.py and its verdict
   proof_result.txt.

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to the
   bits it reads, returning its rung bit IN PLACE; the mask is a plain OR.  The
   act map was posed WHOLE (8 rungs; the REASONING law showed that at 8 rungs
   it comes back, and costs less than a cut):
     rung 0  FOLLOW  ~SYMBOL                              R_GATE  (x & 0x01) ->   1
     rung 1  HOLD    LOCKED | PROTECTED | ~INVOLVED       R_KEEP  (x & 0xC2) ->   2
     rung 2  MOVE    FITS & IMPROVING                     R_REFINE(x & 0x14) ->   4
     rung 3  LOCK    FITS & AGREE                         R_LOCK  (x & 0x0C) ->   8
     rung 4  HOLD    FITS                                 R_FITS  (x & 0x04) ->  16
     rung 5  MOVE    AGREE                                R_AGREE (x & 0x08) ->  32
     rung 6  RESEED  STUCK                                R_STUCK (x & 0x20) ->  64
     rung 7  MOVE    the floor, always set                                      128
   act = ACT_OF(ctz(EMIT(mask))).  SYMBOL, INVOLVED, ~LOCKED, ~PROTECTED, ~FITS
   and ~AGREE are not written into the lower terms: the rungs above take every
   word without them.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 128..255,
   so the rung is 0..7.  ACT_OF was posed on ALL EIGHT rungs (0,1,2,4,1,2,3,2),
   and its contract is checked on that domain, as is every term lane's on its
   whole masked domain.  No value can leave 0..4.

   S11, THE ORDER AND WHY.
     S1 FIRST.  The law must never touch an ordinary dot.
     S2 AND S3 NEXT, as one HOLD rung.  A LOCKED or PROTECTED position is
     structure that other answers already rest on, so nothing may move or
     reseed it, whatever its facts say now.  A cell in fewer than 2 facts has
     no consensus to follow.  Both are absolute, so they sit above every
     measurement of fit, agreement or progress.
     REFINE (S5) ABOVE LOCK (S4).  The two are exclusive (IMPROVING vs
     ~IMPROVING), and the order states the rule: a position that still
     improves has not reached its fixed point, so it keeps moving.  LOCK
     comes only when it fits, agrees, and has stopped improving.
     S4b BELOW LOCK.  FITS without AGREE never arises (every exact fact makes
     every target the cell's own position), but if a fault produced it, the
     LOCK term needs AGREE, so it falls to HOLD and never locks.
     WHY A CELL WHOSE FACTS AGREE MOVES EVEN WHEN IT DOES NOT FIT (S6).  Its
     targets are where its PARTNERS' current positions say it belongs.  AGREE
     means they all name the same place, so the residual is large only
     because the cell has not gone there yet.  Moving half way is the step
     that makes its facts compose, and it needs nothing from the cell itself.
     WHY A DISAGREEING CELL KEEPS MOVING AND RESEEDS ONLY WHEN STUCK (S7, S8).
     Its targets disagree, but they are measured against partners that are
     themselves still moving, so the disagreement may be transient: as the
     partners settle, its targets converge.  RESEED throws away everything
     the cell has gathered, so it is the last resort: only when its residual
     has not fallen for 5 rounds, which is a frustrated configuration that
     moving cannot leave.  STUCK is ignored whenever the cell FITS or AGREEs,
     so a cell with a good position is never reseeded.
     MOVE IS THE FLOOR (S7).  An involved, free, disagreeing cell that is not
     stuck keeps searching.

   NO TWO RULES DEMAND DIFFERENT ACTS ON ANY WORD AT ALL, reachable or not.
   S1-S8 partition the 256 words: every pair is separated by SYMBOL, LOCKED,
   PROTECTED, INVOLVED, FITS, AGREE, IMPROVING or STUCK.  So no body fact is
   needed for consistency.

   THE BODY owns every number and decides nothing; the acts are as listed at
   the top.  Answering (compose LOCKED positions, LAND at mean cosine >= 0.9,
   else abstain) is the body's, never a law act.

   BUILD  cc -O2 -Wall -Wextra -Werror -o structure structure.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_GATE  (int32_t x){ return ((x + 1) - (x + x)); }
static inline int32_t R_KEEP  (int32_t x){ return ((2 - x) + (x & ((2 - x) >> 7))); }
static inline int32_t R_REFINE(int32_t x){ return (x & (x >> 2)); }
static inline int32_t R_LOCK  (int32_t x){ return (x & (x + x)); }
static inline int32_t R_FITS  (int32_t x){ return ((x + x) + (x + x)); }
static inline int32_t R_AGREE (int32_t x){ return ((x + x) + (x + x)); }
static inline int32_t R_STUCK (int32_t x){ return (x - (-x)); }
static inline int32_t ACT_OF  (int32_t x){ return ((1 & ((x + 1) >> 2)) + (x & (2 - ((x - 6) >> 3)))); }
static inline int32_t EMIT    (int32_t x){ return (x & (-x)); }
#define FLOOR 128                               /* rung 7: MOVE, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_GATE(x & 0x01) | R_KEEP(x & 0xC2) | R_REFINE(x & 0x14) | R_LOCK(x & 0x0C)
         | R_FITS(x & 0x04) | R_AGREE(x & 0x08) | R_STUCK(x & 0x20) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t structure_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t structure_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int sy=x&1, in=(x>>1)&1, fi=(x>>2)&1, ag=(x>>3)&1, im=(x>>4)&1, st=(x>>5)&1, lo=(x>>6)&1, pr=(x>>7)&1;
    if (!sy)              return 0;   /* S1  */
    if (lo || pr)         return 1;   /* S2  */
    if (!in)              return 1;   /* S3  */
    if (fi && im)         return 2;   /* S5  */
    if (fi && ag)         return 4;   /* S4  */
    if (fi)               return 1;   /* S4b */
    if (ag)               return 2;   /* S6  */
    if (st)               return 3;   /* S8  */
    return 2; }                       /* S7  */

#define B(x,i) (((x)>>(i))&1)
enum { SY=0, IN=1, FI=2, AG=3, IM=4, ST=5, LO=6, PR=7 };
static int reach(int x)                         /* exactly the spec's body facts */
{   return (!B(x,FI) || B(x,AG)) && !(B(x,ST) && B(x,FI))
        && (B(x,IN) || !(B(x,FI)||B(x,AG)||B(x,IM)||B(x,ST))); }

static int fails=0;
static void rule(const char*n,int b){ printf("    %-72s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    structure_act(x)
#define FLIP(x,i) structure_act((x) ^ (1<<(i)))

static void demands(int x, int d[11])
{   int sy=B(x,SY), in=B(x,IN), fi=B(x,FI), ag=B(x,AG), im=B(x,IM), st=B(x,ST), lo=B(x,LO), pr=B(x,PR);
    int fr = sy && !lo && !pr;                                  /* a free symbol cell */
    d[1]  = !sy                                   ? 0 : -1;     /* S1  */
    d[2]  = (sy && (lo || pr))                    ? 1 : -1;     /* S2  */
    d[3]  = (fr && !in)                           ? 1 : -1;     /* S3  */
    d[4]  = (fr && in && fi && ag && !im)         ? 4 : -1;     /* S4  */
    d[5]  = (fr && in && fi && !ag && !im)        ? 1 : -1;     /* S4b */
    d[6]  = (fr && in && fi && im)                ? 2 : -1;     /* S5  */
    d[7]  = (fr && in && !fi && ag)               ? 2 : -1;     /* S6  */
    d[8]  = (fr && in && !fi && !ag && !st)       ? 2 : -1;     /* S7  */
    d[9]  = (fr && in && !fi && !ag && st)        ? 3 : -1;     /* S8  */
    d[0] = 0; d[10] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE STRUCTURE LAW  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole domain");
    {   int c[9]={0},v;
        for(x=0;x<256;x++){
            v=R_GATE(x&0x01);   if(v!=0&&v!=1)    c[0]++;
            v=R_KEEP(x&0xC2);   if(v!=0&&v!=2)    c[1]++;
            v=R_REFINE(x&0x14); if(v!=0&&v!=4)    c[2]++;
            v=R_LOCK(x&0x0C);   if(v!=0&&v!=8)    c[3]++;
            v=R_FITS(x&0x04);   if(v!=0&&v!=16)   c[4]++;
            v=R_AGREE(x&0x08);  if(v!=0&&v!=32)   c[5]++;
            v=R_STUCK(x&0x20);  if(v!=0&&v!=64)   c[6]++;
            v=ACTMASK(x);       if(v<128||v>255)  c[7]++; }
        for(x=128;x<256;x++){ v=EMIT(x); if(v<=0||v>128||(v&(v-1))||!(x&v)||(x&(v-1))) c[8]++; }
        rule("R_GATE  (x&0x01) in {0,1}",c[0]);
        rule("R_KEEP  (x&0xC2) in {0,2}",c[1]);
        rule("R_REFINE(x&0x14) in {0,4}",c[2]);
        rule("R_LOCK  (x&0x0C) in {0,8}",c[3]);
        rule("R_FITS  (x&0x04) in {0,16}",c[4]);
        rule("R_AGREE (x&0x08) in {0,32}",c[5]);
        rule("R_STUCK (x&0x20) in {0,64}",c[6]);
        rule("the mask lies in 128..255 on every word (floor set)",c[7]);
        rule("EMIT on 128..255 is the lowest set bit, a power of two <= 128",c[8]);
        { const int T[8]={0,1,2,4,1,2,3,2}; int h=0;
          for(x=0;x<8;x++) if(ACT_OF(x)!=T[x] || ACT_OF(x)<0 || ACT_OF(x)>4) h++;
          rule("ACT_OF on ALL eight rungs is the posed table, in 0..4 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<8;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL (every one on all 256 words)");
    {   int w[10]={0}, s[6]={0}, d[11], j;
        const char*SN[10]={"","S1  ~SYMBOL -> FOLLOW","S2  SYMBOL & (LOCKED | PROTECTED) -> HOLD",
            "S3  SYMBOL & ~INVOLVED & ~LOCKED & ~PROTECTED -> HOLD",
            "S4  ..INVOLVED & FITS & AGREE & ~IMPROVING.. -> LOCK",
            "S4b ..INVOLVED & FITS & ~AGREE & ~IMPROVING.. -> HOLD (never LOCK)",
            "S5  ..INVOLVED & FITS & IMPROVING.. -> MOVE",
            "S6  ..INVOLVED & ~FITS & AGREE.. -> MOVE",
            "S7  ..INVOLVED & ~FITS & ~AGREE & ~STUCK.. -> MOVE",
            "S8  ..INVOLVED & ~FITS & ~AGREE & STUCK.. -> RESEED"};
        for(x=0;x<256;x++){
            int in=B(x,IN), fi=B(x,FI), ag=B(x,AG), st=B(x,ST), lo=B(x,LO), pr=B(x,PR);
            int a=ACT(x);
            demands(x,d);
            for(j=1;j<=9;j++) if(d[j]>=0 && a!=d[j]) w[j]++;
            if(a==4 && !(in && fi && ag))                   s[0]++;
            if(a==3 && (fi || ag))                          s[1]++;
            if((lo || pr) && B(x,SY) && a!=1)               s[2]++;
            if(a==3 && !st)                                 s[3]++;
            if((a==2 || a==3) && !in)                       s[4]++; }
        for(j=1;j<=9;j++) rule(SN[j],w[j]);
        rule("S9  no LOCK without INVOLVED & FITS & AGREE",s[0]);
        rule("S9  no RESEED of a cell that FITS or AGREEs",s[1]);
        rule("S9  no act but HOLD on a LOCKED or PROTECTED cell",s[2]);
        rule("S9  RESEED only when STUCK",s[3]);
        rule("S9  MOVE and RESEED only when INVOLVED",s[4]); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int ca=0,cr=0; int d[11],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=9;j++) for(k=j+1;k<=9;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) conflict=1;
            if(conflict) ca++;
            if(conflict && reach(x)) cr++; }
        rule("no conflict on ANY of the 256 words (the rules partition them)",ca);
        rule("hence none on a reachable word",cr); }

    puts("\n  S10, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0;
        for(x=0;x<256;x++){
            if((B(x,FI)||B(x,AG)) && FLIP(x,ST)!=ACT(x))                         a++;
            if(!B(x,FI) && FLIP(x,IM)!=ACT(x))                                   b++;
            if(!B(x,IN) && (FLIP(x,AG)!=ACT(x)||FLIP(x,IM)!=ACT(x)||FLIP(x,ST)!=ACT(x)||FLIP(x,FI)!=ACT(x))) c++;
            if(!B(x,SY)) for(i=1;i<8;i++) if(FLIP(x,i)!=ACT(x))                  d++;
            if(B(x,SY)&&(B(x,LO)||B(x,PR))) for(i=1;i<6;i++) if(FLIP(x,i)!=ACT(x)) e++; }
        rule("S10 STUCK is ignored when FITS or AGREE",a);
        rule("S10 IMPROVING is ignored when ~FITS",b);
        rule("S10 FITS, AGREE, IMPROVING, STUCK are ignored when ~INVOLVED",c);
        rule("S10 every fact but SYMBOL is ignored when ~SYMBOL",d);
        rule("    on a LOCKED or PROTECTED cell INVOLVED..STUCK are ignored",e); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GL[4]={SY,IN,FI,AG}; const int GR[3]={SY,IN,ST};
        int gs=0,gl=0,gr=0,h1=0,h2=0,h3=0,h4=0,h5=0;
        for(x=0;x<256;x++){
            int a=ACT(x);
            if(!B(x,SY) && a!=0)                                          gs++;
            for(i=0;i<4;i++){ if(a==4 && ACT(x|(1<<GL[i]))!=4) gl++;
                              if(B(x,GL[i]) && a!=4 && ACT(x&~(1<<GL[i]))==4) gl++; }
            for(i=0;i<3;i++){ if(a==3 && ACT(x|(1<<GR[i]))!=3) gr++;
                              if(B(x,GR[i]) && a!=3 && ACT(x&~(1<<GR[i]))==3) gr++; }
            if(B(x,SY) && (ACT(x|(1<<LO))!=1 || ACT(x|(1<<PR))!=1))       h1++;   /* LOCKED, PROTECTED: HOLD */
            if(a!=4 && ACT(x|(1<<IM))==4)                                 h2++;   /* IMPROVING never creates LOCK */
            if(a!=3 && (ACT(x|(1<<FI))==3 || ACT(x|(1<<AG))==3))          h3++;   /* FITS, AGREE never create RESEED */
            if(a!=3 && ACT(x|(1<<IM))==3)                                 h4++;   /* IMPROVING never creates RESEED */
            if(a!=4 && ACT(x|(1<<ST))==4)                                 h5++; } /* STUCK never creates LOCK */
        rule("gate SYMBOL   : without it, FOLLOW",gs);
        rule("gate of LOCK   SYMBOL, INVOLVED, FITS, AGREE: on never leaves, off never enters",gl);
        rule("gate of RESEED SYMBOL, INVOLVED, STUCK: on never leaves, off never enters",gr);
        rule("hazard LOCKED, PROTECTED: turning either on gives HOLD",h1);
        rule("hazard IMPROVING: turning it on never creates a LOCK",h2);
        rule("hazard FITS, AGREE: turning either on never creates a RESEED",h3);
        rule("hazard IMPROVING: turning it on never creates a RESEED",h4);
        rule("hazard STUCK    : turning it on never creates a LOCK",h5); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"SYMBOL","INVOLVED","FITS","AGREE","IMPROVING","STUCK","LOCKED","PROTECTED"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0,nr=0;
            for(x=0;x<256;x++){
                if(FLIP(x,i)!=ACT(x)) n++;
                if(reach(x) && reach(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
            printf("      bit %d %-9s changes the act on %3d of 256 words, on %3d reachable words\n",i,BN[i],n,nr);
            if(!nr) zero++; }
        rule("no bit is inert on reachable words",zero); }

    puts("\n  THE ACT PARTITION");
    {   int c[5]={0},cr[5]={0},n=0;
        const char*AN[5]={"FOLLOW","HOLD","MOVE","RESEED","LOCK"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
        for(i=0;i<5;i++) printf("      act %d  %-6s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
        printf("      reachable words: %d of 256\n",n);
        rule("partition: FOLLOW 128, HOLD 114, MOVE 10, RESEED 2, LOCK 2 over all 256",
             !(c[0]==128 && c[1]==114 && c[2]==10 && c[3]==2 && c[4]==2)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=structure_act((int32_t)u), r=structure_rung((int32_t)u);
            if(a<0||a>4)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>7)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..4",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..7",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
