/* THE ROUTING LAW (as provided; law, oracle and self-check, header notes trimmed).
   For ONE player at ONE training round of the jar optimizer.  One byte in, one act out, 0..4.
   Acts: 0 TUNE  1 KEEP  2 CLAIM  3 FREE  4 RESERVED
   Bits: 0 OWNED 1 CELL 2 HELPS_NOW 3 HELPS_OLD 4 CONSOLIDATE 5 POOL_LOW (inert) 6 STALLED (inert) 7 CLAIMED
   Priority: KEEP > FREE > CLAIM > [reserved] > TUNE (floor).
   Build: cc -O2 -Wall -Wextra -Werror -o routing routing.c ; run with an argument for the table. */
#include <stdio.h>
#include <stdint.h>
#include <string.h>
static inline int32_t L_OWNED      (int32_t x) { return (x & 1); }
static inline int32_t L_CELL       (int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_HELPS_NOW  (int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_HELPS_OLD  (int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_CONSOLIDATE(int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_POOL_LOW   (int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_STALLED    (int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_CLAIMED    (int32_t x) { return (x >> 7); }
static inline int32_t SIG       (int32_t a, int32_t b) { return a + 2 * b; }
static inline int32_t SIG_AND   (int32_t s) { return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s) { return ((s & 1) - (s & (s >> 1))); }
static inline int32_t SIG_OR    (int32_t s) { return ((s - (s >> 1)) - (s & (s >> 1))); }
static inline int32_t L_ACT_OF(int32_t x) { return ((1 + (x & 3)) ^ ((x + 3) >> 2)); }
static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR 16
static inline int32_t T_KEEP (int32_t x) { return SIG_OR(SIG(L_OWNED(x), L_HELPS_OLD(x))); }
static inline int32_t T_FREE (int32_t x)
{ return SIG_ANDNOT(SIG(SIG_ANDNOT(SIG(L_CLAIMED(x), L_OWNED(x))), L_HELPS_NOW(x))); }
static inline int32_t T_CLAIM(int32_t x)
{   int32_t cc = SIG_AND(SIG(L_CONSOLIDATE(x), L_CELL(x)));
    int32_t ch = SIG_AND(SIG(cc, L_HELPS_NOW(x)));
    return SIG_ANDNOT(SIG(SIG_ANDNOT(SIG(ch, L_OWNED(x))), L_HELPS_OLD(x))); }
static inline int32_t ACTMASK(int32_t x)
{ return (T_KEEP(x) | (T_FREE(x) << 1) | (T_CLAIM(x) << 2) | FLOOR); }
int32_t routing_act(int32_t obs) { int32_t x = obs & 0xFF; return L_ACT_OF(__builtin_ctz(EMIT(ACTMASK(x)))); }
static int oracle(int32_t obs)
{   int x = obs & 0xFF;
    int owned = x & 1, cell = (x >> 1) & 1, hnow = (x >> 2) & 1, hold = (x >> 3) & 1;
    int cons = (x >> 4) & 1, claimed = (x >> 7) & 1;
    if (owned || hold) return 1;
    if (claimed && !hnow) return 3;
    if (cons && cell && hnow) return 2;
    return 0; }
static int fails = 0;
static void rule(const char *nm, int bad)
{ printf("    %-62s %s", nm, bad ? "FAIL " : "ok   "); if (bad) printf("(%d words)", bad); printf("\n"); fails += (bad != 0); }
int main(int argc, char **argv)
{   int x, disagree = 0; (void)argv;
    if (argc > 1) { for (x = 0; x < 256; x++) printf("%d\n", routing_act(x)); return 0; }
    puts("THE ROUTING LAW  --  self-check");
    for (x = 0; x < 256; x++) if (routing_act(x) != oracle(x)) disagree++;
    rule("the branchless law agrees with the branchy oracle", disagree);
    {   int r1=0,r2=0,r3=0,r4=0,r5=0,r5b=0,r6=0,r7a=0,r7b=0,r7c=0,r8=0;
        for (x = 0; x < 256; x++) {
            int owned=x&1, cell=(x>>1)&1, hnow=(x>>2)&1, hold=(x>>3)&1, cons=(x>>4)&1, claimed=(x>>7)&1;
            int a = routing_act(x), p = __builtin_ctz(EMIT(ACTMASK(x)));
            if (owned && a != 1) r1++;
            if (a == 0 && owned) r2++;
            if (!owned && !hold && cons && cell && hnow && !(claimed && !hnow) && a != 2) r3++;
            if (cons && !owned && !hnow && a == 2) r4++;
            if (owned && routing_act(x ^ 32) != 1) r5++;
            if (owned && routing_act(x ^ 64) != 1) r5b++;
            if (!owned && hold && a != 1) r6++;
            if (p == 3) r7a++;
            if (a == 4) r7b++;
            if (a < 0 || a > 4) r7c++;
            if (!owned && !hold && claimed && !hnow && a != 3) r8++; }
        rule("R1  OWNED always gives KEEP", r1);
        rule("R2  TUNE requires ~OWNED", r2);
        rule("R3  at CONSOLIDATE a free CELL that HELPS_NOW is CLAIMed", r3);
        rule("R4  at CONSOLIDATE a non-helper is never claimed", r4);
        rule("R5  POOL_LOW can never move an OWNED player off KEEP", r5);
        rule("R5b STALLED can never move an OWNED player off KEEP", r5b);
        rule("R6  HELPS_OLD on a non-owned player gets the safe act KEEP", r6);
        rule("R7a RESERVED (priority 3) is unreachable", r7a);
        rule("R7b RESERVED act 4 is never emitted", r7b);
        rule("R7c every act lands in 0..4", r7c);
        rule("R8  a claim that stopped helping returns to the pool", r8); }
    {   int pl = 0, st = 0, live = 0;
        for (x = 0; x < 256; x++) {
            if (L_POOL_LOW(x) == L_POOL_LOW(x ^ 32)) live++;
            if (L_STALLED(x)  == L_STALLED(x ^ 64))  live++;
            if (routing_act(x) != routing_act(x ^ 32)) pl++;
            if (routing_act(x) != routing_act(x ^ 64)) st++; }
        rule("both flips really move their bits (the extractors are live)", live);
        rule("POOL_LOW (bit 5) cannot change any act", pl);
        rule("STALLED  (bit 6) cannot change any act", st); }
    {   int c[6]; memset(c, 0, sizeof c); for (x = 0; x < 256; x++) c[routing_act(x)]++;
        printf("    partition: TUNE %d  KEEP %d  CLAIM %d  FREE %d  RESERVED %d\n", c[0], c[1], c[2], c[3], c[4]); }
    {   int8_t tab[256]; long long bad_rng = 0, bad_byte = 0, bad_p3 = 0; uint32_t u = 0;
        for (x = 0; x < 256; x++) tab[x] = (int8_t)routing_act(x);
        do { int32_t xx = (int32_t)u & 0xFF; int32_t a = routing_act((int32_t)u);
             if (a < 0 || a > 4) bad_rng++; if (a != tab[xx]) bad_byte++;
             if (__builtin_ctz(EMIT(ACTMASK(xx))) == 3) bad_p3++; u++; } while (u != 0);
        rule("every one of 2^32 inputs gives an act in 0..4", (int)(bad_rng != 0));
        rule("every input agrees with its low byte", (int)(bad_byte != 0));
        rule("priority 3 unreachable from every one of 2^32 inputs", (int)(bad_p3 != 0)); }
    printf("  %s   %d check%s failed\n", fails ? "NOT CLEAN" : "CLEAN", fails, fails == 1 ? "" : "s");
    return fails != 0; }
