#include "topk.h"

/* Build the baseline variants from the same source, changing only the
   dot kernel and compiler vectorization flags. */
#ifndef I8_NAME
#define I8_NAME i8_topk
#endif
#if !defined(I8_PORTABLE) && defined(__aarch64__) && defined(__ARM_FEATURE_DOTPROD)
#include <arm_neon.h>
#define I8_DOT 1
#else
#define I8_DOT 0
#endif

#ifndef I8_PORTABLE
const char *i8_backend(void) {
    return I8_DOT ? "arm64-sdot" : "portable";
}
#endif

static inline int64_t dot(const int8_t *x, const int8_t *y, size_t d) {
    int64_t sum = 0;
#if I8_DOT
    /* Each lane receives at most 2^16 terms (max absolute value 2^14)
       per chunk, including the reduction of the four independent sums. */
    while (d >= 16) {
        const size_t chunk = d < 262144 ? (d & ~(size_t)15) : 262144;
        int32x4_t a = vdupq_n_s32(0), b = a, c = a, f = a;
        size_t i = 0;
        for (; i + 64 <= chunk; i += 64) {
            a = vdotq_s32(a, vld1q_s8(x+i), vld1q_s8(y+i));
            b = vdotq_s32(b, vld1q_s8(x+i+16), vld1q_s8(y+i+16));
            c = vdotq_s32(c, vld1q_s8(x+i+32), vld1q_s8(y+i+32));
            f = vdotq_s32(f, vld1q_s8(x+i+48), vld1q_s8(y+i+48));
        }
        for (; i < chunk; i += 16)
            a = vdotq_s32(a, vld1q_s8(x+i), vld1q_s8(y+i));
        sum += vaddlvq_s32(vaddq_s32(vaddq_s32(a,b), vaddq_s32(c,f)));
        x += chunk;
        y += chunk;
        d -= chunk;
    }
#endif
    while (d) {
        /* At most 2^30 absolute total per portable chunk. */
        const size_t chunk = d < 65536 ? d : 65536;
        int32_t part = 0;
        for (size_t i = 0; i < chunk; ++i)
            part += (int32_t)x[i] * (int32_t)y[i];
        sum += part;
        x += chunk;
        y += chunk;
        d -= chunk;
    }
    return sum;
}

#if I8_DOT
static inline int8x16_t tail_mask(size_t count) {
    const uint8x16_t lanes = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};
    return vreinterpretq_s8_u8(vcgeq_u8(lanes, vdupq_n_u8((uint8_t)(16-count))));
}

/* For four adjacent rows the same query vector can feed four SDOTs.
   Four adjacent queries can likewise share a single row.
   The last unaligned chunk is loaded from inside each row. Masked query
   lanes discard the overlap. 16 <= d <= 2^18. */
static inline void dot4(const int8_t *x, const int8_t *y, size_t d, int64_t *scores) {
    const int8_t *x1 = x+d, *x2 = x1+d, *x3 = x2+d;
    int32x4_t a = vdupq_n_s32(0), b = a, c = a, f = a;
    size_t i = 0;
    for (; i+16 <= d; i+=16) {
        int8x16_t q = vld1q_s8(y+i);
        a = vdotq_s32(a, vld1q_s8(x+i), q);
        b = vdotq_s32(b, vld1q_s8(x1+i), q);
        c = vdotq_s32(c, vld1q_s8(x2+i), q);
        f = vdotq_s32(f, vld1q_s8(x3+i), q);
    }
    if (i < d) {
        const int8x16_t keep = tail_mask(d-i);
        const size_t j = d-16;
        int8x16_t q = vandq_s8(vld1q_s8(y+j), keep);
        a = vdotq_s32(a, vld1q_s8(x+j), q);
        b = vdotq_s32(b, vld1q_s8(x1+j), q);
        c = vdotq_s32(c, vld1q_s8(x2+j), q);
        f = vdotq_s32(f, vld1q_s8(x3+j), q);
    }
    scores[0] = vaddlvq_s32(a);
    scores[1] = vaddlvq_s32(b);
    scores[2] = vaddlvq_s32(c);
    scores[3] = vaddlvq_s32(f);
}

/* Four queries by four rows. Load eight vectors per sixteen dot updates. */
static inline void tile_step(const int8_t *x, const int8_t *q, size_t d,
                             int32x4_t a[4][4], int8x16_t mask) {
    int8x16_t u[4];
    for (size_t j = 0; j < 4; ++j) u[j] = vandq_s8(vld1q_s8(q+j*d), mask);
    for (size_t r = 0; r < 4; ++r) {
        int8x16_t v = vld1q_s8(x+r*d);
        for (size_t j = 0; j < 4; ++j)
            a[r][j] = vdotq_s32(a[r][j], u[j], v);
    }
}

static inline void tile(const int8_t *x, const int8_t *q, size_t d, int64_t s[4][4]) {
    int32x4_t a[4][4] = {0};
    size_t i = 0;
    for (; i+16 <= d; i += 16) tile_step(x+i, q+i, d, a, vdupq_n_s8(-1));
    if (i < d) tile_step(x+d-16, q+d-16, d, a, tail_mask(d-i));
    for (size_t r = 0; r < 4; ++r)
        for (size_t j = 0; j < 4; ++j)
            s[r][j] = vaddlvq_s32(a[r][j]);
}
#endif

/* A min-heap under the requested ranking keeps the worst retained row at 0. */
static inline int better(i8_hit a, i8_hit b) {
    return a.score > b.score || (a.score == b.score && a.row < b.row);
}

static inline void sift(i8_hit *heap, size_t size, size_t i, i8_hit elem) {
    while (i < size / 2) {
        size_t child = 2*i+1;
        if (child+1 < size && better(heap[child], heap[child+1])) ++child;
        if (!better(elem, heap[child])) break;
        heap[i] = heap[child];
        i = child;
    }
    heap[i] = elem;
}

static inline void heapify(i8_hit *out, size_t k) {
    for (size_t i = k/2; i; --i) sift(out, k, i-1, out[i-1]);
}

static inline void finish(i8_hit *out, size_t k) {
    for (size_t end = k-1; end; --end) {
        i8_hit worst = out[0];
        sift(out, end, 0, out[end]);
        out[end] = worst;
    }
}

int I8_NAME(const int8_t *rows, size_t n, size_t d, const int8_t *query,
            size_t k, i8_hit *out) {
    if (!d || d > INT64_MAX / 16384 || n > SIZE_MAX / d ||
        k > n || k > SIZE_MAX / sizeof(*out)) return -1;
    if (!k) return 0;
    if (!rows || !query || !out) return -1;

    for (size_t i = 0; i < k; ++i)
        out[i] = (i8_hit){dot(rows+i*d, query, d), i};
    heapify(out, k);
    size_t i = k;
#if I8_DOT
    if (d >= 16 && d <= 262144) {
        for (; n-i >= 4; i += 4) {
            int64_t scores[4];
            dot4(rows+i*d, query, d, scores);
            for (size_t j = 0; j < 4; ++j)
                if (scores[j] > out[0].score)
                    sift(out, k, 0, (i8_hit){scores[j], i+j});
        }
    }
#endif
    for (; i < n; ++i) {
        i8_hit h = {dot(rows+i*d, query, d), i};
        /* All later row indices lose ties. */
        if (h.score > out[0].score) sift(out, k, 0, h);
    }
    finish(out, k);
    return 0;
}

#ifndef I8_PORTABLE
int i8_batch(const int8_t *rows, size_t n, size_t d, const int8_t *queries,
             size_t nq, size_t k, i8_hit *out, int grouped) {
    if (!d || d > INT64_MAX / 16384 || n > SIZE_MAX / d ||
        nq > SIZE_MAX / d || k > n || (k && nq > SIZE_MAX / sizeof(*out) / k))
        return -1;
    if (!k || !nq) return 0;
    if (!rows || !queries || !out) return -1;

    size_t q = 0;
#if I8_DOT
    if (grouped && d >= 16 && d <= 262144) {
        for (; nq-q >= 4; q += 4) {
            i8_hit *heap = out+q*k;
            const int8_t *base = queries+q*d;
            int64_t scores[4];
            for (size_t i = 0; i < k; ++i) {
                dot4(base, rows+i*d, d, scores);
                for (size_t j = 0; j < 4; ++j)
                    heap[j*k+i] = (i8_hit){scores[j], i};
            }
            for (size_t j = 0; j < 4; ++j) heapify(heap+j*k, k);
            size_t i = k;
            for (; n-i >= 4; i += 4) {
                int64_t group[4][4];
                tile(rows+i*d, base, d, group);
                for (size_t j = 0; j < 4; ++j)
                    for (size_t r = 0; r < 4; ++r)
                        if (group[r][j] > heap[j*k].score)
                            sift(heap+j*k, k, 0, (i8_hit){group[r][j], i+r});
            }
            for (; i < n; ++i) {
                dot4(base, rows+i*d, d, scores);
                for (size_t j = 0; j < 4; ++j)
                    if (scores[j] > heap[j*k].score)
                        sift(heap+j*k, k, 0, (i8_hit){scores[j], i});
            }
            for (size_t j = 0; j < 4; ++j) finish(heap+j*k, k);
        }
    }
#else
    (void)grouped;
#endif
    for (; q < nq; ++q)
        if (i8_topk(rows, n, d, queries+q*d, k, out+q*k)) return -1;
    return 0;
}
#endif
