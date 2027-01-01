#include <stdint.h>
#include <string.h>

/* A monotone row may preserve or reverse order. */
enum { ORDERED = 1, OTHER = 2, CONSTANT = 4 };

static unsigned kind(const uint8_t *r, unsigned s)
{
    if (r[0] == r[s-1])
        return memcmp(r, r+1, s-1) == 0 ? CONSTANT : OTHER;
    if (r[0] < r[s-1]) {
        for (unsigned i = 1; i < s; ++i)
            if (r[i-1] > r[i]) return OTHER;
    } else {
        for (unsigned i = 1; i < s; ++i)
            if (r[i-1] < r[i]) return OTHER;
    }
    return ORDERED;
}

/* Check a multiple of four events. Each distinct image only propagates once
   through the next four. Budget counts four-transition evaluations. */
static int merged(unsigned s, const uint8_t *const t[], const uint8_t *p,
                  unsigned n, unsigned *budget)
{
    uint8_t live[256];
    uint16_t seen[256];
    memset(seen, 0, s * sizeof *seen);
    for (unsigned x = 0; x < s; ++x) live[x] = (uint8_t)x;
    unsigned k = s;
    for (unsigned j = 0; j < n; j += 4) {
        if (k > *budget) {
            *budget = 0;
            return 0;
        }
        *budget -= k;
        const uint8_t *a = t[p[j]], *b = t[p[j+1]];
        const uint8_t *c = t[p[j+2]], *d = t[p[j+3]];
        uint16_t tag = (uint16_t)(j / 4 + 1);
        unsigned count = 0;
        for (unsigned i = 0; i < k; ++i) {
            uint8_t y = d[c[b[a[live[i]]]]];
            if (seen[y] != tag) {
                seen[y] = tag;
                live[count++] = y;
            }
        }
        if (count == 1) return 1;
        k = count;
    }
    return 0;
}

/* A failed proof says nothing about the answer. The endpoints give an
   inexpensive veto before testing all possible incoming states. */
static int suffix(unsigned s, const uint8_t *const t[], const uint8_t *p,
                  unsigned n, uint8_t classes[])
{
    unsigned budget = n / 16;
    for (unsigned len = 4; len <= n / 16; len *= 4) {
        const uint8_t *q = p + (n - len);
        unsigned x = 0, y = s - 1;
        for (unsigned j = 0; j < len; ++j) {
            const uint8_t *row = t[q[j]];
            x = row[x];
            y = row[y];
        }
        if (x != y) continue;
        if (s == 2) return (int)x;
        unsigned flags = 0;
        for (unsigned j = len; j != 0; --j) {
            unsigned e = q[j-1];
            if (!classes[e]) classes[e] = (uint8_t)kind(t[e], s);
            flags |= classes[e];
            if (flags & CONSTANT) return (int)x;
        }
        if (!(flags & OTHER)) return (int)x;
        if (budget >= s && merged(s, t, q, len, &budget)) return (int)x;
    }
    return -1;
}

typedef struct {
    const uint8_t *p;
    unsigned n, id;
} Job;

/* In the folded case n is even, and each table row consumes two bytes. */
static inline uint8_t step(const uint8_t *const t[], unsigned radix,
                           const uint8_t *p, unsigned x)
{
    unsigned key = radix ? p[0] * radix + p[1] : p[0];
    return t[key][x];
}

static void replay(const uint8_t *const t[], unsigned radix, Job job[],
                   unsigned h, uint8_t out[])
{
    unsigned stride = radix ? 2 : 1;
    while (h >= 4) {
        unsigned first = 0;
        for (unsigned i = 1; i < 4; ++i)
            if (job[i].n < job[first].n) first = i;
        unsigned take = job[first].n;
        Job a = job[0], b = job[1], c = job[2], d = job[3];
        uint8_t w = out[a.id], x = out[b.id], y = out[c.id], z = out[d.id];
        for (unsigned j = 0; j < take; j += stride) {
            w = step(t, radix, a.p+j, w);
            x = step(t, radix, b.p+j, x);
            y = step(t, radix, c.p+j, y);
            z = step(t, radix, d.p+j, z);
        }
        out[a.id] = w;
        out[b.id] = x;
        out[c.id] = y;
        out[d.id] = z;
        for (unsigned i = 0; i < 4; ++i) {
            job[i].p += take;
            job[i].n -= take;
        }
        job[first] = job[--h];
    }
    for (unsigned i = 0; i < h; ++i) {
        Job a = job[i];
        uint8_t x = out[a.id];
        for (unsigned j = 0; j < a.n; j += stride)
            x = step(t, radix, a.p+j, x);
        out[a.id] = x;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H) return;
    if (S == 1) {
        memset(result, 0, H);
        return;
    }
    uint8_t classes[256] = {0};
    Job job[128];
    unsigned h = 0;
    uint32_t remaining = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        if (n >= 64) {
            int value = suffix(S, table, events[i], n, classes);
            if (value >= 0) {
                result[i] = (uint8_t)value;
                continue;
            }
        }
        result[i] = start[i];
        if (n) {
            job[h++] = (Job){events[i], n, i};
            remaining += n;
        }
    }
    if (!h) return;

    /* Only compose pairs when enough unresolved work can use them. */
    uint32_t cells = (uint32_t)A * A * S;
    if (A <= 16 && cells <= 8192 && cells <= remaining / 8) {
        const uint8_t *pairs[256];
        uint8_t data[8192];
        for (unsigned a = 0; a < A; ++a) {
            for (unsigned b = 0; b < A; ++b) {
                unsigned key = a * A + b;
                uint8_t *row = data + key * S;
                pairs[key] = row;
                for (unsigned x = 0; x < S; ++x)
                    row[x] = table[b][table[a][x]];
            }
        }
        for (unsigned i = 0; i < h; ++i) {
            if (job[i].n & 1u) {
                unsigned id = job[i].id;
                result[id] = table[*job[i].p][result[id]];
                ++job[i].p;
                --job[i].n;
            }
        }
        replay(pairs, A, job, h, result);
    } else {
        replay(table, 0, job, h, result);
    }
}
