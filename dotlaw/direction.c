/* direction.c - THE DIRECTION LAW (as provided). For one hunter, before it moves:
 * which direction (lane) and how far (step).  act = 3 * lane + step. */
#include <stdio.h>
#include <stdint.h>

static inline int32_t L_IMPROVED(int32_t x) { return (x & 1); }
static inline int32_t L_WINFRESH(int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_PAIRED  (int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_SPREAD  (int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_STALE   (int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_NEARFREE(int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_AGREE   (int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_LATE    (int32_t x) { return (x >> 7); }
static inline int32_t L_LANE_OF(int32_t x) { return ((x + ((4 - x) >> 3)) ^ (x + (4 | ((x >> 2) - x)))); }
static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR 64
static inline int32_t LANEMASK(int32_t x)
{   return ( (L_IMPROVED(x) & (1-L_NEARFREE(x)) & (1-L_STALE(x)))
         | ((L_WINFRESH(x) & L_AGREE(x))                    << 1)
         | ( L_PAIRED(x)                                    << 2)
         | ((1 - L_SPREAD(x))                               << 3)
         | ((L_STALE(x) | L_NEARFREE(x))                    << 4)
         | FLOOR ); }
static inline int32_t SHRINK(int32_t x) { return L_STALE(x) | L_LATE(x) | L_NEARFREE(x); }
static inline int32_t STEP(int32_t x) { int32_t s = SHRINK(x); return (1 - s) + (L_IMPROVED(x) & (1 - s)); }
int32_t direction(int32_t obs)
{   int32_t x = obs & 0xFF;
    return 3 * L_LANE_OF(__builtin_ctz(EMIT(LANEMASK(x)))) + STEP(x); }

static int oracle(int x)
{   int im=(x>>0)&1, wf=(x>>1)&1, pr=(x>>2)&1, sp=(x>>3)&1;
    int st=(x>>4)&1, nf=(x>>5)&1, ag=(x>>6)&1, lt=(x>>7)&1, lane, step;
    if      (im && !nf && !st) lane = 4;
    else if (wf && ag)         lane = 1;
    else if (pr)               lane = 2;
    else if (!sp)              lane = 3;
    else if (st || nf)         lane = 5;
    else                       lane = 0;
    if      (st || lt || nf)   step = 0;
    else if (im)               step = 2;
    else                       step = 1;
    return 3 * lane + step; }

int main(int argc, char **argv)
{   long bad = 0, out = 0, low = 0, lanes[6] = {0}, steps[3] = {0};
    for (int x = 0; x < 256; x++) { int a = direction(x);
        if (a != oracle(x)) bad++; lanes[a / 3]++; steps[a % 3]++;
        if (argc > 1) printf("%d\n", a); }
    if (argc > 1) return 0;
    uint32_t u = 0;
    for (;;) { int32_t xx = (int32_t)u; int a = direction(xx);
        if (a < 0 || a > 17) out++; if (a != direction(xx & 0xFF)) low++;
        if (u == 0xFFFFFFFFu) break; u++; }
    printf("law vs its own oracle, all 256: %ld mismatches | over all 2^32 inputs: %ld outside 0..17, "
           "%ld disagree with their low byte\n", bad, out, low);
    printf("lanes over the 256 situations: CHASE %ld WINNER %ld PAIRED %ld CONTRAST %ld REPEAT %ld EXPLORE %ld | "
           "steps: SHRINK %ld HOLD %ld GROW %ld\n", lanes[0], lanes[1], lanes[2], lanes[3], lanes[4], lanes[5],
           steps[0], steps[1], steps[2]);
    return bad || out || low; }
