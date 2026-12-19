/* conjecture.c - THE CONJECTURE LAW for the jar. For ONE dream cell d at ONE judging round: one byte of measured facts in,
   one act out. Branchless: 9 priority lanes, EMIT(m) = m & -m, ctz, ACT_OF. Lane and ACT_OF expressions are machine-authored
   by integer program synthesis (verbatim). Build: cc -O2 -fwrapv -o conjecture conjecture.c && ./conjecture
   x = CAND | HELD<<1 | DERIVES<<2 | CONTRA<<3 | FITS<<4 | GAIN<<5 | SUPPORT<<6 | STALE<<7
   acts FOLLOW 0, HOLD 1, ADMIT 2, REJECT 3, CONFIRM 4, REFUTE 5, EXPIRE 6
   PRIORITY (lowest bit first): FOLLOW(~CAND) > REFUTE(CONTRA&HELD) > REJECT(CONTRA) > CONFIRM(DERIVES) > ADMIT(FITS&~HELD)
     > REJECT(~HELD) > EXPIRE(HELD&~FITS) > CONFIRM(GAIN&SUPPORT) > EXPIRE(STALE) > HOLD
   WHY: CONTRA above CONFIRM - one contradiction outweighs any support (data beats dreams; nothing false is stored).
        Two kinds of evidence for a conjecture - GAIN alone can be one lucky shadow move; SUPPORT alone can be the same wrong
        dream repeated; together they are independent.  Expiry is not refutation - no evidence yet is not evidence of
        falsehood, so an expired dream may come back; a refuted one never does.
   CHOICES: C3 a ~HELD dream that DERIVES is CONFIRMed on arrival (it is already provable, so storing it adds nothing unproven).
        C6/C8 overlap (HELD & GAIN & SUPPORT & ~FITS): EXPIRE wins (C6 read as needing FITS). STALE: H = 4 judging rounds.
        ROOM: not needed.  Act-level fact that keeps conjectures out of the real cells: only CONFIRM turns a dream or
        conjecture into a DERIVED fact; ADMIT only moves a DREAM into the shadow set. */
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
static int32_t R_EXPIREN(int32_t v){ return ((64 & (v << 5)) - (64 & ((v << 2) & (v << 5)))); }   /* reads bits 0x12 of the byte, fires -> bit 6 */
static int32_t R_CONFE(int32_t v){ return ((v & 128) ^ (128 & (v + (1 << 5)))); }   /* reads bits 0x60 of the byte, fires -> bit 7 */
static int32_t R_EXPIRES(int32_t v){ return ((v & (256 >> 1)) + (v & (256 >> 1))); }   /* reads bits 0x80 of the byte, fires -> bit 8 */
static int32_t ACT_OF(int32_t v){ return (((4 & (1 + ((v) >> 1))) ^ (((v) << 2) & ((v) ^ 4))) + (((1 & ((v) + ((v) >> 1))) + ((((v) ^ 6) - 1) >> 31)) + ((2 & ((v) + (((v) - 7) >> 31))) ^ (2 & ((v) | (((v) + 7) >> 1)))))); }
int conjecture_act(int32_t obs){
    int32_t x = obs & 0xFF;
    int32_t mask = R_FOLLOW(x) | R_REFUTE(x) | R_REJECTC(x) | R_CONFD(x) | R_ADMIT(x) | R_REJECTN(x) | R_EXPIREN(x) | R_CONFE(x) | R_EXPIRES(x) | 512;
    int32_t emit = mask & -mask;
    return ACT_OF(__builtin_ctz((uint32_t)emit));
}
/* ---------------- independent branchy oracle (C1-C9) ---------------- */
#define B(n) ((x >> (n)) & 1)
#define CAND B(0)
#define HELD B(1)
#define DERIVES B(2)
#define CONTRA B(3)
#define FITS B(4)
#define GAIN B(5)
#define SUPPORT B(6)
#define STALE B(7)
static int oracle(int x){
    if (!CAND) return FOLLOW;
    if (CONTRA) return HELD ? REFUTE : REJECT;
    if (DERIVES) return CONFIRM;
    if (!HELD) return FITS ? ADMIT : REJECT;
    if (!FITS) return EXPIRE;
    if (GAIN && SUPPORT) return CONFIRM;
    if (STALE) return EXPIRE;
    return HOLD;
}
static int fails = 0;
#define CHECK(c, msg) do { if (!(c)) { if (fails < 20) printf("FAIL %s (x=%d)\n", msg, x); fails++; } } while (0)
int main(void){
    int x, cnt[7] = {0}, ocnt[7] = {0};
    for (x = 0; x < 256; x++) { int a = conjecture_act(x); CHECK(a == oracle(x), "oracle agreement"); cnt[a]++; ocnt[oracle(x)]++; }
    { uint64_t u, bad = 0; for (u = 0; u < (1ull << 32); u++) { int a = conjecture_act((int32_t)(uint32_t)u); bad += (a < 0 || a > 6) | (a != conjecture_act((int32_t)(u & 0xFF))); }
      x = -1; CHECK(bad == 0, "totality over all 2^32 inputs (in range, depends only on the low byte)"); }
    for (x = 0; x <= 9; x++) CHECK(ACT_OF(x) >= 0 && ACT_OF(x) <= 6, "ACT_OF in range for every lowest-set-bit index 0..9 (bit 9 always set)");
    /* monotonicity: each lane rises with its positive bits, falls with its negated bits */
    { struct { int32_t (*f)(int32_t); int m, pos, neg; } G[] = {
        {R_FOLLOW,0x01,0x00,0x01},{R_REFUTE,0x0A,0x0A,0},{R_REJECTC,0x08,0x08,0},{R_CONFD,0x04,0x04,0},{R_ADMIT,0x12,0x10,0x02},
        {R_REJECTN,0x02,0,0x02},{R_EXPIREN,0x12,0x02,0x10},{R_CONFE,0x60,0x60,0},{R_EXPIRES,0x80,0x80,0} };
      int g, b; for (g = 0; g < 9; g++) for (x = 0; x < 256; x++) for (b = 0; b < 8; b++) if (!(x >> b & 1)) {
        int lo = G[g].f(x) != 0, hi = G[g].f(x | 1 << b) != 0;
        if (G[g].pos >> b & 1) CHECK(hi >= lo, "monotone (positive bit)"); if (G[g].neg >> b & 1) CHECK(hi <= lo, "monotone (negated bit)"); if (!(G[g].m >> b & 1)) CHECK(hi == lo, "lane ignores bits it does not read"); } }
    for (x = 0; x < 256; x++) { int a = conjecture_act(x);
        CHECK(CAND || a == FOLLOW, "C1");
        CHECK(!(CAND && CONTRA) || a == (HELD ? REFUTE : REJECT), "C2");
        CHECK(!(CAND && DERIVES && !CONTRA) || a == CONFIRM, "C3 (CONFIRM, also on arrival)");
        CHECK(!(CAND && !HELD && FITS && !DERIVES && !CONTRA) || a == ADMIT, "C4");
        CHECK(!(CAND && !HELD && !FITS && !DERIVES && !CONTRA) || a == REJECT, "C5");
        CHECK(!(CAND && HELD && FITS && GAIN && SUPPORT && !DERIVES && !CONTRA) || a == CONFIRM, "C6 (with FITS)");
        CHECK(!(CAND && HELD && STALE && !(GAIN && SUPPORT) && !DERIVES && !CONTRA) || a == EXPIRE, "C7");
        CHECK(!(CAND && HELD && !FITS && !DERIVES && !CONTRA) || a == EXPIRE, "C8");
        CHECK(!(CAND && HELD && FITS && !STALE && !(GAIN && SUPPORT) && !DERIVES && !CONTRA) || a == HOLD, "C9 young fitting conjecture holds");
        CHECK(a != CONFIRM || ((DERIVES || (GAIN && SUPPORT)) && !CONTRA), "C10 CONFIRM only on DERIVES or GAIN&SUPPORT, never CONTRA");
        CHECK(a != ADMIT || (FITS && !CONTRA), "C10 ADMIT only on FITS & ~CONTRA");
        CHECK(!CONTRA || (a != CONFIRM && a != ADMIT), "C10 nothing stored from a dream with CONTRA");
        CHECK(a != REFUTE || (HELD && CONTRA), "C10 REFUTE only on HELD & CONTRA");
        CHECK(CAND || a == FOLLOW, "C10 never acts on an ORIGINAL/DERIVED cell");
        CHECK(a != ADMIT || !HELD, "C10 ADMIT only moves a DREAM into the shadow");
    }
    /* C11 flip tests: flipping an inert bit never changes the act */
    for (x = 0; x < 256; x++) { int a = conjecture_act(x), b;
        if (!CAND) for (b = 1; b < 8; b++) CHECK(conjecture_act(x ^ 1 << b) == a, "C11 all bits inert when ~CAND");
        if (CAND && CONTRA) { int in[] = {4, 2, 5, 6, 7}; for (b = 0; b < 5; b++) CHECK(conjecture_act(x ^ 1 << in[b]) == a, "C11 FITS/GAIN/SUPPORT/STALE/DERIVES inert on CONTRA"); }
        if (CAND && !HELD) for (b = 5; b < 8; b++) CHECK(conjecture_act(x ^ 1 << b) == a, "C11 GAIN/SUPPORT/STALE inert when ~HELD");
        if (CAND && GAIN && SUPPORT) CHECK(conjecture_act(x ^ 1 << 7) == a, "C11 STALE inert when GAIN & SUPPORT"); }
    /* no two rules demand different acts on any word (C6 read with FITS) */
    for (x = 0; x < 256; x++) { int want = -1, r; int dem[9] = {
        !CAND ? FOLLOW : -1, CAND && CONTRA ? (HELD ? REFUTE : REJECT) : -1, CAND && DERIVES && !CONTRA ? CONFIRM : -1,
        CAND && !HELD && FITS && !DERIVES && !CONTRA ? ADMIT : -1, CAND && !HELD && !FITS && !DERIVES && !CONTRA ? REJECT : -1,
        CAND && HELD && FITS && GAIN && SUPPORT && !DERIVES && !CONTRA ? CONFIRM : -1,
        CAND && HELD && STALE && !(GAIN && SUPPORT) && !DERIVES && !CONTRA ? EXPIRE : -1, CAND && HELD && !FITS && !DERIVES && !CONTRA ? EXPIRE : -1,
        CAND && HELD && FITS && !STALE && !(GAIN && SUPPORT) && !DERIVES && !CONTRA ? HOLD : -1 };
      for (r = 0; r < 9; r++) if (dem[r] >= 0) { CHECK(want < 0 || want == dem[r], "rules agree"); want = dem[r]; } }
    printf("act partition over 256 words:"); for (x = 0; x < 7; x++) printf(" %s %d", NAME[x], cnt[x]); printf("\n");
    for (x = 0; x < 7; x++) if (cnt[x] != ocnt[x]) { printf("FAIL partition differs from the oracle\n"); fails++; break; }
    printf(fails ? "SELF-CHECK FAILED: %d\n" : "SELF-CHECK CLEAN\n", fails); return fails != 0;
}
