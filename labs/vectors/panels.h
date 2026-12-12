/* Eight rows by one or four queries. Only independent lanes are
 * vectorized. No reduction is allowed to skip error certification. */
#ifndef VECTORLAB_PANELS_H
#define VECTORLAB_PANELS_H

#if defined(__aarch64__) && defined(__ARM_NEON)
#include <arm_neon.h>
#define VL_NEON 1
#else
#define VL_NEON 0
#endif

#if defined(__GNUC__) || defined(__clang__)
#define VL_INLINE static inline __attribute__((always_inline))
#else
#define VL_INLINE static inline
#endif

int vl_neon(void) { return VL_NEON; }

/* A conventional SIMD row-major baseline using the same filter. */
VL_INLINE double row_dot32(const float *a, const float *b, size_t d) {
    size_t j=0;
#if VL_NEON
    float32x4_t s0=vdupq_n_f32(0), s1=s0, s2=s0, s3=s0;
    for (; j+16<=d; j+=16) {
        s0=vfmaq_f32(s0,vld1q_f32(a+j),vld1q_f32(b+j));
        s1=vfmaq_f32(s1,vld1q_f32(a+j+4),vld1q_f32(b+j+4));
        s2=vfmaq_f32(s2,vld1q_f32(a+j+8),vld1q_f32(b+j+8));
        s3=vfmaq_f32(s3,vld1q_f32(a+j+12),vld1q_f32(b+j+12));
    }
    float sum=vaddvq_f32(vaddq_f32(vaddq_f32(s0,s1),vaddq_f32(s2,s3)));
#else
    float lane[16]={0};
    for (; j+16<=d; j+=16)
        for (int t=0; t<16; ++t) lane[t]+=a[j+t]*b[j+t];
    for (int w=8; w; w>>=1)
        for (int t=0; t<w; ++t) lane[t]+=lane[t+w];
    float sum=lane[0];
#endif
    for (; j<d; ++j) sum+=a[j]*b[j];
    return sum;
}

/* The caller checks the exponent range of every nonzero coordinate.
 * Four independent partial sums shorten the chain for a single query. */
VL_INLINE void panel32(const float *restrict a, const float *restrict q, size_t d,
                       int count, double out[TILE][LANES]) {
#if VL_NEON
    float32x4_t x[TILE][2];
    for (int i=0; i<TILE; ++i) x[i][0]=x[i][1]=vdupq_n_f32(0);
    if (count==1) {
        size_t j=0;
        for (; j+4<=d; j+=4) {
            for (int r=0; r<4; ++r) {
                const float *p=a+LANES*(j+r);
                x[r][0]=vfmaq_n_f32(x[r][0],vld1q_f32(p),q[j+r]);
                x[r][1]=vfmaq_n_f32(x[r][1],vld1q_f32(p+4),q[j+r]);
            }
        }
        for (; j<d; ++j) {
            const float *p=a+LANES*j;
            x[0][0]=vfmaq_n_f32(x[0][0],vld1q_f32(p),q[j]);
            x[0][1]=vfmaq_n_f32(x[0][1],vld1q_f32(p+4),q[j]);
        }
        for (int i=0; i<2; ++i)
            x[0][i]=vaddq_f32(vaddq_f32(x[0][i],x[1][i]),vaddq_f32(x[2][i],x[3][i]));
    } else {
        for (size_t j=0; j<d; ++j) {
            const float32x4_t u=vld1q_f32(a+LANES*j);
            const float32x4_t v=vld1q_f32(a+LANES*j+4);
            for (int r=0; r<TILE; ++r) {
                const float y=q[r*d+j];
                x[r][0]=vfmaq_n_f32(x[r][0],u,y);
                x[r][1]=vfmaq_n_f32(x[r][1],v,y);
            }
        }
    }
    for (int r=0; r<count; ++r) {
        for (int i=0; i<2; ++i) {
            vst1q_f64(out[r]+i*4,vcvt_f64_f32(vget_low_f32(x[r][i])));
            vst1q_f64(out[r]+i*4+2,vcvt_f64_f32(vget_high_f32(x[r][i])));
        }
    }
#else
    float acc[TILE][LANES]={{0}};
    for (size_t j=0; j<d; ++j)
        for (int r=0; r<count; ++r)
            for (int i=0; i<LANES; ++i) acc[r][i]+=a[j*LANES+i]*q[r*d+j];
    for (int r=0; r<count; ++r)
        for (int i=0; i<LANES; ++i) out[r][i]=acc[r][i];
#endif
}

VL_INLINE void panel64(const float *restrict a, const float *restrict q, size_t d,
                       int count, double out[TILE][LANES]) {
    for (int r=0; r<count; ++r)
        for (int i=0; i<LANES; ++i) out[r][i]=0;
    for (size_t j=0; j<d; ++j)
        for (int r=0; r<count; ++r)
            for (int i=0; i<LANES; ++i)
                out[r][i]+=(double)a[j*LANES+i]*(double)q[r*d+j];
}

#endif
