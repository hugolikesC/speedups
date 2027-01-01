#include <stdint.h>
#include <string.h>

enum { CONSTANT = 1, ORDERED, OTHER };

static unsigned classify(const uint8_t *row, unsigned S)
{
    if (row[0] == row[S - 1])
        return memcmp(row, row + 1, S - 1) ? OTHER : CONSTANT;
    if (row[0] < row[S - 1]) {
        for (unsigned i = 1; i < S; ++i)
            if (row[i] < row[i - 1]) return OTHER;
    } else {
        for (unsigned i = 1; i < S; ++i)
            if (row[i] > row[i - 1]) return OTHER;
    }
    return ORDERED;
}

/* Called only after the four sample paths agree, including both extremes. */
static unsigned prove(unsigned S, const uint8_t *const table[], uint8_t kind[],
                      const uint8_t *p, unsigned width, unsigned *credit)
{
    if (S <= 4) return width;
    unsigned ordered = 1;
    for (unsigned i = width; i; --i) {
        unsigned a = p[i - 1];
        if (!kind[a]) kind[a] = (uint8_t)classify(table[a], S);
        if (kind[a] == CONSTANT) return width - i + 1;
        if (kind[a] == OTHER) ordered = 0;
    }
    if (ordered) return width;
    if (*credit < S) return 0;

    /* Keep the exact image. Compact it after 1, 2, 4, ... events. */
    uint8_t image[256], seen[256] = {0};
    unsigned count = S;
    uint8_t epoch = 0;
    for (unsigned k = 0; k < S; ++k) image[k] = (uint8_t)k;
    for (unsigned j = 1; j <= width; ++j) {
        if (count > *credit) { *credit = 0; return 0; }
        *credit -= count;
        const uint8_t *row = table[p[j - 1]];
        if (j & (j - 1)) {
            for (unsigned k = 0; k < count; ++k) image[k] = row[image[k]];
        } else {
            unsigned next = 0;
            ++epoch;
            for (unsigned k = 0; k < count; ++k) {
                uint8_t x = row[image[k]];
                if (seen[x] != epoch) {
                    seen[x] = epoch;
                    image[next++] = x;
                }
            }
            if (next == 1) return width;
            count = next;
        }
    }
    return 0;
}

struct job { const uint8_t *p; unsigned n, x, id; };

static void finish(unsigned S, unsigned A, const uint8_t *const table[],
                   struct job jobs[], unsigned m, unsigned long work, uint8_t out[])
{
    /* Fuse two events only when many residual steps amortize construction. */
    uint8_t store[16384];
    const uint8_t *pair[16][16];
    unsigned long size = (unsigned long)S * A * A;
    int fused = A <= 16 && size <= sizeof store && work >= 256 + 16 * size;
    if (fused) {
        unsigned pos = 0;
        for (unsigned a = 0; a < A; ++a)
            for (unsigned b = 0; b < A; ++b) {
                pair[a][b] = store + pos;
                for (unsigned x = 0; x < S; ++x)
                    store[pos++] = table[b][table[a][x]];
            }
    }
    while (m >= 4) {
        unsigned n = jobs[0].n;
        for (unsigned k = 1; k < 4; ++k)
            if (jobs[k].n < n) n = jobs[k].n;
        const uint8_t *a = jobs[0].p, *b = jobs[1].p, *c = jobs[2].p, *d = jobs[3].p;
        unsigned w = jobs[0].x, x = jobs[1].x, y = jobs[2].x, z = jobs[3].x;
        unsigned j = 0;
        if (fused) {
            for (; j < (n & ~1u); j += 2) {
                w = pair[a[j]][a[j + 1]][w];
                x = pair[b[j]][b[j + 1]][x];
                y = pair[c[j]][c[j + 1]][y];
                z = pair[d[j]][d[j + 1]][z];
            }
        }
        for (; j < n; ++j) {
            w = table[a[j]][w]; x = table[b[j]][x];
            y = table[c[j]][y]; z = table[d[j]][z];
        }
        jobs[0].x = w; jobs[1].x = x; jobs[2].x = y; jobs[3].x = z;
        /* Descending order makes each replacement an already advanced
           lane or an untouched waiting job. */
        for (unsigned k = 4; k; ) {
            struct job *v = &jobs[--k];
            v->n -= n;
            if (v->n) v->p += n;
            else {
                out[v->id] = (uint8_t)v->x;
                *v = jobs[--m];
            }
        }
    }
    while (m) {
        struct job v = jobs[--m];
        unsigned x = v.x, j = 0;
        if (fused)
            for (; j < (v.n & ~1u); j += 2) x = pair[v.p[j]][v.p[j + 1]][x];
        for (; j < v.n; ++j) x = table[v.p[j]][x];
        out[v.id] = (uint8_t)x;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H) return;
    if (S == 1) { memset(result, 0, H); return; }
    uint8_t kind[256] = {0}, last[256] = {0}, copy[128] = {0};
    struct job jobs[128];
    unsigned proof[128], m = 0, hint = 4, delay = 0, skip = 0;
    unsigned long work = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        const uint8_t *p = events[i];
        if (n < 16) {
            unsigned x = start[i];
            for (unsigned j = 0; j < n; ++j) x = table[p[j]][x];
            result[i] = (uint8_t)x;
            continue;
        }
        unsigned a = p[n - 1];
        if (!kind[a] && table[a][0] == table[a][S - 1])
            kind[a] = (uint8_t)classify(table[a], S);
        if (kind[a] == CONSTANT) { result[i] = table[a][0]; continue; }
        if (last[a]) {
            unsigned k = last[a] - 1, t = proof[k];
            /* Without a certificate require the whole input and start. */
            if (!t && n == length[k] && start[i] == start[k]) t = n;
            if (t && t <= n && !memcmp(p + (n - t), events[k] + (length[k] - t), t)) {
                copy[i] = last[a];
                continue;
            }
        }
        last[a] = (uint8_t)(i + 1);
        proof[i] = 0;
        if (n >= 64 && skip) --skip;
        else if (n >= 64) {
            unsigned limit = n / 16, credit = n / 2, width = hint;
            if (limit > 1024) limit = 1024;
            while (width > limit) width /= 2;
            /* A longer tail can still contain a reset after image credit runs out. */
            for (; width <= limit; width *= 2) {
                const uint8_t *tail = p + (n - width);
                unsigned w = 0, x = S / 3, y = 2 * S / 3, z = S - 1;
                for (unsigned j = 0; j < width; ++j) {
                    const uint8_t *r = table[tail[j]];
                    w = r[w]; x = r[x]; y = r[y]; z = r[z];
                }
                if (w != x || w != y || w != z) continue;
                proof[i] = prove(S, table, kind, tail, width, &credit);
                if (proof[i]) {
                    result[i] = (uint8_t)w;
                    hint = width == hint && width > 4 ? width / 2 : width;
                    while (hint > 4 && hint / 2 >= proof[i]) hint /= 2;
                    delay = 0;
                    break;
                }
            }
            if (proof[i]) continue;
            hint = 4;
            if (delay < 7) delay = 2 * delay + 1;
            skip = delay;
        }
        jobs[m++] = (struct job){p, n, start[i], i};
        work += n;
    }
    if (m) finish(S, A, table, jobs, m, work, result);
    for (unsigned i = 0; i < H; ++i)
        if (copy[i]) result[i] = result[copy[i] - 1];
}
