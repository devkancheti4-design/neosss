/* dot.c - THE DOT LAW (as provided). Decides one dot's act from 8 measured bits. */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_BEAT     (int32_t x) { return (x & 1); }
static inline int32_t L_DEAD     (int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_KEEPALIVE(int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_CONVERGED(int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_CAPPED   (int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_NEARFREE (int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_CROWDED  (int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_RESEEDED (int32_t x) { return (x >> 7); }

static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR    16
#define RESERVED  8

static inline int32_t RESTART(int32_t x)
{ return L_DEAD(x) & (1 - L_KEEPALIVE(x)) & (1 - L_RESEEDED(x)); }
static inline int32_t DRIFT(int32_t x)
{ return (L_CONVERGED(x) | L_CAPPED(x) | L_NEARFREE(x) | L_CROWDED(x)) & 1; }
static inline int32_t MASK(int32_t x)
{   x &= 0xFF;
    return (((RESTART(x) | (DRIFT(x) << 1) | 4) & ~(0 - L_BEAT(x))) | FLOOR); }
int32_t dot(int32_t x) { return __builtin_ctz(EMIT(MASK(x))); }

static int oracle(int x)
{   int beat=(x>>0)&1, dead=(x>>1)&1, keep=(x>>2)&1, conv=(x>>3)&1;
    int cap=(x>>4)&1, near=(x>>5)&1, crowd=(x>>6)&1, rese=(x>>7)&1;
    if (beat) return 4;
    if (dead && !keep && !rese) return 0;
    if (conv || cap || near || crowd) return 1;
    return 2; }

int main(int argc, char **argv)
{   long bad = 0, n[5] = {0,0,0,0,0};
    for (int x = 0; x < 256; x++) { int a = dot(x); if (a != oracle(x)) bad++; n[a]++;
        if (argc > 1) printf("%d\n", a); }
    if (argc == 1) printf("law vs its own oracle, all 256 situations: %ld mismatches; "
                          "PROMOTE %ld DRIFT %ld PREDICT %ld RESTART %ld RESERVED %ld\n",
                          bad, n[4], n[1], n[2], n[0], n[3]);
    return bad != 0; }
