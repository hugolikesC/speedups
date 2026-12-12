/* Four-digit upper products. The difference identity and storage schedule
   of the nine-product path are due to Team J. Both methods keep the same
   four separate truncations. See PROOF.md for the common error bound. */
#ifndef MEANS_UPPER_H
#define MEANS_UPPER_H
#include <gmp.h>

/* p[4*l] accumulates the result modulo W^4. z[2*l] is temporary.
   p,z,a,b are disjoint and W = 2^(64*l). */
static void add_product(mp_ptr p, mp_srcptr z, long l, long degree) {
    if (degree == 3) {
        (void)mpn_add(p, p, 4*l, z+l, l);
    } else {
        long at = (degree-4)*l;
        (void)mpn_add(p+at, p+at, 4*l-at, z, 2*l);
    }
}

static void upper10(mp_ptr p, mp_ptr z, mp_srcptr a, mp_srcptr b, long l) {
    mpn_zero(p, 4*l);
    for (long i=0; i<4; ++i) {
        for (long j=3-i; j<4; ++j) {
            mpn_mul_n(z, a+i*l, b+j*l, l);
            add_product(p, z, l, i+j);
        }
    }
}

/* Store the magnitude and return whether the difference was negative. */
static int magnitude(mp_ptr d, mp_srcptr x, mp_srcptr y, long l) {
    if (mpn_cmp(x,y,l)<0) {
        mpn_sub_n(d,y,x,l);
        return 1;
    }
    mpn_sub_n(d,x,y,l);
    return 0;
}

static void upper9(mp_ptr p, mp_ptr z, mp_srcptr a, mp_srcptr b, long l) {
    /* Use the still-empty result for temporary differences. */
    int sa = magnitude(p,   a+3*l, a+2*l, l);
    int sb = magnitude(p+l, b+3*l, b+2*l, l);
    mpn_mul_n(z,p,p+l,l);
    mpn_zero(p,4*l);
    if (sa == sb) (void)mpn_sub(p+l,p+l,3*l,z,2*l);
    else add_product(p,z,l,5);

    /* Reuse diagonal products in the missing degree-five coefficient. */
    for (long i=2; i<=3; ++i) {
        mpn_mul_n(z,a+i*l,b+i*l,l);
        add_product(p,z,l,2*i);
        add_product(p,z,l,5);
    }
    /* Other degree-four terms. */
    for (long i=1; i<=3; i+=2) {
        mpn_mul_n(z,a+i*l,b+(4-i)*l,l);
        add_product(p,z,l,4);
    }
    /* The four separate floors at degree three. */
    for (long i=0; i<4; ++i) {
        mpn_mul_n(z,a+i*l,b+(3-i)*l,l);
        add_product(p,z,l,3);
    }
}
#endif
