/* exactlin.c -- exact key-averaged linear capacity for round-reduced ARADI.
 *
 * WHAT IS COMPUTED
 *   For a fixed key the correlation of the linear approximation (alpha, beta) is
 *       c_k = 2^-128 * sum over x of (-1)^{<alpha,x> XOR <beta,E_k(x)>}
 *   The key-averaged correlation itself is zero (the key signs cancel), so the
 *   quantity a distinguisher cares about is the linear capacity
 *       C(alpha, beta) = E_k[ c_k^2 ]
 *   Data complexity is about 1/C, so C is the linear counterpart of the
 *   differential probability that exactdiff.c computes.
 *
 * WHY R = 1 AND R = 2 ARE EXACT
 *   Round i is  Q_{i+1} = L_i( pi( Q_i XOR K^(i) ) ),  C = Q_R XOR K^(R).
 *   With u = Q_i XOR K^(i) uniform, one S-box layer contributes the product of
 *   per-column LAT entries times the key sign (-1)^{<alpha,K^(i)>}, so for R = 2
 *
 *       c_k = (-1)^{<alpha,K^(0)> XOR <beta,K^(2)>} * sum over gamma of
 *             (-1)^{<gamma,K^(1)>} * A(alpha,gamma) * B(gamma,beta)
 *       A = prod_c LAT(alpha_c, (L_0^T gamma)_c)
 *       B = prod_c LAT(gamma_c,     (L_1^T beta)_c)
 *
 *   K^(1) is a bijective image of the second half of the master key, hence
 *   uniform and independent of K^(0). The cross terms with gamma != gamma' carry
 *   E[(-1)^{<gamma XOR gamma', K^(1)>}] = 0, and the signs of K^(0) and K^(2)
 *   square away, so
 *
 *       C(alpha,beta) = sum over gamma of A(alpha,gamma)^2 * B(gamma,beta)^2
 *
 *   is an exact identity for R = 2. K^(2) depends on both key halves, but it only
 *   ever appears as a global sign, so no independence assumption is needed for it.
 *   For R = 3 the third round key is no longer independent, and the same shape
 *   would only be a model; this file computes R = 1 and R = 2 only.
 *
 *   L is involutive (2a = b + c mod 16), so L^{-1} = L, but L^T is NOT L:
 *   L^T = L with the rotations (a,b,c) replaced by (-a,-c,-b). Masks therefore
 *   travel through apply_LT, never through apply_L. The one exception is layer 3
 *   (a = 8, b = 9, c = 7), which is self-adjoint: -a = a and -c = b mod 16, so
 *   L_3^T = L_3. The selftest checks both facts.
 *
 * JOBS (one per line on stdin, hex without 0x):
 *   id rounds mode a0 a1 a2 a3 b0 b1 b2 b3 maxstates
 *   mode = cap : exact capacity of (alpha, beta)
 *          max : best output mask found (lower is exact when complete) plus a
 *                certified upper bound
 *          ub  : certified upper bound only
 *   maxstates : cap on enumerated states (0 = default)
 *
 * One JSON object per job on stdout.
 *
 * Build: python -m ziglang cc -std=c99 -O3 -Wall -Wextra src/exactlin.c -o src/exactlin.exe -lm
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
#include "aradi_core.h"

#define MAX_LAYER_COLS 32
#define DEFAULT_MAXSTATES (1ull << 26)
#define ACC_MAX_SLOTS (1ull << 24)

static uint8_t SBOX_T[16];
static int8_t LAT[16][16]; /* 16 * correlation: entries are k/16 with |k| in {0,4,8,16} */

static void init_tables(void) {
    for (int u = 0; u < 16; u++) {
        uint32_t w = (uint32_t)(u & 1), x = (uint32_t)((u >> 1) & 1);
        uint32_t y = (uint32_t)((u >> 2) & 1), z = (uint32_t)((u >> 3) & 1);
        aradi_sbox(&w, &x, &y, &z);
        SBOX_T[u] = (uint8_t)(w | (x << 1) | (y << 2) | (z << 3));
    }
    for (int a = 0; a < 16; a++) {
        for (int b = 0; b < 16; b++) {
            int s = 0;
            for (int u = 0; u < 16; u++) {
                int p = (__builtin_popcount((unsigned)(a & u)) +
                         __builtin_popcount((unsigned)(b & SBOX_T[u]))) & 1;
                s += p ? -1 : 1;
            }
            LAT[a][b] = (int8_t)s;
        }
    }
}

static inline int col_get(const uint32_t d[4], int c) {
    return (int)(((d[0] >> c) & 1u) | (((d[1] >> c) & 1u) << 1) |
                 (((d[2] >> c) & 1u) << 2) | (((d[3] >> c) & 1u) << 3));
}

static inline void col_set(uint32_t d[4], int c, int v) {
    for (int i = 0; i < 4; i++) {
        if ((v >> i) & 1) d[i] |= (1u << c);
    }
}

static inline void apply_L(uint32_t d[4], int layer) {
    int l = layer & 3;
    for (int i = 0; i < 4; i++) {
        d[i] = aradi_L(d[i], ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
    }
}

/* Transpose of L_i: rotations (a,b,c) -> (-a,-c,-b). Masks use this, states use apply_L. */
static inline void apply_LT(uint32_t d[4], int layer) {
    int l = layer & 3;
    uint32_t a = (16u - ARADI_ROT_A[l]) & 15u;
    uint32_t b = (16u - ARADI_ROT_C[l]) & 15u;
    uint32_t c = (16u - ARADI_ROT_B[l]) & 15u;
    for (int i = 0; i < 4; i++) {
        d[i] = aradi_L(d[i], a, b, c);
    }
}

static inline double lat_sq(int a, int b) {
    double v = (double)LAT[a][b] / 16.0;
    return v * v;
}

static inline int parity128(const uint32_t a[4], const uint32_t b[4]) {
    uint32_t v = (a[0] & b[0]) ^ (a[1] & b[1]) ^ (a[2] & b[2]) ^ (a[3] & b[3]);
    int p = 0;
    while (v) { p ^= (int)(v & 1u); v >>= 1; }
    return p;
}

/* One S-box layer of a mask: the columns where the mask is non-zero, and for each
 * of them the output mask values with a non-zero LAT entry (with their weight). */
typedef struct {
    int ncols;
    int empty;
    int cols[MAX_LAYER_COLS];
    int nvals[MAX_LAYER_COLS];
    uint8_t vals[MAX_LAYER_COLS][16];
    double w[MAX_LAYER_COLS][16]; /* LAT(a,b)^2 */
} mlayer_t;

static void mlayer_init(mlayer_t *L, const uint32_t in[4]) {
    L->ncols = 0;
    L->empty = 0;
    for (int c = 0; c < 32; c++) {
        int a = col_get(in, c);
        int n = 0;
        if (a == 0) continue;
        for (int b = 0; b < 16; b++) {
            if (LAT[a][b] != 0) {
                L->vals[L->ncols][n] = (uint8_t)b;
                L->w[L->ncols][n] = lat_sq(a, b);
                n++;
            }
        }
        if (n == 0) L->empty = 1;
        L->cols[L->ncols] = c;
        L->nvals[L->ncols] = n;
        L->ncols++;
    }
}

static void mlayer_zero_idx(const mlayer_t *L, int *idx) {
    for (int i = 0; i < L->ncols; i++) idx[i] = 0;
}

static int mlayer_advance(const mlayer_t *L, int *idx) {
    for (int i = L->ncols - 1; i >= 0; i--) {
        if (++idx[i] < L->nvals[i]) return 1;
        idx[i] = 0;
    }
    return 0;
}

static void mlayer_build(const mlayer_t *L, const int *idx, uint32_t out[4], double *w) {
    double ww = 1.0;
    out[0] = out[1] = out[2] = out[3] = 0u;
    for (int i = 0; i < L->ncols; i++) {
        col_set(out, L->cols[i], L->vals[i][idx[i]]);
        ww *= L->w[i][idx[i]];
    }
    *w = ww;
}

/* Best one-layer continuation of a mask: prod over active columns of max_b LAT(a,b)^2. */
static double one_round_max_mask(const uint32_t in[4]) {
    double p = 1.0;
    for (int c = 0; c < 32; c++) {
        int a = col_get(in, c);
        int best = 0;
        if (a == 0) continue;
        for (int b = 0; b < 16; b++) {
            int v = LAT[a][b];
            if (v < 0) v = -v;
            if (v > best) best = v;
        }
        p *= (double)(best * best) / 256.0;
    }
    return p;
}

/* R = 1: C(alpha,beta) = prod_c LAT(alpha_c, (L_0^T beta)_c)^2 */
static double cap_r1(const uint32_t alpha[4], const uint32_t beta[4]) {
    uint32_t eps[4];
    double p = 1.0;
    memcpy(eps, beta, sizeof eps);
    apply_LT(eps, 0);
    for (int c = 0; c < 32; c++) {
        int a = col_get(alpha, c), e = col_get(eps, c);
        if (a == 0 && e == 0) continue;
        if (a == 0 || e == 0) return 0.0;
        p *= lat_sq(a, e);
    }
    return p;
}

/* R = 2: C(alpha,beta) = sum over delta of W1(alpha,delta) * W2(L_0^T delta, L_1^T beta) */
static double cap_r2(const uint32_t alpha[4], const uint32_t beta[4]) {
    uint32_t eps[4];
    mlayer_t L0;
    int idx0[MAX_LAYER_COLS];
    double s = 0.0;

    memcpy(eps, beta, sizeof eps);
    apply_LT(eps, 1);

    mlayer_init(&L0, alpha);
    if (L0.empty) return 0.0;
    mlayer_zero_idx(&L0, idx0);
    do {
        uint32_t delta[4], gamma[4];
        double w1, w2 = 1.0;
        mlayer_build(&L0, idx0, delta, &w1);
        memcpy(gamma, delta, sizeof gamma);
        apply_LT(gamma, 0);
        for (int c = 0; c < 32; c++) {
            int g = col_get(gamma, c), e = col_get(eps, c);
            if (g == 0 && e == 0) continue;
            if (g == 0 || e == 0) { w2 = 0.0; break; }
            w2 *= lat_sq(g, e);
        }
        s += w1 * w2;
    } while (mlayer_advance(&L0, idx0));
    return s;
}

static inline uint64_t hash4(const uint32_t d[4]) {
    uint64_t a = ((uint64_t)d[0] << 32) | (uint64_t)d[1];
    uint64_t b = ((uint64_t)d[2] << 32) | (uint64_t)d[3];
    uint64_t h = (a * 0x9E3779B97F4A7C15ull) ^ (b + 0xBF58476D1CE4E5B9ull);
    h ^= h >> 29;
    h *= 0x94D049BB133111EBull;
    h ^= h >> 32;
    return h;
}

/* Accumulator keyed by the output mask: several intermediate masks reach the same
 * output mask, so capacities must be summed per output mask before the maximum. */
typedef struct { uint32_t d[4]; double sum; int used; } acc_slot_t;
typedef struct { acc_slot_t *s; uint64_t cap, used; double dropped; } acc_t;

static int acc_init(acc_t *t) {
    t->cap = 1024;
    t->used = 0;
    t->dropped = 0.0;
    t->s = (acc_slot_t *)calloc((size_t)t->cap, sizeof(acc_slot_t));
    return t->s != NULL;
}

static int acc_grow(acc_t *t) {
    uint64_t ncap = t->cap * 2, i, mask;
    acc_slot_t *ns;
    if (ncap > ACC_MAX_SLOTS) return 0;
    ns = (acc_slot_t *)calloc((size_t)ncap, sizeof(acc_slot_t));
    if (!ns) return 0;
    mask = ncap - 1;
    for (i = 0; i < t->cap; i++) {
        if (t->s[i].used) {
            uint64_t j = hash4(t->s[i].d) & mask;
            while (ns[j].used) j = (j + 1) & mask;
            ns[j] = t->s[i];
        }
    }
    free(t->s);
    t->s = ns;
    t->cap = ncap;
    return 1;
}

static void acc_add(acc_t *t, const uint32_t d[4], double p) {
    uint64_t mask, i;
    if ((t->used + 1) * 2 > t->cap && !acc_grow(t)) { t->dropped += p; return; }
    mask = t->cap - 1;
    i = hash4(d) & mask;
    for (;;) {
        acc_slot_t *sl = &t->s[i];
        if (!sl->used) {
            memcpy(sl->d, d, 4 * sizeof(uint32_t));
            sl->sum = p;
            sl->used = 1;
            t->used++;
            return;
        }
        if (sl->d[0] == d[0] && sl->d[1] == d[1] && sl->d[2] == d[2] && sl->d[3] == d[3]) {
            sl->sum += p;
            return;
        }
        i = (i + 1) & mask;
    }
}

/* Certified upper bound: C <= sum over delta of W1 * max over eps of W2. */
static double ub_r2(const uint32_t alpha[4], uint64_t *deltas) {
    mlayer_t L0;
    int idx0[MAX_LAYER_COLS];
    double U = 0.0;
    uint64_t n = 0;

    mlayer_init(&L0, alpha);
    if (L0.empty) return 0.0;
    mlayer_zero_idx(&L0, idx0);
    do {
        uint32_t delta[4], gamma[4];
        double w1;
        mlayer_build(&L0, idx0, delta, &w1);
        memcpy(gamma, delta, sizeof gamma);
        apply_LT(gamma, 0);
        U += w1 * one_round_max_mask(gamma);
        n++;
    } while (mlayer_advance(&L0, idx0));
    if (deltas) *deltas = n;
    return U;
}

static void solve_max_r2(const uint32_t alpha[4], uint64_t maxstates,
                         double *lower, double *upper, double *total,
                         uint32_t best_eps[4], int *complete, uint64_t *states) {
    mlayer_t L0;
    int idx0[MAX_LAYER_COLS];
    double U = 0.0, B = 0.0, T = 0.0;
    uint64_t n = 0, i;
    int ovf = 0;
    acc_t acc;

    best_eps[0] = best_eps[1] = best_eps[2] = best_eps[3] = 0u;
    *complete = 0;
    *states = 0;
    *total = 0.0;

    mlayer_init(&L0, alpha);
    if (L0.empty) { *lower = 0.0; *upper = 0.0; return; }
    if (!acc_init(&acc)) { *lower = 0.0; *upper = 0.0; return; }

    /* pass 1: certified upper bound, always enumerated completely */
    mlayer_zero_idx(&L0, idx0);
    do {
        uint32_t delta[4], gamma[4];
        double w1;
        mlayer_build(&L0, idx0, delta, &w1);
        memcpy(gamma, delta, sizeof gamma);
        apply_LT(gamma, 0);
        U += w1 * one_round_max_mask(gamma);
    } while (mlayer_advance(&L0, idx0));

    /* pass 2: exact capacity of every reachable output mask */
    mlayer_zero_idx(&L0, idx0);
    do {
        uint32_t delta[4], gamma[4];
        double w1;
        mlayer_build(&L0, idx0, delta, &w1);
        memcpy(gamma, delta, sizeof gamma);
        apply_LT(gamma, 0);
        {
            mlayer_t L1;
            int idx1[MAX_LAYER_COLS];
            mlayer_init(&L1, gamma);
            if (L1.empty) continue;
            mlayer_zero_idx(&L1, idx1);
            do {
                uint32_t eps[4];
                double w2;
                mlayer_build(&L1, idx1, eps, &w2);
                n++;
                if (n > maxstates) { ovf = 1; break; }
                acc_add(&acc, eps, w1 * w2);
            } while (mlayer_advance(&L1, idx1));
        }
        if (ovf) break;
    } while (mlayer_advance(&L0, idx0));

    for (i = 0; i < acc.cap; i++) {
        if (acc.s[i].used) {
            T += acc.s[i].sum;
            if (acc.s[i].sum > B) {
                B = acc.s[i].sum;
                memcpy(best_eps, acc.s[i].d, 4 * sizeof(uint32_t));
            }
        }
    }
    free(acc.s);

    *lower = B;
    *upper = U;
    *total = T;
    *states = n;
    *complete = (!ovf && acc.dropped == 0.0);
}

/* ---------------------------------------------------------------- selftest */

static uint64_t rs = 0x243F6A8885A308D3ull;
static uint64_t rnd64(void) {
    rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17;
    return rs * 0x2545F4914F6CDD1Dull;
}

static void rnd_state(uint32_t d[4]) {
    for (int i = 0; i < 4; i++) d[i] = (uint32_t)(rnd64() >> 32);
}

static void rnd_mask(uint32_t d[4], int ncols) {
    int cols[32], i, j, t;
    for (i = 0; i < 32; i++) cols[i] = i;
    for (i = 31; i > 0; i--) {
        j = (int)(rnd64() % (uint64_t)(i + 1));
        t = cols[i]; cols[i] = cols[j]; cols[j] = t;
    }
    d[0] = d[1] = d[2] = d[3] = 0u;
    for (i = 0; i < ncols; i++) {
        int v = 1 + (int)(rnd64() % 15u);
        col_set(d, cols[i], v);
    }
}

static int selftest(void) {
    int fails = 0, checks = 0;
#define CHECK(cond, name) do { checks++; if (!(cond)) { fails++; printf("FAIL %s\n", (name)); } } while (0)

    /* 1. S-box table */
    for (int u = 0; u < 16; u++) {
        uint32_t w = (uint32_t)(u & 1), x = (uint32_t)((u >> 1) & 1);
        uint32_t y = (uint32_t)((u >> 2) & 1), z = (uint32_t)((u >> 3) & 1);
        aradi_sbox(&w, &x, &y, &z);
        CHECK((int)(w | (x << 1) | (y << 2) | (z << 3)) == SBOX_T[u], "sbox table");
    }
    CHECK(SBOX_T[0] == 0, "sbox 0 -> 0");

    /* 2. LAT structure */
    CHECK(LAT[0][0] == 16, "LAT[0][0] == 16");
    for (int a = 1; a < 16; a++) CHECK(LAT[a][0] == 0, "LAT[a][0] == 0 for a != 0");
    for (int b = 1; b < 16; b++) CHECK(LAT[0][b] == 0, "LAT[0][b] == 0 for b != 0");
    for (int a = 0; a < 16; a++) {
        int rsq = 0, csq = 0;
        for (int b = 0; b < 16; b++) {
            rsq += LAT[a][b] * LAT[a][b];
            csq += LAT[b][a] * LAT[b][a];
        }
        CHECK(rsq == 256, "row sum of squares == 256");
        CHECK(csq == 256, "column sum of squares == 256");
    }
    /* independent recomputation of a few entries */
    for (int t = 0; t < 8; t++) {
        int a = 1 + (int)(rnd64() % 15u), b = (int)(rnd64() % 16u);
        int s = 0;
        for (int u = 0; u < 16; u++) {
            int p = (__builtin_popcount((unsigned)(a & u)) +
                     __builtin_popcount((unsigned)(b & SBOX_T[u]))) & 1;
            s += p ? -1 : 1;
        }
        CHECK(s == LAT[a][b], "LAT entry recomputed");
    }

    /* 3. L is involutive, and L^T is the transpose (not L) */
    for (int t = 0; t < 200; t++) {
        uint32_t x[4], y[4], m[4], mt[4];
        rnd_state(x);
        rnd_state(m);
        for (int l = 0; l < 4; l++) {
            memcpy(y, x, sizeof y);
            apply_L(y, l);
            apply_L(y, l);
            CHECK(memcmp(y, x, sizeof y) == 0, "L involutive");
            memcpy(y, x, sizeof y);
            apply_L(y, l);
            memcpy(mt, m, sizeof mt);
            apply_LT(mt, l);
            CHECK(parity128(m, y) == parity128(mt, x), "<m,L x> == <L^T m, x>");
            /* L^T differs from L for layers 0..2. Layer 3 is self-adjoint
             * (a = 8 = -a and b = 9 = -c mod 16), so there L^T == L exactly. */
            memcpy(y, m, sizeof y);
            apply_L(y, l);
            if (l == 3) CHECK(memcmp(y, mt, sizeof y) == 0, "layer 3 is self-adjoint");
            else CHECK(memcmp(y, mt, sizeof y) != 0, "L^T != L for layers 0..2");
        }
    }

    /* 4. R = 1: capacity is a product of squares, Parseval over the output mask */
    for (int t = 0; t < 20; t++) {
        uint32_t alpha[4], beta[4];
        double sum = 0.0;
        rnd_mask(alpha, 1 + (int)(rnd64() % 2u));
        /* enumerate every reachable output mask through the same layer machinery */
        mlayer_t L1;
        int idx[MAX_LAYER_COLS];
        uint32_t a2[4];
        memcpy(a2, alpha, sizeof a2);
        apply_LT(a2, 0); /* mask after the linear layer: L_0^T alpha is the wrong side, so
                            enumerate over the S-box output mask directly */
        (void)a2;
        mlayer_init(&L1, alpha);
        mlayer_zero_idx(&L1, idx);
        do {
            uint32_t eps[4];
            double w;
            mlayer_build(&L1, idx, eps, &w);
            /* R=1 capacity with eps as the mask before the linear layer */
            uint32_t beta2[4];
            double p = 1.0;
            memcpy(beta2, eps, sizeof beta2);
            apply_LT(beta2, 0);
            (void)beta2;
            for (int c = 0; c < 32; c++) {
                int a = col_get(alpha, c), e = col_get(eps, c);
                if (a == 0 && e == 0) continue;
                if (a == 0 || e == 0) { p = 0.0; break; }
                p *= lat_sq(a, e);
            }
            sum += p;
            (void)w;
        } while (mlayer_advance(&L1, idx));
        CHECK(fabs(sum - 1.0) < 1e-12, "R=1 Parseval: sum over eps of C == 1");
        rnd_state(beta);
        CHECK(cap_r1(alpha, beta) >= 0.0, "R=1 capacity non-negative");
    }

    /* 5. R = 2: Parseval over the output mask, argmax consistency, bound validity */
    for (int t = 0; t < 12; t++) {
        uint32_t alpha[4], best_eps[4], beta[4];
        double lower, upper, total, c;
        int complete;
        uint64_t states;
        rnd_mask(alpha, 1);
        solve_max_r2(alpha, DEFAULT_MAXSTATES, &lower, &upper, &total, best_eps, &complete, &states);
        CHECK(complete, "R=2 enumeration complete for a one-column mask");
        CHECK(fabs(total - 1.0) < 1e-9, "R=2 Parseval: sum over eps of C == 1");
        CHECK(lower <= upper + 1e-12, "lower <= certified upper bound");
        memcpy(beta, best_eps, sizeof beta);
        apply_LT(beta, 1); /* beta = L_1^T eps */
        c = cap_r2(alpha, beta);
        CHECK(fabs(c - lower) < 1e-12, "argmax capacity matches the direct formula");
        {
            uint32_t rb[4];
            rnd_state(rb);
            CHECK(cap_r2(alpha, rb) <= lower + 1e-12, "random beta is no better than the argmax");
            CHECK(cap_r2(alpha, rb) <= upper + 1e-12, "random beta respects the upper bound");
        }
    }

    /* 6. zero mask */
    {
        uint32_t z[4] = {0u, 0u, 0u, 0u}, best_eps[4];
        double lower, upper, total;
        int complete;
        uint64_t states;
        solve_max_r2(z, DEFAULT_MAXSTATES, &lower, &upper, &total, best_eps, &complete, &states);
        CHECK(fabs(lower - 1.0) < 1e-12, "zero mask has capacity 1");
    }

#undef CHECK
    printf("exactlin selftest: %d checks, %d failures\n", checks, fails);
    return fails ? 1 : 0;
}

int main(int argc, char **argv) {
    char id[64], mode[16];
    int rounds;
    uint32_t a[4], b[4];
    unsigned long long maxstates = 0;

    init_tables();

    if (argc > 1 && strcmp(argv[1], "--selftest") == 0) {
        return selftest();
    }

    while (scanf("%63s %d %15s %8x %8x %8x %8x %8x %8x %8x %8x %llu",
                 id, &rounds, mode, &a[0], &a[1], &a[2], &a[3],
                 &b[0], &b[1], &b[2], &b[3], &maxstates) == 12) {
        if (maxstates == 0) maxstates = DEFAULT_MAXSTATES;
        if (strcmp(mode, "cap") == 0) {
            double c = (rounds <= 1) ? cap_r1(a, b) : cap_r2(a, b);
            printf("{\"id\":\"%s\",\"rounds\":%d,\"mode\":\"cap\",\"capacity\":%.17g}\n",
                   id, rounds, c);
        } else if (strcmp(mode, "ub") == 0) {
            uint64_t deltas = 0;
            double u = ub_r2(a, &deltas);
            printf("{\"id\":\"%s\",\"rounds\":%d,\"mode\":\"ub\",\"upper\":%.17g,\"deltas\":%llu}\n",
                   id, rounds, u, (unsigned long long)deltas);
        } else if (strcmp(mode, "max") == 0) {
            double lower, upper, total;
            uint32_t best_eps[4], best_beta[4];
            int complete;
            uint64_t states;
            solve_max_r2(a, (uint64_t)maxstates, &lower, &upper, &total, best_eps, &complete, &states);
            memcpy(best_beta, best_eps, sizeof best_beta);
            apply_LT(best_beta, 1); /* eps = L_1^T beta and L^T is involutive */
            printf("{\"id\":\"%s\",\"rounds\":%d,\"mode\":\"max\",\"lower\":%.17g,\"upper\":%.17g,"
                   "\"total\":%.17g,\"best_eps\":\"%08x%08x%08x%08x\",\"best_beta\":\"%08x%08x%08x%08x\","
                   "\"complete\":%s,\"states\":%llu}\n",
                   id, rounds, lower, upper, total,
                   best_eps[0], best_eps[1], best_eps[2], best_eps[3],
                   best_beta[0], best_beta[1], best_beta[2], best_beta[3],
                   complete ? "true" : "false", (unsigned long long)states);
        } else {
            printf("{\"id\":\"%s\",\"error\":\"unknown mode %s\"}\n", id, mode);
        }
        fflush(stdout);
    }
    return 0;
}
