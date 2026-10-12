/* ===========================================================================
   THE DERIVATION LAW.  For ONE fact cell f (and the partner g the body pairs
   with it) at ONE derivation round.  One byte of measured facts in;  one act
   out, 0..6.
       0 FOLLOW  nothing (not a fact cell)
       1 HOLD    nothing changes
       2 DERIVE  r is stored as a DERIVED fact (feeds the cells)
       3 STEP    r is stored as a STEP (never feeds the cells; only combined)
       4 FLAG    f and g are marked CONFLICTING (never combined; never lock)
       5 SWAP    f (a STEP) is removed and r stored as a DERIVED fact
       6 DROP    f (a STEP) is removed
   x = FACT | STEPCELL<<1 | SHORTER<<2 | WITHIN<<3 | NOVEL<<4
     | CONFLICT<<5 | ROOM<<6 | PROTECTED<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (9 lanes), every organism of every colony ticked and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_GATE    ((x + 1) - (x + x))                                          4 evals
     R_PROT    (x >> 6)                                                     8 evals
     R_FLAG    (x >> 3)                                                     8 evals
     R_DERIVE  ((x & ((x >> 2) & (x >> 4))) + (x & ((x >> 2) & (x >> 4))))  4,593 evals
     R_SWAP    ((x - (x & (x + x))) - (x & (x + (x + x))))                689 evals
     R_STEP    (32 & (x + (x >> 3)))                                    1,036 evals
     R_DROP    ((64 & (x << 5)) - (x & (x - 1)))                          185 evals
     ACT_OF    ((4 - ((x ^ 6) & (4 - x))) ^ ((x + (x + (x + 1))) >> 3))   1,155,862 evals
     EMIT      (x & (-x))                                                   7 evals
   THE PROOF is in derivation_proof/: author_lanes.py (the poses),
   authoring.log (the sphere's live output), lanes.json (every record),
   verify_proof.py and its verdict proof_result.txt.

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to the
   bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
     rung 0  FOLLOW  ~FACT                        R_GATE  (x & 0x01) ->   1
     rung 1  HOLD    PROTECTED                    R_PROT  (x & 0x80) ->   2
     rung 2  FLAG    CONFLICT                     R_FLAG  (x & 0x20) ->   4
     rung 3  DERIVE  NOVEL & SHORTER & ROOM       R_DERIVE(x & 0x54) ->   8
     rung 4  SWAP    STEPCELL & NOVEL & SHORTER   R_SWAP  (x & 0x16) ->  16
     rung 5  STEP    NOVEL & WITHIN & ROOM        R_STEP  (x & 0x58) ->  32
     rung 6  DROP    STEPCELL & ~ROOM             R_DROP  (x & 0x42) ->  64
     rung 7  HOLD    the floor, always set                              128
   act = ACT_OF(ctz(EMIT(mask))).  The order supplies each term's missing
   negations:
     SWAP needs no ~ROOM: every ROOM reduction is DERIVEd at rung 3.
     STEP needs no ~SHORTER: every reduction with ROOM is DERIVEd above it.
     DROP needs no ~(NOVEL & SHORTER): a step with a reduction is SWAPped at
       rung 4.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 128..255, so
   the rung is 0..7.  ACT_OF was posed on ALL EIGHT rungs (0,1,4,2,5,3,6,1), and
   its contract is checked on that domain, as is every term lane's on its whole
   masked domain.  No value can leave 0..6.

   D11, THE ORDER AND WHY.
     D1 FIRST.  The law must never touch an ordinary dot.
     PROTECTED (D2) ABOVE EVERYTHING ELSE.  A protected skill's facts are never
     combined, stepped, swapped or dropped; its positions stay bit for bit.
     WHY CONFLICT (FLAG, D3) STAYS ABOVE EVERY WAY OF STORING.  A conflicting
     r says two different answers are the same.  DERIVED or SWAPPED, it would
     feed the cells and pull the two answers together.  Stored as a STEP, it
     would be combined again and spread into every fact derived from it.  So
     FLAG sits above all three storing rungs, and on CONFLICT every other
     fact but PROTECTED is inert.
     WHY A REDUCTION OUTRANKS GROWTH (rungs 3-4 above rung 5).  A reduction is
     a shorter TRUE relation: stored as DERIVED, it feeds the cells directly
     and carries the strong signal short facts carry.  Growth is only a means
     to a later reduction.  When r is a reduction, storing it as a mere step
     would waste it (a step never feeds the cells) and spend room the
     reduction already earns.  So SHORTER takes the storing rungs first, and
     WITHIN is inert when SHORTER.
     WHY ONLY A STEP MAY PAY FOR A REDUCTION, OR BE DROPPED (D5, D7).  An
     ORIGINAL fact is data, the ground truth every derivation rests on.  A
     DERIVED fact is a proven reduction that already feeds the cells.
     Removing either would destroy evidence the jar has.  A STEP is only an
     intermediate, so it can be traded for the reduction it produced (SWAP),
     or freed when it leads nowhere (DROP).  Both act on f only when it is a
     STEPCELL, and only without ROOM, so derived facts + steps never grow
     without room.  A non-step without room holds even with a reduction.
     WHY DROP MUST EXIST.  Elimination on short facts must pass through longer
     steps, and most steps lead nowhere.  Without a way to free them, memory
     fills with dead steps and every later reduction finds no room.  That
     stalls the search, as v2 did at room 4x and only cleared at 100x.  DROP
     frees a step that cannot reduce now, so the room cycles through new
     steps instead of freezing on old ones.
     STEP (D6) ONLY INSIDE THE BOUND AND WITH ROOM.  Growth is allowed, but
     only to B = the longest original fact + 2 symbols, so it cannot run off.
     HOLD IS THE FLOOR (D8).
   WHAT ROOM SWITCHES, EXACTLY (D9).  Taking ROOM away changes an act in only
   these ways, and nothing else:
       DERIVE -> SWAP   (f is a step: it pays for the reduction)
       DERIVE -> HOLD   (f is not a step: it waits)
       STEP   -> HOLD   (f is not a step)
       STEP   -> DROP   (f is a step that cannot reduce)
       HOLD   -> DROP   (f is a step that cannot reduce)
   ROOM never touches FLAG, a PROTECTED fact or a non-fact.  The self-check
   enumerates every word and prints the switches.

   NO TWO RULES DEMAND DIFFERENT ACTS ON ANY WORD AT ALL.  D1-D8 partition the
   256 words.

   THE BODY owns every number and decides nothing; the acts are as listed at
   the top.

   BUILD  cc -O2 -Wall -Wextra -Werror -o derivation derivation.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_GATE  (int32_t x){ return ((x + 1) - (x + x)); }
static inline int32_t R_PROT  (int32_t x){ return (x >> 6); }
static inline int32_t R_FLAG  (int32_t x){ return (x >> 3); }
static inline int32_t R_DERIVE(int32_t x){ return ((x & ((x >> 2) & (x >> 4))) + (x & ((x >> 2) & (x >> 4)))); }
static inline int32_t R_SWAP  (int32_t x){ return ((x - (x & (x + x))) - (x & (x + (x + x)))); }
static inline int32_t R_STEP  (int32_t x){ return (32 & (x + (x >> 3))); }
static inline int32_t R_DROP  (int32_t x){ return ((64 & (x << 5)) - (x & (x - 1))); }
static inline int32_t ACT_OF  (int32_t x){ return ((4 - ((x ^ 6) & (4 - x))) ^ ((x + (x + (x + 1))) >> 3)); }
static inline int32_t EMIT    (int32_t x){ return (x & (-x)); }
#define FLOOR 128                                /* rung 7: HOLD, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_FLAG(x & 0x20) | R_DERIVE(x & 0x54)
         | R_SWAP(x & 0x16) | R_STEP(x & 0x58) | R_DROP(x & 0x42) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t derivation_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t derivation_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int fa=x&1, sc=(x>>1)&1, sh=(x>>2)&1, wi=(x>>3)&1, no=(x>>4)&1, co=(x>>5)&1, ro=(x>>6)&1, pr=(x>>7)&1;
    if (!fa)                          return 0;   /* D1 */
    if (pr)                           return 1;   /* D2 */
    if (co)                           return 4;   /* D3 */
    if (no && sh && ro)               return 2;   /* D4 */
    if (sc && no && sh && !ro)        return 5;   /* D5 */
    if (no && !sh && wi && ro)        return 3;   /* D6 */
    if (sc && !ro)                    return 6;   /* D7 */
    return 1; }                                   /* D8 */

#define B(x,i) (((x)>>(i))&1)
enum { FA=0, SC=1, SH=2, WI=3, NO=4, CO=5, RO=6, PR=7 };
static int reach(int x){ return (!B(x,SH) || B(x,WI)) && (!B(x,CO) || B(x,SH)); }   /* the spec's body facts */

static int fails=0;
static void rule(const char*n,int b){ printf("    %-76s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    derivation_act(x)
#define FLIP(x,i) derivation_act((x) ^ (1<<(i)))

static void demands(int x, int d[9])
{   int fa=B(x,FA), sc=B(x,SC), sh=B(x,SH), wi=B(x,WI), no=B(x,NO), co=B(x,CO), ro=B(x,RO), pr=B(x,PR);
    int f = fa && !co && !pr, j, any=0;
    d[1] = !fa                                      ? 0 : -1;   /* D1 */
    d[2] = (fa && pr)                               ? 1 : -1;   /* D2 */
    d[3] = (fa && co && !pr)                        ? 4 : -1;   /* D3 */
    d[4] = (f && no && sh && ro)                    ? 2 : -1;   /* D4 */
    d[5] = (f && sc && no && sh && !ro)             ? 5 : -1;   /* D5 */
    d[6] = (f && no && !sh && wi && ro)             ? 3 : -1;   /* D6 */
    d[7] = (f && sc && !ro && !(no && sh))          ? 6 : -1;   /* D7 */
    for(j=1;j<=7;j++) if(d[j]>=0) any=1;
    d[8] = any ? -1 : 1;                                        /* D8 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE DERIVATION LAW  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole domain");
    {   int c[9]={0},v;
        for(x=0;x<256;x++){
            v=R_GATE(x&0x01);   if(v!=0&&v!=1)   c[0]++;
            v=R_PROT(x&0x80);   if(v!=0&&v!=2)   c[1]++;
            v=R_FLAG(x&0x20);   if(v!=0&&v!=4)   c[2]++;
            v=R_DERIVE(x&0x54); if(v!=0&&v!=8)   c[3]++;
            v=R_SWAP(x&0x16);   if(v!=0&&v!=16)  c[4]++;
            v=R_STEP(x&0x58);   if(v!=0&&v!=32)  c[5]++;
            v=R_DROP(x&0x42);   if(v!=0&&v!=64)  c[6]++;
            v=ACTMASK(x);       if(v<128||v>255) c[7]++; }
        for(x=128;x<256;x++){ v=EMIT(x); if(v<=0||v>128||(v&(v-1))||!(x&v)||(x&(v-1))) c[8]++; }
        rule("R_GATE  (x&0x01) in {0,1}",c[0]);
        rule("R_PROT  (x&0x80) in {0,2}",c[1]);
        rule("R_FLAG  (x&0x20) in {0,4}",c[2]);
        rule("R_DERIVE(x&0x54) in {0,8}",c[3]);
        rule("R_SWAP  (x&0x16) in {0,16}",c[4]);
        rule("R_STEP  (x&0x58) in {0,32}",c[5]);
        rule("R_DROP  (x&0x42) in {0,64}",c[6]);
        rule("the mask lies in 128..255 on every word (floor set)",c[7]);
        rule("EMIT on 128..255 is the lowest set bit, a power of two <= 128",c[8]);
        { const int T[8]={0,1,4,2,5,3,6,1}; int h=0;
          for(x=0;x<8;x++) if(ACT_OF(x)!=T[x] || ACT_OF(x)<0 || ACT_OF(x)>6) h++;
          rule("ACT_OF on ALL eight rungs is the posed table, in 0..6 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<8;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL (every one on all 256 words)");
    {   int w[9]={0}, s[7]={0}, d[9], j;
        const char*DN[9]={"","D1  ~FACT -> FOLLOW","D2  FACT & PROTECTED -> HOLD, whatever any other bit says",
            "D3  FACT & CONFLICT & ~PROTECTED -> FLAG",
            "D4  FACT & NOVEL & SHORTER & ROOM & ~CONFLICT & ~PROTECTED -> DERIVE",
            "D5  FACT & STEPCELL & NOVEL & SHORTER & ~ROOM & ~CONFLICT.. -> SWAP",
            "D6  FACT & NOVEL & ~SHORTER & WITHIN & ROOM & ~CONFLICT.. -> STEP",
            "D7  FACT & STEPCELL & ~ROOM & ~(NOVEL & SHORTER) & ~CONFLICT.. -> DROP",
            "D8  everything else -> HOLD"};
        for(x=0;x<256;x++){
            int sc=B(x,SC), sh=B(x,SH), wi=B(x,WI), no=B(x,NO), co=B(x,CO), ro=B(x,RO), pr=B(x,PR);
            int a=ACT(x);
            demands(x,d);
            for(j=1;j<=8;j++) if(d[j]>=0 && a!=d[j]) w[j]++;
            if((a==2 || a==5) && !(no && sh))                 s[0]++;
            if(a==3 && !(no && wi && ro && !sh))              s[1]++;
            if((a==5 || a==6) && !(sc && !ro))                s[2]++;
            if(a==4 && !co)                                   s[3]++;
            if(B(x,FA) && pr && a!=1)                         s[4]++;
            if(!B(x,FA) && a!=0)                              s[5]++;
            if(!sc && (a==5 || a==6))                         s[6]++; }
        for(j=1;j<=8;j++) rule(DN[j],w[j]);
        rule("D9  DERIVE and SWAP only with NOVEL & SHORTER",s[0]);
        rule("D9  STEP only with NOVEL & WITHIN & ROOM & ~SHORTER",s[1]);
        rule("D9  SWAP and DROP only on a STEPCELL & ~ROOM",s[2]);
        rule("D9  FLAG only with CONFLICT",s[3]);
        rule("D9  nothing but HOLD on PROTECTED",s[4]);
        rule("D9  no act on ~FACT but FOLLOW",s[5]);
        rule("D8  an ORIGINAL or DERIVED fact (not a step) is never removed",s[6]);
        {   int sw[7][7]={{0}}, bad=0, a0, a1;
            const char*AN[7]={"FOLLOW","HOLD","DERIVE","STEP","FLAG","SWAP","DROP"};
            for(x=0;x<256;x++){ a1=ACT(x|(1<<RO)); a0=ACT(x&~(1<<RO)); if(a0!=a1) sw[a1][a0]++; }
            for(a1=0;a1<7;a1++) for(a0=0;a0<7;a0++) if(sw[a1][a0]){
                printf("      ROOM off switches %-6s -> %-6s on %2d word pairs\n",AN[a1],AN[a0],sw[a1][a0]);
                if(!((a1==2&&a0==5)||(a1==2&&a0==1)||(a1==3&&a0==1)||(a1==3&&a0==6)||(a1==1&&a0==6))) bad++; }
            rule("D9  ROOM switches only DERIVE->SWAP/HOLD, STEP->HOLD/DROP, HOLD->DROP",bad); } }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int ca=0; int d[9],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=8;j++) for(k=j+1;k<=8;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) conflict=1;
            if(conflict) ca++; }
        rule("no conflict on ANY of the 256 words (the rules partition them)",ca); }

    puts("\n  D10, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0;
        for(x=0;x<256;x++){
            if(!B(x,FA)) for(i=1;i<8;i++) if(FLIP(x,i)!=ACT(x))                         a++;
            if(B(x,FA) && B(x,PR)) for(i=1;i<7;i++) if(FLIP(x,i)!=ACT(x))               b++;
            if(B(x,CO) && (FLIP(x,SH)!=ACT(x)||FLIP(x,WI)!=ACT(x)||FLIP(x,NO)!=ACT(x)||FLIP(x,RO)!=ACT(x)||FLIP(x,SC)!=ACT(x))) c++;
            if(B(x,SH) && FLIP(x,WI)!=ACT(x))                                           d++;
            if(B(x,RO) && FLIP(x,SC)!=ACT(x))                                           e++; }
        rule("D10 every bit but FACT is ignored when ~FACT",a);
        rule("D10 everything but PROTECTED is ignored on a PROTECTED fact",b);
        rule("D10 SHORTER, WITHIN, NOVEL, ROOM and STEPCELL are ignored on CONFLICT",c);
        rule("D10 WITHIN is ignored when SHORTER",d);
        rule("D10 STEPCELL is ignored when ROOM",e); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GD[4]={FA,NO,SH,RO}; const int GS[4]={FA,SC,NO,SH}; const int GT[4]={FA,NO,WI,RO};
        const int GP[2]={FA,SC};       const int GF[2]={FA,CO};
        int gd=0,gs=0,gt=0,gp=0,gf=0,gg=0,h1=0,h2=0,h3=0,h4=0,h5=0;
        for(x=0;x<256;x++){
            int a=ACT(x);
            if(!B(x,FA) && a!=0)                                          gg++;
            for(i=0;i<4;i++){ if(a==2 && ACT(x|(1<<GD[i]))!=2) gd++;
                              if(B(x,GD[i]) && a!=2 && ACT(x&~(1<<GD[i]))==2) gd++; }
            for(i=0;i<4;i++){ if(a==5 && ACT(x|(1<<GS[i]))!=5) gs++;
                              if(B(x,GS[i]) && a!=5 && ACT(x&~(1<<GS[i]))==5) gs++; }
            for(i=0;i<4;i++){ if(a==3 && ACT(x|(1<<GT[i]))!=3) gt++;
                              if(B(x,GT[i]) && a!=3 && ACT(x&~(1<<GT[i]))==3) gt++; }
            for(i=0;i<2;i++){ if(a==6 && ACT(x|(1<<GP[i]))!=6) gp++;
                              if(B(x,GP[i]) && a!=6 && ACT(x&~(1<<GP[i]))==6) gp++; }
            for(i=0;i<2;i++){ if(a==4 && ACT(x|(1<<GF[i]))!=4) gf++;
                              if(B(x,GF[i]) && a!=4 && ACT(x&~(1<<GF[i]))==4) gf++; }
            if(B(x,FA) && ACT(x|(1<<PR))!=1)                              h1++;   /* PROTECTED: HOLD */
            if(a!=2&&a!=3&&a!=5 && (ACT(x|(1<<CO))==2||ACT(x|(1<<CO))==3||ACT(x|(1<<CO))==5)) h2++; /* CONFLICT never stores */
            if(a==3 && ACT(x|(1<<SH))!=2 && ACT(x|(1<<SH))!=5)            h3++;   /* SHORTER: growth becomes a reduction */
            if(ACT(x|(1<<SC))!=a && !(ACT(x|(1<<SC))==5 || ACT(x|(1<<SC))==6)) h4++;   /* STEPCELL: only -> SWAP/DROP */
            if(a!=6 && ACT(x|(1<<RO))==6)                                 h5++; } /* ROOM never creates DROP */
        rule("gate FACT      : without it, FOLLOW",gg);
        rule("gate of DERIVE  FACT, NOVEL, SHORTER, ROOM: monotone",gd);
        rule("gate of SWAP    FACT, STEPCELL, NOVEL, SHORTER: monotone",gs);
        rule("gate of STEP    FACT, NOVEL, WITHIN, ROOM: monotone",gt);
        rule("gate of DROP    FACT, STEPCELL: monotone",gp);
        rule("gate of FLAG    FACT, CONFLICT: monotone",gf);
        rule("hazard PROTECTED: turning it on gives HOLD, whatever any other bit says",h1);
        rule("hazard CONFLICT : turning it on never creates a DERIVE, STEP or SWAP",h2);
        rule("hazard SHORTER  : turning it on makes a STEP a DERIVE or SWAP (reduction first)",h3);
        rule("hazard STEPCELL : turning it on changes an act only to SWAP or DROP",h4);
        rule("hazard ROOM     : turning it on never creates a DROP",h5); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"FACT","STEPCELL","SHORTER","WITHIN","NOVEL","CONFLICT","ROOM","PROTECTED"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0,nr=0;
            for(x=0;x<256;x++){
                if(FLIP(x,i)!=ACT(x)) n++;
                if(reach(x) && reach(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
            printf("      bit %d %-9s changes the act on %3d of 256 words, on %3d reachable words\n",i,BN[i],n,nr);
            if(!nr) zero++; }
        rule("no bit is inert on reachable words",zero); }

    puts("\n  THE ACT PARTITION");
    {   int c[7]={0},cr[7]={0},n=0;
        const char*AN[7]={"FOLLOW","HOLD","DERIVE","STEP","FLAG","SWAP","DROP"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
        for(i=0;i<7;i++) printf("      act %d  %-6s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
        printf("      reachable words: %d of 256\n",n);
        rule("partition: FOLLOW 128, HOLD 82, DERIVE 4, STEP 2, FLAG 32, SWAP 2, DROP 6",
             !(c[0]==128 && c[1]==82 && c[2]==4 && c[3]==2 && c[4]==32 && c[5]==2 && c[6]==6)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=derivation_act((int32_t)u), r=derivation_rung((int32_t)u);
            if(a<0||a>6)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>7)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..6",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..7",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
