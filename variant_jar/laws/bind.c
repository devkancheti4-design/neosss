/* ===========================================================================
   THE BIND LAW.  For ONE link slot of ONE concept cell at the end of ONE
   window, run BEFORE the relate law.  One byte of measured facts in;  one
   act out, 0..3.
       0 PASS   the relate law decides for this slot as before
       1 BIND   set the BOUND latch: the link joins its two concepts
       2 DROP   empty the slot: it recurs, but no more than chance
       3 HOLD   nothing about the slot changes in this window
   x = LINKED | PRE<<1 | POST<<2 | RECURRED<<3 | BEYOND<<4
     | MATURE<<5 | BOUND<<6 | BELOW<<7

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (6 lanes, 6 resets), every organism of every colony ticked
   and alive.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     R_HOLD   (x >> 6)                                        8 evals
     R_GATE   (2 - (x + x))                                   2 evals
     R_DROP   ((x >> 3) & (x >> 5))                       2,810 evals
     R_BIND   (x & (x >> 1))                                 57 evals
     ACT_OF   (((x - 2) >> 2) ^ (x - (x ^ (4 - x))))      2,783 evals
     EMIT     (x & (-x))                                      7 evals

   THE CUT (lane law).  Each rung's term is ONE lane on the byte masked to
   the bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
     rung 0  HOLD  BOUND                 R_HOLD(x & 0x40)  -> 1 / 0
     rung 1  PASS  ~LINKED               R_GATE(x & 0x01)  -> 2 / 0
     rung 2  DROP  MATURE & BELOW        R_DROP(x & 0xA0)  -> 4 / 0
     rung 3  BIND  RECURRED & BEYOND     R_BIND(x & 0x18)  -> 8 / 0
     rung 4  PASS  the floor, always set                      16
   act = ACT_OF(ctz(EMIT(mask))).  LINKED & ~BOUND is not written into the
   DROP and BIND terms: the two rungs above them take every word without it.

   RANGE BY CONSTRUCTION -- NO FREE RUNG.  The mask always lies in 16..31, so
   EMIT gives one of 1,2,4,8,16 and the rung is 0..4.  ACT_OF was posed on
   ALL FIVE rungs (3,0,2,1,0).  The self-check verifies each lane's contract
   on its whole masked domain, so the range follows from the contracts, not
   from any word being unreachable.

   B7, THE ORDER AND WHY.
     HOLD (B2) FIRST.  A bound link is never dropped or weakened, so B2 must
     not depend on any other measurement being right.  It also outranks the
     gate.  If a latch and its slot ever disagree (BOUND set on an empty
     slot), PASS would let the relate law FORM a fresh, unproven link UNDER a
     set latch, and that link would join a macro-concept with no evidence.
     Freezing the slot instead can only waste it.  So B2 holds on all 256
     words.  B1 holds on every word that is not BOUND, and on every reachable
     word, because BOUND => LINKED is a body fact.
     THE GATE (B1) NEXT.  An empty slot is the relate law's (FORM as before).
     DROP (B4) OVER BIND (B3).  The two are exclusive on reachable words,
     since BEYOND and BELOW are exclusive, so the order changes no reachable
     act.  It is chosen for faults.  BIND is IRREVERSIBLE (B2 then protects
     the link forever, and one wrong strong link fused two classes in Test 4),
     while DROP is undone by the relate law re-forming the link.  If a fault
     ever reports both BEYOND and BELOW, the reversible act wins.
     PASS IS THE FLOOR (B5).  A link still gathering evidence goes to the
     relate law, so nothing binds or drops by default.
   WHY BIND NEEDS BOTH RECURRED AND BEYOND.  Each alone fails, on a different
   kind of concept:
     BEYOND alone fails on RARE concepts.  With E_ij -> 0 the 3-sigma line
       E + 3 sqrt(E) falls below 2, so ONE or TWO chance co-occurrences "beat
       chance", and the z-test is meaningless at counts that small.
     RECURRED alone fails on FREQUENT concepts.  A frequent quarter concept
       co-occurs >= 3 times with almost everything; that is exactly the
       Test-4 failure.
   Together: at least 3 SEPARATE windows (so never one window's evidence),
   AND more than chance given each concept's own frequency.

   NO CONFLICT ON ANY REACHABLE WORD, WITH ONLY THE SPEC'S BODY FACTS.
   B1 vs B2 needs ~LINKED & BOUND (BOUND => LINKED forbids it), and B3 vs B4
   needs BEYOND & BELOW (exclusive).  No other pair can disagree: B3 and B4
   require LINKED & ~BOUND.  No extra fact is assumed.

   TWO BITS ARE INERT IN THIS LAW: PRE and POST.  No rule reads them, and the
   flip test shows they change no act on any of the 256 words.  They are the
   relate law's facts, not this law's.  They are the two I would replace (see
   the V-proposal printed by main); the law keeps the spec's eight bits,
   because K1-K5 were fixed before any run.
   LINKED IS INERT ON REACHABLE PAIRS TOO.  Every other measured fact implies
   it, so wherever LINKED could change the act, another bit already settles
   it.  It stays as the gate: on the unreachable words a fault can produce,
   it keeps B1 and every safety rule.

   THE BODY owns every number and decides nothing:
     PASS   the relate law runs on this slot as before
     BIND   bound := 1   (macro-concepts are built from bound links only)
     DROP   slot := empty;  n_ij := 0;  age := 0;  bound := 0
     HOLD   n_ij, age, weight, bound unchanged

   BUILD  cc -O2 -Wall -Wextra -Werror -o bind bind.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t R_HOLD(int32_t x){ return (x >> 6); }
static inline int32_t R_GATE(int32_t x){ return (2 - (x + x)); }
static inline int32_t R_DROP(int32_t x){ return ((x >> 3) & (x >> 5)); }
static inline int32_t R_BIND(int32_t x){ return (x & (x >> 1)); }
static inline int32_t ACT_OF(int32_t x){ return (((x - 2) >> 2) ^ (x - (x ^ (4 - x)))); }
static inline int32_t EMIT  (int32_t x){ return (x & (-x)); }
#define FLOOR 16                                /* rung 4: PASS, always set */

static inline int32_t ACTMASK(int32_t x)
{   return R_HOLD(x & 0x40) | R_GATE(x & 0x01) | R_DROP(x & 0xA0) | R_BIND(x & 0x18) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t bind_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t bind_rung(int32_t obs)
{   return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int linked=x&1, rec=(x>>3)&1, bey=(x>>4)&1, mat=(x>>5)&1, bound=(x>>6)&1, below=(x>>7)&1;
    if (bound)                 return 3;   /* B2 */
    if (!linked)               return 0;   /* B1 */
    if (mat && below)          return 2;   /* B4 */
    if (rec && bey)            return 1;   /* B3 */
    return 0; }                            /* B5 */

#define B(x,i) (((x)>>(i))&1)
enum { LINKED=0, PRE=1, POST=2, REC=3, BEY=4, MAT=5, BOUND=6, BELOW=7 };
/* reachability: exactly the spec's body facts */
static int reach(int x)
{   int l=B(x,LINKED);
    return (l || !(B(x,REC)||B(x,BEY)||B(x,MAT)||B(x,BOUND)||B(x,BELOW)))
        && !(B(x,BEY) && B(x,BELOW)); }

static int fails=0;
static void rule(const char*n,int b){ printf("    %-66s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define ACT(x)    bind_act(x)
#define FLIP(x,i) bind_act((x) ^ (1<<(i)))

static void demands(int x, int d[6])
{   int l=B(x,LINKED), rec=B(x,REC), bey=B(x,BEY), mat=B(x,MAT), bd=B(x,BOUND), bl=B(x,BELOW);
    d[1] = !l                          ? 0 : -1;   /* B1 */
    d[2] = bd                          ? 3 : -1;   /* B2 */
    d[3] = (l && !bd && rec && bey)    ? 1 : -1;   /* B3 */
    d[4] = (l && !bd && mat && bl)     ? 2 : -1;   /* B4 */
    d[5] = (d[1]<0 && d[2]<0 && d[3]<0 && d[4]<0) ? 0 : -1;   /* B5 */
    d[0] = 0; }

int main(void)
{   int x,i,dis=0;
    puts("THE BIND LAW  --  self-check\n");
    for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    rule("the branchless law agrees with the branchy oracle",dis);

    puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole masked domain");
    {   int a=0,b=0,c=0,d=0,f=0,g=0,h=0,v;
        for(x=0;x<256;x++){
            v=R_HOLD(x&0x40); if(v!=0&&v!=1) a++;
            v=R_GATE(x&0x01); if(v!=0&&v!=2) b++;
            v=R_DROP(x&0xA0); if(v!=0&&v!=4) c++;
            v=R_BIND(x&0x18); if(v!=0&&v!=8) d++;
            v=ACTMASK(x);     if(v<16||v>31) f++; }
        for(x=16;x<32;x++){ v=EMIT(x); if(v<=0||v>16||(v&(v-1))||!(x&v)||(x&(v-1))) g++; }
        for(x=0;x<5;x++){ v=ACT_OF(x); if(v<0||v>3) h++; }
        rule("R_HOLD(x&0x40) in {0,1}",a);
        rule("R_GATE(x&0x01) in {0,2}",b);
        rule("R_DROP(x&0xA0) in {0,4}",c);
        rule("R_BIND(x&0x18) in {0,8}",d);
        rule("the mask lies in 16..31 on every word (floor set, nothing above bit 4)",f);
        rule("EMIT on 16..31 is the lowest set bit, a power of two <= 16",g);
        rule("ACT_OF on ALL five rungs lands in 0..3 (no free rung)",h);
        printf("      rung -> act:");
        for(x=0;x<5;x++) printf("  %d->%d",x,ACT_OF(x));
        puts(""); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int b1=0,b1r=0,b1b=0,b2=0,b3=0,b3a=0,b4=0,b5=0,ex1=0,ex2=0,s1=0,s2=0,s3=0,s4=0,hb=0;
        for(x=0;x<256;x++){
            int l=B(x,LINKED), rec=B(x,REC), bey=B(x,BEY), mat=B(x,MAT), bd=B(x,BOUND), bl=B(x,BELOW);
            int a=ACT(x), cov;
            if(!l && !bd && a!=0)                                   b1++;
            if(!l && reach(x) && a!=0)                              b1r++;
            if(!l && bd)                                            b1b++;
            if(bd && a!=3)                                          b2++;
            if(l && !bd && rec && bey && reach(x) && a!=1)          b3++;
            if(l && !bd && rec && bey && !(mat && bl) && a!=1)      b3a++;
            if(l && !bd && mat && bl && a!=2)                       b4++;
            cov = !l || bd || (l&&!bd&&rec&&bey) || (l&&!bd&&mat&&bl);
            if(!cov && a!=0)                                        b5++;
            if((a==1) != (l&&!bd&&rec&&bey&&!(mat&&bl)))           ex1++;
            if((a==2) != (l&&!bd&&mat&&bl))                         ex2++;
            if(a==1 && !(rec&&bey))                                 s1++;
            if(a==2 && bd)                                          s2++;
            if(a==2 && !mat)                                        s3++;
            if(a==1 && !rec)                                        s4++;
            if((a==3) != bd)                                        hb++; }
        rule("B1  ~LINKED -> PASS, every word not BOUND",b1);
        rule("B1  ~LINKED -> PASS, every reachable word",b1r);
        printf("      (the %d words ~LINKED & BOUND go to B2: HOLD -- unreachable, BOUND => LINKED)\n",b1b);
        rule("B2  BOUND -> HOLD, every one of the 256 words",b2);
        rule("B3  LINKED&~BOUND&RECURRED&BEYOND -> BIND, every reachable word",b3);
        rule("B3  ... and on every word not also MATURE&BELOW",b3a);
        rule("B4  LINKED&~BOUND&MATURE&BELOW -> DROP, every one of the 256 words",b4);
        rule("B5  every word no rule covers -> PASS",b5);
        rule("BIND iff LINKED&~BOUND&RECURRED&BEYOND&~(MATURE&BELOW), all 256",ex1);
        rule("DROP iff LINKED&~BOUND&MATURE&BELOW, all 256",ex2);
        rule("B6a no BIND without RECURRED and BEYOND, all 256",s1);
        rule("B6b no DROP of a BOUND link, all 256",s2);
        rule("B6c no DROP before MATURE, all 256",s3);
        rule("B6d nothing binds on one window's evidence (BIND needs RECURRED), all 256",s4);
        rule("HOLD exactly on BOUND words (an unbound slot is never frozen)",hb); }

    puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
    {   int cr=0,ca=0,c12=0,c34=0; int d[6],j,k;
        for(x=0;x<256;x++){
            int conflict=0;
            demands(x,d);
            for(j=1;j<=5;j++) for(k=j+1;k<=5;k++)
                if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]){ conflict=1;
                    if(j==1&&k==2) c12++;
                    if(j==3&&k==4) c34++; }
            if(conflict) ca++;
            if(conflict && reach(x)) cr++; }
        printf("      conflicts over all 256 words: %d  (B1 vs B2 on %d, B3 vs B4 on %d)\n",ca,c12,c34);
        rule("with the spec's body facts only: no conflict on any reachable word",cr); }

    puts("\n  THE INERT-FACT FLIP TESTS");
    {   int a=0,b=0,c=0,d=0,e=0,f=0;
        for(x=0;x<256;x++){
            if(FLIP(x,PRE)!=ACT(x) || FLIP(x,POST)!=ACT(x)) a++;
            for(i=0;i<8;i++) if(i!=BOUND && B(x,BOUND) && FLIP(x,i)!=ACT(x)) b++;
            if(!B(x,LINKED) && !B(x,BOUND))
                for(i=1;i<8;i++) if(i!=BOUND && FLIP(x,i)!=ACT(x)) c++;
            if(B(x,MAT)&&B(x,BELOW) && (FLIP(x,REC)!=ACT(x) || FLIP(x,BEY)!=ACT(x))) d++;
            if(!(B(x,REC)&&B(x,BEY)) && !B(x,BELOW) && FLIP(x,MAT)!=ACT(x)) e++;
            if(!B(x,REC) && FLIP(x,BEY)!=ACT(x) && !(B(x,MAT)&&B(x,BELOW))) f++; }
        rule("I1 PRE and POST are inert on all 256 words  -> the two bits to replace",a);
        rule("I2 on BOUND words every other bit is inert",b);
        rule("I3 on empty, unbound slots RECURRED..BELOW (and PRE, POST) are inert",c);
        rule("I4 on MATURE&BELOW words RECURRED and BEYOND are inert (DROP stands)",d);
        rule("I5 MATURE is inert unless BELOW (no DROP before the chance test)",e);
        rule("I6 BEYOND is inert without RECURRED (no bind at small counts)",f);
        {   int g=0,pairs=0;
            for(x=0;x<256;x++) if(reach(x) && reach(x^1)){ pairs++; if(FLIP(x,LINKED)!=ACT(x)) g++; }
            printf("      I7 LINKED over its %d reachable pairs:\n",pairs/2);
            rule("I7 LINKED is inert on every reachable pair (the other facts imply it)",g); } }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   const int GB[3]={LINKED,REC,BEY}; const char*NB[3]={"LINKED","RECURRED","BEYOND"};
        const int GD[3]={LINKED,MAT,BELOW}; const char*ND[3]={"LINKED","MATURE","BELOW"};
        int p=0,h1=0,h2=0;
        for(i=0;i<3;i++){ int on=0,off=0; char nm[90];
            for(x=0;x<256;x++){
                if(B(x,BEY)&&B(x,BELOW)) continue;          /* exclusive by body fact */
                if(ACT(x)==1 && ACT(x|(1<<GB[i]))!=1)                                                 on++;
                if(B(x,GB[i]) && ACT(x)!=1 && ACT(x&~(1<<GB[i]))==1)                                 off++; }
            snprintf(nm,sizeof nm,"gate of BIND %-8s: on never leaves BIND, off never enters it",NB[i]);
            rule(nm,on+off); }
        for(i=0;i<3;i++){ int on=0,off=0; char nm[90];
            for(x=0;x<256;x++){
                if(ACT(x)==2 && ACT(x|(1<<GD[i]))!=2)                          on++;
                if(B(x,GD[i]) && ACT(x)!=2 && ACT(x&~(1<<GD[i]))==2)           off++; }
            snprintf(nm,sizeof nm,"gate of DROP %-8s: on never leaves DROP, off never enters it",ND[i]);
            rule(nm,on+off); }
        for(x=0;x<256;x++){
            if(ACT(x|(1<<BOUND))!=3)                                p++;
            if(ACT(x)!=1 && ACT(x|(1<<BELOW))==1)                   h1++;
            if(ACT(x)!=1 && ACT(x|(1<<MAT))==1)                     h2++; }
        rule("hazard BOUND : turning it on always gives HOLD",p);
        rule("hazard BELOW : turning it on never creates a BIND",h1);
        rule("hazard MATURE: turning it on never creates a BIND",h2); }

    puts("\n  WHERE EACH BIT VOTES");
    {   const char*BN[8]={"LINKED","PRE","POST","RECURRED","BEYOND","MATURE","BOUND","BELOW"};
        for(i=0;i<8;i++){ int n=0,nr=0;
            for(x=0;x<256;x++){
                if(FLIP(x,i)!=ACT(x)) n++;
                if(reach(x) && reach(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
            printf("      bit %d %-9s changes the act on %3d of 256 words, on %3d reachable words\n",i,BN[i],n,nr); } }

    puts("\n  THE ACT PARTITION");
    {   int c[4]={0,0,0,0},cr[4]={0,0,0,0},n=0;
        const char*AN[4]={"PASS","BIND","DROP","HOLD"};
        for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
        for(i=0;i<4;i++) printf("      act %d  %-5s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
        printf("      reachable words: %d of 256\n",n);
        rule("partition: PASS 100, BIND 12, DROP 16, HOLD 128 over all 256",
             !(c[0]==100 && c[1]==12 && c[2]==16 && c[3]==128)); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
        do{ int32_t a=bind_act((int32_t)u), r=bind_rung((int32_t)u);
            if(a<0||a>3)                       br++;
            if(a!=t[u&0xFF])                   bb++;
            if(r<0||r>4)                       brg++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);}
            u++; }while(u);
        printf("      100%%\n");
        rule("every one of 2^32 inputs gives an act in 0..3",(int)(br!=0));
        rule("every one of 2^32 inputs lands on a rung in 0..4",(int)(brg!=0));
        rule("every input depends on its low byte ALONE",(int)(bb!=0)); }

    puts("\n  V-PROPOSAL (not applied; K1-K5 were fixed first)");
    puts("      PRE and POST are inert here (I1).  Their slots could carry:");
    puts("      PERSIST  BEYOND also held at this slot's previous evaluation.  The 3-sigma");
    puts("               test is looked at every window, and a chance pair's excursion");
    puts("               above it is brief, so repeated looks inflate false binds (K4).");
    puts("      EXCESS2  n_ij >= 2 E_ij as well as BEYOND.  A frequent concept with a large");
    puts("               E passes 3 sqrt(E) on a small relative excess; this demands");
    puts("               the pair be twice as common as chance (K3).");

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
