#ifndef ARITHMETIC_HIGH_PRODUCT_H
#define ARITHMETIC_HIGH_PRODUCT_H
/*
 * Exact signed floor(a*b/2^drop) for initialized GMP integers.
 *
 * Return 1 after a successful projection or a trivial zero/overshift.
 * Return 0 after the ordinary GMP product and shift. Both paths write
 * the exact result. Aliases are supported via the ordinary path.
 *
 * Compile as C11 with GMP 6. Use of a nonnegative drop is part of the
 * mp_bitcnt_t interface. This algorithm has input-dependent running time.
 */
#include <gmp.h>
#include <limits.h>
#include <stdint.h>

static inline int arithmetic_mul_shift(mpz_ptr out, mpz_srcptr a,
                                       mpz_srcptr b, mp_bitcnt_t drop) {
#if GMP_NUMB_BITS == 64 && GMP_NAIL_BITS == 0 && ULONG_MAX == UINT64_MAX && SIZE_MAX == UINT64_MAX
    if (out != a && out != b && drop >= 128) {
        const size_t x = mpz_size(a), y = mpz_size(b);
        const int negative = (mpz_sgn(a) < 0) != (mpz_sgn(b) < 0);
        if (!x || !y) {
            mpz_set_ui(out, 0);
            return 1;
        }
        if (x <= LONG_MAX / 128 && y <= LONG_MAX / 128) {
            const size_t total = x + y;
            if (drop >= 64 * total) {
                mpz_set_si(out, negative ? -1 : 0);
                return 1;
            }
            /* The two guard words are measured below the requested cut. */
            const size_t k = total - drop / 64 + 2;
            const size_t u = x < k ? x : k;
            const size_t v = y < k ? y : k;
            const unsigned missing = (unsigned)(x > u) + (unsigned)(y > v);
            if (missing && u + v <= INT_MAX) {
                const size_t skip = u + v - k;
                const mp_srcptr p = mpz_limbs_read(a) + (x - u);
                const mp_srcptr q = mpz_limbs_read(b) + (y - v);
                mp_ptr z = mpz_limbs_write(out, (mp_size_t)(u + v));
                if (a == b)
                    mpn_sqr(z, p, (mp_size_t)u);
                else if (u >= v)
                    mpn_mul(z, p, (mp_size_t)u, q, (mp_size_t)v);
                else
                    mpn_mul(z, q, (mp_size_t)v, p, (mp_size_t)u);
                /*
                 * floor(|a*b| / 2^(64*(total-k))) differs from the
                 * projected integer z >> (64*skip) by 0..missing.
                 * If the two low words absorb this entire interval,
                 * every remaining high bit is fixed.
                 */
                int certain = z[skip+1] != GMP_NUMB_MASK ||
                              z[skip] <= GMP_NUMB_MASK - missing;
                if (!certain) {
                    /* A carry out of two whole guard limbs can still be
                     * absorbed by a partial guard limb. k >= 3. */
                    const mp_limb_t mask = ((mp_limb_t)1 << (drop % 64)) - 1;
                    certain = (z[skip+2] & mask) != mask;
                }
                if (!certain) {
                    /*
                     * Tighten using the strict upper endpoint. In units
                     * of the retained product A*C, floor((A+tail_a) *
                     * (C+tail_b)) is at most A*C + A + C if both tails
                     * are present, or A*C + C - 1 if only A has a tail.
                     * Modify only words which are going to be dropped.
                     * Each added prefix has skip limbs. A subtraction
                     * cannot borrow out because z[skip+1] is all ones.
                     */
                    const mp_size_t low = (mp_size_t)(skip + 2);
                    mp_limb_t carry = 0;
                    if (missing == 1) mpn_sub_1(z, z, low, 1);
                    if (x > u) carry |= mpn_add(z, z, low, q, (mp_size_t)v);
                    if (y > v) carry |= mpn_add(z, z, low, p, (mp_size_t)u);
                    certain = !carry;
                }
                size_t len = u + v;
                while (len && !z[len-1]) --len;
                mpz_limbs_finish(out, (mp_size_t)len);
                if (certain) {
                    const mp_bitcnt_t removed = 64 * (total - u - v);
                    mpz_fdiv_q_2exp(out, out, drop - removed);
                    if (negative) {
                        /* Negative floors require a correction iff some
                         * discarded bit is set. Find the exact valuation. */
                        mp_bitcnt_t tz = mpz_scan1(a, 0) + mpz_scan1(b, 0);
                        if (tz < drop) mpz_add_ui(out, out, 1);
                        mpz_neg(out, out);
                    }
                    return 1;
                }
            }
        }
    }
#endif
    mpz_mul(out, a, b);
    mpz_fdiv_q_2exp(out, out, drop);
    return 0;
}
#endif
