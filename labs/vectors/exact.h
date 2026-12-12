/* Exact comparison of binary32 dot products and cosines.
 * Each coordinate is an integer in units of 2^-149. A signed sum of up
 * to 2^32 products fits in 586 magnitude bits. Twenty 30-bit digits
 * suffice. Uncarried signed bins fit in 63 bits, including propagation.
 */
#ifndef VECTORLAB_EXACT_H
#define VECTORLAB_EXACT_H

#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

enum { LIMBS = 20, SHIFT = 30 };
#define RADIX (INT64_C(1) << SHIFT)
#define MASK ((uint32_t)(RADIX - 1))
typedef struct { uint32_t word[LIMBS]; int sign; } wide_t;

static inline uint32_t binary32(float x) {
    uint32_t u;
    memcpy(&u, &x, 4);
    return u;
}

static inline void add_term(int64_t *bins, uint32_t u, uint32_t v) {
    const unsigned eu = (u >> 23) & 255, ev = (v >> 23) & 255;
    const uint32_t a = (u & 0x7fffff) | ((eu != 0) << 23);
    const uint32_t b = (v & 0x7fffff) | ((ev != 0) << 23);
    const unsigned s = (eu ? eu-1 : 0) + (ev ? ev-1 : 0);
    const int sign = ((u ^ v) >> 31) ? -1 : 1;
    const uint64_t p = (uint64_t)a * b;
    const unsigned lo = s / SHIFT, off = s % SHIFT;
    const uint64_t upper = p >> (SHIFT - off);
    bins[lo]   += sign * (int64_t)((p << off) & MASK);
    bins[lo+1] += sign * (int64_t)(upper & MASK);
    bins[lo+2] += sign * (int64_t)(upper >> SHIFT);
}

static wide_t carry_bins(const int64_t *bins) {
    wide_t z;
    uint32_t any = 0;
    int64_t carry = 0;
    for (int i = 0; i < LIMBS; ++i) {
        const int64_t x = bins[i] + carry;
        z.word[i] = ((uint64_t)x) & MASK;
        carry = (x - z.word[i]) / RADIX;
        any |= z.word[i];
    }
    z.sign = !any ? 0 : carry < 0 ? -1 : 1;
    if (z.sign < 0) {
        uint32_t one = 1;
        for (int i = 0; i < LIMBS; ++i) {
            const uint32_t v = MASK - z.word[i] + one;
            z.word[i] = v & MASK;
            one = v >> SHIFT;
        }
    }
    return z;
}

static wide_t exact_sum(const float *a, size_t sa, const float *b, size_t sb, size_t d) {
    int64_t bins[LIMBS] = {0};
    for (size_t j = 0; j < d; ++j)
        add_term(bins, binary32(a[j*sa]), binary32(b[j*sb]));
    return carry_bins(bins);
}

/* Correctly round a scaled exact sum to binary64 (nearest, even).
 * Its nonzero exponent always lies strictly in the normal range. */
static double display_value(wide_t a) {
    if (!a.sign) return 0.0;
    int hi = LIMBS-1;
    while (!a.word[hi]) --hi;
    int bits = hi*SHIFT;
    for (uint32_t w=a.word[hi]; w; w >>= 1) ++bits;
    const int skip = bits>53 ? bits-53 : 0;
    const int end = skip/SHIFT, partial = skip%SHIFT;
    uint64_t top = 0;
    for (int i=hi; i>end; --i) top=(top<<SHIFT)|a.word[i];
    top = (top<<(SHIFT-partial)) | (a.word[end]>>partial);
    if (skip) {
        const int index = (skip-1)/SHIFT, bit = (skip-1)%SHIFT;
        const uint32_t mid = UINT32_C(1)<<bit;
        uint32_t sticky = a.word[index] & (mid-1);
        for (int j=0; j<index; ++j) sticky |= a.word[j];
        if ((a.word[index]&mid) && (sticky || (top&1))) ++top;
    }
    return ldexp(a.sign*(double)top, skip-298);
}

static int cmp_mag(const uint32_t *a, const uint32_t *b, int n) {
    for (int j = n-1; j >= 0; --j)
        if (a[j] != b[j]) return a[j] < b[j] ? -1 : 1;
    return 0;
}

static void multiply(uint32_t *out, const uint32_t *a, int n, const uint32_t *b, int m) {
    memset(out, 0, (n+m)*sizeof(*out));
    for (int i = 0; i < n; ++i) {
        if (!a[i]) continue;
        uint64_t carry = 0;
        for (int j = 0; j < m; ++j) {
            const uint64_t t = (uint64_t)a[i]*b[j] + out[i+j] + carry;
            out[i+j] = t & MASK;
            carry = t >> SHIFT;
        }
        out[i+m] = (uint32_t)carry;
    }
}

static int exact_cmp(const float *q, const float *a, const float *b, size_t stride,
                     size_t d, int cosine) {
    const wide_t x = exact_sum(q, 1, a, stride, d);
    const wide_t y = exact_sum(q, 1, b, stride, d);
    if (x.sign != y.sign) return x.sign < y.sign ? -1 : 1;
    if (!x.sign) return 0;
    if (!cosine)
        return x.sign * cmp_mag(x.word, y.word, LIMBS);
    const wide_t aa = exact_sum(a, stride, a, stride, d);
    const wide_t bb = exact_sum(b, stride, b, stride, d);
    uint32_t sq[2*LIMBS], left[3*LIMBS], right[3*LIMBS];
    multiply(sq, x.word, LIMBS, x.word, LIMBS);
    multiply(left, sq, 2*LIMBS, bb.word, LIMBS);
    multiply(sq, y.word, LIMBS, y.word, LIMBS);
    multiply(right, sq, 2*LIMBS, aa.word, LIMBS);
    return x.sign * cmp_mag(left, right, 3*LIMBS);
}

#endif
