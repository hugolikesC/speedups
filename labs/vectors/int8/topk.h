#ifndef SIGNED_INT8_TOPK_H
#define SIGNED_INT8_TOPK_H

#include <stdint.h>
#include <stddef.h>

typedef struct {
    int64_t score;
    size_t row;
} i8_hit;

/* Caller supplies n*d bytes in row-major order, d query bytes and k output
   elements. Output must not overlap input. 0 on success, -1 on bad arguments.
   Scores decrease, ties have increasing row index. No allocation. */
int i8_topk(const int8_t *rows, size_t n, size_t d, const int8_t *query,
            size_t k, i8_hit *out);
/* Consecutive query rows and consecutive blocks of k hits. With grouped
   nonzero, use shared row loads when available. */
int i8_batch(const int8_t *rows, size_t n, size_t d, const int8_t *queries,
             size_t nq, size_t k, i8_hit *out, int grouped);
const char *i8_backend(void);

#endif
