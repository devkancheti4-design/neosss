/* REPAIRED COPY of ultimate_paste.txt (the law exactly as pasted). The chat rendering ate comment
   asterisks and added markdown fences; ONLY these were restored, nothing else was touched:
   removed 2 markdown fence lines (```)
   comment delimiters restored: '/\* ---------------- THE ORACLE. Independent, branchy, from t' -> '/\* ---------------- THE ORACLE. Independent, branchy, from t'
   comment delimiters restored: 'if (pr) return 2; / U1 /' -> 'if (pr) return 2; /\* U1 *\/'
   comment delimiters restored: 'if (dm && el && sh) return 5; / U2 /' -> 'if (dm && el && sh) return 5; /\* U2 *\/'
   comment delimiters restored: 'if (dm) return 2; / U3 /' -> 'if (dm) return 2; /\* U3 *\/'
   comment delimiters restored: 'if (!el && ve) return 2; / U4 /' -> 'if (!el && ve) return 2; /\* U4 *\/'
   comment delimiters restored: 'if (!el) return 0; / U5 /' -> 'if (!el) return 0; /\* U5 *\/'
   comment delimiters restored: 'if (wo && (st || sh) && ve) return 4; / U7 /' -> 'if (wo && (st || sh) && ve) return 4; /\* U7 *\/'
   comment delimiters restored: 'if (wo && (st || sh)) return 3; / U8 /' -> 'if (wo && (st || sh)) return 3; /\* U8 *\/'
   comment delimiters restored: 'if (be) return 1; / U6 /' -> 'if (be) return 1; /\* U6 *\/'
   comment delimiters restored: 'return 0; } / U9 *\/' -> 'return 0; } /\* U9 *\/'
   comment delimiters restored: 'd[1] = pr ? 2 : -1; /\* U1 /' -> 'd[1] = pr ? 2 : -1; /\* U1 *\/'
   comment delimiters restored: 'd[2] = (dm && el && sh && !pr) ? 5 : -1; / U2 /' -> 'd[2] = (dm && el && sh && !pr) ? 5 : -1; /\* U2 *\/'
   comment delimiters restored: 'd[3] = (dm && !(el && sh) && !pr) ? 2 : -1; / U3 /' -> 'd[3] = (dm && !(el && sh) && !pr) ? 2 : -1; /\* U3 *\/'
   comment delimiters restored: 'd[4] = (!el && ve && !dm && !pr) ? 2 : -1; / U4 /' -> 'd[4] = (!el && ve && !dm && !pr) ? 2 : -1; /\* U4 *\/'
   comment delimiters restored: 'd[5] = (!el && !ve && !dm && !pr) ? 0 : -1; / U5 /' -> 'd[5] = (!el && !ve && !dm && !pr) ? 0 : -1; /\* U5 *\/'
   comment delimiters restored: 'd[6] = (el && be && !dm && !pr) ? 1 : -1; / U6 /' -> 'd[6] = (el && be && !dm && !pr) ? 1 : -1; /\* U6 *\/'
   comment delimiters restored: 'd[7] = (el && wo && (st||sh) && ve && !dm && !pr) ? 4 : -1; ' -> 'd[7] = (el && wo && (st||sh) && ve && !dm && !pr) ? 4 : -1; '
   comment delimiters restored: 'd[8] = (el && wo && (st||sh) && !ve && !dm && !pr) ? 3 : -1;' -> 'd[8] = (el && wo && (st||sh) && !ve && !dm && !pr) ? 3 : -1;'
   comment delimiters restored: 'd[9] = any ? -1 : 0; / U9 *\/' -> 'd[9] = any ? -1 : 0; /\* U9 *\/' */
/* ===========================================================================
THE ULTIMATE LAW. For ONE committed concept cell at the end of ONE
episode. One byte of measured facts in; one act out, 0..5.
0 PASS no change to prototype or action; counters updated
1 REINFORCE success += 1; failed set cleared; prototype toward the
close readings it answered (cosine >= 0.9)
2 HOLD nothing changes, counters included
3 SWITCH action := next action not in the failed set; failed set
gains the old action; last 3 evaluations cleared
4 SHELVE DORMANT := 1; kept bit for bit; stops answering
5 WAKE DORMANT := 0; answers again exactly as shelved
x = ELIGIBLE | BETTER<<1 | WORSE<<2 | STREAK<<3 | VERIFIED<<4
| SHIFT<<5 | DORMANT<<6 | PROTECTED<<7
EVERY EXPRESSION AUTHORED BY THE SPHERE, each from its OWN fresh colony at
generation 0 (10 lanes, 10 resets), every organism of every colony ticked
and alive.
sphere.py 2663da88a56e3e0dc2c68e6b58a64707 synth.py 980e69940d76fde98e7be7f43452dbf1
core.py fe109444585a94b2dfcf89a94b7b533a
R_PROT (x >> 7) 8 evals
R_WAKE ((x & ((x >> 5) & (x >> 6))) + (x & ((x >> 5) & (x >> 6)))) 3,546 evals
R_DORM (x >> 4) 8 evals
R_KEEP ((8 & (x - 1)) - (8 & ((x - 1) >> 2))) 1,806 evals
R_IDLE (((x + 1) << 4) - ((x + x) << 4)) 64 evals
R_SHELVE ((x | (32 & (x + (x >> 2)))) - (x - (x & ((x + x) & (x << 3))))) 89,548 evals
R_SWITCH ((64 - (64 & ((x << 4) - x))) - (64 & (x + ((64 - 1) << 3)))) 15,413 evals
R_REINF ((x << 5) + (x << 5)) 6 evals
ACT_OF (((x + (x & (x - 5))) >> 2) ^ (x - ((x - 2) & (4 | (x - 5))))) 3,032,899 evals
EMIT (x & (-x)) 7 evals
The two wide terms (SHELVE over 4 bits, SWITCH over 3) and the 9-rung
ACT_OF were posed whole and did not starve.
THE CUT (lane law). Each rung's term is ONE lane on the byte masked to
the bits it reads, returning its rung bit IN PLACE; the mask is a plain OR:
rung 0 HOLD PROTECTED R_PROT (x & 0x80) -> 1
rung 1 WAKE DORMANT & ELIGIBLE & SHIFT R_WAKE (x & 0x61) -> 2
rung 2 HOLD DORMANT R_DORM (x & 0x40) -> 4
rung 3 HOLD ~ELIGIBLE & VERIFIED R_KEEP (x & 0x11) -> 8
rung 4 PASS ~ELIGIBLE R_IDLE (x & 0x01) -> 16
rung 5 SHELVE WORSE & VERIFIED & (STREAK|SHIFT) R_SHELVE(x & 0x3C) -> 32
rung 6 SWITCH WORSE & (STREAK|SHIFT) R_SWITCH(x & 0x2C) -> 64
rung 7 REINFORCE BETTER R_REINF (x & 0x02) -> 128
rung 8 PASS the floor, always set 256
act = ACT_OF(ctz(EMIT(mask))). ~PROTECTED, ~DORMANT, ELIGIBLE and ~VERIFIED
are not written into the lower terms: the rungs above take every word
without them.
RANGE BY CONSTRUCTION -- NO FREE RUNG. The mask always lies in 256..511,
so EMIT gives one of 1,2,...,256 and the rung is 0..8. ACT_OF was posed on
ALL NINE rungs (2,5,2,2,0,4,3,1,0), and each lane's contract is checked on
its whole masked domain.
U11, THE ORDER AND WHY.
U1 FIRST. A frozen reader's promise may not rest on any other
measurement; it holds on all 256 words.
U2 OVER U3. The two are exclusive, so the order changes no act. The
HOLD term is written as DORMANT alone, so the order carries the rule: a
shelved cell is kept by default, and the single way out is its world
returning (it would have answered, AND the stream has shifted). So a
dormant cell's only acts are HOLD and WAKE (U10).
DORMANT (U2, U3) ABOVE EVERYTHING ELSE. A shelved cell must never be
reinforced, switched or re-shelved by an episode it did not play.
U4 (and U5) BEFORE U6-U8. A cell that did not answer is not judged by
the episode. For a VERIFIED cell that is the whole fix for (3): another
world's episode, good or bad, cannot reinforce, switch or shelve proven
knowledge, so its prototype and action are untouched. (REINFORCE also
moves a prototype only toward close readings, cosine >= 0.9; that is the
body's half of the same promise.)
SHELVE AND SWITCH ABOVE REINFORCE. On reachable words they are exclusive
(BETTER and WORSE are exclusive), so the order changes no act. It is
chosen for faults. REINFORCE consolidates an outcome into the prototype,
while SHELVE keeps the cell bit for bit (undone by WAKE) and SWITCH is
undone by later outcomes. A word that faults to both BETTER and WORSE
must not consolidate, which is the concept law's REPEL-over-LEARN, again.
SHELVE ABOVE SWITCH. The SWITCH term carries no ~VERIFIED; rung 5 takes
every VERIFIED word first. So a VERIFIED cell is NEVER switched: proven
knowledge is shelved, never overwritten (U7, U10).
PASS IS THE FLOOR (U9). One WORSE episode with no STREAK and no SHIFT
changes nothing.
WHY A SHIFT MAY REPLACE THE STREAK. SHIFT is a fact about the WHOLE
stream: the last 10 episodes' mean fell more than 3 standard errors below
the previous 100. Under a stationary world it is a 0.13%-per-look event,
so a cell still needs 3 consecutive WORSE evaluations of its own (STREAK)
before it changes: calm, as RELABEL v2. When the world really changes,
every cell's returns fall together and SHIFT is set, so a cell's FIRST
WORSE evaluation is enough: fast, as RELABEL v1. The speed is gated by a
global change detector, not by local evidence, and that is what removes
v1/v2's trade-off (4). For (1) and (2): under reversed controls every
episode is WORSE with SHIFT set, so answering cells are switched
(unproven) or shelved (proven), and shelving frees their readings for
exploration.
EVERY BIT VOTES ON REACHABLE WORDS (ELIGIBLE 30, BETTER 8, WORSE 4,
STREAK 4, VERIFIED 18, SHIFT 20, DORMANT 44, PROTECTED 60 words), so no bit
is inert and none is free to replace. The two proposals in the risks
below REDEFINE measurements (STREAK's threshold, a two-sided SHIFT for
WAKE); they do not swap bits.
REPRODUCED. After a scratchpad wipe all ten lanes were posed again, each
from a fresh colony, and the sphere returned the identical expressions
with the identical evaluation counts, every organism alive.
NO CONFLICT ON ANY REACHABLE WORD, WITH ONLY THE SPEC'S BODY FACTS. The
only pair that can disagree is U6 vs U7/U8, which needs BETTER & WORSE
(exclusive). Every other pair is separated by PROTECTED, DORMANT,
ELIGIBLE or VERIFIED.
*** RISKS IN THE BODY'S MEASUREMENTS, stated now because no ladder can fix
them (the self-check cannot see them either):
a. BETTER and WORSE are RELATIVE to the last 50 episodes. In a
stationary world about 40% of episodes are WORSE (Phi(-0.25) = 0.40
for normal returns). So STREAK fires by chance on about
0.40^3 = 6.4% of a cell's eligible evaluations, and VERIFIED ("<= 1
WORSE per 4 BETTER") is hard to keep where returns barely vary. This
bears on K5 (< 2% SWITCH+SHELVE) and K2. A stricter WORSE for STREAK
(R <= m - 1 s: 0.16^3 = 0.4%) or an absolute success fact would fix it.
b. SHIFT detects only DROPS. WAKE needs SHIFT, so a world that returns
paying MORE than the world it replaces never wakes its shelved cells
(K2). A two-sided CHANGE fact (|mean10 - mean100| > 3 SE) for the
WAKE term would fix it. These are proposals, not applied: K1-K7 were
fixed first. ***
THE BODY owns every number and decides nothing; the acts are as listed
at the top. HOLD leaves even the counters, so a protected or dormant cell
is bit for bit unchanged.
BUILD cc -O2 -Wall -Wextra -Werror -o ultimate ultimate.c
=========================================================================== */
#include <stdio.h>
#include <stdint.h>
static inline int32_t R_PROT (int32_t x){ return (x >> 7); }
static inline int32_t R_WAKE (int32_t x){ return ((x & ((x >> 5) & (x >> 6))) + (x & ((x >> 5) & (x >> 6)))); }
static inline int32_t R_DORM (int32_t x){ return (x >> 4); }
static inline int32_t R_KEEP (int32_t x){ return ((8 & (x - 1)) - (8 & ((x - 1) >> 2))); }
static inline int32_t R_IDLE (int32_t x){ return (((x + 1) << 4) - ((x + x) << 4)); }
static inline int32_t R_SHELVE(int32_t x){ return ((x | (32 & (x + (x >> 2)))) - (x - (x & ((x + x) & (x << 3))))); }
static inline int32_t R_SWITCH(int32_t x){ return ((64 - (64 & ((x << 4) - x))) - (64 & (x + ((64 - 1) << 3)))); }
static inline int32_t R_REINF (int32_t x){ return ((x << 5) + (x << 5)); }
static inline int32_t ACT_OF (int32_t x){ return (((x + (x & (x - 5))) >> 2) ^ (x - ((x - 2) & (4 | (x - 5))))); }
static inline int32_t EMIT (int32_t x){ return (x & (-x)); }
#define FLOOR 256 /* rung 8: PASS, always set */
static inline int32_t ACTMASK(int32_t x)
{ return R_PROT(x & 0x80) | R_WAKE(x & 0x61) | R_DORM(x & 0x40) | R_KEEP(x & 0x11)
| R_IDLE(x & 0x01) | R_SHELVE(x & 0x3C) | R_SWITCH(x & 0x2C) | R_REINF(x & 0x02) | FLOOR; }
/* THE CLAMP IS HERE AND ONLY HERE. */
int32_t ultimate_act(int32_t obs)
{ int32_t x = obs & 0xFF;
return ACT_OF(__builtin_ctz((uint32_t)EMIT(ACTMASK(x)))); }
static inline int32_t ultimate_rung(int32_t obs)
{ return __builtin_ctz((uint32_t)EMIT(ACTMASK(obs & 0xFF))); }
/* ---------------- THE ORACLE. Independent, branchy, from the rules. ------ */
static int oracle(int32_t obs)
{ int x = obs & 0xFF;
int el=x&1, be=(x>>1)&1, wo=(x>>2)&1, st=(x>>3)&1, ve=(x>>4)&1, sh=(x>>5)&1, dm=(x>>6)&1, pr=(x>>7)&1;
if (pr) return 2; /* U1 */
if (dm && el && sh) return 5; /* U2 */
if (dm) return 2; /* U3 */
if (!el && ve) return 2; /* U4 */
if (!el) return 0; /* U5 */
if (wo && (st || sh) && ve) return 4; /* U7 */
if (wo && (st || sh)) return 3; /* U8 */
if (be) return 1; /* U6 */
return 0; } /* U9 */
#define B(x,i) (((x)>>(i))&1)
enum { EL=0, BE=1, WO=2, ST=3, VE=4, SH=5, DM=6, PR=7 };
static int reach(int x) /* exactly the spec's body facts */
{ return !(B(x,BE) && B(x,WO)) && (!B(x,ST) || (B(x,WO) && B(x,EL))); }
static int fails=0;
static void rule(const char*n,int b){ printf(" %-70s %s\n",n,b?"FAIL":"ok "); fails+=(b!=0); }
#define ACT(x) ultimate_act(x)
#define FLIP(x,i) ultimate_act((x) ^ (1<<(i)))
static void demands(int x, int d[10])
{ int el=B(x,EL), be=B(x,BE), wo=B(x,WO), st=B(x,ST), ve=B(x,VE), sh=B(x,SH), dm=B(x,DM), pr=B(x,PR), j, any=0;
d[1] = pr ? 2 : -1; /* U1 */
d[2] = (dm && el && sh && !pr) ? 5 : -1; /* U2 */
d[3] = (dm && !(el && sh) && !pr) ? 2 : -1; /* U3 */
d[4] = (!el && ve && !dm && !pr) ? 2 : -1; /* U4 */
d[5] = (!el && !ve && !dm && !pr) ? 0 : -1; /* U5 */
d[6] = (el && be && !dm && !pr) ? 1 : -1; /* U6 */
d[7] = (el && wo && (st||sh) && ve && !dm && !pr) ? 4 : -1; /* U7 */
d[8] = (el && wo && (st||sh) && !ve && !dm && !pr) ? 3 : -1; /* U8 */
for(j=1;j<=8;j++) if(d[j]>=0) any=1;
d[9] = any ? -1 : 0; /* U9 */
d[0] = 0; }
int main(void)
{ int x,i,dis=0;
puts("THE ULTIMATE LAW -- self-check\n");
for(x=0;x<256;x++) if(ACT(x)!=oracle(x)) dis++;
puts(" LAW vs ORACLE over all 256 words");
rule("the branchless law agrees with the branchy oracle",dis);

puts("\n  RANGE BY CONSTRUCTION -- every lane contract on its whole masked domain");
{   int c[10]={0},v;
    for(x=0;x<256;x++){
        v=R_PROT(x&0x80);   if(v!=0&&v!=1)    c[0]++;
        v=R_WAKE(x&0x61);   if(v!=0&&v!=2)    c[1]++;
        v=R_DORM(x&0x40);   if(v!=0&&v!=4)    c[2]++;
        v=R_KEEP(x&0x11);   if(v!=0&&v!=8)    c[3]++;
        v=R_IDLE(x&0x01);   if(v!=0&&v!=16)   c[4]++;
        v=R_SHELVE(x&0x3C); if(v!=0&&v!=32)   c[5]++;
        v=R_SWITCH(x&0x2C); if(v!=0&&v!=64)   c[6]++;
        v=R_REINF(x&0x02);  if(v!=0&&v!=128)  c[7]++;
        v=ACTMASK(x);       if(v<256||v>511)  c[8]++; }
    for(x=256;x<512;x++){ v=EMIT(x); if(v<=0||v>256||(v&(v-1))||!(x&v)||(x&(v-1))) c[9]++; }
    rule("R_PROT  (x&0x80) in {0,1}",c[0]);
    rule("R_WAKE  (x&0x61) in {0,2}",c[1]);
    rule("R_DORM  (x&0x40) in {0,4}",c[2]);
    rule("R_KEEP  (x&0x11) in {0,8}",c[3]);
    rule("R_IDLE  (x&0x01) in {0,16}",c[4]);
    rule("R_SHELVE(x&0x3C) in {0,32}",c[5]);
    rule("R_SWITCH(x&0x2C) in {0,64}",c[6]);
    rule("R_REINF (x&0x02) in {0,128}",c[7]);
    rule("the mask lies in 256..511 on every word (floor set)",c[8]);
    rule("EMIT on 256..511 is the lowest set bit, a power of two <= 256",c[9]);
    { int h=0; for(x=0;x<9;x++){ v=ACT_OF(x); if(v<0||v>5) h++; }
      rule("ACT_OF on ALL nine rungs lands in 0..5 (no free rung)",h); }
    printf("      rung -> act:");
    for(x=0;x<9;x++) printf("  %d->%d",x,ACT_OF(x));
    puts(""); }

puts("\n  THE RULES, re-enumerated ON THE KERNEL");
{   int u[10]={0}, u6r=0, s[7]={0}, exw=0, exs=0, exw2=0;
    for(x=0;x<256;x++){
        int el=B(x,EL), be=B(x,BE), wo=B(x,WO), st=B(x,ST), ve=B(x,VE), sh=B(x,SH), dm=B(x,DM), pr=B(x,PR);
        int a=ACT(x), cov, fail=wo&&(st||sh);
        if(pr && a!=2)                                     u[1]++;
        if(dm&&el&&sh&&!pr && a!=5)                        u[2]++;
        if(dm&&!(el&&sh)&&!pr && a!=2)                     u[3]++;
        if(!el&&ve&&!dm&&!pr && a!=2)                      u[4]++;
        if(!el&&!ve&&!dm&&!pr && a!=0)                     u[5]++;
        if(el&&be&&!dm&&!pr && !fail && a!=1)              u[6]++;
        if(el&&be&&!dm&&!pr && reach(x) && a!=1)           u6r++;
        if(el&&fail&&ve&&!dm&&!pr && a!=4)                 u[7]++;
        if(el&&fail&&!ve&&!dm&&!pr && a!=3)                u[8]++;
        cov = pr || dm || !el || be || fail;
        if(!cov && a!=0)                                   u[9]++;
        if(a!=2 && pr)                                     s[0]++;
        if(a==3 && ve)                                     s[1]++;
        if((a==3||a==4) && !fail)                          s[2]++;
        if(a==5 && !(sh&&el))                              s[3]++;
        if(dm && a!=2 && a!=5)                             s[4]++;
        if(a==1 && !(el&&be))                              s[5]++;
        if(a!=2 && a!=0 && !el && !dm)                     s[6]++;
        if((a==5) != (dm&&el&&sh&&!pr))                    exw++;
        if((a==4) != (el&&fail&&ve&&!dm&&!pr))             exs++;
        if((a==3) != (el&&fail&&!ve&&!dm&&!pr))            exw2++; }
    rule("U1  PROTECTED -> HOLD, every one of the 256 words",u[1]);
    rule("U2  DORMANT & ELIGIBLE & SHIFT & ~PROT -> WAKE, every word",u[2]);
    rule("U3  DORMANT & ~(ELIGIBLE & SHIFT) & ~PROT -> HOLD, every word",u[3]);
    rule("U4  ~ELIGIBLE & VERIFIED & ~DORMANT & ~PROT -> HOLD, every word",u[4]);
    rule("U5  ~ELIGIBLE & ~VERIFIED & ~DORMANT & ~PROT -> PASS, every word",u[5]);
    rule("U6  ELIGIBLE & BETTER & ~DORMANT & ~PROT -> REINFORCE, every reachable word",u6r);
    rule("U6  ... and on every word that is not also WORSE & (STREAK|SHIFT)",u[6]);
    rule("U7  ELIG & WORSE & (STREAK|SHIFT) & VERIFIED & ~DORM & ~PROT -> SHELVE",u[7]);
    rule("U8  ELIG & WORSE & (STREAK|SHIFT) & ~VERIFIED & ~DORM & ~PROT -> SWITCH",u[8]);
    rule("U9  every word no rule covers -> PASS",u[9]);
    rule("WAKE   iff DORMANT & ELIGIBLE & SHIFT & ~PROTECTED, all 256",exw);
    rule("SHELVE iff ELIG & WORSE & (STREAK|SHIFT) & VERIFIED & ~DORM & ~PROT, all 256",exs);
    rule("SWITCH iff ELIG & WORSE & (STREAK|SHIFT) & ~VERIFIED & ~DORM & ~PROT, all 256",exw2);
    rule("U10a nothing changes on PROTECTED words (HOLD), all 256",s[0]);
    rule("U10b a VERIFIED cell is never SWITCHed, all 256",s[1]);
    rule("U10c no SWITCH or SHELVE without WORSE and (STREAK or SHIFT), all 256",s[2]);
    rule("U10d no WAKE without SHIFT and ELIGIBLE, all 256",s[3]);
    rule("U10e a DORMANT cell's only acts are HOLD and WAKE, all 256",s[4]);
    rule("U10f no REINFORCE without ELIGIBLE and BETTER, all 256",s[5]);
    rule("     a cell that did not answer is never changed (PASS or HOLD), all 256",s[6]); }

puts("\n  NO TWO RULES DEMAND DIFFERENT ACTS");
{   int ca=0,cr=0; int d[10],j,k;
    for(x=0;x<256;x++){
        int conflict=0;
        demands(x,d);
        for(j=1;j<=9;j++) for(k=j+1;k<=9;k++) if(d[j]>=0 && d[k]>=0 && d[j]!=d[k]) conflict=1;
        if(conflict) ca++;
        if(conflict && reach(x)) cr++; }
    printf("      conflicts over all 256 words: %d (all U6 vs U7/U8, BETTER & WORSE)\n",ca);
    rule("with the spec's body facts only: no conflict on any reachable word",cr); }

puts("\n  THE INERT-FACT FLIP TESTS");
{   int a=0,b=0,c=0,d=0,e=0,f=0,g=0;
    for(x=0;x<256;x++){
        for(i=0;i<8;i++) if(i!=PR && B(x,PR) && FLIP(x,i)!=ACT(x)) a++;
        if(B(x,DM)&&!B(x,PR)) for(i=BE;i<=VE;i++) if(FLIP(x,i)!=ACT(x)) b++;
        if(!B(x,EL)&&!B(x,DM)&&!B(x,PR)) for(i=BE;i<=SH;i++) if(i!=VE && FLIP(x,i)!=ACT(x)) c++;
        if(!B(x,WO) && (FLIP(x,ST)!=ACT(x) || FLIP(x,SH)!=ACT(x)) && !B(x,DM)) d++;
        if(B(x,ST) && FLIP(x,SH)!=ACT(x) && !B(x,DM)) e++;
        if(B(x,SH) && FLIP(x,ST)!=ACT(x)) f++;
        if(B(x,EL)&&!B(x,DM)&&!B(x,PR) && !(B(x,WO)&&(B(x,ST)||B(x,SH))) && FLIP(x,VE)!=ACT(x)) g++; }
    rule("I1 on PROTECTED words every other bit is inert",a);
    rule("I2 on a DORMANT cell BETTER, WORSE, STREAK, VERIFIED are inert",b);
    rule("I3 on a cell that did not answer, BETTER..SHIFT are inert (only VERIFIED votes)",c);
    rule("I4 STREAK and SHIFT are inert without WORSE (an awake cell)",d);
    rule("I5 SHIFT is inert when STREAK is set (an awake cell)",e);
    rule("I6 STREAK is inert when SHIFT is set",f);
    rule("I7 VERIFIED is inert on an answering cell unless it failed",g); }

puts("\n  MONOTONICITY of every declared gate and hazard");
{   int g1=0,g2=0,g3=0,g4=0,g5=0,h1=0,h2=0,h3=0,h4=0;
    for(x=0;x<256;x++){
        int a=ACT(x);
        /* gates of WAKE: ELIGIBLE, SHIFT, DORMANT */
        for(i=0;i<8;i++) if((i==EL||i==SH||i==DM)){
            if(a==5 && ACT(x|(1<<i))!=5) g1++;
            if(B(x,i) && a!=5 && ACT(x&~(1<<i))==5) g1++; }
        /* gates of SHELVE: ELIGIBLE, WORSE, VERIFIED; and STREAK, SHIFT */
        for(i=0;i<8;i++) if(i==EL||i==WO||i==VE||i==ST||i==SH){
            if(a==4 && ACT(x|(1<<i))!=4) g2++;
            if(B(x,i) && a!=4 && ACT(x&~(1<<i))==4) g2++; }
        /* gates of SWITCH: ELIGIBLE, WORSE, STREAK, SHIFT */
        for(i=0;i<8;i++) if(i==EL||i==WO||i==ST||i==SH){
            if(a==3 && ACT(x|(1<<i))!=3) g3++;
            if(B(x,i) && a!=3 && ACT(x&~(1<<i))==3) g3++; }
        /* gate of REINFORCE: BETTER, ELIGIBLE */
        for(i=0;i<8;i++) if(i==BE||i==EL){
            if(B(x,i) && a!=1 && ACT(x&~(1<<i))==1) g4++; }
        if(ACT(x|(1<<PR))!=2)                                 g5++;
        /* hazards */
        if(a!=3 && ACT(x|(1<<VE))==3)                         h1++;   /* VERIFIED never creates SWITCH */
        if(ACT(x|(1<<DM))!=2 && ACT(x|(1<<DM))!=5)            h2++;   /* DORMANT: only HOLD or WAKE */
        if(a!=1 && ACT(x|(1<<WO))==1)                         h3++;   /* WORSE never creates REINFORCE */
        if(a!=1 && ACT(x|(1<<SH))==1)                         h4++; } /* SHIFT never creates REINFORCE */
    rule("gate of WAKE   ELIGIBLE, SHIFT, DORMANT: on never leaves, off never enters",g1);
    rule("gate of SHELVE ELIGIBLE, WORSE, STREAK, SHIFT, VERIFIED: monotone",g2);
    rule("gate of SWITCH ELIGIBLE, STREAK, SHIFT, WORSE: monotone",g3);
    rule("gate of REINFORCE BETTER, ELIGIBLE: off never enters",g4);
    rule("hazard PROTECTED: turning it on always gives HOLD",g5);
    rule("hazard VERIFIED : turning it on never creates a SWITCH",h1);
    rule("hazard DORMANT  : turning it on leaves only HOLD or WAKE",h2);
    rule("hazard WORSE    : turning it on never creates a REINFORCE",h3);
    rule("hazard SHIFT    : turning it on never creates a REINFORCE",h4); }

puts("\n  WHERE EACH BIT VOTES");
{   const char*BN[8]={"ELIGIBLE","BETTER","WORSE","STREAK","VERIFIED","SHIFT","DORMANT","PROTECTED"};
    for(i=0;i<8;i++){ int n=0,nr=0;
        for(x=0;x<256;x++){
            if(FLIP(x,i)!=ACT(x)) n++;
            if(reach(x) && reach(x^(1<<i)) && FLIP(x,i)!=ACT(x)) nr++; }
        printf("      bit %d %-9s changes the act on %3d of 256 words, on %3d reachable words\n",i,BN[i],n,nr); } }

puts("\n  THE ACT PARTITION");
{   int c[6]={0},cr[6]={0},n=0;
    const char*AN[6]={"PASS","REINFORCE","HOLD","SWITCH","SHELVE","WAKE"};
    for(x=0;x<256;x++){ int a=ACT(x); c[a]++; if(reach(x)){ cr[a]++; n++; } }
    for(i=0;i<6;i++) printf("      act %d  %-9s all 256: %3d   reachable: %3d\n",i,AN[i],c[i],cr[i]);
    printf("      reachable words: %d of 256\n",n);
    rule("partition: PASS 26, REINFORCE 10, HOLD 192, SWITCH 6, SHELVE 6, WAKE 16",
         !(c[0]==26 && c[1]==10 && c[2]==192 && c[3]==6 && c[4]==6 && c[5]==16)); }

puts("\n  TOTALITY over all 2^32 inputs");
{   int8_t t[256]; long long br=0,bb=0,brg=0; uint32_t u=0;
    for(x=0;x<256;x++) t[x]=(int8_t)ACT(x);
    do{ int32_t a=ultimate_act((int32_t)u), r=ultimate_rung((int32_t)u);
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


