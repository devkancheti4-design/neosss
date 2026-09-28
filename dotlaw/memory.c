/* THE MEMORY LAW (as provided; law, oracle and self-check, header notes trimmed).
   For ONE dot at ONE step of the running jar.  One byte in, one act out, 0..5.
   Acts: 0 FOLLOW  1 HOLD  2 CLEAR  3 TAKE  4 RELEASE  5 RESERVED
   Bits: 0 MARK 1 ASK 2 CELL 3 LOADED 4 DRIFTED 5 NEARFREE (inert) 6 NOISY (inert) 7 RECENT
   Priority: CLEAR > HOLD > TAKE > RELEASE > [reserved] > FOLLOW (floor).
   Precondition stated by the law: k >= 2 for RECENT, and the body must present the
   symbol's push for the whole RECENT window so a TAKE anywhere in it still accepts it.
   Build: cc -O2 -Wall -Wextra -Werror -o memory memory.c
   Run with an argument to print the 256-entry act table instead of the self-check. */

#include <stdio.h>
#include <stdint.h>
#include <string.h>

static inline int32_t L_MARK    (int32_t x) { return (x & 1); }
static inline int32_t L_ASK     (int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_CELL    (int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_LOADED  (int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_DRIFTED (int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_NEARFREE(int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_NOISY   (int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_RECENT  (int32_t x) { return (x >> 7); }

static inline int32_t SIG       (int32_t a, int32_t b) { return a + 2 * b; }
static inline int32_t SIG_AND   (int32_t s) { return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s) { return ((s & 1) - (s & (s >> 1))); }
static inline int32_t SIG_OR    (int32_t s) { return ((s - (s >> 1)) - (s & (s >> 1))); }

static inline int32_t L_ACT_OF(int32_t x)
{ return ((x + ((8 - x) >> 2)) - (x & (1 - (x >> 1)))); }

static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR 32

static inline int32_t T_HOLD   (int32_t x)
{ return SIG_AND   (SIG(L_CELL(x), L_LOADED(x))); }
static inline int32_t T_RELEASE(int32_t x)
{ return SIG_ANDNOT(SIG(L_CELL(x), L_LOADED(x))); }
static inline int32_t T_TAKE   (int32_t x)
{ return SIG_AND(SIG(T_RELEASE(x), SIG_OR(SIG(L_MARK(x), L_RECENT(x))))); }
static inline int32_t T_CLEAR  (int32_t x)
{   int32_t b1 = SIG_AND(SIG(L_LOADED(x), L_MARK(x)));
    int32_t b2 = SIG_ANDNOT(SIG(SIG_ANDNOT(SIG(L_DRIFTED(x), L_LOADED(x))), L_RECENT(x)));
    return SIG_ANDNOT(SIG(SIG_AND(SIG(L_CELL(x), SIG_OR(SIG(b1, b2)))), L_ASK(x))); }

static inline int32_t ACTMASK(int32_t x)
{   return (  T_CLEAR(x)
           | (T_HOLD(x)    << 1)
           | (T_TAKE(x)    << 2)
           | (T_RELEASE(x) << 3)
           |  FLOOR ); }

int32_t memory_act(int32_t obs)
{   int32_t x = obs & 0xFF;
    return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }

static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int mark = (x >> 0) & 1, ask = (x >> 1) & 1, cell = (x >> 2) & 1, loaded = (x >> 3) & 1;
    int drift = (x >> 4) & 1, recent = (x >> 7) & 1;
    if (!cell)                                                   return 0;
    if (!ask && ((loaded && mark) || (drift && !loaded && !recent))) return 2;
    if (loaded)                                                  return 1;
    if (mark || recent)                                          return 3;
    return 4; }

static int fails = 0;
static void rule(const char *nm, int bad)
{   printf("    %-60s %s", nm, bad ? "FAIL " : "ok   ");
    if (bad) printf("(%d words)", bad);
    printf("\n"); fails += (bad != 0); }

int main(int argc, char **argv)
{
    int x, disagree = 0;
    (void)argv;
    if (argc > 1) { for (x = 0; x < 256; x++) printf("%d\n", memory_act(x)); return 0; }
    puts("THE MEMORY LAW  --  self-check");
    for (x = 0; x < 256; x++) if (memory_act(x) != oracle(x)) disagree++;
    rule("the branchless law agrees with the branchy oracle", disagree);
    {   int m1=0,m2=0,m3=0,m4=0,m5=0,m6a=0,m6b=0,m6c=0,m7=0,m8=0;
        for (x = 0; x < 256; x++) {
            int mark=(x>>0)&1, ask=(x>>1)&1, cell=(x>>2)&1, loaded=(x>>3)&1;
            int drift=(x>>4)&1, recent=(x>>7)&1;
            int a = memory_act(x), p = __builtin_ctz(EMIT(ACTMASK(x)));
            if (cell && loaded && mark && !ask && a != 2)                 m1++;
            if (cell && loaded && !mark && a != 1)                        m2++;
            if (cell && loaded && a == 0)                                 m3++;
            if (!cell && a != 0)                                          m4++;
            if (ask && loaded && (a == 2 || a == 4))                       m5++;
            if (p == 4)                                                   m6a++;
            if (a == 5)                                                   m6b++;
            if (a < 0 || a > 5)                                           m6c++;
            if (cell && !loaded && drift && !recent && !ask && a != 2)     m7++;
            if (cell && !loaded && recent && !(drift && !ask) && a != 3)    m8++;
        }
        rule("M1  clear before you store (CLEAR outranks TAKE)", m1);
        rule("M2  a loaded cell holds, whatever noise/chase/NEARFREE say", m2);
        rule("M3  DRIFTED never lets a loaded cell FOLLOW", m3);
        rule("M4  a dot without CELL always FOLLOWs", m4);
        rule("M5  ASK never CLEARs or RELEASEs a loaded cell", m5);
        rule("M6a RESERVED (priority 4) is unreachable", m6a);
        rule("M6b RESERVED act 5 is never emitted", m6b);
        rule("M6c every act lands in 0..5", m6c);
        rule("M7  an idle cell off its rest point CLEARs", m7);
        rule("M8  TAKE fires across the RECENT window", m8); }
    {   int nf = 0, nz = 0, live = 0;
        for (x = 0; x < 256; x++) {
            if (L_NEARFREE(x) == L_NEARFREE(x ^ 32)) live++;
            if (L_NOISY(x)    == L_NOISY(x ^ 64))    live++;
            if (memory_act(x) != memory_act(x ^ 32)) nf++;
            if (memory_act(x) != memory_act(x ^ 64)) nz++;
        }
        rule("both flips really move their bits", live);
        rule("NEARFREE (bit 5) cannot change any act", nf);
        rule("NOISY    (bit 6) cannot change any act", nz); }
    {   int c[6]; memset(c, 0, sizeof c);
        for (x = 0; x < 256; x++) c[memory_act(x)]++;
        printf("    partition: FOLLOW %d  HOLD %d  CLEAR %d  TAKE %d  RELEASE %d  RESERVED %d\n",
               c[0], c[1], c[2], c[3], c[4], c[5]); }
    {   int8_t tab[256]; long long bad_rng = 0, bad_byte = 0; uint32_t u = 0;
        for (x = 0; x < 256; x++) tab[x] = (int8_t)memory_act(x);
        do {
            int32_t a = memory_act((int32_t)u);
            if (a < 0 || a > 5)               bad_rng++;
            if (a != tab[(int32_t)u & 0xFF])  bad_byte++;
            u++;
        } while (u != 0);
        rule("every one of 2^32 inputs gives an act in 0..5", (int)(bad_rng != 0));
        rule("every input agrees with its low byte", (int)(bad_byte != 0)); }
    printf("  %s   %d check%s failed\n", fails ? "NOT CLEAN" : "CLEAN", fails, fails == 1 ? "" : "s");
    return fails != 0;
}
