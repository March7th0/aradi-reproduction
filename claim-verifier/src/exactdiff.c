/* exactdiff.c -- exact key-averaged differential probabilities for round-reduced ARADI.
 *
 * WHY THIS IS EXACT FOR R = 1 AND R = 2
 *   Round 0 uses K^(0) = K[0..3] and round 1 uses K^(1) = K[4..7]: two
 *   independent uniform halves of the 256-bit master key. With a random master
 *   key and a random plaintext the S-box input of round 0 is uniform, and the
 *   S-box input of round 1 is Q_1 XOR K^(1), which is uniform even after
 *   conditioning on the intermediate difference because K^(1) is independent
 *   and uniform. The S-box layer acts column-wise, so one layer's transition
 *   probability is the product over the 32 columns of DDT[a][b]/16, and for
 *   R <= 2 the key-averaged probability is exactly
 *
 *       p(d0 -> dR) = sum over intermediate differences of the layer products
 *
 *   Post-whitening does not change differences. For R = 3 the third round key
 *   K^(2) is a function of both key halves, so the same formula is a model
 *   (independent round keys); its R = 3 output is a prediction, not a theorem.
 *
 * JOBS (one per line on stdin, hex without 0x):
 *   id rounds mode d0 d1 d2 d3 t0 t1 t2 t3 thresh maxstates
 *   mode = prob : exact probability of the claimed output difference t
 *          max  : best output difference found (p_lower, exact when the
 *                 enumeration is complete) plus a certified upper bound p_upper
 *          ub   : certified upper bound only (no output enumeration)
 *   thresh    : keep only S-box transitions with DDT[a][b] >= thresh in the
 *               last enumerated layer (1 = complete enumeration)
 *   maxstates : cap on enumerated states
 *
 * One JSON object per job on stdout.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
#include "aradi_core.h"

#define MAX_LAYER_COLS 32
#define DEFAULT_MAXSTATES (1ull << 26)

static uint8_t SBOX_T[16];
static uint8_t DDT[16][16];

static void init_tables(void) {
    for (int u = 0; u < 16; u++) {
        uint32_t w = (uint32_t)(u & 1), x = (uint32_t)((u >> 1) & 1);
        uint32_t y = (uint32_t)((u >> 2) & 1), z = (uint32_t)((u >> 3) & 1);
        aradi_sbox(&w, &x, &y, &z);
        SBOX_T[u] = (uint8_t)(w | (x << 1) | (y << 2) | (z << 3));
    }
    memset(DDT, 0, sizeof DDT);
    for (int a = 0; a < 16; a++) {
        for (int u = 0; u < 16; u++) {
            DDT[a][SBOX_T[u] ^ SBOX_T[u ^ a]]++;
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

/* Probability of one S-box layer taking difference in -> out. */
static double sbox_layer_prob(const uint32_t in[4], const uint32_t out[4]) {
    double p = 1.0;
    for (int c = 0; c < 32; c++) {
        int a = col_get(in, c), b = col_get(out, c);
        if (a == 0 && b == 0) continue;
        if (a == 0 || b == 0) return 0.0;
        p *= (double)DDT[a][b] / 16.0;
    }
    return p;
}

/* Best one-layer continuation for a given input difference. */
static double one_round_max(const uint32_t in[4], uint32_t argmax_out[4]) {
    double p = 1.0;
    uint32_t out[4] = {0u, 0u, 0u, 0u};
    for (int c = 0; c < 32; c++) {
        int a = col_get(in, c);
        int bb = 0, bestb = 0;
        if (a == 0) continue;
        for (int b = 0; b < 16; b++) {
            if (DDT[a][b] > bb) { bb = DDT[a][b]; bestb = b; }
        }
        col_set(out, c, bestb);
        p *= (double)bb / 16.0;
    }
    if (argmax_out) memcpy(argmax_out, out, 4 * sizeof(uint32_t));
    return p;
}

typedef struct {
    int ncols;
    int empty;
    int cols[MAX_LAYER_COLS];
    int nvals[MAX_LAYER_COLS];
    uint8_t vals[MAX_LAYER_COLS][16];
    double probs[MAX_LAYER_COLS][16];
} layer_t;

static void layer_init(layer_t *L, const uint32_t in[4], int thresh) {
    L->ncols = 0;
    L->empty = 0;
    for (int c = 0; c < 32; c++) {
        int a = col_get(in, c);
        int n = 0;
        if (a == 0) continue;
        for (int b = 0; b < 16; b++) {
            if (DDT[a][b] > 0 && DDT[a][b] >= thresh) {
                L->vals[L->ncols][n] = (uint8_t)b;
                L->probs[L->ncols][n] = (double)DDT[a][b] / 16.0;
                n++;
            }
        }
        if (n == 0) L->empty = 1;
        L->cols[L->ncols] = c;
        L->nvals[L->ncols] = n;
        L->ncols++;
    }
}

static void layer_zero_idx(const layer_t *L, int *idx) {
    for (int i = 0; i < L->ncols; i++) idx[i] = 0;
}

static int layer_advance(const layer_t *L, int *idx) {
    for (int i = L->ncols - 1; i >= 0; i--) {
        if (++idx[i] < L->nvals[i]) return 1;
        idx[i] = 0;
    }
    return 0;
}

static void layer_build(const layer_t *L, const int *idx, uint32_t out[4], double *p) {
    double pp = 1.0;
    out[0] = out[1] = out[2] = out[3] = 0u;
    for (int i = 0; i < L->ncols; i++) {
        col_set(out, L->cols[i], L->vals[i][idx[i]]);
        pp *= L->probs[i][idx[i]];
    }
    *p = pp;
}

typedef struct { uint32_t d[4]; double p; } state_t;
typedef struct {
    state_t *s;
    uint64_t n, cap;
    int overflow;
    double dropped; /* probability mass not represented in the list */
} statelist_t;

static int sl_init(statelist_t *sl, uint64_t cap) {
    sl->s = (state_t *)malloc((size_t)cap * sizeof(state_t));
    sl->n = 0;
    sl->cap = cap;
    sl->overflow = 0;
    sl->dropped = 0.0;
    return sl->s != NULL;
}

static inline void sl_push(statelist_t *sl, const uint32_t d[4], double p) {
    if (sl->n >= sl->cap) { sl->overflow = 1; sl->dropped += p; return; }
    memcpy(sl->s[sl->n].d, d, 4 * sizeof(uint32_t));
    sl->s[sl->n].p = p;
    sl->n++;
}

/* Difference states entering the last S-box layer, with exact probabilities.
 * Transitions removed by thresh or by the state cap are accounted for in
 * sl->dropped, so that a caller can still form a valid upper bound. */
static void build_prefix(int R, const uint32_t din[4], int thresh, statelist_t *sl) {
    layer_t L0;
    int idx0[MAX_LAYER_COLS];

    if (R <= 1) { sl_push(sl, din, 1.0); return; }

    layer_init(&L0, din, 1);
    if (L0.empty || L0.ncols == 0) return;
    layer_zero_idx(&L0, idx0);
    do {
        uint32_t d1p[4], d1[4];
        double p0;
        layer_build(&L0, idx0, d1p, &p0);
        memcpy(d1, d1p, sizeof d1);
        apply_L(d1, 0);
        if (R == 2) { sl_push(sl, d1, p0); continue; }
        {
            layer_t L1;
            int idx1[MAX_LAYER_COLS];
            double kept = 0.0;
            layer_init(&L1, d1, thresh);
            if (L1.empty || L1.ncols == 0) { sl->dropped += p0; continue; }
            layer_zero_idx(&L1, idx1);
            do {
                uint32_t d2p[4], d2[4];
                double p1;
                layer_build(&L1, idx1, d2p, &p1);
                memcpy(d2, d2p, sizeof d2);
                apply_L(d2, 1);
                kept += p1;
                sl_push(sl, d2, p0 * p1);
            } while (layer_advance(&L1, idx1));
            if (kept < 1.0) sl->dropped += p0 * (1.0 - kept);
        }
    } while (layer_advance(&L0, idx0));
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

/* Accumulator keyed by output difference: several intermediate paths reach the
 * same output difference, so probabilities must be summed per output
 * difference before the maximum is taken. */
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
    if (ncap > (1ull << 24)) return 0;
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

static void solve_max_r2(const uint32_t din[4], int thresh, uint64_t maxstates,
                         double *lower, double *upper, uint32_t best[4],
                         int *complete, uint64_t *states, int *pruned) {
    layer_t L0;
    int idx0[MAX_LAYER_COLS];
    double U = 0.0, B = 0.0;
    uint64_t n = 0, i;
    int ovf = 0;
    acc_t acc;

    best[0] = best[1] = best[2] = best[3] = 0u;
    *complete = 0;
    *pruned = 0;
    *states = 0;

    layer_init(&L0, din, 1);
    if (L0.empty || L0.ncols == 0) { *lower = 0.0; *upper = 0.0; return; }
    if (!acc_init(&acc)) { *lower = 0.0; *upper = 0.0; *pruned = 1; return; }

    /* pass 1: certified upper bound, always enumerated completely */
    layer_zero_idx(&L0, idx0);
    do {
        uint32_t d1p[4], d1[4];
        double p0;
        layer_build(&L0, idx0, d1p, &p0);
        memcpy(d1, d1p, sizeof d1);
        apply_L(d1, 0);
        U += p0 * one_round_max(d1, NULL);
    } while (layer_advance(&L0, idx0));

    /* pass 2: exact probability of every reachable output difference */
    layer_zero_idx(&L0, idx0);
    do {
        uint32_t d1p[4], d1[4];
        double p0;
        layer_build(&L0, idx0, d1p, &p0);
        memcpy(d1, d1p, sizeof d1);
        apply_L(d1, 0);
        {
            layer_t L1;
            int idx1[MAX_LAYER_COLS];
            layer_init(&L1, d1, thresh);
            if (L1.empty) { *pruned = 1; continue; }
            if (L1.ncols == 0) continue;
            layer_zero_idx(&L1, idx1);
            do {
                uint32_t d2p[4], dout[4];
                double p1;
                layer_build(&L1, idx1, d2p, &p1);
                memcpy(dout, d2p, sizeof dout);
                apply_L(dout, 1);
                n++;
                if (n > maxstates) { ovf = 1; break; }
                acc_add(&acc, dout, p0 * p1);
            } while (layer_advance(&L1, idx1));
        }
        if (ovf) break;
    } while (layer_advance(&L0, idx0));

    for (i = 0; i < acc.cap; i++) {
        if (acc.s[i].used && acc.s[i].sum > B) {
            B = acc.s[i].sum;
            memcpy(best, acc.s[i].d, 4 * sizeof(uint32_t));
        }
    }
    free(acc.s);

    *lower = B;
    *upper = U;
    *states = n;
    *complete = (!ovf && thresh <= 1 && acc.dropped == 0.0);
    if (ovf || acc.dropped > 0.0) *pruned = 1;
}

static void solve_max_r3(statelist_t *sl, double *lower, double *upper,
                         uint32_t best[4], int *complete, int *exact, int *pruned) {
    double U = 0.0, B = 0.0;
    uint64_t i, j;
    int m, topm = 64;
    char *used;

    best[0] = best[1] = best[2] = best[3] = 0u;
    for (i = 0; i < sl->n; i++) U += sl->s[i].p * one_round_max(sl->s[i].d, NULL);
    U += sl->dropped; /* dropped transitions contribute at most probability 1 */
    *complete = (!sl->overflow && sl->n > 0);
    *pruned = sl->overflow;

    if (sl->n == 0) { *lower = 0.0; *upper = U; *exact = 0; return; }
    if ((uint64_t)topm > sl->n) topm = (int)sl->n;

    used = (char *)calloc((size_t)sl->n, 1);
    if (!used) { *lower = 0.0; *upper = U; *exact = 0; *pruned = 1; return; }

    for (m = 0; m < topm; m++) {
        uint64_t bi = 0;
        double bkey = -1.0;
        uint32_t d3p[4], cand[4];
        double p = 0.0;
        int found = 0;
        for (i = 0; i < sl->n; i++) {
            double key;
            if (used[i]) continue;
            key = sl->s[i].p * one_round_max(sl->s[i].d, NULL);
            if (!found || key > bkey) { bkey = key; bi = i; found = 1; }
        }
        if (!found) break;
        used[bi] = 1;
        one_round_max(sl->s[bi].d, d3p);
        for (j = 0; j < sl->n; j++) p += sl->s[j].p * sbox_layer_prob(sl->s[j].d, d3p);
        if (p > B) {
            B = p;
            memcpy(cand, d3p, sizeof cand);
            apply_L(cand, 2);
            memcpy(best, cand, 4 * sizeof(uint32_t));
        }
    }
    free(used);
    *lower = B;
    *upper = U;
    *exact = (U > 0.0 && B > 0.0 && fabs(log2(U) - log2(B)) < 1e-9);
}

/* R = 2 lower bound without enumerating the output space: one candidate output
 * difference per intermediate difference (its column-wise best continuation),
 * each evaluated exactly by summing over all intermediate differences. */
static void solve_cand_r2(const uint32_t din[4], statelist_t *sl, double *lower,
                          double *upper, uint32_t best[4], uint64_t *states) {
    uint64_t i, j;
    double U = 0.0, B = 0.0;

    best[0] = best[1] = best[2] = best[3] = 0u;
    build_prefix(2, din, 1, sl);
    for (i = 0; i < sl->n; i++) U += sl->s[i].p * one_round_max(sl->s[i].d, NULL);
    U += sl->dropped;
    for (i = 0; i < sl->n; i++) {
        uint32_t d2p[4], dout[4];
        double p = 0.0;
        one_round_max(sl->s[i].d, d2p);
        for (j = 0; j < sl->n; j++) p += sl->s[j].p * sbox_layer_prob(sl->s[j].d, d2p);
        if (p > B) {
            B = p;
            memcpy(dout, d2p, 4 * sizeof(uint32_t));
            apply_L(dout, 1);
            memcpy(best, dout, 4 * sizeof(uint32_t));
        }
    }
    *lower = B;
    *upper = U;
    *states = sl->n;
}

static double solve_prob(int R, const uint32_t din[4], const uint32_t dout[4],
                         statelist_t *sl, int *computable, uint64_t *states) {
    uint32_t target[4];
    double p = 0.0;
    uint64_t i;

    build_prefix(R, din, 1, sl);
    if (sl->overflow) { *computable = 0; *states = sl->n; return 0.0; }
    memcpy(target, dout, sizeof target);
    apply_L(target, R - 1);
    for (i = 0; i < sl->n; i++) p += sl->s[i].p * sbox_layer_prob(sl->s[i].d, target);
    *computable = 1;
    *states = sl->n;
    return p;
}

static void print_words(const char *key, const uint32_t d[4]) {
    printf("\"%s\":[\"%08X\",\"%08X\",\"%08X\",\"%08X\"]", key,
           (unsigned)d[0], (unsigned)d[1], (unsigned)d[2], (unsigned)d[3]);
}

static void print_log2(const char *key, double p) {
    if (p > 0.0) printf(",\"%s\":%.6f", key, log2(p));
    else printf(",\"%s\":null", key);
}

static int selftest(void) {
    int fails = 0, checks = 0;
    uint32_t dins[5][4];
    statelist_t sl;
    int i;

    for (int a = 0; a < 16; a++) {
        int sum = 0;
        for (int b = 0; b < 16; b++) sum += DDT[a][b];
        checks++;
        if (sum != 16) { fails++; printf("FAIL DDT row %d sums to %d\n", a, sum); }
    }
    checks++;
    if (DDT[0][0] != 16) { fails++; printf("FAIL DDT[0][0]\n"); }

    memset(dins, 0, sizeof dins);
    for (i = 0; i < 4; i++) dins[0][i] = 0u;
    dins[0][0] = 1u;                    /* column 0, value 1 */
    dins[1][0] = 0x80000000u;           /* column 31, value 1 */
    dins[2][0] = 0x0000000Fu;           /* columns 0..3, value 1 each (4 columns) */
    dins[3][0] = 1u; dins[3][1] = 1u;   /* column 0 value 3 */
    dins[4][0] = 0x00010000u; dins[4][2] = 0x00080000u; /* two columns, value 5 */

    for (i = 0; i < 5; i++) {
        double mass = 0.0, lo, up, pp, ubv = 0.0;
        uint32_t best[4];
        int complete, pruned, computable;
        uint64_t states;
        int wide = (i == 2 || i == 4); /* 4 and 2 active columns: max enumeration is capped */

        if (!sl_init(&sl, 1ull << 22)) { printf("FAIL alloc\n"); return 1; }
        sl.n = 0; sl.overflow = 0; sl.dropped = 0.0;
        build_prefix(2, dins[i], 1, &sl);
        for (uint64_t k = 0; k < sl.n; k++) {
            mass += sl.s[k].p;
            ubv += sl.s[k].p * one_round_max(sl.s[k].d, NULL);
        }
        mass += sl.dropped;
        ubv += sl.dropped;
        checks++;
        if (fabs(mass - 1.0) > 1e-9) {
            fails++;
            printf("FAIL prefix mass for din %d: %.15f (states %llu)\n", i, mass,
                   (unsigned long long)sl.n);
        }
        free(sl.s);

        solve_max_r2(dins[i], 1, wide ? (1ull << 20) : DEFAULT_MAXSTATES,
                     &lo, &up, best, &complete, &states, &pruned);
        checks++;
        if (complete == wide) {
            fails++;
            printf("FAIL completeness flag for din %d: %d\n", i, complete);
        }
        checks++;
        if (lo > up * (1.0 + 1e-12)) { fails++; printf("FAIL lower > upper for din %d\n", i); }
        checks++;
        if (fabs(up - ubv) > 1e-12 * (up > 0 ? up : 1.0)) {
            fails++;
            printf("FAIL ub/max upper bound mismatch for din %d: %.15g vs %.15g\n", i, up, ubv);
        }

        if (wide) continue; /* prob/max cross-check needs an exact maximum */

        if (!sl_init(&sl, 1ull << 22)) { printf("FAIL alloc\n"); return 1; }
        sl.n = 0; sl.overflow = 0; sl.dropped = 0.0;
        pp = solve_prob(2, dins[i], best, &sl, &computable, &states);
        checks++;
        if (!computable || fabs(pp - lo) > 1e-12 * (lo > 0 ? lo : 1.0)) {
            fails++;
            printf("FAIL prob/max mismatch for din %d: %.15g vs %.15g\n", i, pp, lo);
        }
        free(sl.s);
    }

    {
        double lo, up, pp;
        uint32_t best[4], arg[4];
        int complete, pruned, computable;
        uint64_t states;
        double m1 = one_round_max(dins[0], arg);
        apply_L(arg, 0);
        lo = m1;
        up = m1;
        best[0] = arg[0]; best[1] = arg[1]; best[2] = arg[2]; best[3] = arg[3];
        if (!sl_init(&sl, 16)) { printf("FAIL alloc\n"); return 1; }
        sl.n = 0; sl.overflow = 0;
        pp = solve_prob(1, dins[0], best, &sl, &computable, &states);
        checks++;
        if (!computable || fabs(pp - lo) > 1e-15) {
            fails++;
            printf("FAIL R=1 prob mismatch: %.15g vs %.15g\n", pp, lo);
        }
        free(sl.s);
        (void)complete; (void)pruned; (void)up;
    }

    {
        double lo, up, pp;
        uint32_t best[4];
        int complete, exact, pruned, computable;
        uint64_t states;

        if (!sl_init(&sl, 1ull << 22)) { printf("FAIL alloc\n"); return 1; }
        sl.n = 0; sl.overflow = 0; sl.dropped = 0.0;
        build_prefix(3, dins[0], 1, &sl);
        solve_max_r3(&sl, &lo, &up, best, &complete, &exact, &pruned);
        free(sl.s);
        checks++;
        if (lo > up * (1.0 + 1e-12)) { fails++; printf("FAIL R=3 lower > upper\n"); }

        if (!sl_init(&sl, 1ull << 22)) { printf("FAIL alloc\n"); return 1; }
        sl.n = 0; sl.overflow = 0; sl.dropped = 0.0;
        pp = solve_prob(3, dins[0], best, &sl, &computable, &states);
        checks++;
        if (!computable || fabs(pp - lo) > 1e-12 * (lo > 0 ? lo : 1.0)) {
            fails++;
            printf("FAIL R=3 prob/max mismatch: %.15g vs %.15g\n", pp, lo);
        }
        free(sl.s);
    }

    printf("exactdiff selftest: %d checks, %d failures\n", checks, fails);
    printf("sbox table:");
    for (i = 0; i < 16; i++) printf(" %X", SBOX_T[i]);
    printf("\nDDT:\n");
    for (int a = 0; a < 16; a++) {
        printf("  a=%X:", a);
        for (int b = 0; b < 16; b++) printf(" %2d", DDT[a][b]);
        printf("\n");
    }
    return fails ? 1 : 0;
}

int main(int argc, char **argv) {
    char line[1024];

    init_tables();
    if (argc > 1 && strcmp(argv[1], "--selftest") == 0) return selftest();

    while (fgets(line, sizeof line, stdin)) {
        char id[64], mode[16];
        unsigned long long dv[8], thresh, maxstates;
        int rounds, computable = 1, complete = 0, pruned = 0, exact = 0;
        uint32_t din[4], dt[4], best[4];
        double lo = 0.0, up = 0.0, pp = 0.0;
        uint64_t states = 0;
        statelist_t sl;

        if (sscanf(line,
                   "%63s %d %15s %llx %llx %llx %llx %llx %llx %llx %llx %llu %llu",
                   id, &rounds, mode,
                   &dv[0], &dv[1], &dv[2], &dv[3], &dv[4], &dv[5], &dv[6], &dv[7],
                   &thresh, &maxstates) != 13) {
            fprintf(stderr, "exactdiff: bad job line: %s", line);
            continue;
        }
        if (rounds < 1 || rounds > 3) {
            fprintf(stderr, "exactdiff: rounds must be 1..3, got %d\n", rounds);
            continue;
        }
        for (int i = 0; i < 4; i++) din[i] = (uint32_t)dv[i];
        for (int i = 0; i < 4; i++) dt[i] = (uint32_t)dv[4 + i];
        if (thresh < 1) thresh = 1;
        if (thresh > 16) thresh = 16;
        if (maxstates == 0) maxstates = DEFAULT_MAXSTATES;

        if (aradi_active_columns(din) == 0) {
            fprintf(stderr, "exactdiff: zero input difference in job %s\n", id);
            continue;
        }

        printf("{\"id\":\"%s\",\"rounds\":%d,\"mode\":\"%s\",", id, rounds, mode);
        print_words("din", din);
        printf(",\"active_cols\":%d", aradi_active_columns(din));

        if (strcmp(mode, "prob") == 0) {
            if (!sl_init(&sl, maxstates)) { fprintf(stderr, "exactdiff: out of memory\n"); return 2; }
            pp = solve_prob(rounds, din, dt, &sl, &computable, &states);
            free(sl.s);
            printf(",");
            print_words("dout", dt);
            printf(",\"computable\":%d,\"states\":%llu", computable, (unsigned long long)states);
            printf(",\"p\":%.17g", pp);
            print_log2("log2_p", pp);
        } else if (strcmp(mode, "max") == 0) {
            if (rounds == 1) {
                uint32_t arg[4];
                lo = one_round_max(din, arg);
                up = lo;
                apply_L(arg, 0);
                memcpy(best, arg, sizeof best);
                complete = 1;
                exact = 1;
                states = 1;
            } else if (rounds == 2) {
                solve_max_r2(din, (int)thresh, maxstates, &lo, &up, best,
                             &complete, &states, &pruned);
                exact = complete;
            } else {
                if (!sl_init(&sl, maxstates)) { fprintf(stderr, "exactdiff: out of memory\n"); return 2; }
                build_prefix(3, din, (int)thresh, &sl);
                solve_max_r3(&sl, &lo, &up, best, &complete, &exact, &pruned);
                states = sl.n;
                free(sl.s);
            }
            printf(",");
            print_words("best_dout", best);
            printf(",\"complete\":%d,\"exact\":%d,\"pruned\":%d,\"states\":%llu",
                   complete, exact, pruned, (unsigned long long)states);
            printf(",\"p_lower\":%.17g,\"p_upper\":%.17g", lo, up);
            print_log2("log2_lower", lo);
            print_log2("log2_upper", up);
        } else if (strcmp(mode, "cand") == 0) {
            if (rounds != 2) {
                fprintf(stderr, "exactdiff: cand mode supports rounds=2 only\n");
                continue;
            }
            if (!sl_init(&sl, maxstates)) { fprintf(stderr, "exactdiff: out of memory\n"); return 2; }
            solve_cand_r2(din, &sl, &lo, &up, best, &states);
            free(sl.s);
            printf(",");
            print_words("best_dout", best);
            printf(",\"complete\":0,\"exact\":0,\"pruned\":1,\"states\":%llu",
                   (unsigned long long)states);
            printf(",\"p_lower\":%.17g,\"p_upper\":%.17g", lo, up);
            print_log2("log2_lower", lo);
            print_log2("log2_upper", up);
        } else if (strcmp(mode, "ub") == 0) {
            if (!sl_init(&sl, maxstates)) { fprintf(stderr, "exactdiff: out of memory\n"); return 2; }
            build_prefix(rounds, din, (int)thresh, &sl);
            for (uint64_t i = 0; i < sl.n; i++) up += sl.s[i].p * one_round_max(sl.s[i].d, NULL);
            up += sl.dropped;
            states = sl.n;
            computable = !sl.overflow;
            free(sl.s);
            printf(",\"computable\":%d,\"states\":%llu", computable, (unsigned long long)states);
            printf(",\"p_upper\":%.17g", up);
            print_log2("log2_upper", up);
        } else {
            fprintf(stderr, "exactdiff: unknown mode %s\n", mode);
            continue;
        }
        printf("}\n");
        fflush(stdout);
    }
    return 0;
}
