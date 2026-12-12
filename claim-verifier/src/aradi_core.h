/* aradi_core.h -- self-contained ARADI core (round-reduced), written for the
 * claim-verifier experiment in this repository.
 *
 * Bit-exact with ARADI as specified in
 *   P. Greene, M. Motley, B. Weeks, "ARADI and LLAMA: Low-Latency Cryptography
 *   for Memory Encryption", IACR ePrint 2024/1240, Sections 3.1-3.4,
 * and with the official reference artifacts (aradi_ref.py, attack_8r_mitm.c).
 * Correctness is checked by src/selftest.c against the 21 official test
 * vectors (Fig. 3.4 / 4.3 / 4.4), the Fig. 3.4 round keys and round states,
 * and 60 extra vectors produced by the official Python reference.
 *
 * Conventions (identical to the official artifacts):
 *   state  = (w, x, y, z), four 32-bit words, w most significant
 *   column b = bit b of each of the four words,
 *             packed as w_b | (x_b << 1) | (y_b << 2) | (z_b << 3)
 *   round i : Q_{i+1} = L_{(r0+i) mod 4}( pi( Q_i ^ K^(i) ) ),  r0 = 0
 *   output  : C = Q_R ^ K^(R)   (post-whitening)
 */
#ifndef ARADI_CORE_H
#define ARADI_CORE_H

#include <stdint.h>

#define ARADI_MAX_ROUNDS 16
#define ARADI_MAX_RK (ARADI_MAX_ROUNDS + 1)

/* (a_j, b_j, c_j) for L_j, j = 0..3 -- ePrint 2024/1240, Fig. 3.5. */
static const uint32_t ARADI_ROT_A[4] = {11u, 10u, 9u, 8u};
static const uint32_t ARADI_ROT_B[4] = {8u, 9u, 4u, 9u};
static const uint32_t ARADI_ROT_C[4] = {14u, 11u, 14u, 7u};

static inline uint32_t aradi_rol32(uint32_t x, uint32_t n) {
    n &= 31u;
    return n ? ((x << n) | (x >> (32u - n))) : x;
}

static inline uint32_t aradi_ror32(uint32_t x, uint32_t n) {
    n &= 31u;
    return n ? ((x >> n) | (x << (32u - n))) : x;
}

static inline uint16_t aradi_rol16(uint16_t x, uint32_t n) {
    n &= 15u;
    return n ? (uint16_t)((uint16_t)(x << n) | (uint16_t)(x >> (16u - n))) : x;
}

/* Word-wise linear map L(a, b, c, u || l). Involutive because 2a = b + c (mod 16). */
static inline uint32_t aradi_L(uint32_t s, uint32_t a, uint32_t b, uint32_t c) {
    uint16_t u = (uint16_t)(s >> 16);
    uint16_t l = (uint16_t)(s & 0xFFFFu);
    uint16_t uo = (uint16_t)(u ^ aradi_rol16(u, a) ^ aradi_rol16(l, c));
    uint16_t lo = (uint16_t)(l ^ aradi_rol16(l, a) ^ aradi_rol16(u, b));
    return ((uint32_t)uo << 16) | (uint32_t)lo;
}

/* Bit-sliced 4-bit S-box pi, applied to all 32 columns at once. */
static inline void aradi_sbox(uint32_t *w, uint32_t *x, uint32_t *y, uint32_t *z) {
    *x ^= (*w & *y);
    *z ^= (*x & *y);
    *y ^= (*w & *z);
    *w ^= (*x & *z);
}

static inline void aradi_sbox_inv(uint32_t *w, uint32_t *x, uint32_t *y, uint32_t *z) {
    *w ^= (*x & *z);
    *y ^= (*w & *z);
    *z ^= (*x & *y);
    *x ^= (*w & *y);
}

/* Key-schedule pair mixing M(i, j, X, Y) -> (o1, o0). */
static inline void aradi_key_M(uint32_t ri, uint32_t rj, uint32_t X, uint32_t Y,
                               uint32_t *o1, uint32_t *o0) {
    uint32_t rY = aradi_rol32(Y, ri);
    *o1 = rY ^ aradi_rol32(X, rj) ^ X;
    *o0 = rY ^ X;
}

static inline void aradi_key_M_inv(uint32_t ri, uint32_t rj, uint32_t A, uint32_t B,
                                   uint32_t *X, uint32_t *Y) {
    *X = aradi_ror32(A ^ B, rj);
    *Y = aradi_ror32(B ^ *X, ri);
}

/* 256-bit master key K[0..7] -> R + 1 round keys K^(0) .. K^(R). */
static inline void aradi_expand_key(const uint32_t mk[8], int R,
                                    uint32_t rks[ARADI_MAX_RK][4]) {
    uint32_t K[8];
    for (int i = 0; i < 8; i++) K[i] = mk[i];
    for (int i = 0; i < R; i++) {
        int j = i & 1;
        for (int w = 0; w < 4; w++) rks[i][w] = K[4 * j + w];
        uint32_t n1, n0, n3, n2, n5, n4, n7, n6, tmp;
        aradi_key_M(1u, 3u, K[1], K[0], &n1, &n0); K[1] = n1; K[0] = n0;
        aradi_key_M(9u, 28u, K[3], K[2], &n3, &n2); K[3] = n3; K[2] = n2;
        aradi_key_M(1u, 3u, K[5], K[4], &n5, &n4); K[5] = n5; K[4] = n4;
        aradi_key_M(9u, 28u, K[7], K[6], &n7, &n6); K[7] = n7 ^ (uint32_t)i; K[6] = n6;
        if (j == 0) {
            tmp = K[1]; K[1] = K[2]; K[2] = tmp;
            tmp = K[5]; K[5] = K[6]; K[6] = tmp;
        } else {
            tmp = K[1]; K[1] = K[4]; K[4] = tmp;
            tmp = K[3]; K[3] = K[6]; K[6] = tmp;
        }
    }
    int j = R & 1;
    for (int w = 0; w < 4; w++) rks[R][w] = K[4 * j + w];
}

static inline void aradi_encrypt_rounds(const uint32_t pt[4], const uint32_t rks[][4],
                                        int R, uint32_t ct[4]) {
    uint32_t w = pt[0], x = pt[1], y = pt[2], z = pt[3];
    for (int i = 0; i < R; i++) {
        w ^= rks[i][0]; x ^= rks[i][1]; y ^= rks[i][2]; z ^= rks[i][3];
        aradi_sbox(&w, &x, &y, &z);
        int l = i & 3;
        w = aradi_L(w, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        x = aradi_L(x, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        y = aradi_L(y, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        z = aradi_L(z, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
    }
    ct[0] = w ^ rks[R][0]; ct[1] = x ^ rks[R][1];
    ct[2] = y ^ rks[R][2]; ct[3] = z ^ rks[R][3];
}

/* Inverse of aradi_encrypt_rounds (L is involutive, pi is inverted gate-wise). */
static inline void aradi_decrypt_rounds(const uint32_t ct[4], const uint32_t rks[][4],
                                        int R, uint32_t pt[4]) {
    uint32_t w = ct[0] ^ rks[R][0], x = ct[1] ^ rks[R][1];
    uint32_t y = ct[2] ^ rks[R][2], z = ct[3] ^ rks[R][3];
    for (int i = R - 1; i >= 0; i--) {
        int l = i & 3;
        w = aradi_L(w, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        x = aradi_L(x, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        y = aradi_L(y, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        z = aradi_L(z, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        aradi_sbox_inv(&w, &x, &y, &z);
        w ^= rks[i][0]; x ^= rks[i][1]; y ^= rks[i][2]; z ^= rks[i][3];
    }
    pt[0] = w; pt[1] = x; pt[2] = y; pt[3] = z;
}

/* Round states Q_1 .. Q_R (state after each full round, before post-whitening). */
static inline void aradi_round_states(const uint32_t pt[4], const uint32_t rks[][4],
                                      int R, uint32_t states[][4]) {
    uint32_t w = pt[0], x = pt[1], y = pt[2], z = pt[3];
    for (int i = 0; i < R; i++) {
        w ^= rks[i][0]; x ^= rks[i][1]; y ^= rks[i][2]; z ^= rks[i][3];
        aradi_sbox(&w, &x, &y, &z);
        int l = i & 3;
        w = aradi_L(w, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        x = aradi_L(x, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        y = aradi_L(y, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        z = aradi_L(z, ARADI_ROT_A[l], ARADI_ROT_B[l], ARADI_ROT_C[l]);
        states[i][0] = w; states[i][1] = x; states[i][2] = y; states[i][3] = z;
    }
}

/* Number of active columns of a 128-bit difference (columns where any word differs). */
static inline int aradi_active_columns(const uint32_t d[4]) {
    uint32_t any = d[0] | d[1] | d[2] | d[3];
    int c = 0;
    while (any) { c += (int)(any & 1u); any >>= 1; }
    return c;
}

#endif /* ARADI_CORE_H */
