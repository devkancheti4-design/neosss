/* speed.c - THE SPEED LAW for the jar: call the big net only where it is needed. Lossless and decoder-reproducible.
   For ONE decoding step: one byte of measured facts in, one act out. Branchless: 9 priority lanes, EMIT(m) = m & -m, ctz,
   ACT_OF. Lane and ACT_OF expressions are machine-authored by integer program synthesis (verbatim).
   Build: cc -O2 -fwrapv -o speed speed.c && ./speed
   x = LIVE | FORCED<<1 | JARSURE<<2 | COPYLONG<<3 | EASY<<4 | HARD<<5 | OVER<<6 | DRIFT<<7
   acts FOLLOW 0, FORCE 1, JAR 2, COPY 3, CHEAP 4, BIG 5
   PRIORITY (lowest bit first): FOLLOW(~LIVE) > FORCE(FORCED) > JAR(JARSURE) > BIG(DRIFT) > BIG(HARD&~OVER) > COPY(COPYLONG)
     > CHEAP(HARD) > CHEAP(EASY) > BIG(~OVER) > CHEAP
   WHY (P11):
     FORCE first: one legal continuation costs zero bits and no model; no path can beat zero, and the net cannot drift on a
       byte the rules fix. JAR next: inside a coded slot the jar's list is exact, so the net adds little even on HARD text.
       Both sit above the drift check because neither path dreams: they code what the rules and the map already hold, so
       drift cannot build up on them.
     DRIFT beats the budget: a dream left alone drifts (free dreaming went 1.28 -> 2.64 bits per byte). Bits lost to drift
       are lost for good; one extra BIG call costs only time. The budget is a speed target, the anchor is the lossless goal.
     HARD overrides EASY and COPY: RECENT is measured on the coder's real code lengths; the cheap model's confidence and the
       match history are local guesses that were just wrong. When the text turned hard, the net is called (if the budget
       allows); over budget, COPY is kept when a long right match exists (it is still the best exact guess), else CHEAP.
   CHOICE P7: HARD & OVER -> COPY if COPYLONG, else CHEAP. Consequence: over budget, hard text costs the cheap path's bits
     (more than BIG's) but no time; DRIFT still forces BIG once SINCE >= R and RECENT rises, so the loss is bounded by R steps.
   P3 bit cost: JAR codes with (1-e)*p_jar(c) for a listed candidate and e*p_cheap(byte) on escape. With e = 1/256 a hit
     costs log2(1/p_jar) + 0.0056 bits; a miss costs 8 bits + the cheap model's bits for the escaped bytes.
   P9 (body duties, not provable inside this byte, stated as contract):
     - every bit is computed from decoded bytes, the page map, the jar's rule state and counters only (no lookahead);
       RECENT and SINCE and CALLS are updated AFTER the step's byte is coded, on both sides alike;
     - FORCE is taken only on FORCED (proven below); the encoder asserts the actual byte equals the forced one;
     - JAR, COPY, CHEAP and BIG all mix in an escape, so every byte has nonzero probability and any page is codable;
     - DRIFT alone yields BIG on every live step that is not FORCED or JARSURE (proven below). FORCE and JAR steps do not
       dream, so they do not count toward drift; the body counts SINCE over dreaming steps only. */
#include <stdint.h>
#include <stdio.h>
enum { FOLLOW, FORCE, JAR, COPY, CHEAP, BIG };
static const char *NAME[] = {"FOLLOW", "FORCE", "JAR", "COPY", "CHEAP", "BIG"};
static int32_t R_FOLLOW(int32_t v){ return (1 - (v & 1)); }   /* reads 0x01, fires -> bit 0 */
static int32_t R_FORCE(int32_t v){ return (v & 2); }   /* reads 0x02, fires -> bit 1 */
static int32_t R_JAR(int32_t v){ return (v & 4); }   /* reads 0x04, fires -> bit 2 */
static int32_t R_BIGD(int32_t v){ return (8 & (v >> 4)); }   /* reads 0x80, fires -> bit 3 */
static int32_t R_BIGH(int32_t v){ return ((16 & (v >> 1)) - (16 & ((v >> 1) & (v >> 2)))); }   /* reads 0x60, fires -> bit 4 */
static int32_t R_COPYL(int32_t v){ return (32 & (v << 2)); }   /* reads 0x08, fires -> bit 5 */
static int32_t R_CHEAPH(int32_t v){ return ((v & (1 << 5)) + (v & (1 << 5))); }   /* reads 0x20, fires -> bit 6 */
static int32_t R_CHEAPE(int32_t v){ return (128 & (v << 3)); }   /* reads 0x10, fires -> bit 7 */
static int32_t R_BIGN(int32_t v){ return (256 - (256 & (v << 2))); }   /* reads 0x40, fires -> bit 8 */
static int32_t ACT_OF(int32_t v){ return (((3 | ((v) + ((v) >> 1))) - (3 | ((v) & (4 - (v))))) + ((((v) - ((((v) & 5) - 1) >> 31)) ^ ((v) ^ (0 - (((v) - 6) >> 31)))) + ((((v) + (v)) & ((v) >> 1)) ^ ((v) & (2 & ((v) + ((v) >> 1))))))); }
int speed_act(int32_t obs){
    int32_t x = obs & 0xFF;
    int32_t mask = R_FOLLOW(x) | R_FORCE(x) | R_JAR(x) | R_BIGD(x) | R_BIGH(x) | R_COPYL(x) | R_CHEAPH(x) | R_CHEAPE(x) | R_BIGN(x) | 512;
    int32_t emit = mask & -mask;
    return ACT_OF(__builtin_ctz((uint32_t)emit));
}
#define B(n) ((x >> (n)) & 1)
#define LIVE B(0)
#define FORCED B(1)
#define JARSURE B(2)
#define COPYLONG B(3)
#define EASY B(4)
#define HARD B(5)
#define OVER B(6)
#define DRIFT B(7)
static int oracle(int x){
    if (!LIVE) return FOLLOW;
    if (FORCED) return FORCE;
    if (JARSURE) return JAR;
    if (DRIFT) return BIG;
    if (HARD) { if (!OVER) return BIG; return COPYLONG ? COPY : CHEAP; }
    if (COPYLONG) return COPY;
    if (EASY) return CHEAP;
    return OVER ? CHEAP : BIG;
}
static int fails = 0;
#define CHECK(c, msg) do { if (!(c)) { if (fails < 20) printf("FAIL %s (x=%d)\n", msg, x); fails++; } } while (0)
int main(void){
    int x, cnt[6] = {0}, ocnt[6] = {0};
    for (x = 0; x < 256; x++) { int a = speed_act(x); CHECK(a == oracle(x), "oracle agreement"); cnt[a]++; ocnt[oracle(x)]++; }
    { uint64_t u, bad = 0; for (u = 0; u < (1ull << 32); u++) { int a = speed_act((int32_t)(uint32_t)u); bad += (a < 0 || a > 5) | (a != speed_act((int32_t)(u & 0xFF))); }
      x = -1; CHECK(bad == 0, "totality over all 2^32 inputs (in range, depends only on the low byte)"); }
    /* in range BY CONSTRUCTION: emit is one bit of mask; mask has bit 9 set and lanes fire only bits 0..8, so ctz is 0..9 */
    { int g; int32_t all = 0; for (x = 0; x < 256; x++) { int32_t m = R_FOLLOW(x) | R_FORCE(x) | R_JAR(x) | R_BIGD(x) | R_BIGH(x) | R_COPYL(x) | R_CHEAPH(x) | R_CHEAPE(x) | R_BIGN(x) | 512; all |= m; }
      x = -2; CHECK((all & ~0x3FF) == 0, "lanes fire only bits 0..9: ctz index always 0..9");
      for (x = 0; x <= 9; x++) CHECK(ACT_OF(x) >= 0 && ACT_OF(x) <= 5, "ACT_OF in range on every index 0..9"); (void)g; }
    { struct { int32_t (*f)(int32_t); int m, pos, neg; } G[] = {
        {R_FOLLOW,0x01,0,0x01},{R_FORCE,0x02,0x02,0},{R_JAR,0x04,0x04,0},{R_BIGD,0x80,0x80,0},{R_BIGH,0x60,0x20,0x40},
        {R_COPYL,0x08,0x08,0},{R_CHEAPH,0x20,0x20,0},{R_CHEAPE,0x10,0x10,0},{R_BIGN,0x40,0,0x40} };
      int g, b; for (g = 0; g < 9; g++) for (x = 0; x < 256; x++) for (b = 0; b < 8; b++) if (!(x >> b & 1)) {
        int lo = G[g].f(x) != 0, hi = G[g].f(x | 1 << b) != 0;
        if (G[g].pos >> b & 1) CHECK(hi >= lo, "gate monotone (positive bit)"); if (G[g].neg >> b & 1) CHECK(hi <= lo, "gate monotone (negated bit)");
        if (!(G[g].m >> b & 1)) CHECK(hi == lo, "lane ignores bits it does not read"); } }
    for (x = 0; x < 256; x++) if (!(x & 0x80)) { int dr = LIVE && !FORCED && !JARSURE;
        CHECK(!dr || speed_act(x | 0x80) == BIG, "hazard DRIFT: raising DRIFT on a dreaming step gives BIG");
        if (!(x & 0x40)) CHECK(!(speed_act(x | 0x40) == BIG) || speed_act(x) == BIG, "hazard OVER: raising OVER never adds a BIG call");
        if (!(x & 0x20) && !OVER) CHECK(!(speed_act(x) == BIG) || speed_act(x | 0x20) == BIG, "hazard HARD: raising HARD under budget never removes BIG"); }
    for (x = 0; x < 256; x++) { int a = speed_act(x), dr = LIVE && !FORCED && !JARSURE;
        CHECK(LIVE || a == FOLLOW, "P1");
        CHECK(!(LIVE && FORCED) || a == FORCE, "P2");
        CHECK(!(LIVE && !FORCED && JARSURE) || a == JAR, "P3 (even when HARD)");
        CHECK(!(dr && DRIFT) || a == BIG, "P4 (even when OVER)");
        CHECK(!(dr && !DRIFT && COPYLONG && !HARD) || a == COPY, "P5");
        CHECK(!(dr && !DRIFT && !COPYLONG && EASY && !HARD) || a == CHEAP, "P6");
        CHECK(!(dr && !DRIFT && HARD && !OVER) || a == BIG, "P7 under budget");
        CHECK(!(dr && !DRIFT && HARD && OVER) || a == (COPYLONG ? COPY : CHEAP), "P7 over budget (choice)");
        CHECK(!(dr && !DRIFT && !HARD && !COPYLONG && !EASY) || a == (OVER ? CHEAP : BIG), "P8");
        CHECK(a != FORCE || FORCED, "P9 FORCE only on FORCED");
        CHECK(a != JAR || JARSURE, "P9 JAR only on JARSURE");
        CHECK(a != COPY || COPYLONG, "P9 COPY only on COPYLONG");
        CHECK(!(a == BIG && OVER) || DRIFT, "P9 over budget, BIG only on DRIFT");
        CHECK(LIVE || a == FOLLOW, "P9 FOLLOW exactly on ~LIVE"); CHECK(!LIVE || a != FOLLOW, "P9 a live step always acts"); }
    for (x = 0; x < 256; x++) { int a = speed_act(x), b;
        if (!LIVE) for (b = 1; b < 8; b++) CHECK(speed_act(x ^ 1 << b) == a, "P10 all bits but LIVE inert when ~LIVE");
        if (LIVE && FORCED) for (b = 2; b < 8; b++) CHECK(speed_act(x ^ 1 << b) == a, "P10 all bits but LIVE inert when FORCED");
        if (LIVE && !FORCED && JARSURE) { int in[] = {5, 4, 3, 6, 7}; for (b = 0; b < 5; b++) CHECK(speed_act(x ^ 1 << in[b]) == a, "P10 HARD/EASY/COPYLONG/OVER/DRIFT inert when JARSURE"); }
        if (HARD) CHECK(speed_act(x ^ 1 << 4) == a, "P10 EASY inert when HARD");
        if (DRIFT) CHECK(speed_act(x ^ 1 << 6) == a, "P10 OVER inert when DRIFT"); }
    for (x = 0; x < 256; x++) { int want = -1, r, dr = LIVE && !FORCED && !JARSURE; int dem[9] = {
        !LIVE ? FOLLOW : -1, LIVE && FORCED ? FORCE : -1, LIVE && !FORCED && JARSURE ? JAR : -1, dr && DRIFT ? BIG : -1,
        dr && !DRIFT && COPYLONG && !HARD ? COPY : -1, dr && !DRIFT && !COPYLONG && EASY && !HARD ? CHEAP : -1,
        dr && !DRIFT && HARD ? (!OVER ? BIG : (COPYLONG ? COPY : CHEAP)) : -1,
        dr && !DRIFT && !HARD && !COPYLONG && !EASY ? (OVER ? CHEAP : BIG) : -1, -1 };
      for (r = 0; r < 9; r++) if (dem[r] >= 0) { CHECK(want < 0 || want == dem[r], "no two rules demand different acts"); want = dem[r]; }
      CHECK(want >= 0, "every word is covered by a rule"); }
    printf("act partition over 256 words:"); for (x = 0; x < 6; x++) printf(" %s %d", NAME[x], cnt[x]); printf("\n");
    for (x = 0; x < 6; x++) if (cnt[x] != ocnt[x]) { printf("FAIL partition differs from the oracle\n"); fails++; break; }
    printf(fails ? "SELF-CHECK FAILED: %d\n" : "SELF-CHECK CLEAN\n", fails); return fails != 0;
}
