/* Optional grouped scan. Immutable index metadata is two radii and
 * one pivot per block. See README.md for the rounding allowance.
 */
#ifndef VECTORLAB_BOUNDS_H
#define VECTORLAB_BOUNDS_H

int vl_bounds(const float *base, const double *norms, size_t n, size_t d, int packed,
              size_t block, float *pivots, double *radii) {
    if (!vl_ready()) return 2;
    if (!block || block%LANES) return 3;
    state_t h={.base=base, .d=d, .stride=packed?LANES:1};
    for (size_t i=0; i<n; i+=block) {
        const size_t b=i/block, end=n-i<block?n:i+block;
        const float *p=row(&h,i);
        const double ip=norms[i] ? 1.0/norms[i] : 0;
        for (size_t j=0; j<d; ++j) pivots[b*d+j]=p[j*h.stride];
        double raw=0, unit=0;
        for (size_t r=i+1; r<end; ++r) {
            const float *x=row(&h,r);
            const double ix=norms[r] ? 1.0/norms[r] : 0;
            double a=0, z=0;
            for (size_t j=0; j<d; ++j) {
                const double u=x[j*h.stride], v=pivots[b*d+j];
                const double delta=u-v, normal=u*ix-v*ip;
                a+=delta*delta;
                z+=normal*normal;
            }
            if (a>raw) raw=a;
            if (z>unit) unit=z;
        }
        radii[2*b]=sqrt(raw);
        radii[2*b+1]=sqrt(unit);
    }
    return 0;
}

/* Visit the highest scoring pivot's block first. This only changes
 * traversal order. A skip requires a strict gap below a certified
 * lower bound for the worst selected row, preserving exact ties.
 */
static void bounded_scan(state_t *h, size_t n, size_t block, const float *pivots,
                         const double *radii, double *upper, uint64_t *skipped) {
    const size_t count=(n+block-1)/block;
    const double margin=512*DBL_EPSILON*(h->d+32) + 2*h->tolerance;
    size_t best=0;
    double highest=-INFINITY;
    for (size_t b=0; b<count; ++b) {
        const float *p=pivots+b*h->d;
        const double dot=h->fast ? row_dot32(p,h->q,h->d) : row_dot(p,h->q,h->d);
        const double norm=h->norms[b*block];
        double score=dot;
        if (h->cosine) {
            score=norm ? dot/(h->qnorm*norm) : 0;
            upper[b]=score+radii[2*b+1]+margin;
        } else {
            const double radius=radii[2*b];
            upper[b]=score+h->qnorm*(radius+margin*(radius+norm));
        }
        if (score>highest) { highest=score; best=b; }
    }
    for (size_t t=0; t<count; ++t) {
        const size_t b=t==0?best:t==best?0:t;
        const size_t i=b*block, end=n-i<block?n:i+block;
        if (h->used==h->k && upper[b]<h->heap[0].score-h->heap[0].radius) {
            *skipped+=(uint64_t)(end-i);
            continue;
        }
        scan_range(h,1,i,end);
    }
}
#endif
