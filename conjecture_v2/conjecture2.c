/* conjecture2.c - THE CONJECTURE LAW v2 for the jar: a conjecture that endures and is corroborated may be confirmed.
   For ONE dream cell d at ONE judging round: one byte in, one act out. Branchless: 10 priority lanes, EMIT(m) = m & -m, ctz,
   ACT_OF. Lane and ACT_OF expressions are machine-authored by integer program synthesis (verbatim).
   Build: cc -O2 -fwrapv -o conjecture2 conjecture2.c && ./conjecture2
   x = CAND | HELD<<1 | DERIVES<<2 | CONTRA<<3 | FITS<<4 | GAIN<<5 | CORROB<<6 | ENDURED<<7
   acts FOLLOW 0, HOLD 1, ADMIT 2, REJECT 3, CONFIRM 4, REFUTE 5, EXPIRE 6 (v1 numbers)
   PRIORITY (lowest bit first): FOLLOW(~CAND) > REFUTE(CONTRA&HELD) > REJECT(CONTRA) > CONFIRM(DERIVES) > ADMIT(FITS&~HELD)
     > REJECT(~HELD) > EXPIRE(~FITS&~ENDURED) > HOLD(~FITS) > CONFIRM(GAIN&CORROB) > CONFIRM(ENDURED&(GAIN|CORROB)) > HOLD
   WHY: contradiction first - data beats dreams. Misfit sits above every evidence-based CONFIRM, so a HELD d is confirmed only
     while it FITS (unless the real jar derives it). Endurance stands in for ONE kind of evidence, never both: surviving E
     rounds of re-consolidation without misfit or contradiction is itself a test passed, but time alone tests nothing new.
     One misfit is not expiry for an enduring conjecture: the real cells move when they re-consolidate, so one bad round is
     noise; a second misfit resets ENDURED in the body and V8 then expires it. A shadow that derives d WITHOUT d is
     corroboration: data plus OTHER independent conjectures point to the same answer; it is not circular because d is left
     out of that shadow (leave-out by folds).
   CHOICES: no MISFIT2 bit (V8/V9 by ENDURED). E = 3 judging rounds. A new dream that DERIVES is CONFIRMed on arrival.
   Act-level fact that keeps conjectures out of the real cells: only CONFIRM makes a dream or conjecture a DERIVED fact; ADMIT
   only moves a DREAM into the shadow set; HOLD changes nothing. Eviction for ROOM is the body's EXPIRE, never a REFUTE. */
#include <stdint.h>
#include <stdio.h>
enum { FOLLOW, HOLD, ADMIT, REJECT, CONFIRM, REFUTE, EXPIRE };
static const char *NAME[] = {"FOLLOW", "HOLD", "ADMIT", "REJECT", "CONFIRM", "REFUTE", "EXPIRE"};
static int32_t R_FOLLOW(int32_t v){ return (1 - (v & 1)); }   /* reads bits 0x01 of the byte, fires -> bit 0 */
static int32_t R_REFUTE(int32_t v){ return (v & (2 & (v >> 2))); }   /* reads bits 0x0A of the byte, fires -> bit 1 */
static int32_t R_REJECTC(int32_t v){ return (4 & (v >> 1)); }   /* reads bits 0x08 of the byte, fires -> bit 2 */
static int32_t R_CONFD(int32_t v){ return ((v & (1 << 2)) + (v & (1 << 2))); }   /* reads bits 0x04 of the byte, fires -> bit 3 */
static int32_t R_ADMIT(int32_t v){ return ((v & 16) - (v & (16 & (v << 3)))); }   /* reads bits 0x12 of the byte, fires -> bit 4 */
static int32_t R_REJECTN(int32_t v){ return (32 - (32 & (v << 4))); }   /* reads bits 0x02 of the byte, fires -> bit 5 */
static int32_t R_EXPIREY(int32_t v){ return (64 - (64 & ((v << 2) | (v >> 1)))); }   /* reads bits 0x90 of the byte, fires -> bit 6 */
static int32_t R_HOLDM(int32_t v){ return (128 - (128 & (v << 3))); }   /* reads bits 0x10 of the byte, fires -> bit 7 */
static int32_t R_CONFGC(int32_t v){ return (256 & ((v << 2) & (v << 3))); }   /* reads bits 0x60 of the byte, fires -> bit 8 */
static int32_t R_CONFEN(int32_t v){ return ((0 - (512 & (v - (1 << 5)))) + (512 & ((v << 2) - (512 >> 2)))); }   /* reads bits 0xE0 of the byte, fires -> bit 9 */
static int32_t ACT_OF(int32_t v){ return (((4 & (0 - ((v) ^ 2))) - (4 & (((v) - 1) >> 31))) + (((0 - ((1 - ((v) ^ 2)) >> 31)) ^ (1 & ((v) + (((v) - 9) >> 31)))) + (((v) - (2 & ((v) - ((v) >> 1)))) ^ ((v) & (1 | ((5 - (v)) >> 31)))))); }
int conjecture2_act(int32_t obs){
    int32_t x = obs & 0xFF;
    int32_t mask = R_FOLLOW(x) | R_REFUTE(x) | R_REJECTC(x) | R_CONFD(x) | R_ADMIT(x) | R_REJECTN(x) | R_EXPIREY(x) | R_HOLDM(x) | R_CONFGC(x) | R_CONFEN(x) | 1024;
    int32_t emit = mask & -mask;
    return ACT_OF(__builtin_ctz((uint32_t)emit));
}
#define B(n) ((x >> (n)) & 1)
#define CAND B(0)
#define HELD B(1)
#define DERIVES B(2)
#define CONTRA B(3)
#define FITS B(4)
#define GAIN B(5)
#define CORROB B(6)
#define ENDURED B(7)
static int oracle(int x){
    if (!CAND) return FOLLOW;
    if (CONTRA) return HELD ? REFUTE : REJECT;
    if (DERIVES) return CONFIRM;
    if (!HELD) return FITS ? ADMIT : REJECT;
    if (!FITS) return ENDURED ? HOLD : EXPIRE;
    if (GAIN && CORROB) return CONFIRM;
    if (ENDURED && (GAIN || CORROB)) return CONFIRM;
    return HOLD;
}
static int fails = 0;
#define CHECK(c, msg) do { if (!(c)) { if (fails < 20) printf("FAIL %s (x=%d)\n", msg, x); fails++; } } while (0)
int main(void){
    int x, cnt[7] = {0}, ocnt[7] = {0};
    for (x = 0; x < 256; x++) { int a = conjecture2_act(x); CHECK(a == oracle(x), "oracle agreement"); cnt[a]++; ocnt[oracle(x)]++; }
    { uint64_t u, bad = 0; for (u = 0; u < (1ull << 32); u++) { int a = conjecture2_act((int32_t)(uint32_t)u); bad += (a < 0 || a > 6) | (a != conjecture2_act((int32_t)(u & 0xFF))); }
      x = -1; CHECK(bad == 0, "totality over all 2^32 inputs (in range, depends only on the low byte)"); }
    for (x = 0; x <= 10; x++) CHECK(ACT_OF(x) >= 0 && ACT_OF(x) <= 6, "ACT_OF in range for every index 0..10 (bit 10 always set)");
    { struct { int32_t (*f)(int32_t); int m, pos, neg; } G[] = {
        {R_FOLLOW,0x01,0,0x01},{R_REFUTE,0x0A,0x0A,0},{R_REJECTC,0x08,0x08,0},{R_CONFD,0x04,0x04,0},{R_ADMIT,0x12,0x10,0x02},
        {R_REJECTN,0x02,0,0x02},{R_EXPIREY,0x90,0,0x90},{R_HOLDM,0x10,0,0x10},{R_CONFGC,0x60,0x60,0},{R_CONFEN,0xE0,0xE0,0} };
      int g, b; for (g = 0; g < 10; g++) for (x = 0; x < 256; x++) for (b = 0; b < 8; b++) if (!(x >> b & 1)) {
        int lo = G[g].f(x) != 0, hi = G[g].f(x | 1 << b) != 0;
        if (G[g].pos >> b & 1) CHECK(hi >= lo, "monotone (positive bit)"); if (G[g].neg >> b & 1) CHECK(hi <= lo, "monotone (negated bit)");
        if (!(G[g].m >> b & 1)) CHECK(hi == lo, "lane ignores bits it does not read"); } }
    for (x = 0; x < 256; x++) { int a = conjecture2_act(x); int nd = !DERIVES && !CONTRA;
        CHECK(CAND || a == FOLLOW, "V1");
        CHECK(!(CAND && CONTRA) || a == (HELD ? REFUTE : REJECT), "V2");
        CHECK(!(CAND && DERIVES && !CONTRA) || a == CONFIRM, "V3");
        CHECK(!(CAND && !HELD && FITS && nd) || a == ADMIT, "V4 admit");
        CHECK(!(CAND && !HELD && !FITS && nd) || a == REJECT, "V4 reject");
        CHECK(!(CAND && HELD && FITS && GAIN && CORROB && !CONTRA) || a == CONFIRM, "V5");
        CHECK(!(CAND && HELD && FITS && ENDURED && (GAIN || CORROB) && !CONTRA) || a == CONFIRM, "V6");
        CHECK(!(CAND && HELD && ENDURED && !GAIN && !CORROB && nd) || a == HOLD, "V7 time alone holds (FITS or not)");
        CHECK(!(CAND && HELD && !FITS && !ENDURED && nd) || a == EXPIRE, "V8");
        CHECK(!(CAND && HELD && !FITS && ENDURED && nd) || a == HOLD, "V9");
        CHECK(!(CAND && HELD && FITS && !ENDURED && !(GAIN && CORROB) && nd) || a == HOLD, "V10 young fitting conjecture holds");
        CHECK(a != CONFIRM || ((DERIVES || (GAIN && CORROB) || (ENDURED && (GAIN || CORROB))) && !CONTRA), "V11 CONFIRM needs evidence, never CONTRA");
        CHECK(!(a == CONFIRM && HELD && !DERIVES) || FITS, "V11 CONFIRM on HELD needs FITS unless DERIVES");
        CHECK(!(a == CONFIRM && !DERIVES) || GAIN || CORROB, "V11 never CONFIRM on ENDURED alone");
        CHECK(a != ADMIT || (FITS && !CONTRA && !HELD), "V11 ADMIT only on FITS & ~CONTRA & ~HELD");
        CHECK(a != REFUTE || (HELD && CONTRA), "V11 REFUTE only on HELD & CONTRA");
        CHECK(CAND || a == FOLLOW, "V11 acts only on DREAM/CONJECTURE cells"); }
    for (x = 0; x < 256; x++) { int a = conjecture2_act(x), b;
        if (!CAND) for (b = 1; b < 8; b++) CHECK(conjecture2_act(x ^ 1 << b) == a, "V12 all bits inert when ~CAND");
        if (CAND && CONTRA) { int in[] = {4, 5, 6, 7, 2}; for (b = 0; b < 5; b++) CHECK(conjecture2_act(x ^ 1 << in[b]) == a, "V12 FITS/GAIN/CORROB/ENDURED/DERIVES inert on CONTRA"); }
        if (CAND && !HELD) for (b = 5; b < 8; b++) CHECK(conjecture2_act(x ^ 1 << b) == a, "V12 GAIN/CORROB/ENDURED inert when ~HELD");
        if (CAND && FITS && GAIN && CORROB) CHECK(conjecture2_act(x ^ 1 << 7) == a, "V12 ENDURED inert when FITS & GAIN & CORROB"); }
    for (x = 0; x < 256; x++) { int want = -1, r, nd = !DERIVES && !CONTRA; int dem[11] = {
        !CAND ? FOLLOW : -1, CAND && CONTRA ? (HELD ? REFUTE : REJECT) : -1, CAND && DERIVES && !CONTRA ? CONFIRM : -1,
        CAND && !HELD && FITS && nd ? ADMIT : -1, CAND && !HELD && !FITS && nd ? REJECT : -1,
        CAND && HELD && FITS && GAIN && CORROB && !CONTRA ? CONFIRM : -1, CAND && HELD && FITS && ENDURED && (GAIN || CORROB) && !CONTRA ? CONFIRM : -1,
        CAND && HELD && ENDURED && !GAIN && !CORROB && nd ? HOLD : -1, CAND && HELD && !FITS && !ENDURED && nd ? EXPIRE : -1,
        CAND && HELD && !FITS && ENDURED && nd ? HOLD : -1, CAND && HELD && FITS && !ENDURED && !(GAIN && CORROB) && nd ? HOLD : -1 };
      for (r = 0; r < 11; r++) if (dem[r] >= 0) { CHECK(want < 0 || want == dem[r], "rules agree"); want = dem[r]; } }
    printf("act partition over 256 words:"); for (x = 0; x < 7; x++) printf(" %s %d", NAME[x], cnt[x]); printf("\n");
    for (x = 0; x < 7; x++) if (cnt[x] != ocnt[x]) { printf("FAIL partition differs from the oracle\n"); fails++; break; }
    printf(fails ? "SELF-CHECK FAILED: %d\n" : "SELF-CHECK CLEAN\n", fails); return fails != 0;
}
