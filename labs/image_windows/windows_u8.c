/*
 * Exact valid-window minima and maxima of unsigned 8-bit samples.
 * Row-major, one byte per pixel. Input and both output buffers are disjoint.
 * Required output capacity per buffer: (rows-h+1)*(cols-w+1) bytes.
 * Returns 0 on success, 1 on invalid sizes, 2 on workspace failure.
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef uint8_t sample;
static inline sample lower(sample a, sample b) { return a < b ? a : b; }
static inline sample upper(sample a, sample b) { return a > b ? a : b; }

static int valid(const sample *in, size_t rows, size_t cols, size_t h, size_t w,
                 const sample *lo, const sample *hi) {
    return in && lo && hi && h && w && h <= rows && w <= cols &&
           rows <= SIZE_MAX / cols;
}

/* Independent direct reference: visit every pixel of every window. */
int win8_direct(const sample *restrict in, size_t rows, size_t cols,
                size_t h, size_t w, sample *restrict lo, sample *restrict hi) {
    if (!valid(in, rows, cols, h, w, lo, hi)) return 1;
    const size_t ow = cols - w + 1, oh = rows - h + 1;
    for (size_t y = 0; y < oh; ++y) {
        for (size_t x = 0; x < ow; ++x) {
            sample a = UINT8_MAX, b = 0;
            for (size_t dy = 0; dy < h; ++dy) {
                const sample *p = in + (y + dy) * cols + x;
                for (size_t dx = 0; dx < w; ++dx) {
                    a = lower(a, p[dx]);
                    b = upper(b, p[dx]);
                }
            }
            lo[y * ow + x] = a;
            hi[y * ow + x] = b;
        }
    }
    return 0;
}

/* Horizontal variant using redundant but independent comparisons. During a
 * pass, every lane reads only from the preceding pass. The source planes
 * are identical on the first pass and disjoint from the destinations. */
static void doubling(const sample *in, size_t cols, size_t width,
                     sample *restrict lo, sample *restrict hi,
                     sample *restrict scratch) {
    const sample *a = in, *b = in;
    size_t done = 1, page = 0;
    while (done < width) {
        const size_t step = done < width - done ? done : width - done;
        done += step;
        const size_t n = cols - done + 1;
        sample *restrict dst_lo = done == width ? lo : scratch + page;
        sample *restrict dst_hi = done == width ? hi : scratch + page + cols;
        for (size_t i = 0; i < n; ++i) {
            dst_lo[i] = lower(a[i], a[i + step]);
            dst_hi[i] = upper(b[i], b[i + step]);
        }
        a = dst_lo;
        b = dst_hi;
        page = 2 * cols - page;
    }
}

/* Horizontal version of the block prefix/suffix scan. Prefixes of the
 * following block are accumulated in registers. Only output suffixes
 * that can participate in a complete window are stored. */
static void horizontal(const sample *restrict in, size_t cols, size_t w,
                       sample *restrict lo, sample *restrict hi, sample *scratch) {
    const size_t ow = cols - w + 1;
    if (w == 1) {
        memcpy(lo, in, cols);
        memcpy(hi, in, cols);
        return;
    }
    if (w == 2) {
        for (size_t i = 0; i < ow; ++i) {
            lo[i] = lower(in[i], in[i+1]);
            hi[i] = upper(in[i], in[i+1]);
        }
        return;
    }
    if (w == 3) {
        for (size_t i = 0; i < ow; ++i) {
            lo[i] = lower(lower(in[i], in[i+1]), in[i+2]);
            hi[i] = upper(upper(in[i], in[i+1]), in[i+2]);
        }
        return;
    }
    if (scratch) {
        doubling(in, cols, w, lo, hi, scratch);
        return;
    }
    for (size_t start = 0; start < ow; start += w) {
        size_t count = ow - start;
        if (count > w) count = w;
        sample a = UINT8_MAX, b = 0;
        for (size_t j = w; j > count; --j) {
            const sample x = in[start + j - 1];
            a = lower(a, x);
            b = upper(b, x);
        }
        for (size_t j = count; j > 0; --j) {
            const sample x = in[start + j - 1];
            a = lower(a, x);
            b = upper(b, x);
            lo[start + j - 1] = a;
            hi[start + j - 1] = b;
        }
        a = UINT8_MAX;
        b = 0;
        for (size_t j = 1; j < count; ++j) {
            const sample x = in[start + w + j - 1];
            a = lower(a, x);
            b = upper(b, x);
            lo[start + j] = lower(lo[start + j], a);
            hi[start + j] = upper(hi[start + j], b);
        }
    }
}

static void merge(size_t n, sample *restrict lo, sample *restrict hi,
                  const sample *restrict a, const sample *restrict b) {
    for (size_t i = 0; i < n; ++i) {
        lo[i] = lower(lo[i], a[i]);
        hi[i] = upper(hi[i], b[i]);
    }
}

static void emit(size_t n, sample *restrict lo, sample *restrict hi,
                 const sample *restrict a, const sample *restrict b,
                 const sample *restrict c, const sample *restrict d) {
    for (size_t i = 0; i < n; ++i) {
        lo[i] = lower(a[i], c[i]);
        hi[i] = upper(b[i], d[i]);
    }
}

static int scan(const sample *restrict in, size_t rows, size_t cols,
                size_t h, size_t w, sample *restrict lo, sample *restrict hi,
                sample *scratch) {
    if (!valid(in, rows, cols, h, w, lo, hi)) return 1;
    const size_t ow = cols - w + 1;
    if (h == 1) {
        for (size_t y = 0; y < rows; ++y)
            horizontal(in + y * cols, cols, w, lo + y * ow, hi + y * ow, scratch);
        return 0;
    }
    if (h == SIZE_MAX || h + 1 > (SIZE_MAX / 2) / ow) return 2;
    const size_t span = (h + 1) * ow;
    sample *work = malloc(2 * span);
    if (!work) return 2;
    sample *low = work, *high = work + span;
    sample *prefix_low = low + h * ow, *prefix_high = high + h * ow;

    size_t base = 0;
    while (base < rows) {
        size_t used = rows - base;
        if (used > h) used = h;
        /* Before writing slot j, its previous suffix was already emitted.
         * The next crossing window needs slot j+1, still from the old block. */
        for (size_t j = 0; j < used; ++j) {
            sample *a = low + j * ow, *b = high + j * ow;
            horizontal(in + (base + j) * cols, cols, w, a, b, scratch);
            if (base != 0 && j + 1 < h) {
                if (j == 0) {
                    memcpy(prefix_low, a, ow);
                    memcpy(prefix_high, b, ow);
                } else {
                    merge(ow, prefix_low, prefix_high, a, b);
                }
                size_t pos = (base - h + j + 1) * ow;
                emit(ow, lo + pos, hi + pos, prefix_low, prefix_high,
                     a + ow, b + ow);
            }
        }
        if (used == h) {
            /* Replace this entire block by its row suffixes in place. */
            for (size_t j = h - 1; j > 0; --j) {
                sample *a = low + j * ow, *b = high + j * ow;
                merge(ow, a - ow, b - ow, a, b);
            }
            memcpy(lo + base * ow, low, ow);
            memcpy(hi + base * ow, high, ow);
        }
        base += used;
    }
    free(work);
    return 0;
}

int win8_blocks(const sample *restrict in, size_t rows, size_t cols,
                size_t h, size_t w, sample *restrict lo, sample *restrict hi) {
    return scan(in, rows, cols, h, w, lo, hi, NULL);
}

int win8_doubling(const sample *restrict in, size_t rows, size_t cols,
                  size_t h, size_t w, sample *restrict lo, sample *restrict hi) {
    if (!valid(in, rows, cols, h, w, lo, hi)) return 1;
    if (w <= 3) return scan(in, rows, cols, h, w, lo, hi, NULL);
    if (cols > SIZE_MAX / 4) return 2;
    sample *scratch = malloc(4 * cols);
    if (!scratch) return 2;
    int status = scan(in, rows, cols, h, w, lo, hi, scratch);
    free(scratch);
    return status;
}

/* Stronger reference. Fold whole contiguous row slices, then fold rows.
 * Every output still scans all positions in each 1-D window. Distinct
 * parameter names are used because both source pointers here are equal. */
static void merge_one(size_t n, sample *restrict lo, sample *restrict hi,
                      const sample *restrict p) {
    for (size_t i = 0; i < n; ++i) {
        lo[i] = lower(lo[i], p[i]);
        hi[i] = upper(hi[i], p[i]);
    }
}

int win8_separable(const sample *restrict in, size_t rows, size_t cols,
                   size_t h, size_t w, sample *restrict lo, sample *restrict hi) {
    if (!valid(in, rows, cols, h, w, lo, hi)) return 1;
    const size_t ow = cols - w + 1, oh = rows - h + 1;
    if (rows > (SIZE_MAX / 2) / ow) return 2;
    const size_t span = rows * ow;
    sample *a = malloc(2 * span);
    if (!a) return 2;
    sample *b = a + span;
    for (size_t y = 0; y < rows; ++y) {
        const sample *p = in + y * cols;
        sample *l = a + y * ow, *r = b + y * ow;
        memcpy(l, p, ow);
        memcpy(r, p, ow);
        for (size_t dx = 1; dx < w; ++dx)
            merge_one(ow, l, r, p + dx);
    }
    for (size_t y = 0; y < oh; ++y) {
        size_t out = y * ow;
        memcpy(lo + out, a + out, ow);
        memcpy(hi + out, b + out, ow);
        for (size_t dy = 1; dy < h; ++dy) {
            size_t src = (y + dy) * ow;
            merge(ow, lo + out, hi + out, a + src, b + src);
        }
    }
    free(a);
    return 0;
}
