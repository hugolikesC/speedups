/* C11 test and timing fixture for high_product.h. */
#include "high_product.h"
#include <stddef.h>
#include <time.h>

static void direct(mpz_t result, const mpz_t a, const mpz_t b, mp_bitcnt_t drop) {
    mpz_mul(result, a, b);
    mpz_fdiv_q_2exp(result, result, drop);
}

static int compare(const mpz_t a, const mpz_t b, mp_bitcnt_t drop,
                   unsigned long *stats, int alias) {
    mpz_t want, got;
    mpz_inits(want, got, NULL);
    int shortcut;
    direct(want, a, b, drop);
    if (alias == 1) {
        mpz_set(got, a);
        shortcut = arithmetic_mul_shift(got, got, b, drop);
    } else if (alias == 2) {
        mpz_set(got, b);
        shortcut = arithmetic_mul_shift(got, a, got, drop);
    } else {
        shortcut = arithmetic_mul_shift(got, a, b, drop);
    }
    ++stats[0];
    ++stats[1 + shortcut];
    int ok = mpz_cmp(got, want) == 0;
    mpz_clears(got, want, NULL);
    return ok;
}

int arithmetic_check(unsigned long *stats) {
    mpz_t a, b;
    mpz_inits(a,b,NULL);
    gmp_randstate_t state;
    gmp_randinit_default(state);
    gmp_randseed_ui(state,719);
    int ok = 1;
    for (unsigned long i=0; ok && i<4096; ++i) {
        unsigned long n=1+(i*241)%5201, m=1+(i*673)%6131;
        mpz_urandomb(a,state,n);
        mpz_urandomb(b,state,m);
        if (i & 1) mpz_neg(a,a);
        if (i & 2) mpz_neg(b,b);
        unsigned long cut = (i*1129)%(m+n+40);
        ok = compare(a,b,cut,stats,0) && compare(b,a,cut,stats,0);
        if (i%4==0) ok = ok && compare(a,a,cut,stats,0);
        if (i%9==0) ok = ok && compare(a,b,cut,stats,1+(i&1));
    }
    for (unsigned long n=384; ok && n<=8192; n+=64) {
        mpz_set_ui(a,0);
        mpz_setbit(a,n);
        mpz_neg(b,a);
        for (long d=-2; ok && d<=2; ++d)
            ok = compare(a,b,2*n+d,stats,0);
        mpz_sub_ui(a,a,1);
        unsigned long fallback = stats[1];
        /* Retained high projection U^k - 2 cannot absorb a carry of 2. */
        ok = ok && compare(a,a,2*n-128,stats,0);
        if (stats[1] != fallback+1) ok = 0;
        mpz_set_ui(b,0);
        ok = ok && compare(a,b,128,stats,0);
        mpz_set_si(b,-1);
        ok = ok && compare(a,b,n-129,stats,0);
        mpz_setbit(a,n+1);
        mpz_neg(a,a);
        ok = ok && compare(a,b,ULONG_MAX,stats,0);
    }
    mpz_clears(a,b,NULL);
    gmp_randclear(state);
    return ok;
}

#define INPUTS 4
typedef struct {
    mpz_t a[INPUTS], b[INPUTS], answer;
    unsigned long drop;
} Fixture;

static volatile unsigned long unused_result;

static double sample(Fixture *f, int method, unsigned long loops) {
    clock_t start=clock();
    for (unsigned long r=0; r<loops; ++r) {
        for (int i=0; i<INPUTS; ++i) {
            if (method)
                arithmetic_mul_shift(f->answer,f->a[i],f->b[i],f->drop);
            else
                direct(f->answer,f->a[i],f->b[i],f->drop);
        }
    }
    clock_t end=clock();
    unused_result = mpz_get_ui(f->answer);
    return (double)(end-start)/CLOCKS_PER_SEC;
}

const char *arithmetic_gmp_version(void) {
    return gmp_version;
}

int arithmetic_bench(unsigned long bits, unsigned long keep, int edge,
                     int trials, double *times, unsigned long *meta) {
    if (bits < 384 || bits > 1048576 || !keep || keep>=2*bits ||
        trials<1 || trials>15) return 0;
    Fixture f;
    f.drop=2*bits-keep;
    gmp_randstate_t state;
    gmp_randinit_default(state);
    gmp_randseed_ui(state,307);
    mpz_init(f.answer);
    unsigned long stats[3]={0};
    int ok=1;
    for (int i=0;i<INPUTS;++i) {
        mpz_inits(f.a[i],f.b[i],NULL);
        if (edge) {
            mpz_setbit(f.a[i],bits);
            mpz_setbit(f.b[i],bits);
            mpz_sub_ui(f.a[i],f.a[i],1+i);
            mpz_sub_ui(f.b[i],f.b[i],3+i);
        } else {
            mpz_urandomb(f.a[i],state,bits);
            mpz_urandomb(f.b[i],state,bits);
            mpz_setbit(f.a[i],bits-1);
            mpz_setbit(f.b[i],bits-1);
        }
        if (!compare(f.a[i],f.b[i],f.drop,stats,0)) ok=0;
    }
    meta[0]=stats[2];
    unsigned long reps[2]={1,1};
    for (int m=0;m<2;++m) {
        for (;;) {
            double t=sample(&f,m,reps[m]);
            if (t>=0.0005 || reps[m]>=16384) break;
            reps[m]*=2;
        }
        meta[m+1]=reps[m]*INPUTS;
    }
    for (int j=0;j<trials;++j) {
        for (int t=0;t<2;++t) {
            int m=(j+t)&1;
            times[2*j+m]=sample(&f,m,reps[m])*1e9/(reps[m]*INPUTS);
        }
    }
    for (int i=0;i<INPUTS;++i) mpz_clears(f.a[i],f.b[i],NULL);
    mpz_clear(f.answer);
    gmp_randclear(state);
    return ok;
}
