/* ===========================================================================
   THE COMBINATION LAW v2.  For ONE fact cell f (and the partner g the body
   pairs with it) at ONE derivation round.  One byte of measured facts in;
   one act out, 0..4.
       0 FOLLOW   nothing (not a fact cell)
       1 HOLD     nothing changes
       2 DERIVE   r is stored as a new derived fact cell
       3 FLAG     f and g are marked CONFLICTING (never combined; never lock)
       4 REPLACE  r takes f's place: f (a DERIVED fact) is removed, r stored
   x = FACT | DERIVED<<1 | REDUCES<<2 | SHORT<<3 | NOVEL<<4
     | CONFLICT<<5 | ROOM<<6 | PROTECTED<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (7 lanes), every organism of every colony ticked and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_GATE     ((x + 1) - (x + x))                                        4 evals
     R_PROT     (x >> 6)                                                   8 evals
     R_FLAG     (x >> 3)                                                   8 evals
     R_DERIVE   ((8 & (x >> 3)) - (8 & ((x >> 2) - (x >> 4))))        14,038 evals
     R_REPLACE  ((x & (x + (x - 1))) - (x - (x & (x - 1))))              693 evals
     ACT_OF     ((x + (1 & (x >> 1))) - (x & (x - 1)))                 3,466 evals
     EMIT       (x & (-x))                                                 7 evals
   THE PROOF is in combination2_proof/: author_lanes.py (the poses),
   authoring.log (the sphere's live output), lanes.json (every record),
   verify_proof.py and its verdict proof_result.txt.

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to the
   bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
     rung 0  FOLLOW   ~FACT                             R_GATE   (x & 0x01) ->  1
     rung 1  HOLD     PROTECTED                         R_PROT   (x & 0x80) ->  2
     rung 2  FLAG     CONFLICT                          R_FLAG   (x & 0x20) ->  4
     rung 3  DERIVE   NOVEL & ROOM & (REDUCES | SHORT)  R_DERIVE (x & 0x5C) ->  8
     rung 4  REPLACE  DERIVED & NOVEL & SHORT           R_REPLACE(x & 0x1A) -> 16
     rung 5  HOLD     the floor, always set                                    32
   act = ACT_OF(ctz(EMIT(mask))).  The REPLACE term carries no ~ROOM: every
   word with ROOM & NOVEL & SHORT is taken by the DERIVE rung above it, so a
   REPLACE happens only without room, by the order alone.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 32..63, so
   the rung is 0..5.  ACT_OF was posed on ALL SIX rungs (0,1,3,2,4,1), and its
   contract is checked on that domain, as is every term lane's on its whole
   masked domain.  No value can leave 0..4.

   D9, THE ORDER AND WHY.
     D1 FIRST.  The law must never touch an ordinary dot.
     PROTECTED (D2) ABOVE EVERYTHING ELSE.  A protected skill's facts are never
     combined, flagged or replaced, so its positions stay bit for bit as they
     are.
     WHY CONFLICT (FLAG, D3) STAYS ABOVE EVERY WAY OF STORING A FACT.  A
     conflicting r says two different answers are the same.  Stored, whether
     DERIVED as new or REPLACING an old fact, it would pull the two answer
     symbols together, every fact built on them would inherit the error, and
     later combinations would spread it.  So FLAG sits above both storing
     rungs, and on a CONFLICT word every other fact (ROOM, DERIVED, REDUCES,
     SHORT, NOVEL) is inert.
     WHY REDUCES ALONE IS ENOUGH TO DERIVE (D4).  Elimination's step reduces
     the LONGER fact by the shorter one.  The result can still be longer than
     the shorter parent and yet be progress: the long fact has lost symbols,
     and the next step reduces it again.  v1 demanded shorter than the shorter
     parent, which forbade that step and also the SUBSTITUTION step (a 4-symbol
     result from a 4-symbol flip fact and a 6-symbol pair fact), and it
     stalled past 14 bits.  So DERIVE takes REDUCES or SHORT, while there is
     room.
     WHY ONLY SHORT MAY REPLACE (D5).  Without room, memory can only trade.  A
     replacement must never lengthen what the jar holds, or the trade could
     cycle (long facts displacing short ones) and lose the short facts that
     carry the signal.  SHORT (no longer than the shorter parent) is the one
     guarantee that the stored fact is at least as useful as what it
     displaces.  So REDUCES alone, without room, holds.
     WHY AN ORIGINAL FACT IS NEVER REPLACED.  An original fact is DATA, the
     only ground truth the jar has; every derived fact is a consequence of the
     originals.  Removing one would remove evidence and could leave the
     derived facts unanchored.  So REPLACE needs DERIVED, and the derived-fact
     count never changes under it (the cap holds).
     HOLD IS THE FLOOR (D6): no progress, a duplicate, no room for a fact that
     is not short, or an original fact without room.
   WHAT ROOM SWITCHES, EXACTLY (D7).  Turning ROOM on changes an act in only
   two ways, and nothing else:
       HOLD    -> DERIVE   a NOVEL reduction that could not be stored
       REPLACE -> DERIVE   a NOVEL short fact, now stored beside f, not over it
   ROOM never creates or removes a FLAG, and never touches a PROTECTED fact or
   a non-fact.  The self-check enumerates every word and prints the switches.

   NO TWO RULES DEMAND DIFFERENT ACTS ON ANY WORD AT ALL.  D1-D6 partition the
   256 words: every pair is separated by FACT, PROTECTED, CONFLICT, ROOM, or the
   conditions of DERIVE and REPLACE.

   THE BODY owns every number and decides nothing; the acts are as listed at
   the top.  The twin guard (answer only when two independent twins agree) is
   the body's answering rule, never a law act.

   BUILD  cc -O2 -Wall -Wextra -Werror -o combination2 combination2.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_GATE   (int32_t x){ return ((x + 1) - (x + x)); }
static inline int32_t R_PROT   (int32_t x){ return (x >> 6); }
static inline int32_t R_FLAG   (int32_t x){ return (x >> 3); }
static inline int32_t R_DERIVE (int32_t x){ return ((8 & (x >> 3)) - (8 & ((x >> 2) - (x >> 4)))); }
static inline int32_t R_REPLACE(int32_t x){ return ((x & (x + (x - 1))) - (x - (x & (x - 1)))); }
static inline int32_t ACT_OF   (int32_t x){ return ((x + (1 & (x >> 1))) - (x & (x - 1))); }
static inline int32_t EMIT     (int32_t x){ return (x & (-x)); }
#define FLOOR 32                                 /* rung 5: HOLD, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_FLAG(x & 0x20) | R_DERIVE(x & 0x5C)
         | R_REPLACE(x & 0x1A) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t combination2_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t combination2_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int fa=x&1, de=(x>>1)&1, re=(x>>2)&1, sh=(x>>3)&1, no=(x>>4)&1, co=(x>>5)&1, ro=(x>>6)&1, pr=(x>>7)&1;
    if (!fa)                          return 0;   /* D1 */
    if (pr)                           return 1;   /* D2 */
    if (co)                           return 3;   /* D3 */
    if (no && ro && (re || sh))       return 2;   /* D4 */
    if (de && no && !ro && sh)        return 4;   /* D5 */
    return 1; }                                   /* D6 */

#define B(x,i) (((x)>>(i))&1)
enum { FA=0, DE=1, RE=2, SH=3, NO=4, CO=5, RO=6, PR=7 };
static int reach(int x){ return !B(x,CO) || B(x,SH); }     /* the spec's body fact CONFLICT => SHORT */

static int fails=0;
static void rule(const char*n,int b){ printf("    %-76s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    combination2_act(x)
#define FLIP(x,i) combination2_act((x) ^ (1<<(i)))

static void demands(int x, int d[7])
{   int fa=B(x,FA), de=B(x,DE), re=B(x,RE), sh=B(x,SH), no=B(x,NO), co=B(x,CO), ro=B(x,RO), pr=B(x,PR);
    int der = fa && !co && no && ro && (re || sh) && !pr;
    int rep = fa && de && !co && no && !ro && sh && !pr;
    d[1] = !fa                         ? 0 : -1;   /* D1 */
    d[2] = (fa && pr)                  ? 1 : -1;   /* D2 */
    d[3] = (fa && co && !pr)           ? 3 : -1;   /* D3 */
    d[4] = der                         ? 2 : -1;   /* D4 */
    d[5] = rep                         ? 4 : -1;   /* D5 */
    d[6] = (fa && !pr && !co && !der && !rep) ? 1 : -1;   /* D6 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE COMBINATION LAW v2  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole domain");
    {   int c[7]={0},v;
        for(x=0;x<256;x++){
            v=R_GATE(x&0x01);    if(v!=0&&v!=1)  c[0]++;
            v=R_PROT(x&0x80);    if(v!=0&&v!=2)  c[1]++;
            v=R_FLAG(x&0x20);    if(v!=0&&v!=4)  c[2]++;
            v=R_DERIVE(x&0x5C);  if(v!=0&&v!=8)  c[3]++;
            v=R_REPLACE(x&0x1A); if(v!=0&&v!=16) c[4]++;
            v=ACTMASK(x);        if(v<32||v>63)  c[5]++; }
        for(x=32;x<64;x++){ v=EMIT(x); if(v<=0||v>32||(v&(v-1))||!(x&v)||(x&(v-1))) c[6]++; }
        rule("R_GATE   (x&0x01) in {0,1}",c[0]);
        rule("R_PROT   (x&0x80) in {0,2}",c[1]);
        rule("R_FLAG   (x&0x20) in {0,4}",c[2]);
        rule("R_DERIVE (x&0x5C) in {0,8}",c[3]);
        rule("R_REPLACE(x&0x1A) in {0,16}",c[4]);
        rule("the mask lies in 32..63 on every word (floor set)",c[5]);
        rule("EMIT on 32..63 is the lowest set bit, a power of two <= 32",c[6]);
        { const int T[6]={0,1,3,2,4,1}; int h=0;
          for(x=0;x<6;x++) if(ACT_OF(x)!=T[x] || ACT_OF(x)<0 || ACT_OF(x)>4) h++;
          rule("ACT_OF on ALL six rungs is the posed table, in 0..4 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<6;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL (every one on all 256 words)");
    {   int w[7]={0}, s[6]={0}, d[7], j;
        const char*DN[7]={"","D1  ~FACT -> FOLLOW","D2  FACT & PROTECTED -> HOLD, whatever any other bit says",
            "D3  FACT & CONFLICT & ~PROTECTED -> FLAG",
            "D4  FACT & ~CONFLICT & NOVEL & ROOM & (REDUCES | SHORT) & ~PROTECTED -> DERIVE",
            "D5  FACT & DERIVED & ~CONFLICT & NOVEL & ~ROOM & SHORT & ~PROTECTED -> REPLACE",
            "D6  everything else -> HOLD"};
        for(x=0;x<256;x++){
            int de=B(x,DE), re=B(x,RE), sh=B(x,SH), no=B(x,NO), co=B(x,CO), ro=B(x,RO), pr=B(x,PR);
            int a=ACT(x);
            demands(x,d);
            for(j=1;j<=6;j++) if(d[j]>=0 && a!=d[j]) w[j]++;
            if((a==2 || a==4) && co)                          s[0]++;
            if(a==2 && !(no && ro && (re || sh)))             s[1]++;
            if(a==4 && !(de && no && sh && !ro))              s[2]++;
            if(a==3 && !co)                                   s[3]++;
            if(B(x,FA) && pr && a!=1)                         s[4]++; }
        for(j=1;j<=6;j++) rule(DN[j],w[j]);
        rule("D7  no DERIVE or REPLACE on CONFLICT",s[0]);
        rule("D7  no DERIVE without NOVEL & ROOM & (REDUCES | SHORT)",s[1]);
        rule("D7  no REPLACE without DERIVED & NOVEL & SHORT & ~ROOM (originals never replaced)",s[2]);
        rule("D7  no FLAG without CONFLICT",s[3]);
        rule("D7  nothing but HOLD on a PROTECTED fact",s[4]);
        {   int sw[5][5]={{0}}, bad=0, a0, a1;
            for(x=0;x<256;x++){ a0=ACT(x&~(1<<RO)); a1=ACT(x|(1<<RO)); if(a0!=a1) sw[a0][a1]++; }
            for(a0=0;a0<5;a0++) for(a1=0;a1<5;a1++) if(sw[a0][a1]){
                const char*AN[5]={"FOLLOW","HOLD","DERIVE","FLAG","REPLACE"};
                printf("      ROOM on switches %-7s -> %-7s on %2d word pairs\n",AN[a0],AN[a1],sw[a0][a1]);
                if(!((a0==1 && a1==2) || (a0==4 && a1==2))) bad++; }
            rule("D7  ROOM switches exactly HOLD->DERIVE and REPLACE->DERIVE, nothing else",bad); } }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int ca=0; int d[7],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=6;j++) for(k=j+1;k<=6;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) conflict=1;
            if(conflict) ca++; }
        rule("no conflict on ANY of the 256 words (the rules partition them)",ca); }

    puts("\n  D8, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0;
        for(x=0;x<256;x++){
            if(!B(x,FA)) for(i=1;i<8;i++) if(FLIP(x,i)!=ACT(x))                         a++;
            if(B(x,RO) && FLIP(x,DE)!=ACT(x))                                           b++;
            if(!B(x,RO) && FLIP(x,RE)!=ACT(x))                                          c++;
            if(B(x,FA) && B(x,PR)) for(i=1;i<7;i++) if(FLIP(x,i)!=ACT(x))               d++;
            if(B(x,CO) && (FLIP(x,RO)!=ACT(x)||FLIP(x,DE)!=ACT(x)||FLIP(x,RE)!=ACT(x)||FLIP(x,SH)!=ACT(x)||FLIP(x,NO)!=ACT(x))) e++; }
        rule("D8  every fact but FACT is ignored when ~FACT",a);
        rule("D8  DERIVED is ignored when ROOM (it matters only for REPLACE)",b);
        rule("D8  REDUCES is ignored when ~ROOM (only SHORT may replace)",c);
        rule("D8  everything but PROTECTED is ignored on a PROTECTED fact",d);
        rule("D8  ROOM, DERIVED, REDUCES, SHORT and NOVEL are ignored on CONFLICT",e); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GD[3]={FA,NO,RO}; const int GR[4]={FA,DE,NO,SH}; const int GF[2]={FA,CO};
        int gd=0,gr=0,gf=0,gg=0,h1=0,h2=0,h3=0,h4=0;
        for(x=0;x<256;x++){
            int a=ACT(x);
            if(!B(x,FA) && a!=0)                                          gg++;
            for(i=0;i<3;i++){ if(a==2 && ACT(x|(1<<GD[i]))!=2) gd++;
                              if(B(x,GD[i]) && a!=2 && ACT(x&~(1<<GD[i]))==2) gd++; }
            if(a==2 && !(ACT(x|(1<<RE))==2 && ACT(x|(1<<SH))==2))        gd++;   /* REDUCES | SHORT: on never leaves */
            for(i=0;i<2;i++){ if(a==3 && ACT(x|(1<<GF[i]))!=3) gf++;
                              if(B(x,GF[i]) && a!=3 && ACT(x&~(1<<GF[i]))==3) gf++; }
            for(i=0;i<4;i++){ if(a==4 && ACT(x|(1<<GR[i]))!=4) gr++;
                              if(B(x,GR[i]) && a!=4 && ACT(x&~(1<<GR[i]))==4) gr++; }
            if(B(x,FA) && ACT(x|(1<<PR))!=1)                              h1++;   /* PROTECTED: HOLD */
            if(a!=2 && a!=4 && (ACT(x|(1<<CO))==2 || ACT(x|(1<<CO))==4)) h2++;   /* CONFLICT never creates storing */
            if((a==2 || a==4) && B(x,FA) && !B(x,PR) && ACT(x|(1<<CO))!=3) h3++;   /* CONFLICT on a store: FLAG */
            if(a!=4 && ACT(x|(1<<RE))==4)                                 h4++; } /* REDUCES never creates REPLACE */
        rule("gate FACT      : without it, FOLLOW",gg);
        rule("gate of DERIVE  FACT, NOVEL, ROOM, and REDUCES|SHORT: monotone",gd);
        rule("gate of FLAG    FACT, CONFLICT: on never leaves, off never enters",gf);
        rule("gate of REPLACE FACT, DERIVED, NOVEL, SHORT: on never leaves, off never enters",gr);
        rule("hazard PROTECTED: turning it on gives HOLD, whatever any other bit says",h1);
        rule("hazard CONFLICT : turning it on never creates a DERIVE or REPLACE",h2);
        rule("hazard CONFLICT : on a storing word it gives FLAG",h3);
        rule("hazard REDUCES  : turning it on never creates a REPLACE",h4); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"FACT","DERIVED","REDUCES","SHORT","NOVEL","CONFLICT","ROOM","PROTECTED"};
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
        const char*AN[5]={"FOLLOW","HOLD","DERIVE","FLAG","REPLACE"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
        for(i=0;i<5;i++) printf("      act %d  %-7s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
        printf("      reachable words: %d of 256\n",n);
        rule("partition: FOLLOW 128, HOLD 88, DERIVE 6, FLAG 32, REPLACE 2 over all 256",
             !(c[0]==128 && c[1]==88 && c[2]==6 && c[3]==32 && c[4]==2)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=combination2_act((int32_t)u), r=combination2_rung((int32_t)u);
            if(a<0||a>4)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>5)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..4",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..5",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
