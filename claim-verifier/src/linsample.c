/* linsample.c -- independent sampling estimate of the key-averaged linear capacity.
 *
 * This program deliberately shares no code with exactlin.c beyond aradi_core.h:
 * it uses the real key schedule and the real encryption, so it checks the whole
 * chain (the LAT formula, the transpose of the linear layer and the key
 * independence argument) instead of re-deriving it.
 *
 * For a fixed key the correlation is c, and the number of plaintexts with
 * <alpha,x> XOR <beta,E_k(x)> = 1 is Binomial(n, (1-c)/2), so
 *     chat = 1 - 2*hits/n,   E[chat^2] = c^2 + (1-c^2)/n
 * and  chat^2 - (1-chat^2)/n  is an unbiased estimator of c^2. Averaging that
 * over random master keys estimates the capacity E_k[c_k^2].
 *
 * Usage: linsample <rounds> <keys> <nsamples> <seed>   (pairs on stdin, one per
 * line: a0 a1 a2 a3 b0 b1 b2 b3 in hex without 0x).  One JSON object per pair.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
#include "aradi_core.h"

static uint64_t S[4];

static inline uint64_t rotl64(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }

static uint64_t next64(void) {
    uint64_t result = rotl64(S[1] * 5u, 7) * 9u;
    uint64_t t = S[1] << 17;
    S[2] ^= S[0];
    S[3] ^= S[1];
    S[1] ^= S[2];
    S[0] ^= S[3];
    S[2] ^= t;
    S[3] = rotl64(S[3], 45);
    return result;
}

static void seed_rng(uint64_t s) {
    for (int i = 0; i < 4; i++) {
        s += 0x9E3779B97F4A7C15ull;
        uint64_t z = s;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        S[i] = z ^ (z >> 31);
    }
}

static inline int parity128(const uint32_t a[4], const uint32_t b[4]) {
    uint32_t v = (a[0] & b[0]) ^ (a[1] & b[1]) ^ (a[2] & b[2]) ^ (a[3] & b[3]);
    int p = 0;
    while (v) { p ^= (int)(v & 1u); v >>= 1; }
    return p;
}

int main(int argc, char **argv) {
    int rounds;
    long keys, n;
    unsigned long long seed;
    uint32_t a[4], b[4];

    if (argc != 5) {
        fprintf(stderr, "usage: %s rounds keys nsamples seed\n", argv[0]);
        return 2;
    }
    rounds = atoi(argv[1]);
    keys = atol(argv[2]);
    n = atol(argv[3]);
    seed = strtoull(argv[4], NULL, 10);
    seed_rng(seed);

    while (scanf("%8x %8x %8x %8x %8x %8x %8x %8x",
                 &a[0], &a[1], &a[2], &a[3], &b[0], &b[1], &b[2], &b[3]) == 8) {
        double sum = 0.0, sumsq = 0.0;
        for (long k = 0; k < keys; k++) {
            uint32_t mk[8], rks[ARADI_MAX_RK][4];
            long hits = 0;
            for (int i = 0; i < 8; i++) mk[i] = (uint32_t)(next64() >> 32);
            aradi_expand_key(mk, rounds, rks);
            for (long i = 0; i < n; i++) {
                uint32_t pt[4], ct[4];
                for (int j = 0; j < 4; j++) pt[j] = (uint32_t)(next64() >> 32);
                aradi_encrypt_rounds(pt, rks, rounds, ct);
                hits += parity128(a, pt) ^ parity128(b, ct);
            }
            {
                double chat = 1.0 - 2.0 * (double)hits / (double)n;
                double v = chat * chat - (1.0 - chat * chat) / (double)n;
                sum += v;
                sumsq += v * v;
            }
        }
        {
            double mean = sum / (double)keys;
            double var = (sumsq / (double)keys - mean * mean) * (double)keys / (double)(keys - 1);
            double se = var > 0.0 ? sqrt(var / (double)keys) : 0.0;
            printf("{\"alpha\":\"%08x%08x%08x%08x\",\"beta\":\"%08x%08x%08x%08x\","
                   "\"estimate\":%.17g,\"stderr\":%.17g,\"keys\":%ld,\"n\":%ld}\n",
                   a[0], a[1], a[2], a[3], b[0], b[1], b[2], b[3], mean, se, keys, n);
            fflush(stdout);
        }
    }
    return 0;
}
