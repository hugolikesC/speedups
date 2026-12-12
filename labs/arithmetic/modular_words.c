/*
 * Optional exact distance summary for unsigned little-endian operands.
 * C11 with unsigned 128-bit arithmetic. No big-integer library is needed.
 *
 * B=2^64, h=ceil(bits/64), Y'=Y << (64h-bits). Scale the product by
 * B^-(h-2), reducing modulo B^2. For limb indices i+j=h-1 retain the low
 * half of x_i*y'_j shifted up by 64. For h-2 retain the whole product. For
 * h-3 retain its high half. Terms at h and above vanish modulo B^2.
 *
 * The discarded fractional parts from h-3 sum to less than h. The other
 * omitted terms sum to at most h*(B-1)^2*sum_{j>=2} B^-j < h. Thus the
 * accumulator gives the scaled residue with error in [0,2h) modulo B^2.
 * The output is set only when the whole enclosure selects one branch of
 * the distance function, one bit length, and one leading word.
 *
 * Return 1 for a certified triple (length, high, low), 0 to request the
 * exact fallback in modular.py, or -1 for malformed argument lengths.
 * Inputs and the output buffer are distinct. Signed inputs are represented
 * by magnitudes since the distance is unchanged under negation.
 */
#include <limits.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#if CHAR_BIT != 8 || !defined(__SIZEOF_INT128__) || __SIZEOF_INT128__ != 16
#error Eight-bit bytes and an unsigned 128-bit integer type are required
#endif

typedef __uint128_t wide;

static uint64_t load_limb(const unsigned char *a, size_t bytes, int64_t j) {
    if (j < 0)
        return 0;
    uint64_t offset = (uint64_t)j * 8;
    if (offset >= bytes)
        return 0;
    size_t count = bytes - (size_t)offset;
    uint64_t value = 0;
#if defined(__BYTE_ORDER__) && defined(__ORDER_LITTLE_ENDIAN__) &&                             \
    __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
    if (count >= 8)
        memcpy(&value, a + offset, 8);
    else
        memcpy(&value, a + offset, count);
#else
    for (size_t i = 0; i < count && i < 8; ++i)
        value |= (uint64_t)a[offset + i] << (8 * i);
#endif
    return value;
}

static uint64_t shifted(const unsigned char *y, size_t bytes, int64_t j, unsigned k) {
    uint64_t main = load_limb(y, bytes, j);
    if (k == 0)
        return main;
    return (main << k) | (load_limb(y, bytes, j - 1) >> (64 - k));
}

static int length(wide x) {
    int n = 0;
    while (x) {
        x >>= 1;
        ++n;
    }
    return n;
}

int modular_words(const unsigned char *x, size_t nx, const unsigned char *y, size_t ny,
                  uint64_t bits, uint64_t *result) {
    if (!x || !y || !result || bits > INT64_MAX || nx > (bits + 7) / 8 || ny > (bits + 7) / 8)
        return -1;
    if (bits < 128 || !nx || !ny)
        return 0;
    /* bits <= INT64_MAX gives h <= 2^57 and byte offsets < 2^60.
     * The largest h*64 may equal 2^63, so form it as unsigned. */
    const int64_t h = (int64_t)((bits + 63) / 64);
    const unsigned k = (unsigned)((uint64_t)h * 64 - bits);
    uint64_t upper = shifted(y, ny, h - 1, k);
    uint64_t center = shifted(y, ny, h - 2, k);
    wide sum = 0;
    for (int64_t i = 0; i < h && (uint64_t)i * 8 < nx; ++i) {
        uint64_t u = load_limb(x, nx, i);
        uint64_t lower = shifted(y, ny, h - 3 - i, k);
        /* Unsigned wraparound implements reduction modulo 2^128. */
        sum += ((wide)u * upper) << 64;
        sum += (wide)u * center;
        sum += ((wide)u * lower) >> 64;
        upper = center;
        center = lower;
    }
    const wide half = (wide)1 << 127;
    const wide err = (wide)2 * (uint64_t)h;
    const int reflect = sum >= half;
    const wide d = reflect ? -sum : sum;
    if (d <= err || d >= half - err)
        return 0;
    /* A symmetric enclosure is sufficient on either branch. */
    wide lo = d - err, hi = d + err;
    int n = length(lo);
    if (n < 64 || n != length(hi) || (lo >> (n - 64)) != (hi >> (n - 64)))
        return 0;
    uint64_t low = load_limb(x, nx, 0) * load_limb(y, ny, 0);
    result[0] = bits - 128 + (uint64_t)n;
    result[1] = (uint64_t)(lo >> (n - 64));
    result[2] = reflect ? -low : low;
    return 1;
}
