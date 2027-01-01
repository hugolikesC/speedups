#include <stdint.h>
#include <string.h>

typedef struct {
    const uint8_t *p;
    unsigned left, state, id;
} Lane;

/* Follow one path through p[0..d). For each possible first output, stop
   checking as soon as it meets the path at the same time coordinate. */
static unsigned settles(unsigned S, const uint8_t *const table[],
                        const uint8_t *p, unsigned d, unsigned budget,
                        uint8_t seen[], uint8_t tag, uint8_t *answer)
{
    uint8_t path[48];
    const uint8_t *row = table[p[0]];
    path[0] = row[0];
    seen[path[0]] = tag;
    for (unsigned j = 1; j < d; ++j)
        path[j] = table[p[j]][path[j - 1]];

    for (unsigned s = 1; s < S; ++s) {
        unsigned x = row[s];
        if (seen[x] == tag)
            continue;
        seen[x] = tag;
        if (budget < d)
            return 0;
        unsigned j = 1;
        for (; j < d; ++j) {
            x = table[p[j]][x];
            if (x == path[j])
                break;
        }
        if (j == d)
            return 0;
        budget -= j;
    }
    *answer = path[d - 1];
    return 1;
}

/* Each call site supplies a constant stripe width. All lanes are valid
   for this entire stretch. No per-event length checks or dummy input. */
static inline void run(Lane lanes[], unsigned width, unsigned n,
                       const uint8_t *const table[])
{
    const uint8_t *p[8];
    unsigned x[8];
    for (unsigned k = 0; k < width; ++k) {
        p[k] = lanes[k].p;
        x[k] = lanes[k].state;
    }
    if (width == 8) {
        for (unsigned j = 0; j < n; ++j) {
            x[0] = table[p[0][j]][x[0]];
            x[1] = table[p[1][j]][x[1]];
            x[2] = table[p[2][j]][x[2]];
            x[3] = table[p[3][j]][x[3]];
            x[4] = table[p[4][j]][x[4]];
            x[5] = table[p[5][j]][x[5]];
            x[6] = table[p[6][j]][x[6]];
            x[7] = table[p[7][j]][x[7]];
        }
    } else {
        for (unsigned j = 0; j < n; ++j)
            for (unsigned k = 0; k < width; ++k)
                x[k] = table[p[k][j]][x[k]];
    }
    for (unsigned k = 0; k < width; ++k) {
        lanes[k].p += n;
        lanes[k].left -= n;
        lanes[k].state = x[k];
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (H == 0)
        return;
    if (S == 1) {
        memset(result, 0, H);
        return;
    }

    uint8_t reset[256] = {0}, seen[256] = {0}, cached[256] = {0};
    uint8_t alias[128] = {0}, next[128], head[12] = {0};
    unsigned proof[128] = {0};
    Lane jobs[128], lanes[8];
    /* Row tags are unknown (0), mixed (1) or constant (2). */
    unsigned possible = A;

    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i], x = start[i];
        const uint8_t *p = events[i];
        if (n >= 128) {
            /* A slot is only a hint. Check the entire relevant suffix. */
            unsigned slot = p[n - 1] ^ p[n - 2] ^ p[n - 4];
            if (cached[slot]) {
                unsigned h = cached[slot] - 1;
                unsigned d = proof[h];
                if (d ? (d <= n && !memcmp(events[h] + length[h] - d, p + n - d, d))
                      : (n == length[h] && x == start[h] && !memcmp(events[h], p, n))) {
                    alias[i] = (uint8_t)(h + 1);
                    continue;
                }
            }
            cached[slot] = (uint8_t)(i + 1);
            if (possible) {
                unsigned stop = n - n / 8;
                for (unsigned j = n; j > stop; ) {
                    unsigned e = p[--j];
                    if (!reset[e]) {
                        const uint8_t *r = table[e];
                        if (r[0] == r[S - 1] && !memcmp(r, r + 1, S - 1)) {
                            reset[e] = 2;
                        } else {
                            reset[e] = 1;
                            if (--possible == 0)
                                break;
                        }
                    }
                    if (reset[e] == 2) {
                        proof[i] = n - j;
                        x = table[e][0];
                        p += j + 1;
                        n -= j + 1;
                        break;
                    }
                }
            }
            if (!proof[i] && n >= 4 * S) {
                unsigned d = n / 32;
                if (d > 48)
                    d = 48;
                if (settles(S, table, p + n - d, d, n / 8, seen,
                            (uint8_t)(i + 1), &result[i])) {
                    proof[i] = d;
                    continue;
                }
            }
        }
        if (n < 8) {
            for (unsigned j = 0; j < n; ++j)
                x = table[p[j]][x];
            result[i] = (uint8_t)x;
            continue;
        }
        /* Start longer histories first to reduce idle lanes near the end. */
        unsigned bin = 0;
        for (unsigned q = n; q > 32; q >>= 1)
            ++bin;
        jobs[i] = (Lane){p, n, x, i};
        next[i] = head[bin];
        head[bin] = (uint8_t)(i + 1);
    }

    unsigned active = 0, bin = 11;
    for (;;) {
        while (active < 8) {
            while (bin && !head[bin])
                --bin;
            if (!head[bin])
                break;
            unsigned id = head[bin] - 1;
            head[bin] = next[id];
            lanes[active++] = jobs[id];
        }
        if (!active)
            break;
        unsigned span = lanes[0].left;
        for (unsigned k = 1; k < active; ++k)
            if (lanes[k].left < span)
                span = lanes[k].left;
        switch (active) {
        case 8: run(lanes, 8, span, table); break;
        case 7: run(lanes, 7, span, table); break;
        case 6: run(lanes, 6, span, table); break;
        case 5: run(lanes, 5, span, table); break;
        case 4: run(lanes, 4, span, table); break;
        case 3: run(lanes, 3, span, table); break;
        case 2: run(lanes, 2, span, table); break;
        default: run(lanes, 1, span, table); break;
        }
        for (unsigned k = active; k; ) {
            --k;
            if (lanes[k].left == 0) {
                result[lanes[k].id] = (uint8_t)lanes[k].state;
                lanes[k] = lanes[--active];
            }
        }
    }
    for (unsigned i = 0; i < H; ++i)
        if (alias[i])
            result[i] = result[alias[i] - 1];
}
