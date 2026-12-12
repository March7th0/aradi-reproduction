/* diffcount.c -- empirical differential counting engine for round-reduced ARADI.
 *
 * Reads one job per line from stdin (whitespace separated, hex without 0x):
 *
 *   id rounds mode d0 d1 d2 d3 t0 t1 t2 t3 n_discover n_confirm topk seed key_mode
 *
 *   mode      "discover" : sample n_discover pairs, keep the topk most frequent
 *                          output differences (discovery count >= 2), then
 *                          confirm them on an independent stream of n_confirm
 *                          pairs.
 *             "exact"    : count only the claimed output difference t over
 *                          n_confirm pairs (n_discover and topk are ignored).
 *   key_mode  "random"    : fresh random 256-bit master key per pair. This is
 *                          the definition used throughout the experiment:
 *                          the key-averaged differential probability.
 *             "fixed"     : one master key derived from the job seed.
 *
 * The two streams are seeded independently, so the confirmation counts are an
 * independent binomial sample for differences selected on the discovery
 * stream; the confidence interval computed from them is therefore valid.
 *
 * Writes one JSON object per job to stdout.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include "aradi_core.h"

#define MAX_TOPK 64

typedef struct { uint64_t s[4]; } rng_t;

static inline uint64_t rotl64(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }

static inline uint64_t mix64(uint64_t z) {
    z += 0x9E3779B97F4A7C15ull;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}

static void rng_seed(rng_t *r, uint64_t seed) {
    uint64_t z = seed;
    for (int i = 0; i < 4; i++) {
        z += 0x9E3779B97F4A7C15ull;
        uint64_t x = z;
        x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ull;
        x = (x ^ (x >> 27)) * 0x94D049BB133111EBull;
        r->s[i] = x ^ (x >> 31);
    }
}

/* xoshiro256** */
static inline uint64_t rng_next(rng_t *r) {
    uint64_t result = rotl64(r->s[1] * 5u, 7) * 9u;
    uint64_t t = r->s[1] << 17;
    r->s[2] ^= r->s[0];
    r->s[3] ^= r->s[1];
    r->s[1] ^= r->s[2];
    r->s[0] ^= r->s[3];
    r->s[2] ^= t;
    r->s[3] = rotl64(r->s[3], 45);
    return result;
}

static inline uint64_t hash_diff(const uint32_t d[4]) {
    uint64_t a = ((uint64_t)d[0] << 32) | (uint64_t)d[1];
    uint64_t b = ((uint64_t)d[2] << 32) | (uint64_t)d[3];
    return mix64(mix64(a) ^ rotl64(mix64(b), 29));
}

typedef struct { uint32_t d[4]; uint32_t count; } slot_t;
typedef struct { slot_t *s; uint64_t cap; uint64_t used; } table_t;

static int table_init(table_t *t, uint64_t n_expected) {
    uint64_t cap = 1024;
    while (cap < 2 * n_expected && cap < (1ull << 26)) cap <<= 1;
    t->s = (slot_t *)calloc((size_t)cap, sizeof(slot_t));
    if (!t->s) return 0;
    t->cap = cap;
    t->used = 0;
    return 1;
}

static inline void table_add(table_t *t, const uint32_t d[4]) {
    uint64_t mask = t->cap - 1;
    uint64_t i;
    if (t->used * 10 >= t->cap * 9) return; /* never fill the table completely */
    i = hash_diff(d) & mask;
    for (;;) {
        slot_t *sl = &t->s[i];
        if (sl->count == 0) {
            sl->d[0] = d[0]; sl->d[1] = d[1]; sl->d[2] = d[2]; sl->d[3] = d[3];
            sl->count = 1;
            t->used++;
            return;
        }
        if (sl->d[0] == d[0] && sl->d[1] == d[1] && sl->d[2] == d[2] && sl->d[3] == d[3]) {
            sl->count++;
            return;
        }
        i = (i + 1) & mask;
    }
}

typedef struct { uint32_t d[4]; uint64_t c_discover; uint64_t c_confirm; } cand_t;

static void build_cand_index(const cand_t *c, int nc, int *idx, int cap) {
    for (int i = 0; i < cap; i++) idx[i] = -1;
    for (int i = 0; i < nc; i++) {
        uint64_t h = hash_diff(c[i].d) & (uint64_t)(cap - 1);
        while (idx[h] != -1) h = (h + 1) & (uint64_t)(cap - 1);
        idx[h] = i;
    }
}

static inline int cand_find(const cand_t *c, const int *idx, int cap, const uint32_t d[4]) {
    uint64_t h = hash_diff(d) & (uint64_t)(cap - 1);
    while (idx[h] != -1) {
        int i = idx[h];
        if (c[i].d[0] == d[0] && c[i].d[1] == d[1] && c[i].d[2] == d[2] && c[i].d[3] == d[3]) {
            return i;
        }
        h = (h + 1) & (uint64_t)(cap - 1);
    }
    return -1;
}

static inline void sample_dout(rng_t *rng, int R, const uint32_t din[4], int fixed_key,
                               const uint32_t fixed_rks[ARADI_MAX_RK][4], uint32_t dout[4]) {
    uint32_t rks[ARADI_MAX_RK][4];
    const uint32_t (*rk)[4] = fixed_rks;
    uint32_t pt[4], pt2[4], ct[4], ct2[4];

    if (!fixed_key) {
        uint32_t mk[8];
        for (int i = 0; i < 8; i++) mk[i] = (uint32_t)(rng_next(rng) >> 32);
        aradi_expand_key(mk, R, rks);
        rk = (const uint32_t (*)[4])rks;
    }
    for (int i = 0; i < 4; i++) pt[i] = (uint32_t)(rng_next(rng) >> 32);
    for (int i = 0; i < 4; i++) pt2[i] = pt[i] ^ din[i];
    aradi_encrypt_rounds(pt, rk, R, ct);
    aradi_encrypt_rounds(pt2, rk, R, ct2);
    for (int i = 0; i < 4; i++) dout[i] = ct[i] ^ ct2[i];
}

int main(void) {
    char line[1024];

    while (fgets(line, sizeof line, stdin)) {
        char id[64], mode[16], kmode[16];
        unsigned long long dv[8], nd, nc, seed;
        int rounds, topk, discover, exact, fixed_key, cap, nc_out;
        uint32_t din[4], dt[4], fixed_rks[ARADI_MAX_RK][4], dout[4];
        uint64_t n_disc, n_conf, distinct, din_h;
        cand_t cands[MAX_TOPK];
        rng_t r1, r2;
        int *idx;
        clock_t t0;
        double secs;

        if (sscanf(line,
                   "%63s %d %15s %llx %llx %llx %llx %llx %llx %llx %llx %llu %llu %d %llu %15s",
                   id, &rounds, mode,
                   &dv[0], &dv[1], &dv[2], &dv[3], &dv[4], &dv[5], &dv[6], &dv[7],
                   &nd, &nc, &topk, &seed, kmode) != 16) {
            fprintf(stderr, "diffcount: bad job line: %s", line);
            continue;
        }
        if (rounds < 1 || rounds > ARADI_MAX_ROUNDS) {
            fprintf(stderr, "diffcount: rounds out of range: %d\n", rounds);
            continue;
        }
        discover = (strcmp(mode, "discover") == 0);
        exact = (strcmp(mode, "exact") == 0);
        if (!discover && !exact) {
            fprintf(stderr, "diffcount: unknown mode: %s\n", mode);
            continue;
        }
        fixed_key = (strcmp(kmode, "fixed") == 0);
        if (topk < 1) topk = 1;
        if (topk > MAX_TOPK) topk = MAX_TOPK;

        for (int i = 0; i < 4; i++) din[i] = (uint32_t)dv[i];
        for (int i = 0; i < 4; i++) dt[i] = (uint32_t)dv[4 + i];
        n_disc = discover ? (uint64_t)nd : 0;
        n_conf = (uint64_t)nc;

        memset(fixed_rks, 0, sizeof fixed_rks);
        if (fixed_key) {
            rng_t kr;
            uint32_t mk[8];
            rng_seed(&kr, mix64(seed ^ 0x5EEDC0DEull));
            for (int i = 0; i < 8; i++) mk[i] = (uint32_t)(rng_next(&kr) >> 32);
            aradi_expand_key(mk, rounds, fixed_rks);
        }

        din_h = hash_diff(din);
        rng_seed(&r1, mix64(seed ^ (din_h + 0x1111ull)));
        rng_seed(&r2, mix64(seed ^ (din_h + 0x2222ull)));

        nc_out = 0;
        distinct = 0;
        t0 = clock();

        if (discover) {
            table_t tab;
            if (!table_init(&tab, n_disc)) {
                fprintf(stderr, "diffcount: out of memory\n");
                return 2;
            }
            for (uint64_t i = 0; i < n_disc; i++) {
                sample_dout(&r1, rounds, din, fixed_key, fixed_rks, dout);
                table_add(&tab, dout);
            }
            distinct = tab.used;
            for (uint64_t i = 0; i < tab.cap; i++) {
                slot_t *sl = &tab.s[i];
                int pos;
                if (sl->count < 2) continue;
                if (nc_out == topk && sl->count <= cands[topk - 1].c_discover) continue;
                pos = (nc_out < topk) ? nc_out++ : (topk - 1);
                while (pos > 0 && cands[pos - 1].c_discover < sl->count) {
                    cands[pos] = cands[pos - 1];
                    pos--;
                }
                memcpy(cands[pos].d, sl->d, sizeof cands[pos].d);
                cands[pos].c_discover = sl->count;
                cands[pos].c_confirm = 0;
            }
            free(tab.s);
        } else {
            nc_out = 1;
            memcpy(cands[0].d, dt, sizeof cands[0].d);
            cands[0].c_discover = 0;
            cands[0].c_confirm = 0;
        }

        cap = 16;
        while (cap < 4 * nc_out) cap <<= 1;
        idx = (int *)malloc((size_t)cap * sizeof(int));
        if (!idx) {
            fprintf(stderr, "diffcount: out of memory\n");
            return 2;
        }
        build_cand_index(cands, nc_out, idx, cap);
        for (uint64_t i = 0; i < n_conf; i++) {
            int k;
            sample_dout(&r2, rounds, din, fixed_key, fixed_rks, dout);
            k = cand_find(cands, idx, cap, dout);
            if (k >= 0) cands[k].c_confirm++;
        }
        free(idx);

        secs = (double)(clock() - t0) / (double)CLOCKS_PER_SEC;

        printf("{\"id\":\"%s\",\"rounds\":%d,\"mode\":\"%s\",\"key_mode\":\"%s\",\"seed\":%llu,"
               "\"din\":[\"%08X\",\"%08X\",\"%08X\",\"%08X\"],"
               "\"n_discover\":%llu,\"n_confirm\":%llu,\"distinct_observed\":%llu,\"candidates\":[",
               id, rounds, mode, kmode, seed,
               (unsigned)din[0], (unsigned)din[1], (unsigned)din[2], (unsigned)din[3],
               (unsigned long long)n_disc, (unsigned long long)n_conf,
               (unsigned long long)distinct);
        for (int i = 0; i < nc_out; i++) {
            printf("%s{\"dout\":[\"%08X\",\"%08X\",\"%08X\",\"%08X\"],"
                   "\"count_discover\":%llu,\"count_confirm\":%llu}",
                   i ? "," : "",
                   (unsigned)cands[i].d[0], (unsigned)cands[i].d[1],
                   (unsigned)cands[i].d[2], (unsigned)cands[i].d[3],
                   (unsigned long long)cands[i].c_discover,
                   (unsigned long long)cands[i].c_confirm);
        }
        printf("],\"seconds\":%.3f}\n", secs);
        fflush(stdout);
    }
    return 0;
}
