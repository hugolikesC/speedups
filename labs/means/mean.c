/*
 * Integer AGM engine. Each invocation advances a pair of normalized
 * fixed-point operands and returns a new pair in the same byte format.
 * The controller validates identities and commits resumable checkpoints.
 */
#define _DEFAULT_SOURCE
#define _DARWIN_C_SOURCE
#include <assert.h>
#include <errno.h>
#include <gmp.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <time.h>
#include "upper.h"

#if defined(NDEBUG) || GMP_NUMB_BITS != 64 || GMP_NAIL_BITS != 0 || ULONG_MAX < UINT64_MAX
#error Requires assertions, 64-bit GMP limbs without nails, and 64-bit unsigned long
#endif
_Static_assert(sizeof(mp_limb_t)==8, "Expected 64-bit limbs");

/* Account for all digit arrays, including temporary GMP heap allocations.
   The process high-water mark is reported separately. */
static size_t live,peak,limit;
static const size_t cutoff=256*1024;
static _Noreturn void die(const char *why) {
    fprintf(stderr,"mean: %s\n",why);
    exit(2);
}
static void *guard_alloc(size_t n) {
    if (!n || n>limit-live) {
        fprintf(stderr,"mean: memory limit (%zu + %zu > %zu bytes)\n",live,n,limit);
        exit(75);
    }
    void *p=n<cutoff ? malloc(n) :
        mmap(NULL,n,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON,-1,0);
    if (!p || p==MAP_FAILED) die("allocation failed");
    live+=n;
    if (peak<live) peak=live;
    return p;
}
static void guard_free(void *p,size_t n) {
    if (!p) return;
    if (n<cutoff) free(p);
    else if (munmap(p,n)) die("cannot return allocated pages");
    assert(live>=n);
    live-=n;
}
static void *guard_realloc(void *p,size_t m,size_t n) {
    void *q=guard_alloc(n);
    if (p) {
        memcpy(q,p,m<n?m:n);
        guard_free(p,m);
    }
    return q;
}
static double now(void) {
    return (double)clock()/CLOCKS_PER_SEC;
}
static long resident_peak(void) {
    struct rusage u;
    if (getrusage(RUSAGE_SELF,&u)) return -1;
#if defined(__APPLE__)
    return u.ru_maxrss;
#elif defined(__linux__)
    return 1024*u.ru_maxrss;
#else
    return -1;
#endif
}
static mp_ptr vec(long n) {
    assert(n>0);
    return (mp_ptr)guard_alloc(8*n);
}
static void drop(mp_ptr v,long n) {guard_free(v,8*n);}
static void view(mpz_t y,mp_srcptr x,long n) {
    while(n>0&&!x[n-1])--n;
    mpz_roinit_n(y,x,n);
}
static void store_vec(mp_ptr p,long n,const mpz_t a) {
    long m=mpz_size(a);
    assert(mpz_sgn(a)>=0&&m<=n);
    if(m)mpn_copyi(p,mpz_limbs_read(a),m);
    if(m<n)mpn_zero(p+m,n-m);
}

/* Input P <= Z/S < P+10, B=2^(64k), S=B^2, 2^(-81) S^2 <= Z < S^2.
 * Consume P. The low two divisions in the final correction use the
 * leading half of the denominator. The omitted term is bounded in
 * PROOF.md. No floating point arithmetic affects the answer. */
static mp_ptr root_of_top(mp_ptr P,long k) {
    long l=k/2;
    assert(2*l==k);
    mpz_t A,H1,x,r,y,h0,w,sq;
    mpz_inits(x,r,y,h0,w,sq,NULL);
    view(A,P+2*l,2*l);view(H1,P+l,l);
    mpz_sqrtrem(x,r,A);
    assert(mpz_sizeinbase(x,2)>=64UL*l-40);
    /* Remainder for the first exact correction, with W=2^(64l). */
    mpz_mul_2exp(x,x,1);
    mpz_mul_2exp(r,r,64*l);mpz_add(r,r,H1);
    mpz_t u;view(u,P,l);mpz_set(h0,u);
    drop(P,2*k);
    mpz_tdiv_qr(w,y,r,x);mpz_clear(r);
    unsigned long reduction=1UL<<42;
    if(mpz_cmp_ui(w,reduction)<0)reduction=mpz_get_ui(w);
    mpz_sub_ui(w,w,reduction);
    mpz_addmul_ui(y,x,reduction);
    mpz_mul_2exp(y,y,64*l);mpz_add(y,y,h0);mpz_clear(h0);
    mpz_mul(sq,w,w);mpz_sub(y,y,sq);mpz_clear(sq);
    assert(mpz_sgn(y)>=0);
    /* x now becomes 2s, where s approximates sqrt(P)
       from below, so y = P-s^2. */
    mpz_mul_2exp(x,x,64*l);
    mpz_addmul_ui(x,w,2);mpz_clear(w);
    assert(mpz_sizeinbase(x,2)>=64UL*k-40);
    /* x=d1 W+d0. Correct the leading quotient q1 before estimating
       the final quotient digit q0. The latter may have either sign. */
    mpz_t d1,d0,q1,q0,t;
    mpz_inits(q1,q0,t,NULL);
    view(d1,mpz_limbs_read(x)+l,mpz_size(x)-l);
    view(d0,mpz_limbs_read(x),l);
    assert(mpz_sizeinbase(d1,2)>=64UL*l-40);
    mpz_tdiv_qr(q1,t,y,d1);mpz_clear(y);
    assert(mpz_sizeinbase(q1,2)<=64UL*l+46);
    mpz_mul_2exp(t,t,64*l);
    mpz_submul(t,q1,d0);
    assert(mpz_sizeinbase(t,2)<=64UL*k+47);
    mpz_t rem;mpz_init(rem);
    mpz_tdiv_qr(q0,rem,t,d1);mpz_clears(rem,t,NULL);
    mpz_mul_2exp(x,x,64*k-1);
    mpz_mul_2exp(q1,q1,64*l);
    mpz_add(x,x,q1);mpz_clear(q1);
    mpz_add(x,x,q0);mpz_clear(q0);
    mp_ptr g=vec(2*k);
    if(mpz_size(x)>(size_t)(2*k)) {
        /* Saturation cannot increase the error, since Z <= (B^2-1)^2. */
        for(long i=0;i<2*k;i++)g[i]=~(mp_limb_t)0;
    } else store_vec(g,2*k,x);
    mpz_clear(x);
    return g;
}

static void arithmetic(mp_ptr a,mp_ptr b,long n,long e) {
    assert(e>=0);
    long shift=e/64;
    if(shift>=n)mpn_zero(b,n);
    else {
        if(e%64)mpn_rshift(b,b+shift,n-shift,e%64);
        else if(shift)mpn_copyi(b,b+shift,n-shift);
        if(shift)mpn_zero(b+n-shift,shift);
    }
    mp_limb_t carry=mpn_add_n(a,a,b,n);
    mpn_rshift(a,a,n,1);
    a[n-1]|=carry<<63;
}

enum method {NINE,TEN,FULL,VERIFY};
static double products, roots;
static int close_pair(mp_srcptr a,mp_srcptr b,long n) {
    mp_ptr diff=vec(n);
    if (mpn_cmp(a,b,n)>=0) mpn_sub_n(diff,a,b,n);
    else mpn_sub_n(diff,b,a,n);
    int done=mpn_zero_p(diff+3,n-3);
    drop(diff,n);
    return done;
}

/* Exact product used only in FULL and VERIFY. */
static void product(mpz_t x,mp_srcptr a,mp_srcptr b,long n,long shift) {
    mpz_t u,v;
    view(u,a,n);
    view(v,b,n);
    mpz_mul(x,u,v);
    if (shift&1) mpz_fdiv_q_2exp(x,x,1);
}

static mp_ptr advance(mp_ptr a,mp_ptr b,long n,long *shift,enum method mode) {
    const long l=n/4,e=*shift;
    assert(n==4*l && e>=0);
    mpz_t exact;
    mpz_init(exact);
    double start=now();
    mp_ptr p=NULL;
    if (mode==FULL || mode==VERIFY) product(exact,a,b,n,e);
    if (mode!=FULL) {
        p=vec(n);
        mp_ptr z=vec(2*l);
        if (mode==TEN) upper10(p,z,a,b,l);
        else upper9(p,z,a,b,l);
        if (mode==VERIFY) {
            mp_ptr slow=vec(n);
            upper10(slow,z,a,b,l);
            assert(mpn_cmp(slow,p,n)==0);
            drop(slow,n);
        }
        drop(z,2*l);
        /* Incorporate one odd shift bit before taking the root. */
        if (e&1) mpn_rshift(p,p,n,1);
        if (mode==VERIFY) {
            mpz_t approx,delta;
            view(approx,p,n);
            mpz_init(delta);
            mpz_fdiv_q_2exp(delta,exact,64*n);
            mpz_sub(delta,delta,approx);
            assert(mpz_sgn(delta)>=0 && mpz_cmp_ui(delta,10)<0);
            mpz_clear(delta);
        }
    }
    products+=now()-start;
    arithmetic(a,b,n,e);
    drop(b,n);
    start=now();
    mp_ptr g;
    if (mode==FULL) {
        mpz_t x;
        mpz_init(x);
        mpz_sqrt(x,exact);
        g=vec(n);
        store_vec(g,n,x);
        mpz_clear(x);
    } else {
        g=root_of_top(p,n/2);
        if (mode==VERIFY) {
            mpz_t approx,err;
            view(approx,g,n);
            mpz_init(err);
            mpz_sqrt(err,exact);
            mpz_sub(err,err,approx);
            assert(mpz_sizeinbase(err,2)<=134);
            mpz_clear(err);
        }
    }
    mpz_clear(exact);
    *shift=e/2;
    if (*shift==1) {
        mpn_rshift(g,g,n,1);
        *shift=0;
    }
    roots+=now()-start;
    return g;
}

/* Fixed-width little-endian bytes, independent of host byte order. */
static void swap_if_big(mp_ptr v,long n) {
    uint16_t one=1;
    if (*(const unsigned char *)&one) return;
    for (long i=0;i<n;i++) {
        mp_limb_t x=v[i],y=0;
        for (int j=0;j<8;j++) {
            y=(y<<8)|(x&255);
            x>>=8;
        }
        v[i]=y;
    }
}
static void read_pair(const char *path,mp_ptr a,mp_ptr b,long n) {
    FILE *f=fopen(path,"rb");
    if (!f) die("cannot open input");
    if (fread(a,8,n,f)!=(size_t)n || fread(b,8,n,f)!=(size_t)n ||
        fgetc(f)!=EOF || ferror(f) || fclose(f)) die("invalid input length or read failure");
    swap_if_big(a,n);
    swap_if_big(b,n);
}
static void write_pair(const char *path,mp_ptr a,mp_ptr b,long n) {
    swap_if_big(a,n);
    swap_if_big(b,n);
    FILE *f=fopen(path,"wb");
    if (!f) die("cannot open output");
    if (fwrite(a,8,n,f)!=(size_t)n || fwrite(b,8,n,f)!=(size_t)n ||
        fclose(f)) die("incomplete output");
}
static long positive(const char *text,long minimum,long maximum) {
    char *end;
    errno=0;
    long v=strtol(text,&end,10);
    if (errno || *text==0 || *end || v<minimum || v>maximum)
        die("numeric parameter out of range");
    return v;
}
int main(int argc,char **argv) {
    if (argc!=9)
        die("usage: mean 9|10|full|verify BITS SHIFT START STOP LIMIT_BYTES INPUT OUTPUT");
    enum method mode;
    if (!strcmp(argv[1],"9")) mode=NINE;
    else if (!strcmp(argv[1],"10")) mode=TEN;
    else if (!strcmp(argv[1],"full")) mode=FULL;
    else if (!strcmp(argv[1],"verify")) mode=VERIFY;
    else die("unknown method");
    long bits=positive(argv[2],2048,1L<<30);
    if (bits%256) die("BITS must be a multiple of 256");
    long e=positive(argv[3],0,1L<<30);
    long start=positive(argv[4],0,160);
    long stop=positive(argv[5],start,160);
    limit=(size_t)positive(argv[6],1,LONG_MAX);
    if (!strcmp(argv[7],argv[8])) die("input and output must be distinct");
    mp_set_memory_functions(guard_alloc,guard_realloc,guard_free);
    long n=bits/64;
    mp_ptr a=vec(n),b=vec(n);
    read_pair(argv[7],a,b,n);
    if (!start && (a[n-1]<(1UL<<63) || b[n-1]<(1UL<<63)))
        die("initial mantissas must be in [1/2, 1)");
    long i=start;
    int done=0;
    double begin=now();
    for (;;) {
        if (a[n-1]<(1UL<<24) || b[n-1]<(1UL<<24))
            die("operand below the guarded domain");
        done=(!e && close_pair(a,b,n));
        if (done || i==stop) break;
        b=advance(a,b,n,&e,mode);
        ++i;
    }
    double elapsed=now()-begin;
    if (i==160 && !done) die("mean has not converged");
    write_pair(argv[8],a,b,n);
    drop(a,n);
    drop(b,n);
    assert(!live);
    printf("{\"method\":\"%s\",\"bits\":%ld,\"shift\":%ld,\"start\":%ld,"
           "\"round\":%ld,\"converged\":%s,\"tracked_bytes\":%zu,"
           "\"cpu_s\":%.9f,\"product_s\":%.9f,\"root_s\":%.9f,"
           "\"rss_bytes\":%ld,\"gmp\":\"%s\"}\n",
           argv[1],bits,e,start,i,done?"true":"false",peak,
           elapsed,products,roots,resident_peak(),gmp_version);
    return 0;
}
