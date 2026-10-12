/* ===========================================================================
   THE STRUCTURE LAW v3.  For ONE symbol cell at ONE consolidation round.
   One byte of measured facts in;  one act out, 0..5.
       0 FOLLOW  nothing (an idle cell: in fewer than 2 facts, or not a symbol)
       1 HOLD    nothing changes
       2 MOVE    theta += (0.5 / n) * wrap(consensus - theta), per coordinate
       3 RESEED  fresh random phases; its best restarts; reseeds += 1
       4 LOCK    LOCKED = 1
       5 REOPEN  LOCKED = 0; the position is KEPT; its best restarts; reopens += 1
   x = ACTIVE | OUTLIER<<1 | FITS<<2 | AGREE<<3 | BLAMED<<4
     | STALLED<<5 | LOCKED<<6 | PROTECTED<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (10 lanes), every organism of every colony ticked and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_GATE    ((x + 1) - (x + x))                                          4 evals
     R_PROT    (x >> 6)                                                     8 evals
     R_REOPEN  ((4 & (4 - (x >> 4))) - (4 & ((x - 4) >> 5)))             810 evals
     R_KEEP    (x >> 3)                                                     8 evals
     R_LOCK    ((16 & (x >> 1)) - (16 & (x - (x >> 2))))                 887 evals
     R_AGREE   ((x + x) + (x + x))                                          2 evals
     R_FITS    ((x << 3) + (x << 3))                                        7 evals
     R_RESEED  ((128 & (x - (x << 5))) - (128 & (x - (x << 3))))       1,057 evals
     ACT_OF    ((x ^ ((3 + (5 ^ (x & 7))) >> 3)) - (1 ^ (x - (1 ^ ((x + 6) >> 2)))))   7,206,335 evals
     EMIT      (x & (-x))                                                   7 evals
   v3's act table is v2's (0,1,5,1,4,2,1,3,2).  Posed again from a FRESH
   colony, not copied, it came back with v2's text and v2's evaluation count:
   the engine is deterministic.  THE PROOF is in structure3_proof/:
   author_lanes.py (the poses), authoring.log (the sphere's live output),
   lanes.json (every record), verify_proof.py and its verdict
   proof_result.txt.

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to the
   bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
     rung 0  FOLLOW  ~ACTIVE                         R_GATE  (x & 0x01) ->   1
     rung 1  HOLD    PROTECTED                       R_PROT  (x & 0x80) ->   2
     rung 2  REOPEN  LOCKED & BLAMED                 R_REOPEN(x & 0x50) ->   4
     rung 3  HOLD    LOCKED                          R_KEEP  (x & 0x40) ->   8
     rung 4  LOCK    FITS & AGREE & STALLED          R_LOCK  (x & 0x2C) ->  16
     rung 5  MOVE    AGREE                           R_AGREE (x & 0x08) ->  32
     rung 6  HOLD    FITS                            R_FITS  (x & 0x04) ->  64
     rung 7  RESEED  STALLED & OUTLIER               R_RESEED(x & 0x22) -> 128
     rung 8  MOVE    the floor, always set                                 256
   act = ACT_OF(ctz(EMIT(mask))).  ACTIVE, ~PROTECTED, ~LOCKED, ~FITS and
   ~AGREE are not written into the lower terms: the rungs above take every
   word without them.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 256..511,
   so the rung is 0..8.  ACT_OF was posed on ALL NINE rungs, and its contract
   is checked on that domain, as is every term lane's on its whole masked
   domain.  No value can leave 0..5.

   S13, THE ORDER AND WHY.
     IDLE (S1) FIRST.  A symbol in fewer than 2 facts has no consensus; like
     any ordinary dot it is never moved, locked or reseeded.
     PROTECTED (S2) ABOVE EVERYTHING ELSE.  An old skill's answers are
     composed from these positions.  No measurement of fit, blame, pace or
     neighbourhood may move one, so that the old skill can never be made
     wrong by a new one.  The body never blames a protected cell, but the
     order makes ownership absolute even against a measurement fault.
     REOPEN (S3) ABOVE THE LOCKED HOLD (S4).  The HOLD term is LOCKED alone,
     so the order carries the rule: a locked cell holds unless the body
     blames it.
     LOCK (S5) NEEDS STALLED, now measured at the system's pace.  A cell that
     still improves by 1% of its residual over the last W rounds refines
     (S6); W follows the jar, so a big slow system does not lock its cells
     early.
     WHY OUTLIER MUST JOIN STALLED BEFORE A RESEED (S10).  v2 reseeded every
     free cell that neither fit nor agreed and was STALLED.  In a big system
     every cell improves only a little each round, so most cells looked
     stalled, and v2 tore them down by the hundred thousand (397,000 reseeds
     at mod 9,973).  Each reseed wiped out progress its partners were
     building on, so their partners lost their footing too: a storm.  Slow
     LIKE ITS NEIGHBOURHOOD is not frustrated; it is the system converging,
     and such a cell must keep moving with its partners (S9).  Only a cell
     that is BOTH stalled AND clearly worse than its partners (an outlier:
     twice their median residual, above its fit margin) is caught in a
     position its partners do not share.  That is the frustration a fresh
     start can escape, and the only case that reseeds.
     WHY OUTLIER CAN NEVER CAUSE LOCK OR REOPEN.  OUTLIER is read by one rung
     only, RESEED, below every rung that holds, locks or reopens.  On every
     other word it is inert.  So it can turn a MOVE into a RESEED and nothing
     else.  That is right: being worse than its partners is a reason to start
     over, never to freeze a position (LOCK) or to release a partner
     (REOPEN).
     MOVE IS THE FLOOR (S9).  A free cell that neither fits nor agrees, and is
     not a stalled outlier, keeps moving with its partners.

   NO TWO RULES DEMAND DIFFERENT ACTS ON ANY WORD AT ALL.  S1-S10 partition
   the 256 words: every pair is separated by ACTIVE, PROTECTED, LOCKED,
   BLAMED, FITS, AGREE, STALLED or OUTLIER.

   THE BODY owns every number and decides nothing; the acts are as listed at
   the top.  Reopening is bounded by the body (a cell reopened twice is never
   blamed again).

   BUILD  cc -O2 -Wall -Wextra -Werror -o structure3 structure3.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_GATE  (int32_t x){ return ((x + 1) - (x + x)); }
static inline int32_t R_PROT  (int32_t x){ return (x >> 6); }
static inline int32_t R_REOPEN(int32_t x){ return ((4 & (4 - (x >> 4))) - (4 & ((x - 4) >> 5))); }
static inline int32_t R_KEEP  (int32_t x){ return (x >> 3); }
static inline int32_t R_LOCK  (int32_t x){ return ((16 & (x >> 1)) - (16 & (x - (x >> 2)))); }
static inline int32_t R_AGREE (int32_t x){ return ((x + x) + (x + x)); }
static inline int32_t R_FITS  (int32_t x){ return ((x << 3) + (x << 3)); }
static inline int32_t R_RESEED(int32_t x){ return ((128 & (x - (x << 5))) - (128 & (x - (x << 3)))); }
static inline int32_t ACT_OF  (int32_t x){ return ((x ^ ((3 + (5 ^ (x & 7))) >> 3)) - (1 ^ (x - (1 ^ ((x + 6) >> 2))))); }
static inline int32_t EMIT    (int32_t x){ return (x & (-x)); }
#define FLOOR 256                               /* rung 8: MOVE, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_REOPEN(x & 0x50) | R_KEEP(x & 0x40)
         | R_LOCK(x & 0x2C) | R_AGREE(x & 0x08) | R_FITS(x & 0x04) | R_RESEED(x & 0x22) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t structure3_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t structure3_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int ac=x&1, ou=(x>>1)&1, fi=(x>>2)&1, ag=(x>>3)&1, bl=(x>>4)&1, st=(x>>5)&1, lo=(x>>6)&1, pr=(x>>7)&1;
    if (!ac)              return 0;   /* S1  */
    if (pr)               return 1;   /* S2  */
    if (lo && bl)         return 5;   /* S3  */
    if (lo)               return 1;   /* S4  */
    if (fi && ag && st)   return 4;   /* S5  */
    if (fi && ag)         return 2;   /* S6  */
    if (fi)               return 1;   /* S7  */
    if (ag)               return 2;   /* S8  */
    if (st && ou)         return 3;   /* S10 */
    return 2; }                       /* S9  */

#define B(x,i) (((x)>>(i))&1)
enum { AC=0, OU=1, FI=2, AG=3, BL=4, ST=5, LO=6, PR=7 };
static int reach(int x)                         /* exactly the spec's body facts */
{   return (!B(x,FI) || B(x,AG)) && (!B(x,FI) || !B(x,OU)) && (!B(x,BL) || (B(x,LO) && !B(x,PR))); }

static int fails=0;
static void rule(const char*n,int b){ printf("    %-76s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    structure3_act(x)
#define FLIP(x,i) structure3_act((x) ^ (1<<(i)))

static void demands(int x, int d[12])
{   int ac=B(x,AC), ou=B(x,OU), fi=B(x,FI), ag=B(x,AG), bl=B(x,BL), st=B(x,ST), lo=B(x,LO), pr=B(x,PR);
    int fr = ac && !lo && !pr;                                     /* free */
    d[1]  = !ac                                      ? 0 : -1;     /* S1  */
    d[2]  = (ac && pr)                               ? 1 : -1;     /* S2  */
    d[3]  = (ac && lo && bl && !pr)                  ? 5 : -1;     /* S3  */
    d[4]  = (ac && lo && !bl && !pr)                 ? 1 : -1;     /* S4  */
    d[5]  = (fr && fi && ag && st)                   ? 4 : -1;     /* S5  */
    d[6]  = (fr && fi && ag && !st)                  ? 2 : -1;     /* S6  */
    d[7]  = (fr && fi && !ag)                        ? 1 : -1;     /* S7  */
    d[8]  = (fr && !fi && ag)                        ? 2 : -1;     /* S8  */
    d[9]  = (fr && !fi && !ag && !(st && ou))        ? 2 : -1;     /* S9  */
    d[10] = (fr && !fi && !ag && st && ou)           ? 3 : -1;     /* S10 */
    d[0] = 0; d[11] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE STRUCTURE LAW v3  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole domain");
    {   int c[10]={0},v;
        for(x=0;x<256;x++){
            v=R_GATE(x&0x01);   if(v!=0&&v!=1)    c[0]++;
            v=R_PROT(x&0x80);   if(v!=0&&v!=2)    c[1]++;
            v=R_REOPEN(x&0x50); if(v!=0&&v!=4)    c[2]++;
            v=R_KEEP(x&0x40);   if(v!=0&&v!=8)    c[3]++;
            v=R_LOCK(x&0x2C);   if(v!=0&&v!=16)   c[4]++;
            v=R_AGREE(x&0x08);  if(v!=0&&v!=32)   c[5]++;
            v=R_FITS(x&0x04);   if(v!=0&&v!=64)   c[6]++;
            v=R_RESEED(x&0x22); if(v!=0&&v!=128)  c[7]++;
            v=ACTMASK(x);       if(v<256||v>511)  c[8]++; }
        for(x=256;x<512;x++){ v=EMIT(x); if(v<=0||v>256||(v&(v-1))||!(x&v)||(x&(v-1))) c[9]++; }
        rule("R_GATE  (x&0x01) in {0,1}",c[0]);
        rule("R_PROT  (x&0x80) in {0,2}",c[1]);
        rule("R_REOPEN(x&0x50) in {0,4}",c[2]);
        rule("R_KEEP  (x&0x40) in {0,8}",c[3]);
        rule("R_LOCK  (x&0x2C) in {0,16}",c[4]);
        rule("R_AGREE (x&0x08) in {0,32}",c[5]);
        rule("R_FITS  (x&0x04) in {0,64}",c[6]);
        rule("R_RESEED(x&0x22) in {0,128}",c[7]);
        rule("the mask lies in 256..511 on every word (floor set)",c[8]);
        rule("EMIT on 256..511 is the lowest set bit, a power of two <= 256",c[9]);
        { const int T[9]={0,1,5,1,4,2,1,3,2}; int h=0;
          for(x=0;x<9;x++) if(ACT_OF(x)!=T[x] || ACT_OF(x)<0 || ACT_OF(x)>5) h++;
          rule("ACT_OF on ALL nine rungs is the posed table, in 0..5 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<9;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL (every one on all 256 words)");
    {   int w[11]={0}, s[6]={0}, d[12], j;
        const char*SN[11]={"","S1  ~ACTIVE -> FOLLOW","S2  ACTIVE & PROTECTED -> HOLD, whatever any other bit says",
            "S3  ACTIVE & LOCKED & BLAMED & ~PROTECTED -> REOPEN",
            "S4  ACTIVE & LOCKED & ~BLAMED & ~PROTECTED -> HOLD",
            "S5  free & FITS & AGREE & STALLED -> LOCK",
            "S6  free & FITS & AGREE & ~STALLED -> MOVE",
            "S7  free & FITS & ~AGREE -> HOLD (never LOCK)",
            "S8  free & ~FITS & AGREE -> MOVE",
            "S9  free & ~FITS & ~AGREE & ~(STALLED & OUTLIER) -> MOVE   (no storm)",
            "S10 free & ~FITS & ~AGREE & STALLED & OUTLIER -> RESEED"};
        for(x=0;x<256;x++){
            int ac=B(x,AC), ou=B(x,OU), fi=B(x,FI), ag=B(x,AG), bl=B(x,BL), st=B(x,ST), lo=B(x,LO), pr=B(x,PR);
            int a=ACT(x), fr = ac && !lo && !pr;
            demands(x,d);
            for(j=1;j<=10;j++) if(d[j]>=0 && a!=d[j]) w[j]++;
            if(a==4 && !(fi && ag && st))                   s[0]++;
            if(a==5 && !(lo && bl && !pr))                  s[1]++;
            if(ac && pr && a!=1)                            s[2]++;
            if(ac && lo && a!=1 && a!=5)                    s[3]++;
            if(a==3 && !(fr && st && ou && !fi && !ag))     s[4]++;
            if(a==2 && !fr)                                 s[5]++; }
        for(j=1;j<=10;j++) rule(SN[j],w[j]);
        rule("S11 no LOCK without FITS & AGREE & STALLED",s[0]);
        rule("S11 REOPEN only on LOCKED & BLAMED & ~PROTECTED",s[1]);
        rule("S11 no act but HOLD on a PROTECTED cell",s[2]);
        rule("S11 no act but HOLD or REOPEN on a LOCKED cell",s[3]);
        rule("S11 RESEED only on a free, STALLED OUTLIER that neither FITS nor AGREEs",s[4]);
        rule("S11 MOVE only on a free cell",s[5]); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int ca=0; int d[12],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=10;j++) for(k=j+1;k<=10;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) conflict=1;
            if(conflict) ca++; }
        rule("no conflict on ANY of the 256 words (the rules partition them)",ca); }

    puts("\n  S12, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,e=0;
        for(x=0;x<256;x++){
            int fr = B(x,AC) && !B(x,LO) && !B(x,PR);
            if(!(fr && !B(x,FI) && !B(x,AG) && B(x,ST)) && FLIP(x,OU)!=ACT(x))   a++;
            if(B(x,AC) && (B(x,PR) || !B(x,LO)) && FLIP(x,BL)!=ACT(x))           b++;
            if(B(x,AC) && (B(x,LO)||B(x,PR)) &&
               (FLIP(x,FI)!=ACT(x)||FLIP(x,AG)!=ACT(x)||FLIP(x,ST)!=ACT(x)||FLIP(x,OU)!=ACT(x))) c++;
            if(!B(x,AC)) for(i=1;i<8;i++) if(FLIP(x,i)!=ACT(x))                  e++; }
        rule("S12 OUTLIER is ignored unless the cell is free, ~FITS, ~AGREE and STALLED",a);
        rule("S12 BLAMED is ignored on a free or PROTECTED cell",b);
        rule("S12 FITS, AGREE, STALLED and OUTLIER are ignored on a LOCKED or PROTECTED cell",c);
        rule("S12 every fact but ACTIVE is ignored when ~ACTIVE",e); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GO[3]={AC,LO,BL}; const int GL[4]={AC,FI,AG,ST}; const int GR[3]={AC,ST,OU};
        int go=0,gl=0,gr=0,gs=0,h1=0,h2=0,h3=0,h4=0,h5=0,h6=0;
        for(x=0;x<256;x++){
            int a=ACT(x);
            if(!B(x,AC) && a!=0)                                          gs++;
            for(i=0;i<3;i++){ if(a==5 && ACT(x|(1<<GO[i]))!=5) go++;
                              if(B(x,GO[i]) && a!=5 && ACT(x&~(1<<GO[i]))==5) go++; }
            for(i=0;i<4;i++){ if(a==4 && ACT(x|(1<<GL[i]))!=4) gl++;
                              if(B(x,GL[i]) && a!=4 && ACT(x&~(1<<GL[i]))==4) gl++; }
            for(i=0;i<3;i++){ if(a==3 && ACT(x|(1<<GR[i]))!=3) gr++;
                              if(B(x,GR[i]) && a!=3 && ACT(x&~(1<<GR[i]))==3) gr++; }
            if(B(x,AC) && ACT(x|(1<<PR))!=1)                              h1++;   /* PROTECTED: HOLD, above all */
            if(B(x,AC) && ACT(x|(1<<LO))!=1 && ACT(x|(1<<LO))!=5)         h2++;   /* LOCKED: HOLD or REOPEN */
            if(a!=3 && (ACT(x|(1<<FI))==3 || ACT(x|(1<<AG))==3))          h3++;   /* FITS, AGREE never create RESEED */
            if(ACT(x|(1<<OU))!=a && !(a==2 && ACT(x|(1<<OU))==3))         h4++;   /* OUTLIER: only MOVE -> RESEED */
            if(a!=4 && a!=5 && (ACT(x|(1<<OU))==4 || ACT(x|(1<<OU))==5))  h5++;   /* OUTLIER never creates LOCK/REOPEN */
            if(a!=5 && ACT(x|(1<<BL))!=a && ACT(x|(1<<BL))!=5)            h6++; } /* BLAMED: only -> REOPEN */
        rule("gate ACTIVE    : without it, FOLLOW",gs);
        rule("gate of REOPEN  ACTIVE, LOCKED, BLAMED: on never leaves, off never enters",go);
        rule("gate of LOCK    ACTIVE, FITS, AGREE, STALLED: monotone",gl);
        rule("gate of RESEED  ACTIVE, STALLED, OUTLIER: monotone",gr);
        rule("hazard PROTECTED: turning it on gives HOLD, whatever any other bit says",h1);
        rule("hazard LOCKED   : turning it on leaves only HOLD or REOPEN",h2);
        rule("hazard FITS, AGREE: turning either on never creates a RESEED",h3);
        rule("hazard OUTLIER  : turning it on changes an act only from MOVE to RESEED",h4);
        rule("hazard OUTLIER  : turning it on never creates a LOCK or a REOPEN",h5);
        rule("hazard BLAMED   : turning it on changes an act only to REOPEN",h6); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"ACTIVE","OUTLIER","FITS","AGREE","BLAMED","STALLED","LOCKED","PROTECTED"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0,nr=0;
            for(x=0;x<256;x++){
                if(FLIP(x,i)!=ACT(x)) n++;
                if(reach(x) && reach(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
            printf("      bit %d %-9s changes the act on %3d of 256 words, on %3d reachable words\n",i,BN[i],n,nr);
            if(!nr) zero++; }
        rule("no bit is inert on reachable words",zero); }

    puts("\n  THE ACT PARTITION");
    {   int c[6]={0},cr[6]={0},n=0;
        const char*AN[6]={"FOLLOW","HOLD","MOVE","RESEED","LOCK","REOPEN"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
        for(i=0;i<6;i++) printf("      act %d  %-6s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
        printf("      reachable words: %d of 256\n",n);
        rule("partition: FOLLOW 128, HOLD 88, MOVE 18, RESEED 2, LOCK 4, REOPEN 16",
             !(c[0]==128 && c[1]==88 && c[2]==18 && c[3]==2 && c[4]==4 && c[5]==16)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=structure3_act((int32_t)u), r=structure3_rung((int32_t)u);
            if(a<0||a>5)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>8)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..5",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..8",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
