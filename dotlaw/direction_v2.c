/* THE DIRECTION LAW -- v2 (as provided; law, oracle and self-check).
   For ONE hunter dot at one step, before it moves.
   One byte of measured facts in;  act = 3 * lane + step  out.
   Bits: 0 IMPROVED 1 WINNING 2 ESTIMATE 3 SPREAD 4 STALE 5 NEARFREE (unused) 6 CONFIRMED 7 LATE
   Priority: REPEAT(4) > PAIRED(2) > WINNER(1) > CONTRAST(3) > EXPLORE(5) > [reserved] > CHASE(0)
   Step: SHRINK = STALE | LATE;  GROW = WINNING & ~SHRINK;  step = (1 - SHRINK) + GROW.
   Build: cc -O2 -Wall -Wextra -Werror -o direction_v2 direction_v2.c
   Run with an argument to print the 256-entry act table instead of the self-check. */

#include <stdio.h>
#include <stdint.h>
#include <string.h>

static inline int32_t L_IMPROVED (int32_t x) { return (x & 1); }
static inline int32_t L_WINNING  (int32_t x) { return (1 & (x >> 1)); }
static inline int32_t L_ESTIMATE (int32_t x) { return (1 & (x >> 2)); }
static inline int32_t L_SPREAD   (int32_t x) { return (1 & (x >> 3)); }
static inline int32_t L_STALE    (int32_t x) { return (1 & (x >> 4)); }
static inline int32_t L_NEARFREE (int32_t x) { return (1 & (x >> 5)); }
static inline int32_t L_CONFIRMED(int32_t x) { return (1 & (x >> 6)); }
static inline int32_t L_LATE     (int32_t x) { return (x >> 7); }

static inline int32_t SIG       (int32_t a, int32_t b) { return a + 2 * b; }
static inline int32_t SIG_AND   (int32_t s) { return (s & (s >> 1)); }
static inline int32_t SIG_ANDNOT(int32_t s) { return ((s & 1) - (s & (s >> 1))); }
static inline int32_t SIG_OR    (int32_t s) { return ((s - (s >> 1)) - (s & (s >> 1))); }
static inline int32_t NOT1      (int32_t b) { return (1 - b); }

static inline int32_t L_LANE_OF(int32_t x)
{ return ((x ^ (7 & (4 - x))) + (1 & ((x + 2) >> 2))); }

static inline int32_t EMIT(int32_t m) { return m & (-m); }
#define FLOOR 64

static inline int32_t T_REPEAT  (int32_t x) { return SIG_ANDNOT(SIG(L_IMPROVED(x), L_STALE(x))); }
static inline int32_t T_PAIRED  (int32_t x) { return L_ESTIMATE(x); }
static inline int32_t T_WINNER  (int32_t x) { return SIG_AND   (SIG(L_WINNING(x),  L_CONFIRMED(x))); }
static inline int32_t T_CONTRAST(int32_t x) { return NOT1      (L_SPREAD(x)); }
static inline int32_t T_EXPLORE (int32_t x) { return SIG_ANDNOT(SIG(L_STALE(x),    L_IMPROVED(x))); }

static inline int32_t LANEMASK(int32_t x)
{   return (  T_REPEAT(x)
           | (T_PAIRED(x)   << 1)
           | (T_WINNER(x)   << 2)
           | (T_CONTRAST(x) << 3)
           | (T_EXPLORE(x)  << 4)
           |  FLOOR ); }

static inline int32_t SHRINK(int32_t x) { return SIG_OR(SIG(L_STALE(x), L_LATE(x))); }
static inline int32_t GROW  (int32_t x) { return SIG_ANDNOT(SIG(L_WINNING(x), SHRINK(x))); }
static inline int32_t STEP  (int32_t x) { return (1 - SHRINK(x)) + GROW(x); }

static inline int32_t law_lane(int32_t x) { return L_LANE_OF(__builtin_ctz(EMIT(LANEMASK(x)))); }
static inline int32_t law_step(int32_t x) { return STEP(x); }

int32_t direction(int32_t obs)
{   int32_t x = obs & 0xFF;
    return 3 * law_lane(x) + law_step(x); }

static int oracle_lane(int32_t obs)
{   int x = obs & 0xFF;
    int improved = (x >> 0) & 1, winning = (x >> 1) & 1;
    int estimate = (x >> 2) & 1, spread  = (x >> 3) & 1;
    int stale    = (x >> 4) & 1, confirmed = (x >> 6) & 1;
    if (improved && !stale)        return 4;
    if (estimate)                  return 2;
    if (winning && confirmed)      return 1;
    if (!spread)                   return 3;
    if (stale && !improved)        return 5;
    return 0; }

static int oracle_step(int32_t obs)
{   int x = obs & 0xFF;
    int winning = (x >> 1) & 1, stale = (x >> 4) & 1, late = (x >> 7) & 1;
    if (stale || late)             return 0;
    if (winning)                   return 2;
    return 1; }

static int oracle(int32_t obs) { return 3 * oracle_lane(obs) + oracle_step(obs); }

static const char *LN[6] = {"CHASE","WINNER","PAIRED","CONTRAST","REPEAT","EXPLORE"};
static const char *SN[3] = {"SHRINK","HOLD","GROW"};
static int fails = 0;
static void rule(const char *nm, int bad)
{   printf("    %-58s %s", nm, bad ? "FAIL " : "ok   ");
    if (bad) printf("(%d words)", bad);
    printf("\n"); fails += (bad != 0); }

int main(int argc, char **argv)
{
    int x, lane_bad = 0, step_bad = 0, act_bad = 0;
    (void)argv;
    if (argc > 1) { for (x = 0; x < 256; x++) printf("%d\n", direction(x)); return 0; }

    puts("THE DIRECTION LAW v2  --  self-check");
    for (x = 0; x < 256; x++) {
        if (law_lane(x) != oracle_lane(x)) lane_bad++;
        if (law_step(x) != oracle_step(x)) step_bad++;
        if (direction(x) != oracle(x))     act_bad++;
    }
    rule("lane agrees on all 256 words",  lane_bad);
    rule("step agrees on all 256 words",  step_bad);
    rule("act  agrees on all 256 words",  act_bad);
    {
        int v1 = 0, v2 = 0, v3 = 0, v4a = 0, v4b = 0;
        int v5a = 0, v5b = 0, v5c = 0, v6 = 0, v7 = 0, f4 = 0, rng = 0;
        for (x = 0; x < 256; x++) {
            int improved = (x >> 0) & 1, winning = (x >> 1) & 1;
            int estimate = (x >> 2) & 1, spread  = (x >> 3) & 1;
            int stale    = (x >> 4) & 1, confirmed = (x >> 6) & 1;
            int late     = (x >> 7) & 1;
            int lane = law_lane(x), step = law_step(x), a = direction(x);
            int fresh_win = winning && confirmed;
            if (estimate && !(improved && !stale) && lane != 2) v1++;
            if (fresh_win && (lane == 3 || lane == 0 || lane == 5)) v2++;
            if (lane == 5 && (estimate || fresh_win || improved || !stale)) v3++;
            if (!((x >> 5) & 1)) {
                if (law_lane(x | 32) != lane) v4a++;
                if (law_step(x | 32) != step) v4b++;
            }
            if (stale && step == 2)                               v5a++;
            if (late  && step == 2)                               v5b++;
            if (winning && !stale && !late && step != 2)           v5c++;
            if (!spread && lane == 0)                              v6++;
            if (__builtin_ctz(EMIT(LANEMASK(x))) == 5)             v7++;
            if (lane == 3 && (estimate || fresh_win))              f4++;
            if (a < 0 || a > 17)                                   rng++;
        }
        rule("V1  ESTIMATE -> PAIRED unless its own last move improved", v1);
        rule("V2  a fresh confirmed win outranks CONTRAST, CHASE, EXPLORE", v2);
        rule("V3  EXPLORE only with no evidence at all and STALE", v3);
        rule("V4a NEARFREE alone never changes the lane", v4a);
        rule("V4b NEARFREE alone never forces SHRINK", v4b);
        rule("V5a STALE never GROWs", v5a);
        rule("V5b LATE never GROWs", v5b);
        rule("V5c WINNING with no hazard GROWs", v5c);
        rule("V6  a collapsed pack never all-CHASEs", v6);
        rule("V7  RESERVED (priority 5) unreachable", v7);
        rule("F4  CONTRAST ranks below ESTIMATE and WINNER", f4);
        rule("act lies in 0..17", rng);
    }
    {   int t = 0, flip = 0;
        for (x = 0; x < 256; x++) {
            int y = x ^ 32;
            if (L_NEARFREE(x) == L_NEARFREE(y)) flip++;
            if (T_REPEAT(x)   != T_REPEAT(y))   t++;
            if (T_PAIRED(x)   != T_PAIRED(y))   t++;
            if (T_WINNER(x)   != T_WINNER(y))   t++;
            if (T_CONTRAST(x) != T_CONTRAST(y)) t++;
            if (T_EXPLORE(x)  != T_EXPLORE(y))  t++;
            if (SHRINK(x)     != SHRINK(y))     t++;
            if (GROW(x)       != GROW(y))       t++;
        }
        rule("the flip really moves bit 5 (L_NEARFREE is live and measured)", flip);
        rule("every lane term and both step terms ignore bit 5", t); }
    {   int cl[6]; int cs[3];
        memset(cl, 0, sizeof cl); memset(cs, 0, sizeof cs);
        for (x = 0; x < 256; x++) { cl[law_lane(x)]++; cs[law_step(x)]++; }
        printf("    lanes  ");
        for (x = 0; x < 6; x++) printf("%s %d   ", LN[x], cl[x]);
        printf("\n    steps  ");
        for (x = 0; x < 3; x++) printf("%s %d   ", SN[x], cs[x]);
        printf("\n"); }
    {   int8_t tab[256]; long long bad_rng = 0, bad_byte = 0; uint32_t u = 0;
        for (x = 0; x < 256; x++) tab[x] = (int8_t)direction(x);
        do {
            int32_t a = direction((int32_t)u);
            if (a < 0 || a > 17)               bad_rng++;
            if (a != tab[(int32_t)u & 0xFF])   bad_byte++;
            u++;
        } while (u != 0);
        rule("every one of 2^32 inputs gives an act in 0..17", (int)(bad_rng != 0));
        rule("every input agrees with its low byte", (int)(bad_byte != 0)); }
    printf("  %s   %d check%s failed\n", fails ? "NOT CLEAN" : "CLEAN", fails, fails == 1 ? "" : "s");
    return fails != 0;
}
