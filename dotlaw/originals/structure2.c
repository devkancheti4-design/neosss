/* ===========================================================================
   THE STRUCTURE LAW v2.  For ONE symbol cell at ONE consolidation round.
   One byte of measured facts in;  one act out, 0..5.
       0 FOLLOW  ordinary jar physics (not a symbol cell)
       1 HOLD    nothing changes
       2 MOVE    theta += (0.5 / n) * wrap(consensus - theta), per coordinate
       3 RESEED  fresh random phases; best and rounds-since-best restart
       4 LOCK    LOCKED = 1
       5 REOPEN  LOCKED = 0; the position is KEPT; best restarts; reopens += 1
   x = SYMBOL | INVOLVED<<1 | FITS<<2 | AGREE<<3 | BLAMED<<4
     | STALLED<<5 | LOCKED<<6 | PROTECTED<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (10 lanes), every organism of every colony ticked and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_GATE    ((x + 1) - (x + x))                                          4 evals
     R_PROT    (x >> 6)                                                     8 evals
     R_REOPEN  ((4 & (4 - (x >> 4))) - (4 & ((x - 4) >> 5)))             810 evals
     R_KEEP    ((8 & ((x - 1) >> 3)) + ((x - 1) & (x >> 3)))           2,026 evals
     R_LOCK    ((16 & (x >> 1)) - (16 & (x - (x >> 2))))                 887 evals
     R_AGREE   ((x + x) + (x + x))                                          2 evals
     R_FITS    ((x << 3) + (x << 3))                                        7 evals
     R_STALL   ((x + x) + (x + x))                                          2 evals
     ACT_OF    ((x ^ ((3 + (5 ^ (x & 7))) >> 3)) - (1 ^ (x - (1 ^ ((x + 6) >> 2)))))   7,206,335 evals
     EMIT      (x & (-x))                                                   7 evals
   The 9-rung act map was posed WHOLE and did not starve: ladder 5, 24.7 s.
   R_AGREE and R_STALL were posed apart, and the sphere returned the same
   text for both: each scales its masked bit by 4 into its rung.  THE PROOF is
   in structure2_proof/: author_lanes.py (the poses), authoring.log (the
   sphere's live output), lanes.json (every record), verify_proof.py and its
   verdict proof_result.txt.

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to the
   bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
     rung 0  FOLLOW  ~SYMBOL                         R_GATE  (x & 0x01) ->   1
     rung 1  HOLD    PROTECTED                       R_PROT  (x & 0x80) ->   2
     rung 2  REOPEN  LOCKED & BLAMED                 R_REOPEN(x & 0x50) ->   4
     rung 3  HOLD    LOCKED | ~INVOLVED              R_KEEP  (x & 0x42) ->   8
     rung 4  LOCK    FITS & AGREE & STALLED          R_LOCK  (x & 0x2C) ->  16
     rung 5  MOVE    AGREE                           R_AGREE (x & 0x08) ->  32
     rung 6  HOLD    FITS                            R_FITS  (x & 0x04) ->  64
     rung 7  RESEED  STALLED                         R_STALL (x & 0x20) -> 128
     rung 8  MOVE    the floor, always set                                 256
   act = ACT_OF(ctz(EMIT(mask))).  SYMBOL, ~PROTECTED, ~LOCKED, INVOLVED, ~FITS
   and ~AGREE are not written into the lower terms: the rungs above take every
   word without them.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 256..511,
   so the rung is 0..8.  ACT_OF was posed on ALL NINE rungs (0,1,5,1,4,2,1,3,2),
   and its contract is checked on that domain, as is every term lane's on its
   whole masked domain.  No value can leave 0..5.

   S14, THE ORDER AND WHY.
     S1 FIRST.  The law must never touch an ordinary dot.
     PROTECTED (S2) ABOVE BLAMED (S3).  An old skill's answers are composed
     from these positions; reopening one would let it move, and the old
     skill would answer wrong with no one to notice.  Ownership is absolute:
     a trapped cell whose only blamed partner is owned stays trapped rather
     than break a finished skill.  (The body also never names a protected
     cell, so this order also shields against a measurement fault.)
     REOPEN (S3) ABOVE THE LOCKED HOLD (S4).  The HOLD term is LOCKED alone,
     so the order carries the rule: a locked cell holds unless the body blames
     it.
     WHY A BLAMED CELL REOPENS INSTEAD OF RESEEDING.  It locked because it fit
     and agreed, so its position is nearly right, and its locked partners and
     every answer that composes it rest on that position.  The trapped cell's
     error floor is small (0.184 against a 0.183 bar): the structure only needs
     to SHARE that error.  REOPEN keeps the position and lets it re-fit from
     where it is, by a small MOVE; a RESEED would destroy a good position and
     un-fit every fact it is in.
     WHY A TRAPPED CELL MOVES INSTEAD OF RESEEDING (S9).  Its facts AGREE: they
     all name one place, its consensus, computed from partners that are locked.
     A fresh random position would be pulled straight back to that same
     consensus while those partners stay where they are.  The release must come
     from a partner, and that is S3.  So STALLED is ignored when it AGREEs.
     LOCK (S6) WAITS FOR STALLED.  v1 locked as soon as the improvement fell
     under 0.01, so a cell still creeping toward its fixed point froze a small
     error in, and every later partner inherited it as a floor.  STALLED (no
     new best for 5 rounds) means the cell has stopped finding better.  Only
     then is its position worth making structure; before that it keeps
     refining (S7).
     FITS & ~AGREE (S8) HOLDS.  The body never produces it, and the LOCK term
     needs AGREE, so it can never lock.
     RESEED (S11) ONLY FOR A FREE, INVOLVED CELL THAT NEITHER FITS NOR AGREES
     AND IS STALLED: a frustrated position that moving cannot leave.
     MOVE IS THE FLOOR (S10).  A disagreeing cell that still finds better keeps
     searching.

   NO TWO RULES DEMAND DIFFERENT ACTS ON ANY WORD AT ALL.  S1-S11 partition
   the 256 words: every pair is separated by SYMBOL, PROTECTED, LOCKED, BLAMED,
   INVOLVED, FITS, AGREE or STALLED.

   THE BODY owns every number and decides nothing; the acts are as listed at
   the top.  Reopening is bounded by the body (a cell reopened twice is never
   blamed again), so the rounds end.

   BUILD  cc -O2 -Wall -Wextra -Werror -o structure2 structure2.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_GATE  (int32_t x){ return ((x + 1) - (x + x)); }
static inline int32_t R_PROT  (int32_t x){ return (x >> 6); }
static inline int32_t R_REOPEN(int32_t x){ return ((4 & (4 - (x >> 4))) - (4 & ((x - 4) >> 5))); }
static inline int32_t R_KEEP  (int32_t x){ return ((8 & ((x - 1) >> 3)) + ((x - 1) & (x >> 3))); }
static inline int32_t R_LOCK  (int32_t x){ return ((16 & (x >> 1)) - (16 & (x - (x >> 2)))); }
static inline int32_t R_AGREE (int32_t x){ return ((x + x) + (x + x)); }
static inline int32_t R_FITS  (int32_t x){ return ((x << 3) + (x << 3)); }
static inline int32_t R_STALL (int32_t x){ return ((x + x) + (x + x)); }
static inline int32_t ACT_OF  (int32_t x){ return ((x ^ ((3 + (5 ^ (x & 7))) >> 3)) - (1 ^ (x - (1 ^ ((x + 6) >> 2))))); }
static inline int32_t EMIT    (int32_t x){ return (x & (-x)); }
#define FLOOR 256                               /* rung 8: MOVE, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_REOPEN(x & 0x50) | R_KEEP(x & 0x42)
         | R_LOCK(x & 0x2C) | R_AGREE(x & 0x08) | R_FITS(x & 0x04) | R_STALL(x & 0x20) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t structure2_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t structure2_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int sy=x&1, in=(x>>1)&1, fi=(x>>2)&1, ag=(x>>3)&1, bl=(x>>4)&1, st=(x>>5)&1, lo=(x>>6)&1, pr=(x>>7)&1;
    if (!sy)              return 0;   /* S1  */
    if (pr)               return 1;   /* S2  */
    if (lo && bl)         return 5;   /* S3  */
    if (lo)               return 1;   /* S4  */
    if (!in)              return 1;   /* S5  */
    if (fi && ag && st)   return 4;   /* S6  */
    if (fi && ag)         return 2;   /* S7  */
    if (fi)               return 1;   /* S8  */
    if (ag)               return 2;   /* S9  */
    if (st)               return 3;   /* S11 */
    return 2; }                       /* S10 */

#define B(x,i) (((x)>>(i))&1)
enum { SY=0, IN=1, FI=2, AG=3, BL=4, ST=5, LO=6, PR=7 };
static int reach(int x)                         /* exactly the spec's body facts */
{   return (!B(x,FI) || B(x,AG)) && (!B(x,BL) || (B(x,LO) && !B(x,PR)))
        && (B(x,IN) || !(B(x,FI)||B(x,AG)||B(x,ST))); }

static int fails=0;
static void rule(const char*n,int b){ printf("    %-74s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    structure2_act(x)
#define FLIP(x,i) structure2_act((x) ^ (1<<(i)))

static void demands(int x, int d[12])
{   int sy=B(x,SY), in=B(x,IN), fi=B(x,FI), ag=B(x,AG), bl=B(x,BL), st=B(x,ST), lo=B(x,LO), pr=B(x,PR);
    int fr = sy && !lo && !pr;                                     /* free */
    d[1]  = !sy                                      ? 0 : -1;     /* S1  */
    d[2]  = (sy && pr)                               ? 1 : -1;     /* S2  */
    d[3]  = (sy && lo && bl && !pr)                  ? 5 : -1;     /* S3  */
    d[4]  = (sy && lo && !bl && !pr)                 ? 1 : -1;     /* S4  */
    d[5]  = (fr && !in)                              ? 1 : -1;     /* S5  */
    d[6]  = (fr && in && fi && ag && st)             ? 4 : -1;     /* S6  */
    d[7]  = (fr && in && fi && ag && !st)            ? 2 : -1;     /* S7  */
    d[8]  = (fr && in && fi && !ag)                  ? 1 : -1;     /* S8  */
    d[9]  = (fr && in && !fi && ag)                  ? 2 : -1;     /* S9  */
    d[10] = (fr && in && !fi && !ag && !st)          ? 2 : -1;     /* S10 */
    d[11] = (fr && in && !fi && !ag && st)           ? 3 : -1;     /* S11 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE STRUCTURE LAW v2  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole domain");
    {   int c[10]={0},v;
        for(x=0;x<256;x++){
            v=R_GATE(x&0x01);   if(v!=0&&v!=1)    c[0]++;
            v=R_PROT(x&0x80);   if(v!=0&&v!=2)    c[1]++;
            v=R_REOPEN(x&0x50); if(v!=0&&v!=4)    c[2]++;
            v=R_KEEP(x&0x42);   if(v!=0&&v!=8)    c[3]++;
            v=R_LOCK(x&0x2C);   if(v!=0&&v!=16)   c[4]++;
            v=R_AGREE(x&0x08);  if(v!=0&&v!=32)   c[5]++;
            v=R_FITS(x&0x04);   if(v!=0&&v!=64)   c[6]++;
            v=R_STALL(x&0x20);  if(v!=0&&v!=128)  c[7]++;
            v=ACTMASK(x);       if(v<256||v>511)  c[8]++; }
        for(x=256;x<512;x++){ v=EMIT(x); if(v<=0||v>256||(v&(v-1))||!(x&v)||(x&(v-1))) c[9]++; }
        rule("R_GATE  (x&0x01) in {0,1}",c[0]);
        rule("R_PROT  (x&0x80) in {0,2}",c[1]);
        rule("R_REOPEN(x&0x50) in {0,4}",c[2]);
        rule("R_KEEP  (x&0x42) in {0,8}",c[3]);
        rule("R_LOCK  (x&0x2C) in {0,16}",c[4]);
        rule("R_AGREE (x&0x08) in {0,32}",c[5]);
        rule("R_FITS  (x&0x04) in {0,64}",c[6]);
        rule("R_STALL (x&0x20) in {0,128}",c[7]);
        rule("the mask lies in 256..511 on every word (floor set)",c[8]);
        rule("EMIT on 256..511 is the lowest set bit, a power of two <= 256",c[9]);
        { const int T[9]={0,1,5,1,4,2,1,3,2}; int h=0;
          for(x=0;x<9;x++) if(ACT_OF(x)!=T[x] || ACT_OF(x)<0 || ACT_OF(x)>5) h++;
          rule("ACT_OF on ALL nine rungs is the posed table, in 0..5 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<9;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL (every one on all 256 words)");
    {   int w[12]={0}, s[7]={0}, d[12], j;
        const char*SN[12]={"","S1  ~SYMBOL -> FOLLOW","S2  SYMBOL & PROTECTED -> HOLD (BLAMED included)",
            "S3  SYMBOL & LOCKED & BLAMED & ~PROTECTED -> REOPEN",
            "S4  SYMBOL & LOCKED & ~BLAMED & ~PROTECTED -> HOLD",
            "S5  SYMBOL & ~LOCKED & ~PROTECTED & ~INVOLVED -> HOLD",
            "S6  free & INVOLVED & FITS & AGREE & STALLED -> LOCK",
            "S7  free & INVOLVED & FITS & AGREE & ~STALLED -> MOVE",
            "S8  free & INVOLVED & FITS & ~AGREE -> HOLD (never LOCK)",
            "S9  free & INVOLVED & ~FITS & AGREE -> MOVE",
            "S10 free & INVOLVED & ~FITS & ~AGREE & ~STALLED -> MOVE",
            "S11 free & INVOLVED & ~FITS & ~AGREE & STALLED -> RESEED"};
        for(x=0;x<256;x++){
            int sy=B(x,SY), in=B(x,IN), fi=B(x,FI), ag=B(x,AG), bl=B(x,BL), st=B(x,ST), lo=B(x,LO), pr=B(x,PR);
            int a=ACT(x), fr = sy && !lo && !pr;
            demands(x,d);
            for(j=1;j<=11;j++) if(d[j]>=0 && a!=d[j]) w[j]++;
            if(a==4 && !(in && fi && ag && st))             s[0]++;
            if(a==5 && !(lo && bl && !pr))                  s[1]++;
            if(sy && pr && a!=1)                            s[2]++;
            if(sy && lo && a!=1 && a!=5)                    s[3]++;
            if(a==3 && (fi || ag))                          s[4]++;
            if((a==3 && !st) || (a==4 && !st) || (a==5 && !bl)) s[5]++;
            if((a==2 || a==3) && !(in && fr))               s[6]++; }
        for(j=1;j<=11;j++) rule(SN[j],w[j]);
        rule("S12 no LOCK without INVOLVED & FITS & AGREE & STALLED",s[0]);
        rule("S12 REOPEN only on LOCKED & BLAMED & ~PROTECTED",s[1]);
        rule("S12 no act but HOLD on a PROTECTED cell",s[2]);
        rule("S12 no act but HOLD or REOPEN on a LOCKED cell",s[3]);
        rule("S12 no RESEED of a cell that FITS or AGREEs",s[4]);
        rule("S12 RESEED and LOCK need STALLED, REOPEN needs BLAMED",s[5]);
        rule("S12 MOVE and RESEED only when INVOLVED and free",s[6]); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int ca=0; int d[12],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=11;j++) for(k=j+1;k<=11;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) conflict=1;
            if(conflict) ca++; }
        rule("no conflict on ANY of the 256 words (the rules partition them)",ca); }

    puts("\n  S13, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0;
        for(x=0;x<256;x++){
            if(B(x,SY) && (B(x,PR) || !B(x,LO)) && FLIP(x,BL)!=ACT(x))           a++;
            if(B(x,SY) && (B(x,LO)||B(x,PR)))
                for(i=IN;i<=ST;i++) if(i!=BL && FLIP(x,i)!=ACT(x))              b++;
            if(!B(x,IN) && (FLIP(x,FI)!=ACT(x)||FLIP(x,AG)!=ACT(x)||FLIP(x,ST)!=ACT(x))) c++;
            if(!B(x,FI) && B(x,AG) && FLIP(x,ST)!=ACT(x))                        d++;
            if(!B(x,SY)) for(i=1;i<8;i++) if(FLIP(x,i)!=ACT(x))                  e++; }
        rule("S13 BLAMED is ignored on a free or PROTECTED cell",a);
        rule("S13 INVOLVED, FITS, AGREE, STALLED are ignored on a LOCKED or PROTECTED cell",b);
        rule("S13 FITS, AGREE and STALLED are ignored when ~INVOLVED",c);
        rule("S13 STALLED is ignored when ~FITS & AGREE (a trapped cell moves)",d);
        rule("S13 every fact but SYMBOL is ignored when ~SYMBOL",e); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GO[3]={SY,LO,BL}; const int GL[5]={SY,IN,FI,AG,ST}; const int GR[3]={SY,IN,ST};
        int go=0,gl=0,gr=0,gs=0,h1=0,h2=0,h3=0,h4=0,h5=0;
        for(x=0;x<256;x++){
            int a=ACT(x);
            if(!B(x,SY) && a!=0)                                          gs++;
            for(i=0;i<3;i++){ if(a==5 && ACT(x|(1<<GO[i]))!=5) go++;
                              if(B(x,GO[i]) && a!=5 && ACT(x&~(1<<GO[i]))==5) go++; }
            for(i=0;i<5;i++){ if(a==4 && ACT(x|(1<<GL[i]))!=4) gl++;
                              if(B(x,GL[i]) && a!=4 && ACT(x&~(1<<GL[i]))==4) gl++; }
            for(i=0;i<3;i++){ if(a==3 && ACT(x|(1<<GR[i]))!=3) gr++;
                              if(B(x,GR[i]) && a!=3 && ACT(x&~(1<<GR[i]))==3) gr++; }
            if(B(x,SY) && ACT(x|(1<<PR))!=1)                              h1++;   /* PROTECTED: HOLD, over BLAMED */
            if(B(x,SY) && ACT(x|(1<<LO))!=1 && ACT(x|(1<<LO))!=5)         h2++;   /* LOCKED: HOLD or REOPEN */
            if(a!=3 && (ACT(x|(1<<FI))==3 || ACT(x|(1<<AG))==3))          h3++;   /* FITS, AGREE never create RESEED */
            if(a!=5 && ACT(x|(1<<BL))!=a && ACT(x|(1<<BL))!=5)            h4++;   /* BLAMED changes nothing but -> REOPEN */
            if(a!=4 && ACT(x|(1<<BL))==4)                                 h5++; } /* BLAMED never creates LOCK */
        rule("gate SYMBOL    : without it, FOLLOW",gs);
        rule("gate of REOPEN  SYMBOL, LOCKED, BLAMED: on never leaves, off never enters",go);
        rule("gate of LOCK    SYMBOL, INVOLVED, FITS, AGREE, STALLED: monotone",gl);
        rule("gate of RESEED  SYMBOL, INVOLVED, STALLED: monotone",gr);
        rule("hazard PROTECTED: turning it on gives HOLD, whatever BLAMED says",h1);
        rule("hazard LOCKED   : turning it on leaves only HOLD or REOPEN",h2);
        rule("hazard FITS, AGREE: turning either on never creates a RESEED",h3);
        rule("hazard BLAMED   : turning it on changes an act only to REOPEN",h4);
        rule("hazard BLAMED   : turning it on never creates a LOCK",h5); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"SYMBOL","INVOLVED","FITS","AGREE","BLAMED","STALLED","LOCKED","PROTECTED"};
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
        rule("partition: FOLLOW 128, HOLD 100, MOVE 8, RESEED 2, LOCK 2, REOPEN 16",
             !(c[0]==128 && c[1]==100 && c[2]==8 && c[3]==2 && c[4]==2 && c[5]==16)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=structure2_act((int32_t)u), r=structure2_rung((int32_t)u);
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
