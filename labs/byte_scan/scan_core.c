/* Optional SIMD kernels for the single-byte path. All reads stay inside
 * the specified byte range. Inputs need no particular alignment. */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#if !defined(BS_PORTABLE) && defined(__aarch64__) && defined(__ARM_NEON)
#  include <arm_neon.h>
#  define BS_NEON
#elif !defined(BS_PORTABLE) && defined(__SSE2__)
#  include <emmintrin.h>
#  define BS_SSE2
#endif

const char *bs_backend(void) {
#ifdef BS_NEON
    return "neon";
#elif defined(BS_SSE2)
    return "sse2";
#else
    return "scalar";
#endif
}

/* A matching byte is 255. Subtracting it from an unsigned byte counts
 * one hit, so each accumulator is safe through 255 vectors. */
static size_t count(const unsigned char *p, size_t n, unsigned char c) {
    size_t sum = 0;
#ifdef BS_NEON
    const uint8x16_t needle = vdupq_n_u8(c);
    while (n >= 16) {
        size_t vectors = n / 16;
        if (vectors > 255) vectors = 255;
        uint8x16_t acc = vdupq_n_u8(0);
        for (size_t j = 0; j < vectors; ++j) {
            uint8x16_t x = vld1q_u8(p + 16*j);
            acc = vsubq_u8(acc, vceqq_u8(x, needle));
        }
        sum += vaddlvq_u8(acc);
        p += 16*vectors;
        n -= 16*vectors;
    }
#elif defined(BS_SSE2)
    const __m128i needle = _mm_set1_epi8((char)c);
    const __m128i zero = _mm_setzero_si128();
    while (n >= 16) {
        size_t vectors = n / 16;
        if (vectors > 255) vectors = 255;
        __m128i acc = zero;
        for (size_t j = 0; j < vectors; ++j) {
            __m128i x = _mm_loadu_si128((const __m128i *)(p + 16*j));
            acc = _mm_sub_epi8(acc, _mm_cmpeq_epi8(x, needle));
        }
        __m128i sums = _mm_sad_epu8(acc, zero);
        sum += (unsigned)_mm_cvtsi128_si32(sums);
        sum += (unsigned)_mm_cvtsi128_si32(_mm_srli_si128(sums, 8));
        p += 16*vectors;
        n -= 16*vectors;
    }
#endif
    for (size_t i = 0; i < n; ++i) sum += p[i] == c;
    return sum;
}

size_t bs_count(const unsigned char *data, size_t n, unsigned char c) {
    return count(data, n, c);
}

/* Fill cumulative counts for ceil(n / width) successive pages. */
uint64_t bs_pages(const unsigned char *p, size_t n, size_t width,
                  unsigned char c, uint64_t prior, uint64_t *out) {
    if (!width) return prior;
    while (n) {
        size_t size = n < width ? n : width;
        prior += count(p, size, c);
        *out++ = prior;
        p += size;
        n -= size;
    }
    return prior;
}

/* Return the offset after a requested occurrence, counting from one.
 * Return zero for a missing or invalid rank. */
size_t bs_select(const unsigned char *p, size_t n, size_t skip, unsigned char c, size_t rank) {
    if (!rank || skip > n) return 0;
    p += skip;
    n -= skip;
    const unsigned char *begin = p;
    while (n > 128 && rank > 3) {
        size_t size = n < 1024 ? n : 1024;
        size_t hits = count(p, size, c);
        if (rank > hits) {
            p += size;
            n -= size;
            rank -= hits;
        } else if (size == 1024) {
            n = size;
            break;
        } else break;
    }
    while (n > 64 && rank > 3) {
        size_t half = n / 2;
        size_t hits = count(p, half, c);
        if (rank > hits) {
            p += half;
            n -= half;
            rank -= hits;
        } else n = half;
    }
    while (rank--) {
        const unsigned char *q = memchr(p, c, n);
        if (!q) return 0;
        n -= (size_t)(q + 1 - p);
        p = q + 1;
    }
    return (size_t)(p - begin);
}

/* Comparison baseline. Materialize every matching byte offset plus one.
 * 'capacity' is checked before each write. */
size_t bs_dense(const unsigned char *p, size_t n, unsigned char c, uint64_t base,
                uint64_t *out, size_t capacity) {
    const unsigned char *begin = p;
    size_t written = 0;
    while (n) {
        const unsigned char *q = memchr(p, c, n);
        if (!q) break;
        if (written == capacity) return SIZE_MAX;
        n -= (size_t)(q + 1 - p);
        p = q + 1;
        out[written++] = base + (uint64_t)(p - begin);
    }
    return written;
}
