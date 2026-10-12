/* ===========================================================================
   THE LIFETIME LAW.  For ONE small jar (a slot of the big jar) at ONE life
   checkpoint.  One byte of measured facts in;  one act out, 0..4.
       0 FOLLOW    nothing (not a jar slot)
       1 KEEP      nothing changes
       2 RETIRE    finished: routing claims its cells (PROTECTED), the jar goes to
                   the archive and still answers; its slot becomes EMPTY
       3 DISSOLVE  dies: its cells are freed, its data return to the pool of
                   unexplained facts; its slot becomes EMPTY
       4 SPAWN     an EMPTY slot gives birth to a new jar for the window's
                   unexplained facts
   x = SLOT | ALIVE<<1 | LEARNING<<2 | SETTLED<<3 | USED<<4
     | NOVEL<<5 | NEXTBORN<<6 | PROTECTED<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (8 lanes), every organism of every colony ticked and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_GATE      ((x + 1) - (x + x))                                       4 evals
     R_PROT      (x >> 6)                                                  8 evals
     R_SPAWN     ((x | ((x & (x - 1)) >> 4)) - (x + (4 & (x + (x >> 5)))))   8,382 evals
     R_EMPTY     (8 - (x << 2))                                            9 evals
     R_RETIRE    (x - (-x))                                                3 evals
     R_DISSOLVE  (32 & (x - 1))                                          158 evals
     ACT_OF      ((3 & (x + (x >> 1))) + ((2 + (x ^ 4)) >> 3))        55,130 evals
     EMIT        (x & (-x))                                                7 evals
   R_RETIRE was first answered by (x + x) in ONE evaluation with no organism
   ticking; re-posed with '+' withheld, the colony composed (x - (-x)) and every
   organism turned.  THE PROOF is in lifetime_proof/: author_lanes.py and
   repose_retire.py (the poses), authoring.log (the sphere's live output),
   lanes.json (every record), verify_proof.py and its verdict proof_result.txt.

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to the
   bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
     rung 0  FOLLOW    ~SLOT                         R_GATE    (x & 0x01) ->  1
     rung 1  KEEP      PROTECTED                     R_PROT    (x & 0x80) ->  2
     rung 2  SPAWN     ~ALIVE & NEXTBORN & NOVEL     R_SPAWN   (x & 0x62) ->  4
     rung 3  KEEP      ~ALIVE                        R_EMPTY   (x & 0x02) ->  8
     rung 4  RETIRE    SETTLED                       R_RETIRE  (x & 0x08) -> 16
     rung 5  DISSOLVE  ~LEARNING & ~USED             R_DISSOLVE(x & 0x14) -> 32
     rung 6  KEEP      the floor, always set                                 64
   act = ACT_OF(ctz(EMIT(mask))).  SLOT, ~PROTECTED, ALIVE and ~SETTLED are not
   written into the lower terms: the rungs above take every word without them.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 64..127, so
   the rung is 0..6.  ACT_OF was posed on ALL SEVEN rungs (0,1,4,1,2,3,1), and its
   contract is checked on that domain, as is every term lane's on its whole
   masked domain.  No value can leave 0..4.

   L11, THE ORDER AND WHY.
     L1 FIRST.  The law must never touch an ordinary dot.
     PROTECTED (L2) ABOVE EVERYTHING ELSE.  A protected jar is a finished skill
     that answers in the archive; no fact of the window may retire, dissolve or
     replace it.
     BIRTH (L3) AND THE EMPTY SLOT (L4) NEXT.  Only an empty slot can be born
     into, and only the NEXTBORN one when the window left NOVEL data, so at most
     one jar is born per checkpoint.  The empty KEEP is written as ~ALIVE alone:
     the order carries "otherwise an empty slot waits".
     WHY SETTLED (RETIRE, L5) SITS ABOVE LEARNING.  Every active cell of a
     settled jar is LOCKED: its knowledge already IS structure.  A residual that
     still creeps changes no answer the jar gives, so keeping it alive only
     holds a slot from new data.  Retiring it keeps the knowledge for good
     (protected, archived) and frees the slot, and that slot is worth more to
     the unexplained data than to a finished jar.
     WHY USED ALONE KEEPS A JAR ALIVE (L7).  A jar that answered at least one
     fact of the window RIGHT is worth something now, whatever its residual
     does; killing it for being slow would throw away answers it is giving.
     So DISSOLVE needs both ~LEARNING and ~USED, written into its own term.
     WHY NOVEL CAN ONLY CREATE AND NEVER DESTROY.  NOVEL is read by one rung
     only, SPAWN, which needs an EMPTY slot.  On a living slot it is inert.  So
     new data can fill a free slot, but can never retire or dissolve a jar that
     holds older data: no new skill is learned by killing an old one.
     WHY A NEWBORN COUNTS AS LEARNING FOR 2 WINDOWS.  A jar born at this
     checkpoint starts from random positions; over its first window its
     residual is a measurement of chance, not of potential, and it has
     answered nothing yet.  Without the grace it would be ~LEARNING & ~USED at
     its first checkpoint and dissolved before it began: births would churn.
     Two windows let it make the first fall that LEARNING measures.
     KEEP IS THE FLOOR (L6, L7).  Life is the default; death has its own rung
     and its own evidence.

   *** L3, AS WRITTEN, DISAGREES WITH L2 ON 8 WORDS. ***
   L3 carries no ~PROTECTED, so on the words PROTECTED & ~ALIVE & NEXTBORN &
   NOVEL it demands SPAWN where L2 demands KEEP.  All 8 words are unreachable
   (the body fact PROTECTED => ALIVE).  L2 settles them itself ("whatever any
   other bit says"), as does L9 ("nothing but KEEP on a PROTECTED slot").  The
   law therefore reads L3 under L2's absolute clause, and then no two rules
   demand different acts on ANY of the 256 words.  The self-check counts both
   readings.

   THE BODY owns every number and decides nothing; the acts are as listed at
   the top.

   BUILD  cc -O2 -Wall -Wextra -Werror -o lifetime lifetime.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_GATE    (int32_t x){ return ((x + 1) - (x + x)); }
static inline int32_t R_PROT    (int32_t x){ return (x >> 6); }
static inline int32_t R_SPAWN   (int32_t x){ return ((x | ((x & (x - 1)) >> 4)) - (x + (4 & (x + (x >> 5))))); }
static inline int32_t R_EMPTY   (int32_t x){ return (8 - (x << 2)); }
static inline int32_t R_RETIRE  (int32_t x){ return (x - (-x)); }
static inline int32_t R_DISSOLVE(int32_t x){ return (32 & (x - 1)); }
static inline int32_t ACT_OF    (int32_t x){ return ((3 & (x + (x >> 1))) + ((2 + (x ^ 4)) >> 3)); }
static inline int32_t EMIT      (int32_t x){ return (x & (-x)); }
#define FLOOR 64                                 /* rung 6: KEEP, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_GATE(x & 0x01) | R_PROT(x & 0x80) | R_SPAWN(x & 0x62) | R_EMPTY(x & 0x02)
         | R_RETIRE(x & 0x08) | R_DISSOLVE(x & 0x14) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t lifetime_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t lifetime_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int sl=x&1, al=(x>>1)&1, le=(x>>2)&1, se=(x>>3)&1, us=(x>>4)&1, no=(x>>5)&1, nb=(x>>6)&1, pr=(x>>7)&1;
    if (!sl)              return 0;   /* L1 */
    if (pr)               return 1;   /* L2 */
    if (!al && nb && no)  return 4;   /* L3 */
    if (!al)              return 1;   /* L4 */
    if (se)               return 2;   /* L5 */
    if (le)               return 1;   /* L6 */
    if (us)               return 1;   /* L7 */
    return 3; }                       /* L8 */

#define B(x,i) (((x)>>(i))&1)
enum { SL=0, AL=1, LE=2, SE=3, US=4, NO=5, NB=6, PR=7 };
static int reach(int x)                         /* exactly the spec's body facts */
{   return (!B(x,NB) || !B(x,AL)) && (!B(x,PR) || B(x,AL)) && (B(x,AL) || !(B(x,LE)||B(x,SE)||B(x,US))); }

static int fails=0;
static void rule(const char*n,int b){ printf("    %-74s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    lifetime_act(x)
#define FLIP(x,i) lifetime_act((x) ^ (1<<(i)))

/* every rule's demand; literal = 1 reads L3 without L2's absolute clause */
static void demands(int x, int d[9], int literal)
{   int sl=B(x,SL), al=B(x,AL), le=B(x,LE), se=B(x,SE), us=B(x,US), no=B(x,NO), nb=B(x,NB), pr=B(x,PR);
    d[1] = !sl                                               ? 0 : -1;   /* L1 */
    d[2] = (sl && pr)                                        ? 1 : -1;   /* L2 */
    d[3] = (sl && !al && nb && no && (literal || !pr))       ? 4 : -1;   /* L3 */
    d[4] = (sl && !al && !(nb && no))                        ? 1 : -1;   /* L4 */
    d[5] = (sl && al && se && !pr)                           ? 2 : -1;   /* L5 */
    d[6] = (sl && al && !se && le && !pr)                    ? 1 : -1;   /* L6 */
    d[7] = (sl && al && !se && !le && us && !pr)             ? 1 : -1;   /* L7 */
    d[8] = (sl && al && !se && !le && !us && !pr)            ? 3 : -1;   /* L8 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE LIFETIME LAW  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole domain");
    {   int c[8]={0},v;
        for(x=0;x<256;x++){
            v=R_GATE(x&0x01);     if(v!=0&&v!=1)   c[0]++;
            v=R_PROT(x&0x80);     if(v!=0&&v!=2)   c[1]++;
            v=R_SPAWN(x&0x62);    if(v!=0&&v!=4)   c[2]++;
            v=R_EMPTY(x&0x02);    if(v!=0&&v!=8)   c[3]++;
            v=R_RETIRE(x&0x08);   if(v!=0&&v!=16)  c[4]++;
            v=R_DISSOLVE(x&0x14); if(v!=0&&v!=32)  c[5]++;
            v=ACTMASK(x);         if(v<64||v>127)  c[6]++; }
        for(x=64;x<128;x++){ v=EMIT(x); if(v<=0||v>64||(v&(v-1))||!(x&v)||(x&(v-1))) c[7]++; }
        rule("R_GATE    (x&0x01) in {0,1}",c[0]);
        rule("R_PROT    (x&0x80) in {0,2}",c[1]);
        rule("R_SPAWN   (x&0x62) in {0,4}",c[2]);
        rule("R_EMPTY   (x&0x02) in {0,8}",c[3]);
        rule("R_RETIRE  (x&0x08) in {0,16}",c[4]);
        rule("R_DISSOLVE(x&0x14) in {0,32}",c[5]);
        rule("the mask lies in 64..127 on every word (floor set)",c[6]);
        rule("EMIT on 64..127 is the lowest set bit, a power of two <= 64",c[7]);
        { const int T[7]={0,1,4,1,2,3,1}; int h=0;
          for(x=0;x<7;x++) if(ACT_OF(x)!=T[x] || ACT_OF(x)<0 || ACT_OF(x)>4) h++;
          rule("ACT_OF on ALL seven rungs is the posed table, in 0..4 (no free rung)",h); }
        printf("      rung -> act:");
        for(x=0;x<7;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL (every one on all 256 words)");
    {   int w[9]={0}, l3lit=0, s[6]={0}, d[9], j;
        const char*LN[9]={"","L1  ~SLOT -> FOLLOW","L2  SLOT & PROTECTED -> KEEP, whatever any other bit says",
            "L3  SLOT & ~ALIVE & NEXTBORN & NOVEL -> SPAWN  (under L2's absolute clause)",
            "L4  SLOT & ~ALIVE & ~(NEXTBORN & NOVEL) -> KEEP",
            "L5  SLOT & ALIVE & SETTLED & ~PROTECTED -> RETIRE",
            "L6  SLOT & ALIVE & ~SETTLED & LEARNING & ~PROTECTED -> KEEP",
            "L7  SLOT & ALIVE & ~SETTLED & ~LEARNING & USED & ~PROTECTED -> KEEP",
            "L8  SLOT & ALIVE & ~SETTLED & ~LEARNING & ~USED & ~PROTECTED -> DISSOLVE"};
        for(x=0;x<256;x++){
            int al=B(x,AL), le=B(x,LE), se=B(x,SE), us=B(x,US), no=B(x,NO), nb=B(x,NB), pr=B(x,PR);
            int a=ACT(x);
            demands(x,d,0);
            for(j=1;j<=8;j++) if(d[j]>=0 && a!=d[j]) w[j]++;
            demands(x,d,1);
            if(d[3]>=0 && reach(x) && a!=4) l3lit++;
            if(a==4 && (al || !no || !nb))                    s[0]++;
            if(a==3 && (le || us || se || pr))                s[1]++;
            if(a==2 && !se)                                   s[2]++;
            if(B(x,SL) && pr && a!=1)                         s[3]++;
            if((a!=2 && ACT(x|(1<<NO))==2) || (a!=3 && ACT(x|(1<<NO))==3)) s[4]++;
            if(a==4 && !nb)                                   s[5]++; }
        for(j=1;j<=8;j++) rule(LN[j],w[j]);
        rule("L3  read literally: SPAWN on every REACHABLE word it names",l3lit);
        rule("L9  no SPAWN on a living slot, without NOVEL, or anywhere but NEXTBORN",s[0]);
        rule("L9  no DISSOLVE of a jar that is LEARNING, USED, SETTLED or PROTECTED",s[1]);
        rule("L9  no RETIRE without SETTLED",s[2]);
        rule("L9  nothing but KEEP on a PROTECTED slot",s[3]);
        rule("L9  NOVEL never causes RETIRE or DISSOLVE",s[4]);
        rule("L9  SPAWN only on NEXTBORN (one slot), so at most one SPAWN per checkpoint",s[5]); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int lit=0, litr=0, sco=0; int d[9],j,k;
        for(x=0;x<256;x++){
            int c1=0, c0=0;
            demands(x,d,1);
            for(j=1;j<=8;j++) for(k=j+1;k<=8;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) c1=1;
            demands(x,d,0);
            for(j=1;j<=8;j++) for(k=j+1;k<=8;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) c0=1;
            lit += c1; litr += c1 && reach(x); sco += c0; }
        printf("      L3 read literally: %d words carry a conflict (L2 vs L3), %d of them reachable\n",lit,litr);
        rule("L3 read literally: no conflict on any REACHABLE word",litr);
        rule("L3 under L2's absolute clause: no conflict on ANY of the 256 words",sco); }

    puts("\n  L10, THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0;
        for(x=0;x<256;x++){
            if(B(x,AL) && (FLIP(x,NO)!=ACT(x) || FLIP(x,NB)!=ACT(x)))                     a++;
            if((!B(x,AL) || B(x,PR)) && (FLIP(x,LE)!=ACT(x)||FLIP(x,SE)!=ACT(x)||FLIP(x,US)!=ACT(x))) b++;
            if((B(x,LE) || B(x,SE)) && FLIP(x,US)!=ACT(x))                                c++;
            if(B(x,SE) && FLIP(x,LE)!=ACT(x))                                             d++;
            if(!B(x,SL)) for(i=1;i<8;i++) if(FLIP(x,i)!=ACT(x))                           e++; }
        rule("L10 NOVEL and NEXTBORN are ignored on a living slot",a);
        rule("L10 LEARNING, SETTLED and USED are ignored on an empty or PROTECTED slot",b);
        rule("L10 USED is ignored when LEARNING or SETTLED",c);
        rule("L10 LEARNING is ignored when SETTLED",d);
        rule("L10 every fact but SLOT is ignored when ~SLOT",e); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GS[3]={SL,NB,NO}; const int GR[3]={SL,AL,SE};
        int gs=0,gr=0,gd=0,gl=0,h1=0,h2=0,h3=0,h4=0,h5=0;
        for(x=0;x<256;x++){
            int a=ACT(x);
            if(!B(x,SL) && a!=0)                                          gl++;
            for(i=0;i<3;i++){ if(a==4 && ACT(x|(1<<GS[i]))!=4) gs++;
                              if(B(x,GS[i]) && a!=4 && ACT(x&~(1<<GS[i]))==4) gs++; }
            for(i=0;i<3;i++){ if(a==2 && ACT(x|(1<<GR[i]))!=2) gr++;
                              if(B(x,GR[i]) && a!=2 && ACT(x&~(1<<GR[i]))==2) gr++; }
            if(a==3 && (ACT(x|(1<<SL))!=3 || ACT(x|(1<<AL))!=3))          gd++;   /* DISSOLVE gates SLOT, ALIVE */
            if(B(x,SL) && ACT(x|(1<<PR))!=1)                              h1++;   /* PROTECTED: KEEP */
            if(a!=3 && (ACT(x|(1<<LE))==3 || ACT(x|(1<<US))==3 || ACT(x|(1<<SE))==3)) h2++;  /* no DISSOLVE from potential */
            if(a!=4 && ACT(x|(1<<AL))==4)                                 h3++;   /* ALIVE never creates SPAWN */
            if(ACT(x|(1<<NO))!=a && !(a==1 && ACT(x|(1<<NO))==4))         h4++;   /* NOVEL: only KEEP -> SPAWN */
            if(a!=2 && ACT(x|(1<<LE))==2)                                 h5++; } /* LEARNING never creates RETIRE */
        rule("gate SLOT      : without it, FOLLOW",gl);
        rule("gate of SPAWN   SLOT, NEXTBORN, NOVEL: on never leaves, off never enters",gs);
        rule("gate of RETIRE  SLOT, ALIVE, SETTLED: on never leaves, off never enters",gr);
        rule("gate of DISSOLVE SLOT, ALIVE: turning either on never leaves it",gd);
        rule("hazard PROTECTED: turning it on gives KEEP, whatever any other bit says",h1);
        rule("hazard LEARNING, USED, SETTLED: turning any on never creates a DISSOLVE",h2);
        rule("hazard ALIVE    : turning it on never creates a SPAWN",h3);
        rule("hazard NOVEL    : turning it on changes an act only from KEEP to SPAWN",h4);
        rule("hazard LEARNING : turning it on never creates a RETIRE",h5); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"SLOT","ALIVE","LEARNING","SETTLED","USED","NOVEL","NEXTBORN","PROTECTED"};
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
        const char*AN[5]={"FOLLOW","KEEP","RETIRE","DISSOLVE","SPAWN"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
        for(i=0;i<5;i++) printf("      act %d  %-8s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
        printf("      reachable words: %d of 256\n",n);
        rule("partition: FOLLOW 128, KEEP 100, RETIRE 16, DISSOLVE 4, SPAWN 8 over all 256",
             !(c[0]==128 && c[1]==100 && c[2]==16 && c[3]==4 && c[4]==8)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=lifetime_act((int32_t)u), r=lifetime_rung((int32_t)u);
            if(a<0||a>4)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>6)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..4",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..6",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
