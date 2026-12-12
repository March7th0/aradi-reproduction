/* selftest.c -- correctness gate for aradi_core.h.
 *
 * Build:  python -m ziglang cc -std=c99 -O3 -Wall -Wextra src/selftest.c -o src/selftest.exe
 * Run:    src/selftest.exe          (exit code 0 = every check passed)
 *
 * Checks, in order:
 *   1. the 21 official 16-round test vectors (ePrint 2024/1240 Fig. 3.4 / 4.3 / 4.4)
 *   2. the 17 round keys and 16 round states of Fig. 3.4
 *   3. 60 extra vectors computed by the official Python reference for
 *      round-reduced encryption (R = 1..8, 12, 16), plus decrypt round-trips
 *   4. algebraic properties: L involutive, S-box a permutation matching the
 *      official table, S-box inverse, key_M inverse, active-column helper
 */
#include <stdio.h>
#include <string.h>
#include "aradi_core.h"
#include "vectors.h"

static int checks = 0;
static int failures = 0;

static void expect(int ok, const char *what) {
    checks++;
    if (!ok) {
        failures++;
        printf("FAIL  %s\n", what);
    }
}

static void expect_state(const uint32_t got[4], const uint32_t want[4], const char *what) {
    int ok = (got[0] == want[0]) && (got[1] == want[1]) && (got[2] == want[2]) && (got[3] == want[3]);
    checks++;
    if (!ok) {
        failures++;
        printf("FAIL  %s\n      got  %08X %08X %08X %08X\n      want %08X %08X %08X %08X\n",
               what,
               (unsigned)got[0], (unsigned)got[1], (unsigned)got[2], (unsigned)got[3],
               (unsigned)want[0], (unsigned)want[1], (unsigned)want[2], (unsigned)want[3]);
    }
}

static void check_official(void) {
    for (int i = 0; i < ARADI_OFFICIAL_COUNT; i++) {
        uint32_t rks[ARADI_MAX_RK][4], ct[4];
        char what[96];
        aradi_expand_key(ARADI_OFFICIAL[i].key, 16, rks);
        aradi_encrypt_rounds(ARADI_OFFICIAL[i].pt, rks, 16, ct);
        snprintf(what, sizeof what, "official vector %d (16 rounds)", i);
        expect_state(ct, ARADI_OFFICIAL[i].ct, what);
    }
}

static void check_fig34_schedule(void) {
    uint32_t rks[ARADI_MAX_RK][4], states[ARADI_MAX_ROUNDS][4], ct[4];
    char what[96];

    aradi_expand_key(ARADI_FIG34_KEY, 16, rks);
    for (int i = 0; i < ARADI_FIG34_RK_COUNT; i++) {
        snprintf(what, sizeof what, "Fig 3.4 round key %d", i);
        expect_state(rks[i], ARADI_FIG34_ROUND_KEYS[i], what);
    }

    aradi_round_states(ARADI_FIG34_PT, rks, 16, states);
    for (int i = 0; i < ARADI_FIG34_STATE_COUNT; i++) {
        snprintf(what, sizeof what, "Fig 3.4 round state Q_%d", i + 1);
        expect_state(states[i], ARADI_FIG34_ROUND_STATES[i], what);
    }

    aradi_encrypt_rounds(ARADI_FIG34_PT, rks, 16, ct);
    expect_state(ct, ARADI_FIG34_CT, "Fig 3.4 ciphertext");

    for (int w = 0; w < 4; w++) ct[w] = states[15][w] ^ rks[16][w];
    expect_state(ct, ARADI_FIG34_CT, "Fig 3.4 Q_16 XOR K^(16)");
}

static void check_xcheck(void) {
    for (int i = 0; i < ARADI_XCHECK_COUNT; i++) {
        int R = ARADI_XCHECK[i].rounds;
        uint32_t rks[ARADI_MAX_RK][4], ct[4], pt[4];
        char what[96];

        aradi_expand_key(ARADI_XCHECK[i].key, R, rks);
        aradi_encrypt_rounds(ARADI_XCHECK[i].pt, rks, R, ct);
        snprintf(what, sizeof what, "python cross-check %d (R=%d) encrypt", i, R);
        expect_state(ct, ARADI_XCHECK[i].ct, what);

        aradi_decrypt_rounds(ct, rks, R, pt);
        snprintf(what, sizeof what, "python cross-check %d (R=%d) decrypt round-trip", i, R);
        expect_state(pt, ARADI_XCHECK[i].pt, what);
    }
}

static void check_algebra(void) {
    for (int j = 0; j < 4; j++) {
        uint32_t s = 0x12345678u ^ (uint32_t)(j * 0x9E3779B9u);
        for (int it = 0; it < 64; it++) {
            uint32_t t, u;
            s = s * 1664525u + 1013904223u;
            t = aradi_L(s, ARADI_ROT_A[j], ARADI_ROT_B[j], ARADI_ROT_C[j]);
            u = aradi_L(t, ARADI_ROT_A[j], ARADI_ROT_B[j], ARADI_ROT_C[j]);
            expect(u == s, "L is involutive");
        }
    }

    {
        uint8_t seen[16];
        memset(seen, 0, sizeof seen);
        for (int v = 0; v < 16; v++) {
            uint32_t w = (uint32_t)(v & 1), x = (uint32_t)((v >> 1) & 1);
            uint32_t y = (uint32_t)((v >> 2) & 1), z = (uint32_t)((v >> 3) & 1);
            uint32_t w2, x2, y2, z2;
            int out, back;
            aradi_sbox(&w, &x, &y, &z);
            out = (int)(w | (x << 1) | (y << 2) | (z << 3));
            expect(out == (int)ARADI_SBOX_TABLE[v], "S-box matches official table");
            expect(seen[out] == 0, "S-box is a permutation");
            seen[out] = 1;
            w2 = w; x2 = x; y2 = y; z2 = z;
            aradi_sbox_inv(&w2, &x2, &y2, &z2);
            back = (int)(w2 | (x2 << 1) | (y2 << 2) | (z2 << 3));
            expect(back == v, "S-box inverse round-trip");
        }
    }

    {
        uint32_t X = 0xDEADBEEFu, Y = 0x0BADF00Du, A, B, X2, Y2;
        aradi_key_M(1u, 3u, X, Y, &A, &B);
        aradi_key_M_inv(1u, 3u, A, B, &X2, &Y2);
        expect(X2 == X && Y2 == Y, "key_M_inv(1,3) inverts key_M");
        aradi_key_M(9u, 28u, X, Y, &A, &B);
        aradi_key_M_inv(9u, 28u, A, B, &X2, &Y2);
        expect(X2 == X && Y2 == Y, "key_M_inv(9,28) inverts key_M");
    }

    {
        uint32_t d0[4] = {0u, 0u, 0u, 0u};
        uint32_t d1[4] = {1u, 0u, 0u, 0u};
        uint32_t d2[4] = {0x80000001u, 0u, 0u, 0u};
        uint32_t d3[4] = {0xFFFFFFFFu, 0xFFFFFFFFu, 0xFFFFFFFFu, 0xFFFFFFFFu};
        expect(aradi_active_columns(d0) == 0, "active columns: zero difference");
        expect(aradi_active_columns(d1) == 1, "active columns: one column");
        expect(aradi_active_columns(d2) == 2, "active columns: two columns");
        expect(aradi_active_columns(d3) == 32, "active columns: all 32 columns");
    }
}

int main(void) {
    check_official();
    check_fig34_schedule();
    check_xcheck();
    check_algebra();
    printf("selftest: %d checks, %d failures\n", checks, failures);
    if (failures) {
        printf("SELFTEST FAILED\n");
        return 1;
    }
    printf("SELFTEST OK\n");
    return 0;
}
