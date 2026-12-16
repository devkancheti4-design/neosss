/* The partner search and combination step of RelJar.derive3, in C (same rules, same ties, same symbol order).
   For every usable fact f (by position a): its 10 partners = the usable facts sharing most symbols (ties: lowest position);
   for each, the combination f - g or f + g that cancels more (coefficients stay -1/+1, ties f - g); skip empty, held, or
   longer than bound; keep the shortest (ties: lowest fact index). Decides nothing: the law's byte is built by the caller. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define ML 64
typedef struct { int64_t cap; int64_t *slot; const int32_t *ptr, *sym; const int8_t *cf; int64_t n; int32_t *ks; int32_t *kp; } Held;

static int canon(const int32_t *s, const int8_t *c, int n, int32_t *out) {   /* sorted by symbol, first coefficient > 0 */
    int32_t t[ML * 2];
    for (int i = 0; i < n; i++) { int32_t v = s[i] * 2 + (c[i] > 0); int j = i; while (j > 0 && t[j - 1] > v) { t[j] = t[j - 1]; j--; } t[j] = v; }
    int flip = n && !(t[0] & 1);
    for (int i = 0; i < n; i++) out[i] = flip ? (t[i] ^ 1) : t[i];
    return n;
}
static uint64_t hsh(const int32_t *k, int n) { uint64_t h = 1469598103934665603ULL ^ (uint64_t)n; for (int i = 0; i < n; i++) { h ^= (uint32_t)k[i]; h *= 1099511628211ULL; h ^= h >> 29; } return h; }

void *held_new(int64_t n, const int32_t *ptr, const int32_t *sym, const int8_t *cf) {   /* facts with |c| > 1 are passed with n = 0 length */
    Held *H = calloc(1, sizeof(Held)); int64_t cap = 16; while (cap < 2 * n + 16) cap *= 2;
    H->cap = cap; H->slot = malloc(cap * sizeof(int64_t)); for (int64_t i = 0; i < cap; i++) H->slot[i] = -1;
    H->ks = malloc((size_t)(ptr[n] + 1) * sizeof(int32_t)); H->kp = malloc((size_t)(n + 1) * sizeof(int32_t)); H->n = n;
    memcpy(H->kp, ptr, (size_t)(n + 1) * sizeof(int32_t));
    for (int64_t i = 0; i < n; i++) { int L = ptr[i + 1] - ptr[i]; if (!L) continue; canon(sym + ptr[i], cf + ptr[i], L, H->ks + ptr[i]);
        uint64_t h = hsh(H->ks + ptr[i], L) & (cap - 1); while (H->slot[h] >= 0) h = (h + 1) & (cap - 1); H->slot[h] = i; }
    return H;
}
void held_free(void *p) { Held *H = p; free(H->slot); free(H->ks); free(H->kp); free(H); }
static int is_held(const Held *H, const int32_t *k, int n) {
    uint64_t h = hsh(k, n) & (H->cap - 1);
    while (H->slot[h] >= 0) { int64_t i = H->slot[h]; if (H->kp[i + 1] - H->kp[i] == n && !memcmp(H->ks + H->kp[i], k, n * sizeof(int32_t))) return 1; h = (h + 1) & (H->cap - 1); }
    return 0;
}
static int comb(const int32_t *fs, const int8_t *fc, int fn, const int32_t *gs, const int8_t *gc, int gn, int sign, int32_t *rs, int8_t *rc) {
    int n = 0; char used[ML] = {0};
    for (int i = 0; i < fn; i++) { int c = fc[i]; for (int j = 0; j < gn; j++) if (gs[j] == fs[i]) { c += sign * gc[j]; used[j] = 1; }
        if (!c) continue; if (c != 1 && c != -1) return -1; rs[n] = fs[i]; rc[n++] = (int8_t)c; }
    for (int j = 0; j < gn; j++) if (!used[j]) { rs[n] = gs[j]; rc[n++] = (int8_t)(sign * gc[j]); }
    return n;
}
/* a in [a0, a1): usable[a] = fact index; post/pp: posting lists over usable positions, ascending. Writes best g (or -1), length, result. */
int derive_range(int64_t a0, int64_t a1, int64_t nu, const int64_t *usable, const int32_t *ptr, const int32_t *sym, const int8_t *cf,
                 const int64_t *pp, const int32_t *post, const void *held, int bound, int width, int64_t *g_out, int32_t *len_out, int32_t *rs_out, int8_t *rc_out) {
    const Held *H = held; uint8_t *cnt = calloc((size_t)nu, 1); int32_t *seen = malloc((size_t)nu * sizeof(int32_t));
    if (!cnt || !seen) return 1;
    for (int64_t a = a0; a < a1; a++) {
        int64_t i = usable[a]; const int32_t *fs = sym + ptr[i]; const int8_t *fc = cf + ptr[i]; int fn = ptr[i + 1] - ptr[i]; int64_t ns = 0;
        for (int q = 0; q < fn; q++) for (int64_t k = pp[fs[q]]; k < pp[fs[q] + 1]; k++) { int32_t b = post[k]; if (b == a) continue; if (!cnt[b]++) seen[ns++] = b; }
        int32_t top[10]; int nt = 0;
        for (int64_t k = 0; k < ns; k++) { int32_t b = seen[k]; int c = cnt[b];
            if (nt == 10) { int32_t z = top[9]; if (cnt[z] > c || (cnt[z] == c && z < b)) continue; }
            int j = nt < 10 ? nt++ : 9; while (j > 0 && (cnt[top[j - 1]] < c || (cnt[top[j - 1]] == c && top[j - 1] > b))) { top[j] = top[j - 1]; j--; } top[j] = b; }
        int best = -1; int64_t bg = -1; int32_t bs[ML * 2]; int8_t bc[ML * 2];
        for (int t = 0; t < nt; t++) { int64_t g = usable[top[t]]; const int32_t *gs = sym + ptr[g]; const int8_t *gc = cf + ptr[g]; int gn = ptr[g + 1] - ptr[g];
            int32_t r1[ML * 2], r2[ML * 2]; int8_t c1[ML * 2], c2[ML * 2]; int32_t ky[ML * 2];
            int n1 = comb(fs, fc, fn, gs, gc, gn, -1, r1, c1), n2 = comb(fs, fc, fn, gs, gc, gn, 1, r2, c2);
            int32_t *r = r1; int8_t *c = c1; int n = n1; if (n2 >= 0 && (n1 < 0 || n2 < n1)) { r = r2; c = c2; n = n2; }
            if (n <= 0) continue;
            if (n > bound) continue;                      /* the original tests held first, then the bound: neither has a side effect */
            canon(r, c, n, ky); if (is_held(H, ky, n)) continue;
            if (best < 0 || n < best || (n == best && g < bg)) { best = n; bg = g; memcpy(bs, r, n * sizeof(int32_t)); memcpy(bc, c, n); } }
        g_out[a] = bg; len_out[a] = best < 0 ? 0 : best;
        if (best > 0) { memcpy(rs_out + a * width, bs, best * sizeof(int32_t)); memcpy(rc_out + a * width, bc, best); }
        for (int64_t k = 0; k < ns; k++) cnt[seen[k]] = 0;
    }
    free(cnt); free(seen); return 0;
}
