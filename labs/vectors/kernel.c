/* C11 implementation of a finite-binary32 top-k scan. See README.md.
 * Packed storage groups adjacent rows into 8-lane panels. Four queries
 * reuse every panel load. The scalar tails and row-major baseline share
 * the exact same comparison and selection logic.
 */
#include <fenv.h>
#include <float.h>
#include <limits.h>
#include <stdlib.h>
#include "exact.h"

enum { LANES = 8, TILE = 4 };
#include "panels.h"
_Static_assert(sizeof(float)==4 && FLT_MANT_DIG==24 && FLT_RADIX==2, "need binary32");
_Static_assert(sizeof(double)==8 && DBL_MANT_DIG==53, "need binary64");
_Static_assert(sizeof(size_t)>=8, "native kernel requires a 64-bit process");
#ifdef __FAST_MATH__
#error "Certification requires ordinary IEEE arithmetic"
#endif

int vl_ready(void) {
    volatile float tiny = 0x1p-149f;
    return fegetround()==FE_TONEAREST && (double)tiny == 0x1p-149 &&
           binary32(tiny)==1 && binary32(1.0f)==0x3f800000;
}

int vl_lanes(void) { return LANES; }

/* Every nonzero value must be in [2^-40,2^40) in magnitude. Thus even
 * a difference of two exact products is a multiple of 2^-126. */
int vl_fast(const float *a, size_t size) {
    unsigned invalid=0;
    for (size_t i=0; i<size; ++i) {
        const unsigned v=binary32(a[i])&0x7fffffffU;
        invalid |= (v!=0) & ((v>>23)-87U >= 80U);
    }
    return invalid==0;
}

static inline double row_dot(const float *a, const float *b, size_t d) {
    double v[LANES] = {0};
    size_t j = 0;
    for (; j+LANES<=d; j+=LANES)
        for (int i=0; i<LANES; ++i)
            v[i] += (double)a[j+i]*(double)b[j+i];
    double s = ((v[0]+v[1])+(v[2]+v[3])) + ((v[4]+v[5])+(v[6]+v[7]));
    for (; j<d; ++j) s += (double)a[j]*(double)b[j];
    return s;
}

/* Input is row-major. In packed mode output has ceil(n/8)*8*d cells. */
int vl_pack(const float *src, size_t n, size_t d, int packed, float *dst, double *norms) {
    if (!vl_ready()) return 2;
    for (size_t i=0; i<n; ++i) {
        const float *p = src+i*d;
        norms[i] = sqrt(row_dot(p,p,d));
        if (!isfinite(norms[i])) return 1;
    }
    if (!packed) {
        if (src!=dst) memcpy(dst,src,n*d*sizeof(float));
        return 0;
    }
    for (size_t i=0; i<n; i+=LANES) {
        const size_t lanes = n-i<LANES ? n-i : LANES;
        for (size_t j=0; j<d; ++j) {
            float *p=dst+i*d+j*LANES;
            for (size_t t=0; t<lanes; ++t) p[t]=src[(i+t)*d+j];
            for (size_t t=lanes; t<LANES; ++t) p[t]=0;
        }
    }
    return 0;
}

typedef struct {
    double score, radius;
    uint32_t id;
    int precise;
} entry_t;

typedef struct {
    const float *base, *q;
    const double *norms;
    size_t d, stride, used, k;
    int cosine;
    double qnorm, tolerance;
    entry_t *heap;
    uint64_t rechecks, refinements, filtered;
    int fast;
} state_t;

static inline const float *row(const state_t *h, size_t i) {
    if (h->stride==1) return h->base+i*h->d;
    return h->base+(i/LANES)*LANES*h->d + i%LANES;
}

static void refine(state_t *h, entry_t *x) {
    if (x->precise) return;
    const float *a=row(h,x->id);
    double sum=0;
    if (h->stride==1) {
        sum=row_dot(a,h->q,h->d);
    } else {
        double v[4]={0};
        size_t j=0;
        for (; j+4<=h->d; j+=4)
            for (int t=0; t<4; ++t)
                v[t]+=(double)a[(j+t)*LANES]*h->q[j+t];
        sum=(v[0]+v[1])+(v[2]+v[3]);
        for (; j<h->d; ++j) sum+=(double)a[j*LANES]*h->q[j];
    }
    const double scale=h->qnorm*h->norms[x->id];
    x->score=h->cosine && scale ? sum/scale : sum;
    x->radius=(64.0*DBL_EPSILON*(h->d+8))*(h->cosine && scale ? 1.0 : scale);
    x->precise=1;
}

static inline int better(state_t *h, entry_t *a, entry_t *b) {
    double delta=a->score-b->score;
    double band=a->radius+b->radius;
    if (delta< -band) return 0;
    if (delta>band) return 1;
    if (band>0) {
        if (!a->precise || !b->precise) {
            ++h->refinements;
            refine(h,a);
            refine(h,b);
            delta=a->score-b->score;
            band=a->radius+b->radius;
            if (delta< -band) return 0;
            if (delta>band) return 1;
        }
        ++h->rechecks;
        const int cmp=exact_cmp(h->q,row(h,a->id),row(h,b->id),h->stride,h->d,h->cosine);
        if (cmp) return cmp>0;
    }
    return a->id<b->id;
}

/* The root is the worst entry kept so far. */
static inline void down(state_t *h, size_t i) {
    entry_t *a=h->heap;
    entry_t x=a[i];
    for (size_t child=2*i+1; child<h->used; child=2*i+1) {
        if (child+1<h->used && better(h,&a[child],&a[child+1])) ++child;
        if (!better(h,&x,&a[child])) break;
        a[i]=a[child];
        i=child;
    }
    a[i]=x;
}

static inline void consider(state_t *h, size_t i, double dot) {
    const double scale=h->qnorm*h->norms[i];
    entry_t x={dot, h->tolerance*scale, (uint32_t)i, !h->fast};
    if (h->cosine && scale!=0) {
        x.score=dot/scale;
        x.radius=h->tolerance;
    }
    if (h->used<h->k) {
        h->heap[h->used++]=x;
        if (h->used==h->k)
            for (size_t j=h->k/2; j>0; --j) down(h,j-1);
    } else if (better(h,&x,&h->heap[0])) {
        h->heap[0]=x;
        down(h,0);
    }
}

static void finish(state_t *h, uint32_t *ids, double *scores) {
    const double qnorm=scores && h->cosine ? sqrt(display_value(exact_sum(h->q,1,h->q,1,h->d))) : 0;
    for (size_t n=h->used; n>0; --n) {
        const size_t id=h->heap[0].id;
        ids[n-1]=(uint32_t)id;
        if (scores) {
            const float *a=row(h,id);
            double s=display_value(exact_sum(a,h->stride,h->q,1,h->d));
            if (h->cosine) {
                const double norm=sqrt(display_value(exact_sum(a,h->stride,a,h->stride,h->d)));
                s=(qnorm && norm) ? s/(qnorm*norm) : 0;
                if (s>1) s=1;
                if (s< -1) s=-1;
            }
            scores[n-1]=s;
        }
        --h->used;
        if (h->used) {
            h->heap[0]=h->heap[h->used];
            down(h,0);
        }
    }
}

/* A second strict upper-bound test avoids scalar heap visits on a full
 * panel. The factor of two leaves headroom for rounding the comparisons.
 * A zero scale in a cosine query gives 0 >= 0 and keeps the panel. */
static inline int viable(const state_t *h, size_t i, const double *dot) {
    if (h->used!=h->k) return 1;
    const double low=h->heap[0].score-h->heap[0].radius;
    const double slack=2*h->tolerance;
    const double coeff=(h->cosine ? low-slack : slack)*h->qnorm;
#if VL_NEON
    uint64x2_t possible=vdupq_n_u64(0);
    for (int t=0; t<LANES; t+=2) {
        const float64x2_t norm=vld1q_f64(h->norms+i+t);
        const float64x2_t x=vld1q_f64(dot+t);
        const uint64x2_t mask=h->cosine ? vcgeq_f64(x,vmulq_n_f64(norm,coeff))
            : vcgeq_f64(vfmaq_n_f64(x,norm,coeff),vdupq_n_f64(low));
        possible=vorrq_u64(possible,mask);
    }
    return vmaxvq_u32(vreinterpretq_u32_u64(possible))!=0;
#else
    int possible=0;
    for (int t=0; t<LANES; ++t) {
        const double y=h->norms[i+t]*coeff;
        possible |= h->cosine ? dot[t]>=y : dot[t]+y>=low;
    }
    return possible;
#endif
}

static void scan_range(state_t *h, int count, size_t start, size_t n) {
    const size_t d=h->d;
    const int fast=h->fast;
    const float *base=h->base, *q=h->q;
    if (h->stride==LANES) {
        for (size_t i=start; i<n; i+=LANES) {
            double sums[TILE][LANES];
            if (fast) {
                if (count==TILE) panel32(base+i*d,q,d,TILE,sums);
                else panel32(base+i*d,q,d,1,sums);
            } else {
                if (count==TILE) panel64(base+i*d,q,d,TILE,sums);
                else panel64(base+i*d,q,d,1,sums);
            }
            const size_t limit=n-i<LANES?n-i:LANES;
            for (int t=0; t<count; ++t) {
                if (limit==LANES && !viable(&h[t],i,sums[t])) {
                    h[t].filtered+=LANES;
                    continue;
                }
                for (size_t j=0; j<limit; ++j) consider(&h[t],i+j,sums[t][j]);
            }
        }
    } else {
        for (size_t i=start; i<n; ++i)
            for (int t=0; t<count; ++t)
                consider(&h[t],i,fast ? row_dot32(base+i*d,q+t*d,d)
                                      : row_dot(base+i*d,q+t*d,d));
    }
}

#include "bounds.h"

/* k<=n and all dimensions have already been checked by the binding. */
int vl_search(const float *base, const double *norms, size_t n, size_t d, int flags,
              const float *queries, size_t m, size_t k, int cosine,
              uint32_t *ids, double *scores, uint64_t *counters,
              size_t block, const float *pivots, const double *radii) {
    if (!vl_ready()) return 2;
    if (!d || d>UINT32_MAX || n>UINT32_MAX || k>n || block%LANES) return 3;
    const int packed=flags&1;
    counters[0]=counters[1]=counters[2]=counters[3]=counters[4]=0;
    const size_t width=block ? 1 : m<TILE ? m : TILE;
    entry_t *work=k && m ? malloc(width*k*sizeof(*work)) : NULL;
    if (k && m && !work) return 4;
    double *upper=k && block ? malloc(((n+block-1)/block)*sizeof(double)) : NULL;
    if (k && block && !upper) { free(work); return 4; }
    for (size_t b=0; b<m; ) {
        const int count = !block && m-b>=TILE ? TILE : 1;
        state_t h[TILE];
        const float *q=queries+b*d;
        const int fast=(flags&2) && d<=4096 && vl_fast(q,(size_t)count*d);
        if (fast) counters[2]+=(uint64_t)count;
        for (int t=0; t<count; ++t) {
            const float *v=q+t*d;
            const double norm=sqrt(row_dot(v,v,d));
            if (!isfinite(norm)) { free(upper); free(work); return 1; }
            h[t]=(state_t){base,v,norms,d,packed?LANES:1,0,k,cosine,norm,
                          (fast ? FLT_EPSILON : 64.0*DBL_EPSILON)*((double)d+8),
                          k?work+t*k:NULL,0,0,0,fast};
        }
        if (k && count==1 && !h[0].qnorm) {
            for (size_t j=0; j<k; ++j) {
                ids[b*k+j]=(uint32_t)j;
                if (scores) scores[b*k+j]=0;
            }
            ++b;
            continue;
        }
        if (k) {
            if (block) bounded_scan(h,n,block,pivots,radii,upper,&counters[3]);
            else scan_range(h,count,0,n);
        }
        if (k) for (int t=0; t<count; ++t) {
            finish(&h[t],ids+(b+t)*k,scores?scores+(b+t)*k:NULL);
            counters[0]+=h[t].rechecks;
            counters[1]+=h[t].refinements;
            counters[4]+=h[t].filtered;
        }
        b+=(size_t)count;
    }
    free(upper);
    free(work);
    return 0;
}
