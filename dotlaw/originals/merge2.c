/* ===========================================================================
   THE MERGE LAW  --  v2.  For ONE rule cell at ONE consolidation round.
   One byte of measured facts in;  one act out, 0..3.

   WHY v2.  v1 merged on a FIXED cosine threshold plus an AGREE fact, and the
   real runs showed one threshold cannot tell "fragments of one noisy rule" from
   "two tight, distinct rules":
     AGREE as specified   65.4 -> 70.6% right, 19.8 -> 15.9% wrong, BUT it
                          merged two different rules at cosine 0.7 and dropped
                          category purity 92 -> 81%.
     AGREE statistical    never merged different rules, BUT barely merged: the
                          first merges are the closest pairs, so the pooled
                          noise estimate came out too small and later merges
                          were refused.
     at 75% noise         stalled at 32 cells; stray single examples sit at
                          cosine ~0.8 from their rule, exactly at the threshold.
   v2 replaces the fixed threshold with each rule's OWN measured spread: a
   fragment is judged against the spread of the rule it would join (FITS), and
   two well-supported rules are judged by whether their difference is explicable
   by their own spreads (CONSISTENT).

   EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
   generation 0 (13 lanes, 13 resets), each with its OWN LEAN SHIELD.
     sphere.py 2663da88a56e3e0dc2c68e6b58a64707  synth.py 980e69940d76fde98e7be7f43452dbf1
     core.py   fe109444585a94b2dfcf89a94b7b533a
     L_PICK    ((x & (1 - (x >> 2))) ^ ((x >> 1) & (x >> 2)))  ladder 3  6,393 evals
     L_ACT_OF  ((x ^ (x + x)) - (x + (x >> 1)))                ladder 2    526 evals
     SIG_AND   (x & (x >> 1))                 minimal in D&I       29
     SIG_ANDNOT ((x & 1) - (x & (x >> 1)))    forced - join        30
     NOT1      (1 - x)                        forced - join         1
     the eight bit extractors, all minimal in D&I, 1 to 10 evals each.
   Whole law: 7,042 evaluations.  L_ACT_OF came back BYTE-IDENTICAL to v1's --
   same four-row permutation, same lean shield, same 526 evaluations.
   L_PICK is the mux built with XOR rather than OR, which is valid precisely
   because BOTHCONF makes the two halves disjoint -- the engine found the
   cheaper form, not the obvious one.

   *** THE FACTORING IS THE POINT, AND IT KEEPS v1's BEST PROPERTY.  MERGE_F and
   MERGE_C are EXCLUSIVE on BOTHCONF (proved below), so their union is not a
   disjunction of two large conjunctions -- it is ONE base conjunction times a
   MUX:
       BASE  = POOL & COMMITTED & MUTUAL & ~PROTECT
       PICK  = BOTHCONF ? CONSISTENT : FITS       <- L_PICK, a 3-bit lane
       MERGE = BASE & PICK
       ABSORB = MERGE & ~SMALLER     DISSOLVE = MERGE & SMALLER
   So ABSORB and DISSOLVE are still ONE shared condition times ~SMALLER and
   SMALLER -- there is no second copy of the condition that could drift -- and
   two of the rules become identities rather than tests:
     K5  with BOTHCONF the mux reads CONSISTENT, so ~CONSISTENT kills the merge
         no matter what FITS says.  "No false merges" is structural.
     K7  with BOTHCONF the mux never reads FITS; without it never reads
         CONSISTENT.  The inertness is in the mux's shape. ***

   THE LANE-LAW CUT.  The mux is a function of THREE bits, so it was posed over
   its own 3-bit signature s = FITS + 2*CONSISTENT + 4*BOTHCONF -- eight rows,
   not 256 -- and each bit extractor was given only `>>i`, `&` and the constant
   1.  Nothing was posed over a space wider than the thing it depends on.

   THE PRIORITY LADDER (lowest set bit wins)                              act
     0  FOLLOW    ~POOL                                                    0  K1
     1  ABSORB    MERGE & ~SMALLER                                         2  K4
     2  DISSOLVE  MERGE &  SMALLER                                         3  K4
     3  HOLD      FLOOR                                                    1  K6

   K8, THE ORDER AND WHAT THE BODY MUST GUARANTEE.
     ABSORB and DISSOLVE are PROVABLY EXCLUSIVE (they differ in SMALLER), so the
     order cannot change a single act.  ABSORB sits above DISSOLVE for the one
     case it could ever matter: if a single cell's byte somehow satisfied both,
     ABSORB keeps the rule and its partner's examples while DISSOLVE frees the
     cell.  Losing a rule is irrecoverable; double-counting inflates n and
     biases a mean but keeps the information.  The recoverable fault wins.
     HOLD IS THE FLOOR, so K6 and N4 are structural: a protected cell, an
     uncommitted cell and a cell with no partner cannot be reached by any term
     above the floor, and therefore cannot change.
     FOR K4 TO MEAN "EXACTLY ONE ABSORBER AND ONE DISSOLVER PER MERGE", THE BODY
     MUST GUARANTEE EXACTLY TWO THINGS:
       (a) MUTUAL, FITS, CONSISTENT, BOTHCONF and PROTECT are SYMMETRIC -- both
           cells of a pair measure the same value;
       (b) SMALLER is ANTISYMMETRIC -- exactly one of the two has it.
     Note (a) is not automatic for FITS: FITS is DEFINED using smaller-and-larger
     (|r_s - r_L|^2 against the LARGER's spread), so it reads SMALLER internally
     and is symmetric only because both cells pick the same s and L.  So the
     body's antisymmetry of SMALLER is load-bearing TWICE: once to make FITS
     well-defined, once for K4.  The law cannot check either -- it sees ONE cell
     and cannot observe its partner's byte -- and if SMALLER faulted it would
     fault the same way on both cells, which no priority order inside one cell
     could repair.  The whole no-loss / no-double-count guarantee therefore
     reduces to ONE property to test in the body, and that is worth more than
     spreading the obligation across the law.

   v1 -> v2 ON THE BYTE SPACE.  ABSORB 1 -> 4 words, DISSOLVE 1 -> 4 words: the
   merge surface is four times wider, which is what N1 asks for after v1 stalled
   at 32 cells.  It widens WITHOUT loosening K5, because the widening comes from
   the fragment path (~BOTHCONF & FITS) while the confirmed path still demands
   CONSISTENT.

   NO BIT IS INERT, so no replacement is proposed.  Flip counts over 256 words:
     POOL 256  COMMITTED 16  MUTUAL 16  FITS 8  CONSISTENT 8  BOTHCONF 8
     SMALLER 8  PROTECT 16
   Every count doubled or quadrupled from v1 (which had 2 to 4), because the mux
   gives FITS and CONSISTENT each their own half of the space to act in.

   IMPOSSIBLE WORDS.  FITS, CONSISTENT, BOTHCONF and SMALLER are only DEFINED
   when a partner exists, so 120 of 256 words cannot occur.  The law is total.

   THE BODY owns every number and decides nothing:
     v_c = (sum |d|^2 - n_c |r_c|^2) / (n_c - 1)          for n_c >= 2
     FITS       |r_s - r_L|^2 <= 1.5 * v_L * (1/n_s + 1/n_L)   if n_L >= 2
                cos(r_s, r_L) >= rho_r                          if n_L = 1
     CONSISTENT |r_i - r_j|^2 <= 1.5 * (v_i/n_i + v_j/n_j)
     ABSORB     r_i = (n_i r_i + n_j r_j)/(n_i + n_j); n_i += n_j; sum adds
     DISSOLVE   committed = 0; r_i = 0; n_i = 0; sum = 0

   BUILD  cc -O2 -Wall -Wextra -Werror -o merge2 merge2.c
   =========================================================================== */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_POOL      (int32_t x){ return (x & 1); }
static inline int32_t L_COMMITTED (int32_t x){ return (1 & (x >> 1)); }
static inline int32_t L_MUTUAL    (int32_t x){ return (1 & (x >> 2)); }
static inline int32_t L_FITS      (int32_t x){ return (1 & (x >> 3)); }
static inline int32_t L_CONSISTENT(int32_t x){ return (1 & (x >> 4)); }
static inline int32_t L_BOTHCONF  (int32_t x){ return (1 & (x >> 5)); }
static inline int32_t L_SMALLER   (int32_t x){ return (1 & (x >> 6)); }
static inline int32_t L_PROTECT   (int32_t x){ return (x >> 7); }
static inline int32_t SIG       (int32_t a,int32_t b){ return a + 2*b; }
static inline int32_t SIG_AND   (int32_t s){ return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s){ return ((s & 1) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b){ return (1 - b); }
static inline int32_t L_PICK    (int32_t x){ return ((x & (1 - (x >> 2))) ^ ((x >> 1) & (x >> 2))); }
static inline int32_t L_ACT_OF  (int32_t x){ return ((x ^ (x + x)) - (x + (x >> 1))); }
static inline int32_t EMIT(int32_t m){ return m & (-m); }
#define FLOOR 8                              /* priority 3: HOLD, ALWAYS set */
#define AND(a,b)    SIG_AND(SIG((a),(b)))
#define ANDNOT(a,b) SIG_ANDNOT(SIG((a),(b)))

/* the three-bit signature the mux is posed over */
static inline int32_t SEL3(int32_t x)
{   return L_FITS(x) + 2*L_CONSISTENT(x) + 4*L_BOTHCONF(x); }
/* THE SHARED CONDITION, written ONCE.  K4 is an identity because both acts
   below are this expression times SMALLER and ~SMALLER. */
static inline int32_t T_MERGE(int32_t x)
{   int32_t base = ANDNOT(AND(AND(L_POOL(x), L_COMMITTED(x)), L_MUTUAL(x)), L_PROTECT(x));
    return AND(base, L_PICK(SEL3(x))); }
static inline int32_t T_FOLLOW  (int32_t x){ return NOT1(L_POOL(x)); }
static inline int32_t T_ABSORB  (int32_t x){ return ANDNOT(T_MERGE(x), L_SMALLER(x)); }
static inline int32_t T_DISSOLVE(int32_t x){ return AND   (T_MERGE(x), L_SMALLER(x)); }

static inline int32_t ACTMASK(int32_t x)
{   return T_FOLLOW(x) | (T_ABSORB(x)<<1) | (T_DISSOLVE(x)<<2) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE: L_PROTECT is (x >> 7). */
int32_t merge_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static inline int32_t merge_prio(int32_t obs)
{   return __builtin_ctz(EMIT(ACTMASK(obs & 0xFF))); }

/* ---------------- THE ORACLE.  Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int po=x&1, co=(x>>1)&1, mu=(x>>2)&1, fi=(x>>3)&1;
    int cs=(x>>4)&1, bc=(x>>5)&1, sm=(x>>6)&1, pr=(x>>7)&1;
    int mf = po && co && mu && !bc && fi && !pr;         /* K2 */
    int mc = po && co && mu &&  bc && cs && !pr;         /* K3 */
    if (!po)            return 0;
    if ((mf||mc) && !sm) return 2;
    if ((mf||mc) &&  sm) return 3;
    return 1; }

static int fails=0;
static void chk(const char*n,int b){ printf("    %-68s %s\n",n,b?"FAIL":"ok  "); fails+=(b!=0); }
#define FLIP(x,i) merge_act((x) ^ (1<<(i)))

int main(void)
{   int x,i,dis=0;
    puts("THE MERGE LAW v2  --  self-check\n");
    for(x=0;x<256;x++) if(merge_act(x)!=oracle(x)) dis++;
    puts("  LAW vs ORACLE over all 256 words");
    chk("the branchless law agrees with the branchy oracle",dis);

    puts("\n  THE MUX, on all eight of its own rows");
    {   int bad=0;
        for(i=0;i<8;i++){ int want = ((i>>2)&1) ? ((i>>1)&1) : (i&1);
            printf("      s=%d  BOTHCONF %d FITS %d CONSISTENT %d  ->  PICK %d  (reads %s)\n",
                   i,(i>>2)&1,i&1,(i>>1)&1,L_PICK(i),((i>>2)&1)?"CONSISTENT":"FITS");
            if(L_PICK(i)!=want) bad++; }
        chk("L_PICK is exactly BOTHCONF ? CONSISTENT : FITS",bad); }

    puts("\n  RANGE BY CONSTRUCTION  (no free rung)");
    {   int bad=0,p;
        for(p=0;p<4;p++) if(L_ACT_OF(p)<0 || L_ACT_OF(p)>3) bad++;
        chk("L_ACT_OF(p) lies in 0..3 for EVERY p in 0..3",bad);
        bad=0; for(x=0;x<256;x++) if(merge_prio(x)>3) bad++;
        chk("the priority never exceeds 3 (the FLOOR bit is always set)",bad);
        bad=0; for(x=0;x<256;x++) if(!(ACTMASK(x) & FLOOR)) bad++;
        chk("the FLOOR bit is set on every one of the 256 words",bad);
        bad=0; for(p=0;p<4;p++){ int seen=0;
                for(x=0;x<256;x++) if(merge_prio(x)==p) seen=1; if(!seen) bad++; }
        chk("every rung is reached by some word, so none is free",bad); }

    puts("\n  THE RULES, re-enumerated ON THE KERNEL");
    {   int k1=0,k2=0,k3=0,k4=0,k4b=0,k5=0,k6=0,k6b=0,ex=0,exfc=0;
        for(x=0;x<256;x++){
            int po=x&1, co=(x>>1)&1, mu=(x>>2)&1, fi=(x>>3)&1;
            int cs=(x>>4)&1, bc=(x>>5)&1, sm=(x>>6)&1, pr=(x>>7)&1;
            int mf = po&&co&&mu&&!bc&&fi&&!pr, mc = po&&co&&mu&&bc&&cs&&!pr;
            int a=merge_act(x);
            if(!po && a!=0)                                       k1++;
            if(mf && !(a==2||a==3))                               k2++;
            if(mc && !(a==2||a==3))                               k3++;
            if((a==2)!=(merge_act(x^64)==3))                       k4++;
            if((mf||mc) && !((a==2)^(a==3)))                       k4b++;
            if(bc && !cs && (a==2||a==3))                          k5++;
            if(pr && (a==2||a==3))                                 k6++;
            if(po && !co && a!=1)                                  k6b++;
            if(((mf||mc)&&!sm) && ((mf||mc)&&sm))                  ex++;
            if(mf && mc)                                           exfc++; }
        chk("K1  ~POOL gives FOLLOW on every word",k1);
        chk("K2  a fragment joins a rule it FITS",k2);
        chk("K3  two confirmed rules merge only if CONSISTENT",k3);
        chk("K4  ABSORB(x) == DISSOLVE(x ^ SMALLER): one condition, two acts",k4);
        chk("K4b every merging word is exactly one of absorber or dissolver",k4b);
        chk("K5  BOTHCONF & ~CONSISTENT never merges, whatever FITS says",k5);
        chk("K6  PROTECT never merges",k6);
        chk("K6b an uncommitted rule cell always HOLDs",k6b);
        chk("ABSORB and DISSOLVE cannot both apply, so K8's order is free",ex);
        chk("MERGE_F and MERGE_C are exclusive on BOTHCONF (so the mux is exact)",exfc); }

    puts("\n  K7, THE INERT-FACT FLIP TESTS");
    {   const char*BN[8]={"POOL","COMMITTED","MUTUAL","FITS","CONSISTENT","BOTHCONF",
                          "SMALLER","PROTECT"};
        int bad=0;
        for(i=3;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(!((x>>2)&1) && FLIP(x,i)!=merge_act(x)) n++;
            printf("      %-11s without MUTUAL: changes %d words\n",BN[i],n); bad+=n; }
        chk("K7a every bit but POOL and COMMITTED is ignored without MUTUAL",bad);
        bad=0; for(x=0;x<256;x++) if(!((x>>5)&1) && FLIP(x,4)!=merge_act(x)) bad++;
        chk("K7b CONSISTENT is ignored when ~BOTHCONF (the mux reads FITS)",bad);
        bad=0; for(x=0;x<256;x++) if(((x>>5)&1) && FLIP(x,3)!=merge_act(x)) bad++;
        chk("K7c FITS is ignored when BOTHCONF (the mux reads CONSISTENT)",bad); }

    puts("\n  MONOTONICITY of every declared gate and hazard");
    {   int p=0,g=0,h1=0,h2=0,h3=0; const int GB[4]={1,2,3,4};
        for(x=0;x<256;x++){
            int a=merge_act(x);
            if(!(x&1) && merge_act(x|1)==0)                                p++;
            for(i=0;i<4;i++){ int bt=GB[i];
                if(!((x>>bt)&1) && (a==2||a==3)
                   && FLIP(x,bt)!=2 && FLIP(x,bt)!=3)                      g++; }
            if(!((x>>7)&1) && FLIP(x,7)!=0 && FLIP(x,7)!=1)                h1++;
            if(!((x>>6)&1) && a==2 && FLIP(x,6)!=3)                        h2++;
            if(!((x>>5)&1) && (a==2||a==3)
               && FLIP(x,5)!=1 && FLIP(x,5)!=2 && FLIP(x,5)!=3)            h3++; }
        chk("gate POOL : turning it on never yields FOLLOW",p);
        chk("gates COMMITTED/MUTUAL/FITS/CONSISTENT: never leave the merge acts",g);
        chk("hazard PROTECT : turning it on always gives HOLD or FOLLOW",h1);
        chk("hazard SMALLER : turning it on only moves ABSORB -> DISSOLVE",h2);
        chk("hazard BOTHCONF: it only moves a merge act to HOLD or another merge",h3); }

    puts("\n  THE FLIP TEST FOR EVERY BIT  (none is called inert, so none may be)");
    {   const char*BN[8]={"POOL","COMMITTED","MUTUAL","FITS","CONSISTENT","BOTHCONF",
                          "SMALLER","PROTECT"};
        int zero=0;
        for(i=0;i<8;i++){ int n=0;
            for(x=0;x<256;x++) if(FLIP(x,i)!=merge_act(x)) n++;
            printf("      bit %d %-11s changes the act on %3d of 256 words\n",i,BN[i],n);
            if(!n) zero++; }
        chk("no bit is inert, so no bit is proposed for replacement",zero); }

    puts("\n  THE PERMUTATION, on every priority");
    for(i=0;i<4;i++) printf("      priority %d -> act %d\n",i,L_ACT_OF(i));

    puts("\n  THE ACT PARTITION   (v1 had ABSORB 1, DISSOLVE 1)");
    {   int c[4]={0,0,0,0}, cr[4]={0,0,0,0}, n=0;
        const char*AN[4]={"FOLLOW","HOLD","ABSORB","DISSOLVE"};
        for(x=0;x<256;x++){ int mu=(x>>2)&1;
            c[merge_act(x)]++;
            if(mu || !(((x>>3)&1)||((x>>4)&1)||((x>>5)&1)||((x>>6)&1)))
                { cr[merge_act(x)]++; n++; } }
        for(i=0;i<4;i++) printf("      act %d  %-9s all 256: %3d    reachable: %3d\n",
                                i,AN[i],c[i],cr[i]);
        printf("      %d of 256 words impossible: FITS/CONSISTENT/BOTHCONF/SMALLER"
               " need a partner\n",256-n); }

    puts("\n  TOTALITY over all 2^32 inputs");
    {   int8_t t[256]; long long br=0,bb=0; uint32_t u=0;
        for(x=0;x<256;x++) t[x]=(int8_t)merge_act(x);
        do{ int32_t xx=(int32_t)u & 0xFF, a=merge_act((int32_t)u);
            if(a<0||a>3)  br++;
            if(a!=t[xx])  bb++;
            if((u&0x0FFFFFFFu)==0){printf("      %3u%%\r",(unsigned)((u>>22)*100u/1024u));fflush(stdout);} 
            u++; }while(u);
        printf("      100%%\n");
        chk("every one of 2^32 inputs gives an act in 0..3",(int)(br!=0));
        chk("every input depends on its low byte ALONE",(int)(bb!=0)); }

    printf("\n  %s   %d check%s failed\n",fails?"NOT CLEAN":"CLEAN",fails,fails==1?"":"s");
    return fails!=0; }
