#include <stdint.h>
#include <string.h>

enum { RESET = 1, SMALL, ORDERED, GENERAL };

/* Classify a letter on first use. A small image is padded by repetition. */
static uint8_t shape(const uint8_t *r, unsigned S, uint8_t v[4])
{
    if (r[0] == r[S - 1] && memcmp(r, r + 1, S - 1) == 0)
        return RESET;
    unsigned used = 0;
    for (unsigned i = 0; i < S; ++i) {
        unsigned j = 0;
        while (j < used && v[j] != r[i])
            ++j;
        if (j < used)
            continue;
        if (used == 4) {
            if (r[0] < r[S - 1]) {
                for (unsigned k = 1; k < S; ++k)
                    if (r[k] < r[k - 1])
                        return GENERAL;
            } else {
                for (unsigned k = 1; k < S; ++k)
                    if (r[k] > r[k - 1])
                        return GENERAL;
            }
            return ORDERED;
        }
        v[used++] = r[i];
    }
    while (used < 4)
        v[used++] = r[0];
    return SMALL;
}

/* On success, x is the known state after the returned number of events.
   On failure, neither the original state nor the stream is changed. */
static unsigned cut(unsigned S, const uint8_t *const table[],
                    const uint8_t *p, unsigned n, uint8_t *x,
                    uint8_t kind[], uint8_t image[][4])
{
    unsigned depth = n / 32;
    if (depth > 256)
        depth = 256;
    unsigned first = n - depth, ordered = first, pivot = n;
    for (unsigned j = n; j > first;) {
        unsigned e = p[--j];
        if (!kind[e])
            kind[e] = shape(table[e], S, image[e]);
        if (kind[e] == RESET) {
            *x = table[e][0];
            return j + 1;
        }
        if (kind[e] == SMALL)
            pivot = j;
        if (kind[e] == GENERAL && j >= ordered)
            ordered = j + 1;
    }
    if (pivot < n) {
        /* Every state after this letter is one of four candidates. */
        const uint8_t *v = image[p[pivot]];
        unsigned a = v[0], b = v[1], c = v[2], d = v[3];
        for (unsigned j = pivot + 1; j < n; ++j) {
            const uint8_t *r = table[p[j]];
            a = r[a]; b = r[b]; c = r[c]; d = r[d];
        }
        if (a != b || a != c || a != d)
            return 0;
        *x = (uint8_t)a;
    } else {
        /* A monotone suffix maps the endpoints to its two extremes. */
        unsigned a = 0, b = S - 1;
        for (unsigned j = ordered; j < n; ++j) {
            const uint8_t *r = table[p[j]];
            a = r[a]; b = r[b];
        }
        if (a != b)
            return 0;
        *x = (uint8_t)a;
    }
    return n;
}

static inline void advance(const uint8_t *const table[], unsigned n, unsigned k,
                           const uint8_t *const p[], uint8_t *restrict x)
{
    for (unsigned j = 0; j < n; ++j)
        for (unsigned i = 0; i < k; ++i)
            x[i] = table[p[i][j]][x[i]];
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H)
        return;
    if (S == 1) {
        memset(result, 0, H);
        return;
    }
    uint8_t kind[256], image[256][4];
    unsigned head[14] = {0}, next[128], queue[128], left[128];
    const uint8_t *cursor[128];
    memset(kind, 0, A);
    for (unsigned h = 0; h < H; ++h) {
        uint8_t x = start[h];
        unsigned n = length[h];
        const uint8_t *p = events[h];
        if (n >= 128) {
            unsigned skip = cut(S, table, p, n, &x, kind, image);
            p += skip;
            n -= skip;
        }
        if (n < 8 || H == 1) {
            for (unsigned j = 0; j < n; ++j)
                x = table[p[j]][x];
            result[h] = x;
            continue;
        }

        /* Bucket by remaining length, with one-based links and zero ends. */
        unsigned bucket = 0;
        for (unsigned t = n >> 4; t; t >>= 1)
            ++bucket;
        next[h] = head[bucket];
        head[bucket] = h + 1;
        cursor[h] = p;
        left[h] = n;
        result[h] = x;
    }

    unsigned count = 0;
    for (unsigned b = 14; b; --b)
        for (unsigned i = head[b - 1]; i; i = next[i - 1])
            queue[count++] = i - 1;

    unsigned first = 0;
    while (first < count) {
        unsigned *active = queue + first;
        unsigned k = count - first < 8 ? count - first : 8;
        const uint8_t *p[8];
        uint8_t x[8];
        unsigned n = left[active[0]];
        for (unsigned i = 0; i < k; ++i) {
            unsigned h = active[i];
            if (left[h] < n)
                n = left[h];
            p[i] = cursor[h];
            x[i] = result[h];
        }
        /* Fixed widths expose independent table lookups to the compiler. */
        switch (k) {
        case 8: advance(table, n, 8, p, x); break;
        case 7: advance(table, n, 7, p, x); break;
        case 6: advance(table, n, 6, p, x); break;
        case 5: advance(table, n, 5, p, x); break;
        case 4: advance(table, n, 4, p, x); break;
        case 3: advance(table, n, 3, p, x); break;
        case 2: advance(table, n, 2, p, x); break;
        default: advance(table, n, 1, p, x); break;
        }
        for (unsigned i = 0; i < k; ++i) {
            unsigned h = active[i];
            result[h] = x[i];
            cursor[h] += n;
            left[h] -= n;
            /* Fill a hole from the processed front, then expose a new lane. */
            if (!left[h])
                active[i] = queue[first++];
        }
    }
}
