/* Count bytes 10 and 9 in one pass. The input does not require alignment. */
#include <stddef.h>
#include <stdint.h>

#if !defined(SCAN_PORTABLE) && defined(__aarch64__) && defined(__ARM_NEON)
# include <arm_neon.h>
# define SCAN_NEON 1
#else
# define SCAN_NEON 0
#endif

#ifdef _WIN32
# define SCAN_API __declspec(dllexport)
#else
# define SCAN_API
#endif

_Static_assert(sizeof(size_t) <= sizeof(uint64_t), "input length must fit in uint64_t");

SCAN_API int scan_uses_neon(void) {
    return SCAN_NEON;
}

/* The caller supplies n readable bytes and two writable, aligned counters.
   A null input pointer is allowed for n == 0. */
SCAN_API void scan_lf_tab(const uint8_t *src, size_t n, uint64_t out[2]) {
    uint64_t lf = 0, tab = 0;
#if SCAN_NEON
    const uint8x16_t newline = vdupq_n_u8(10), horizontal = vdupq_n_u8(9);
    const uint8x16_t zero = vdupq_n_u8(0);
#endif

    while (n >= 64) {
        /* A lane sees at most 255 inputs before widening and reduction. */
        const size_t blocks = n / 64 < 255 ? n / 64 : 255;
        const size_t extent = blocks * 64;
#if SCAN_NEON
        uint8x16_t a0 = zero, a1 = zero, a2 = zero, a3 = zero;
        uint8x16_t b0 = zero, b1 = zero, b2 = zero, b3 = zero;
        for (size_t i = 0; i < extent; i += 64) {
            const uint8x16_t v0 = vld1q_u8(src + i);
            const uint8x16_t v1 = vld1q_u8(src + i + 16);
            const uint8x16_t v2 = vld1q_u8(src + i + 32);
            const uint8x16_t v3 = vld1q_u8(src + i + 48);
            /* Equality produces 0xff for a match. Subtracting it adds one. */
            a0 = vsubq_u8(a0, vceqq_u8(v0, newline));
            a1 = vsubq_u8(a1, vceqq_u8(v1, newline));
            a2 = vsubq_u8(a2, vceqq_u8(v2, newline));
            a3 = vsubq_u8(a3, vceqq_u8(v3, newline));
            b0 = vsubq_u8(b0, vceqq_u8(v0, horizontal));
            b1 = vsubq_u8(b1, vceqq_u8(v1, horizontal));
            b2 = vsubq_u8(b2, vceqq_u8(v2, horizontal));
            b3 = vsubq_u8(b3, vceqq_u8(v3, horizontal));
        }
        lf += vaddlvq_u8(a0) + vaddlvq_u8(a1) + vaddlvq_u8(a2) + vaddlvq_u8(a3);
        tab += vaddlvq_u8(b0) + vaddlvq_u8(b1) + vaddlvq_u8(b2) + vaddlvq_u8(b3);
#else
        /* The same independent lanes in standard C, amenable to vectorization. */
        uint8_t a[64] = {0}, b[64] = {0};
        for (size_t i = 0; i < extent; i += 64) {
            for (size_t j = 0; j < 64; ++j) {
                const uint8_t value = src[i + j];
                a[j] += value == 10;
                b[j] += value == 9;
            }
        }
        unsigned sum_a = 0, sum_b = 0;
        for (size_t j = 0; j < 64; ++j) {
            sum_a += a[j];
            sum_b += b[j];
        }
        lf += sum_a;
        tab += sum_b;
#endif
        src += extent;
        n -= extent;
    }
    for (size_t i = 0; i < n; ++i) {
        lf += src[i] == 10;
        tab += src[i] == 9;
    }
    out[0] = lf;
    out[1] = tab;
}
