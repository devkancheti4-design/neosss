/* ===========================================================================
   THE COMBINATION LAW.  For ONE fact cell f (and the partner g the body pairs
   with it) at ONE derivation round.  One byte of measured facts in;  one act
   out, 0..3.
       0 FOLLOW  nothing (not a fact cell)
       1 HOLD    nothing changes
       2 DERIVE  r = f -/+ g is stored as a new DERIVED fact cell
       3 FLAG    f and g are marked CONFLICTING: their symbols are unreliable to
                 the structure law, and neither is combined again
   x = FACT | PARTNER<<1 | CANCELS<<2 | SHORTER<<3 | NOVEL<<4
     | CONFLICT<<5 | ROOM<<6 | PROTECTED<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (6 lanes), every organism of every colony ticked and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_GATE    ((x + 1) - (x + x))                                         4 evals
     R_KEEP    ((x & (x >> 6)) - (x - (x | 2)))                           78 evals
     R_FLAG    (x >> 3)                                                    8 evals
     R_DERIVE  ((x & ((x - (x >> 2)) >> 4)) + (x & ((x - (x >> 2)) >> 4)))   5,846 evals
     ACT_OF    ((x >> 1) ^ (x - (x >> 2)))                               211 evals
     EMIT      (x & (-x))                                                  7 evals
   THE PROOF is in combination_proof/: author_lanes.py (the poses),
   authoring.log (the sphere's live output), lanes.json (every record),
   verify_proof.py and its verdict proof_result.txt.

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to the
   bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
     rung 0  FOLLOW  ~FACT                                 R_GATE  (x & 0x01) ->  1
     rung 1  HOLD    PROTECTED | ~PARTNER                  R_KEEP  (x & 0x82) ->  2
     rung 2  FLAG    CONFLICT                              R_FLAG  (x & 0x20) ->  4
     rung 3  DERIVE  CANCELS & SHORTER & NOVEL & ROOM      R_DERIVE(x & 0x5C) ->  8
     rung 4  HOLD    the floor, always set                                       16
   act = ACT_OF(ctz(EMIT(mask))).  FACT, ~PROTECTED, PARTNER and ~CONFLICT are
   not written into the lower terms: the rungs above take every word without
   them.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 16..31, so
   the rung is 0..4.  ACT_OF was posed on ALL FIVE rungs (0,1,3,2,1), and its
   contract is checked on that domain, as is every term lane's on its whole
   masked domain.  No value can leave 0..3.

   C9, THE ORDER AND WHY.
     C1 FIRST.  The law must never touch an ordinary dot.
     PROTECTED (C2) STAYS ABOVE EVERYTHING.  A protected fact is part of a
     finished skill, and its positions answer that skill.  Combining it would
     add derived facts that pull on those positions through the structure law.
     Flagging it would mark its symbols unreliable.  Either one could change
     an old skill's answers, so no measurement of the window may touch it.
     NO PARTNER (C3) shares that HOLD rung: with nothing to combine, there is
     nothing to judge.
     WHY CONFLICT (FLAG, C4) SITS ABOVE DERIVE (C5).  A conflicting combination
     says two DIFFERENT answers are the same (theta(odd) = theta(even)).
     Derived, it would become a fact like any other.  The structure law would
     pull the two answer symbols together, so every fact built on them would
     inherit the error, and the derivations combined from it would spread it
     further: the structure collapses.  So a contradiction is never derived,
     whatever else holds (C7).  It is flagged, so the structure law refuses to
     lock what it touches.  That is how noisy or structure-less data end in
     abstention, not in wrong answers.
     WHY SHORTER IS MEASURED AGAINST THE SHORTER OF f AND g.  Only short facts
     carry a strong, direct signal to every symbol in them; the point of
     combining is to move from long relations to short ones (elimination).  A
     combination shorter than the union, but no shorter than its shorter
     parent, is a reshuffle: it adds a fact of the same length and moves no
     closer to the short facts, while it fills the derived-fact cap.  Against
     the shorter parent, every DERIVE is a real step down.
     DERIVE NEEDS ALL FOUR OF CANCELS, SHORTER, NOVEL AND ROOM: a real
     reduction, not already held, within the memory cap.
     HOLD IS THE FLOOR (C6): no reduction, a duplicate, or no room.

   NO TWO RULES DEMAND DIFFERENT ACTS ON ANY WORD AT ALL.  C1-C6 partition the
   256 words: every pair is separated by FACT, PROTECTED, PARTNER, CONFLICT or
   the four conditions of DERIVE.

   TWO BITS ARE INERT ON REACHABLE WORDS: CANCELS AND PARTNER.
     CANCELS: SHORTER => CANCELS, so wherever CANCELS could change the act,
       it is already set.
     PARTNER: CANCELS, SHORTER, NOVEL and CONFLICT are measured only with a
       partner; without them the act is HOLD whether PARTNER is set or not.
   Both stay as fault guards (C3's HOLD and C5's term) and cost nothing.
   Their two slots are the ones I would give new facts; nothing is replaced,
   because X1-X7 were fixed first.

   THE BODY owns every number and decides nothing; the acts are as listed at
   the top.  The cap (derived <= 4 x originals) is the body's ROOM.

   BUILD  cc -O2 -Wall -Wextra -Werror -o combination combination.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_GATE  (int32_t x){ return ((x + 1) - (x + x)); }
static inline int32_t R_KEEP  (int32_t x){ return ((x & (x >> 6)) - (x - (x | 2))); }
static inline int32_t R_FLAG  (int32_t x){ return (x >> 3); }
static inline int32_t R_DERIVE(int32_t x){ return ((x & ((x - (x >> 2)) >> 4)) + (x & ((x - (x >> 2)) >> 4))); }
static inline int32_t ACT_OF  (int32_t x){ return ((x >> 1) ^ (x - (x >> 2))); }
static inline int32_t EMIT    (int32_t x){ return (x & (-x)); }
#define FLOOR 16                                 /* rung 4: HOLD, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_GATE(x & 0x01) | R_KEEP(x & 0x82) | R_FLAG(x & 0x20) | R_DERIVE(x & 0x5C) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t combination_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t combination_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int fa=x&1, pa=(x>>1)&1, ca=(x>>2)&1, sh=(x>>3)&1, no=(x>>4)&1, co=(x>>5)&1, ro=(x>>6)&1, pr=(x>>7)&1;
    if (!fa)                        return 0;   /* C1 */
    if (pr)                         return 1;   /* C2 */
    if (!pa)                        return 1;   /* C3 */
    if (co)                         return 3;   /* C4 */
    if (ca && sh && no && ro)       return 2;   /* C5 */
    return 1; }                                 /* C6 */

#define B(x,i) (((x)>>(i))&1)
enum { FA=0, PA=1, CA=2, SH=3, NO=4, CO=5, RO=6, PR=7 };
static int reach(int x)                         /* exactly the spec's body facts */
{   return (!B(x,SH) || B(x,CA)) && (!B(x,CO) || B(x,CA)) && (B(x,PA) || !(B(x,CA)||B(x,SH)||B(x,NO)||B(x,CO))); }

static int fails=0;
static void rule(const char*n,int b){ printf("    %-76s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    combination_act(x)
#define FLIP(x,i) combination_act((x) ^ (1<<(i)))

static void demands(int x, int d[7])
{   int fa=B(x,FA), pa=B(x,PA), ca=B(x,CA), sh=B(x,SH), no=B(x,NO), co=B(x,CO), ro=B(x,RO), pr=B(x,PR);
    int red = ca && sh && no && ro;
    d[1] = !fa                                    ? 0 : -1;   /* C1 */
    d[2] = (fa && pr)                             ? 1 : -1;   /* C2 */
    d[3] = (fa && !pa && !pr)                     ? 1 : -1;   /* C3 */
    d[4] = (fa && pa && co && !pr)                ? 3 : -1;   /* C4 */
    d[5] = (fa && pa && !co && red && !pr)        ? 2 : -1;   /* C5 */
    d[6] = (fa && pa && !co && !red && !pr)       ? 1 : -1;   /* C6 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE COMBINATION LAW  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole domain");
    {   int c[6]={0},v;
        for(x=0;x<256;x++){
            v=R_GATE(x&0x01);   if(v!=0&&v!=1)  c[0]++;
            v=R_KEEP(x&0x82);   if(v!=0&&v!=2)  c[1]++;
            v=R_FLAG(x&0x20);   if(v!=0&&v!=4)  c[2]++;
            v=R_DERIVE(x&0x5C); if(v!=0&&v!=8)  c[3]++;
            v=ACTMASK(x);       if(v<16||v>31)  c[4]++; }
        for(x=16;x<32;x++){ v=EMIT(x); if(v<=0||v>16||(v&(v-1))||!(x&v)||(x&(v-1))) c[5]++; }
        rule("R_GATE  (x&0x01) in {0,1}",c[0]);
        rule("R_KEEP  (x&0x82) in {0,2}",c[1]);
        rule("R_FLAG  (x&0x20) in {0,4}",c[2]);
        rule("R_DERIVE(x&0x5C) in {0,8}",c[3]);
        rule("the mask lies in 16..31 on every word (floor set)",c[4]);
        rule("EMIT on 16..31 is the lowest set bit, a power of two <= 16",c[5]);
        { const int T[5]={0,1,3,2,1}; int h=0;
          for(x=0;x<5;x++) if(ACT_OF(x)!=T[x] || ACT_OF(x)<0 || ACT_OF(x)>3) h++;
          rule("ACT_OF on ALL five rungs is the posed table, in 0..3 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<5;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL (every one on all 256 words)");
    {   int w[7]={0}, s[6]={0}, d[7], j;
        const char*CN[7]={"","C1  ~FACT -> FOLLOW","C2  FACT & PROTECTED -> HOLD, whatever any other bit says",
            "C3  FACT & ~PARTNER & ~PROTECTED -> HOLD",
            "C4  FACT & PARTNER & CONFLICT & ~PROTECTED -> FLAG",
            "C5  FACT & PARTNER & ~CONFLICT & CANCELS & SHORTER & NOVEL & ROOM.. -> DERIVE",
            "C6  FACT & PARTNER & ~CONFLICT & ~(CANCELS&SHORTER&NOVEL&ROOM).. -> HOLD"};
        for(x=0;x<256;x++){
            int ca=B(x,CA), sh=B(x,SH), no=B(x,NO), co=B(x,CO), ro=B(x,RO), pr=B(x,PR);
            int a=ACT(x);
            demands(x,d);
            for(j=1;j<=6;j++) if(d[j]>=0 && a!=d[j]) w[j]++;
            if(a==2 && !(ca && sh && no && ro))                       s[0]++;
            if(a==2 && co)                                            s[1]++;
            if(a==3 && !co)                                           s[2]++;
            if(B(x,FA) && pr && a!=1)                                 s[3]++;
            if(a!=3 && ACT(x|(1<<RO))==3)                             s[4]++;
            if(a!=3 && ACT(x|(1<<NO))==3)                             s[5]++; }
        for(j=1;j<=6;j++) rule(CN[j],w[j]);
        rule("C7  no DERIVE without CANCELS & SHORTER & NOVEL & ROOM",s[0]);
        rule("C7  no DERIVE on CONFLICT",s[1]);
        rule("C7  no FLAG without CONFLICT",s[2]);
        rule("C7  nothing but HOLD on a PROTECTED fact",s[3]);
        rule("C7  ROOM never causes FLAG",s[4]);
        rule("C7  NOVEL never causes FLAG",s[5]); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int ca=0; int d[7],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=6;j++) for(k=j+1;k<=6;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) conflict=1;
            if(conflict) ca++; }
        rule("no conflict on ANY of the 256 words (the rules partition them)",ca); }

    puts("\n  C8, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0,pairs=0;
        for(x=0;x<256;x++){
            if(!B(x,FA)) for(i=1;i<8;i++) if(FLIP(x,i)!=ACT(x))                        a++;
            if(!B(x,PA) || B(x,PR)) for(i=CA;i<=RO;i++) if(FLIP(x,i)!=ACT(x))          b++;
            if(B(x,CO) && FLIP(x,RO)!=ACT(x))                                          c++;
            if(!B(x,SH) && (FLIP(x,NO)!=ACT(x) || FLIP(x,RO)!=ACT(x)))                 d++;
            for(i=PA;i<=CA;i++) if(reach(x) && reach(x^(1<<i))){ pairs++; if(FLIP(x,i)!=ACT(x)) e++; } }
        rule("C8  every fact but FACT is ignored when ~FACT",a);
        rule("C8  CANCELS..ROOM are ignored without a PARTNER and on a PROTECTED fact",b);
        rule("C8  ROOM is ignored when CONFLICT",c);
        rule("C8  NOVEL and ROOM are ignored when ~SHORTER",d);
        printf("      PARTNER and CANCELS over their %d reachable pairs:\n",pairs/2);
        rule("    PARTNER and CANCELS are inert on every reachable pair",e); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GD[6]={FA,PA,CA,SH,NO,RO}; const int GF[3]={FA,PA,CO};
        int gd=0,gf=0,gg=0,h1=0,h2=0,h3=0;
        for(x=0;x<256;x++){
            int a=ACT(x);
            if(!B(x,FA) && a!=0)                                         gg++;
            for(i=0;i<6;i++){ if(a==2 && ACT(x|(1<<GD[i]))!=2) gd++;
                              if(B(x,GD[i]) && a!=2 && ACT(x&~(1<<GD[i]))==2) gd++; }
            for(i=0;i<3;i++){ if(a==3 && ACT(x|(1<<GF[i]))!=3) gf++;
                              if(B(x,GF[i]) && a!=3 && ACT(x&~(1<<GF[i]))==3) gf++; }
            if(B(x,FA) && ACT(x|(1<<PR))!=1)                             h1++;   /* PROTECTED: HOLD */
            if(a!=2 && ACT(x|(1<<CO))==2)                                h2++;   /* CONFLICT never creates DERIVE */
            if(a==2 && ACT(x|(1<<CO))!=3)                                h3++; } /* CONFLICT turns DERIVE into FLAG */
        rule("gate FACT      : without it, FOLLOW",gg);
        rule("gate of DERIVE  FACT, PARTNER, CANCELS, SHORTER, NOVEL, ROOM: monotone",gd);
        rule("gate of FLAG    FACT, PARTNER, CONFLICT: on never leaves, off never enters",gf);
        rule("hazard PROTECTED: turning it on gives HOLD, whatever any other bit says",h1);
        rule("hazard CONFLICT : turning it on never creates a DERIVE",h2);
        rule("hazard CONFLICT : on a DERIVE word it gives FLAG (never derived)",h3); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"FACT","PARTNER","CANCELS","SHORTER","NOVEL","CONFLICT","ROOM","PROTECTED"};
        for(i=0;i<8;i++){ int n=0,nr=0;
            for(x=0;x<256;x++){
                if(FLIP(x,i)!=ACT(x)) n++;
                if(reach(x) && reach(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
            printf("      bit %d %-9s changes the act on %3d of 256 words, on %3d reachable words\n",i,BN[i],n,nr); } }

    puts("\n  THE ACT PARTITION");
    {   int c[4]={0},cr[4]={0},n=0;
        const char*AN[4]={"FOLLOW","HOLD","DERIVE","FLAG"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
        for(i=0;i<4;i++) printf("      act %d  %-6s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
        printf("      reachable words: %d of 256\n",n);
        rule("partition: FOLLOW 128, HOLD 111, DERIVE 1, FLAG 16 over all 256",
             !(c[0]==128 && c[1]==111 && c[2]==1 && c[3]==16)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=combination_act((int32_t)u), r=combination_rung((int32_t)u);
            if(a<0||a>3)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>4)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..3",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..4",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
