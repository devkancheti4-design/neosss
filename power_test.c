/* Test 3, the power cap (predictions: PREDICTIONS_jar_tests.md).
   The jar's online learning step (THE CONCEPT LAW, exact port of concept_jar.ConceptPool.present)
   in plain C: float32, fixed arrays, no allocation, one core; as a microcontroller would run it.
   Task: learn sensor patterns (3-axis windows of 16 samples, 8 gestures) on the fly from a stream;
   gesture 8 appears only halfway through (a NEW pattern to learn). Baseline: a small MLP trained by
   per-sample backprop (SGD) on the same stream.
     cc -O2 -o power_test power_test.c -lm
     ./power_test report        accuracy, steps to learn the new gesture, memory, multiply-adds, ns/step
     ./power_test idle|jar|mlp S    run that phase for S seconds (for powermetrics), printing timestamps
*/
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define AX 3
#define T 16
#define D (AX * T)
#define G 8          /* gestures */
#define CAP 128      /* concept cells */
#define RHO 0.8f
#define HID 32
#define N_STREAM 4000

static const uint8_t CON[256] = {0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,2,0,1,0,1,0,1,0,3,0,1,0,1,0,1,0,3,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,2,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,2,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,2,0,1,0,1,0,1,0,3,0,1,0,1,0,1,0,3,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,2,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,2,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,2,0,1,0,1,0,1,0,3,0,1,0,1,0,1,0,3,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,2,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,2,0,4,0,1,0,4,0,1,0,4,0,1,0,4,0,2,0,4,0,1,0,4,0,3,0,4,0,1,0,4,0,3,0,4,0,1,0,4,0,1,0,4,0,1,0,4,0,2,0,4,0,1,0,4,0,1,0,4,0,1,0,4,0,2};
enum { FOLLOW, HOLD, LEARN, REPEL, RECRUIT };

/* ---------------- the jar: concept cells ---------------- */
static float P[CAP][D], U[CAP][D], cnt[CAP];
static int label[CAP];
static uint8_t com[CAP];
static long long macs;

static void unit(const float *x, float *u) {
    float s = 0; for (int k = 0; k < D; k++) s += x[k] * x[k];
    s = 1.0f / (sqrtf(s) + 1e-12f); for (int k = 0; k < D; k++) u[k] = x[k] * s;
    macs += 2 * D;
}

static int jar_predict(const float *x) {
    float xn[D], best = -1e30f; int w = -1;
    unit(x, xn);
    for (int i = 0; i < CAP; i++) if (com[i]) {
        float s = 0; for (int k = 0; k < D; k++) s += U[i][k] * xn[k];
        macs += D;
        if (s > best) { best = s; w = i; }
    }
    return w < 0 ? -1 : label[w];
}

static void jar_present(const float *x, int y) {
    float xn[D], s[CAP]; int w = -1, any = 0, anyres = 0, nf = -1;
    unit(x, xn);
    for (int i = 0; i < CAP; i++) {
        s[i] = -1e30f;
        if (com[i]) {
            float d = 0; for (int k = 0; k < D; k++) d += U[i][k] * xn[k];
            macs += D; s[i] = d; any = 1;
            if (w < 0 || d > s[w]) w = i;
            if (d >= RHO) anyres = 1;
        } else if (nf < 0) nf = i;
    }
    int need = !anyres || (any && label[w] != y);
    for (int i = 0; i < CAP; i++) {
        int bits = 1 | (com[i] << 1) | ((i == w) << 2) | ((com[i] && s[i] >= RHO) << 3) | (1 << 4)
                 | ((com[i] && label[i] == y) << 5) | ((i == nf) << 6) | (need << 7);
        int a = CON[bits];
        if (a == LEARN) {
            cnt[i] += 1; for (int k = 0; k < D; k++) P[i][k] += (x[k] - P[i][k]) / cnt[i];
            unit(P[i], U[i]); macs += D;
        } else if (a == REPEL) {
            for (int k = 0; k < D; k++) P[i][k] -= 0.1f * (x[k] - P[i][k]) / cnt[i];
            unit(P[i], U[i]); macs += D;
        } else if (a == RECRUIT) {
            memcpy(P[i], x, sizeof(float) * D); label[i] = y; cnt[i] = 1; com[i] = 1;
            unit(x, U[i]);
        }
    }
}

/* ---------------- baseline: MLP with per-sample backprop ---------------- */
static float W1[HID][D], b1[HID], W2[G][HID], b2[G];
static const float LR = 0.05f;

static int mlp_step(const float *x, int y, int learn) {
    float h[HID], o[G], m = -1e30f, z = 0;
    for (int j = 0; j < HID; j++) { float a = b1[j]; for (int k = 0; k < D; k++) a += W1[j][k] * x[k]; h[j] = a > 0 ? a : 0; }
    for (int c = 0; c < G; c++) { float a = b2[c]; for (int j = 0; j < HID; j++) a += W2[c][j] * h[j]; o[c] = a; if (a > m) m = a; }
    macs += D * HID + HID * G;
    int pred = 0; for (int c = 1; c < G; c++) if (o[c] > o[pred]) pred = c;
    if (!learn) return pred;
    for (int c = 0; c < G; c++) { o[c] = expf(o[c] - m); z += o[c]; }
    float dh[HID] = {0};
    for (int c = 0; c < G; c++) {
        float g = o[c] / z - (c == y);
        for (int j = 0; j < HID; j++) { dh[j] += g * W2[c][j]; W2[c][j] -= LR * g * h[j]; }
        b2[c] -= LR * g;
    }
    for (int j = 0; j < HID; j++) if (h[j] > 0) {
        for (int k = 0; k < D; k++) W1[j][k] -= LR * dh[j] * x[k];
        b1[j] -= LR * dh[j];
    }
    macs += 2 * HID * G + D * HID;
    return pred;
}

/* ---------------- the sensor stream ---------------- */
static uint64_t rs = 12345;
static float frand(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (rs >> 11) * (1.0f / 9007199254740992.0f); }
static float gauss(void) { float u = frand() + 1e-9f, v = frand(); return sqrtf(-2 * logf(u)) * cosf(6.2831853f * v); }
static float FREQ[G][AX], PHASE[G][AX], AMP[G][AX];
static float X[N_STREAM][D]; static int Y[N_STREAM];

static void make_stream(void) {
    for (int g = 0; g < G; g++) for (int a = 0; a < AX; a++) {
        FREQ[g][a] = 0.5f + 2.5f * frand(); PHASE[g][a] = 6.2831853f * frand(); AMP[g][a] = 0.5f + frand();
    }
    for (int n = 0; n < N_STREAM; n++) {
        int g = (n < N_STREAM / 2) ? (int)(frand() * (G - 1)) : (int)(frand() * G);   /* gesture 8 from halfway */
        float sc = 0.8f + 0.4f * frand(), sh = 2 * frand();
        for (int a = 0; a < AX; a++) for (int t = 0; t < T; t++)
            X[n][a * T + t] = sc * AMP[g][a] * sinf(FREQ[g][a] * (t + sh) * 0.4f + PHASE[g][a]) + 0.3f * gauss();
        Y[n] = g;
    }
}

static void init_mlp(void) {
    rs = 777;
    for (int j = 0; j < HID; j++) { b1[j] = 0; for (int k = 0; k < D; k++) W1[j][k] = gauss() * sqrtf(2.0f / D); }
    for (int c = 0; c < G; c++) { b2[c] = 0; for (int j = 0; j < HID; j++) W2[c][j] = gauss() * sqrtf(1.0f / HID); }
}

static double now_s(void) { struct timespec ts; clock_gettime(CLOCK_REALTIME, &ts); return ts.tv_sec + ts.tv_nsec * 1e-9; }
static double mono_ns(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec * 1e9 + ts.tv_nsec; }

/* one prequential pass (predict, then learn): accuracy before/after the new gesture, steps to learn it */
static void pass(int jar, double *acc_old, double *acc_new_late, int *steps_new) {
    int ok_old = 0, n_old = 0, ok_late = 0, n_late = 0, roll[50] = {0}, seen = 0, sum = 0; *steps_new = -1;
    for (int n = 0; n < N_STREAM; n++) {
        int p = jar ? jar_predict(X[n]) : mlp_step(X[n], Y[n], 0);
        if (jar) jar_present(X[n], Y[n]); else mlp_step(X[n], Y[n], 1);
        int ok = (p == Y[n]);
        if (n < N_STREAM / 2) { ok_old += ok; n_old++; }
        if (n >= 3 * N_STREAM / 4) { ok_late += ok; n_late++; }
        if (Y[n] == G - 1) {
            sum += ok - roll[seen % 50]; roll[seen % 50] = ok; seen++;
            if (*steps_new < 0 && seen >= 50 && sum >= 45) *steps_new = seen;
        }
    }
    *acc_old = (double)ok_old / n_old; *acc_new_late = (double)ok_late / n_late;
}

int main(int argc, char **argv) {
    make_stream();
    if (argc > 1 && strcmp(argv[1], "report") == 0) {
        for (int jar = 1; jar >= 0; jar--) {
            memset(com, 0, sizeof com); init_mlp(); macs = 0;
            double a_old, a_late; int st;
            double t0 = mono_ns();
            pass(jar, &a_old, &a_late, &st);
            double ns = (mono_ns() - t0) / N_STREAM;
            int cells = 0; for (int i = 0; i < CAP; i++) cells += com[i];
            printf("%s: accuracy first half %.1f%%, last quarter (with the new gesture) %.1f%%, new gesture learned after %d of its examples "
                   "(45 of the last 50 right), %.0f multiply-adds per step (predict + learn), %.0f ns per step, memory %zu bytes%s\n",
                   jar ? "JAR" : "MLP", 100 * a_old, 100 * a_late, st, (double)macs / N_STREAM, ns,
                   jar ? sizeof P + sizeof U + sizeof cnt + sizeof label + sizeof com : sizeof W1 + sizeof b1 + sizeof W2 + sizeof b2,
                   jar ? "" : " (+ the same again for gradient buffers on a real device: computed in place here)");
            if (jar) printf("JAR: %d concept cells used of %d\n", cells, CAP);
        }
        return 0;
    }
    if (argc < 3) { fprintf(stderr, "usage: power_test report | idle|jar|mlp SECONDS\n"); return 1; }
    double secs = atof(argv[2]), start = now_s(), t0 = mono_ns();
    long long steps = 0;
    printf("PHASE %s START %.3f\n", argv[1], start); fflush(stdout);
    if (strcmp(argv[1], "idle") == 0) sleep((unsigned)secs);
    else {
        int jar = strcmp(argv[1], "jar") == 0;
        while (now_s() - start < secs) {
            memset(com, 0, sizeof com); init_mlp();
            double a, b; int st;
            pass(jar, &a, &b, &st);
            steps += N_STREAM;
        }
    }
    double el = (mono_ns() - t0) * 1e-9;
    printf("PHASE %s END %.3f steps %lld seconds %.3f ns_per_step %.1f\n", argv[1], now_s(), steps, el, steps ? el * 1e9 / steps : 0.0);
    return 0;
}
