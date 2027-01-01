#include <stdint.h>
#include <string.h>

enum { capacity = 16384 };
struct blocks {
    uint8_t map[capacity];
    uint16_t offset[4][256];
};

/* Try to prove that the tail maps every possible incoming state to one value. */
static int settled(unsigned s, const uint8_t *const table[],
                   const uint8_t *p, unsigned n, uint8_t *answer)
{
    uint8_t tmp[2][256];
    unsigned limit = n / (8 * s);
    if (limit > 16) limit = 16;
    const uint8_t *tail = table[p[--n]];
    for (unsigned j = 0; ; ++j) {
        if (tail[0] == tail[s-1] && !memcmp(tail, tail+1, s-1)) {
            *answer = tail[0];
            return 1;
        }
        if (j == limit) return 0;
        const uint8_t *row = table[p[--n]];
        uint8_t *next = tmp[j & 1];
        for (unsigned x = 0; x < s; ++x) next[x] = tail[row[x]];
        tail = next;
    }
}

/* Return 0 for direct lookup, 1 for powers of a single map, or a block width. */
static unsigned build(struct blocks *b, unsigned s, unsigned a,
                      const uint8_t *const table[], unsigned budget)
{
    uint8_t head[256] = {0}, link[128], rep[128], code[256];
    unsigned k = 0, tests = 0;
    for (unsigned e = 0; e < a; ++e) {
        const uint8_t *row = table[e];
        unsigned h = (row[0] + 17u*row[s/2] + 71u*row[s-1]) & 255u;
        unsigned id = head[h];
        while (id) {
            if (++tests > 3*a) return 0;
            const uint8_t *prior = table[rep[id-1]];
            if (row == prior || !memcmp(row, prior, s)) break;
            id = link[id-1];
        }
        if (!id) {
            if ((uint32_t)(k+1)*(k+1)*s > budget) return 0;
            link[k] = head[h];
            rep[k] = (uint8_t)e;
            id = ++k;
            head[h] = (uint8_t)id;
        }
        code[e] = (uint8_t)(id - 1);
    }

    uint8_t *m = b->map;
    for (unsigned i = 0; i < k; ++i) memcpy(m+i*s, table[rep[i]], s);
    if (k == 1) {
        for (unsigned i = s; i < 17*s; i += s) {
            const uint8_t *prev = m + (i-s);
            for (unsigned x = 0; x < s; ++x) m[i+x] = prev[prev[x]];
        }
        return 1;
    }

    unsigned rows = k, width = 1;
    while (width < 4 && (uint32_t)rows*k*s <= budget) {
        /* Descend so each prefix is read before any other prefix overwrites it. */
        for (unsigned i = rows; i-- > 0; ) {
            const uint8_t *prefix = m + i*s;
            for (unsigned j = k; j-- > 0; ) {
                const uint8_t *last = table[rep[j]];
                uint8_t *out = m + (i*k+j)*s;
                for (unsigned x = 0; x < s; ++x) out[x] = last[prefix[x]];
            }
        }
        rows *= k;
        ++width;
    }
    unsigned stride = s;
    for (unsigned j = width; j-- > 0; ) {
        for (unsigned e = 0; e < a; ++e)
            b->offset[j][e] = (uint16_t)(stride * code[e]);
        stride *= k;
    }
    return width;
}

static uint8_t apply(const struct blocks *b, unsigned s, unsigned width,
                     const uint8_t *const table[], const uint8_t *p, unsigned n, uint8_t x)
{
    const uint16_t (*d)[256] = b->offset;
    if (width == 1) {
        for (unsigned i = 0; n; n >>= 1, i += s)
            if (n & 1u) x = b->map[i+x];
        return x;
    }
    if (width == 4) {
        while (n >= 4) {
            unsigned t = d[0][p[0]] + d[1][p[1]] + d[2][p[2]] + d[3][p[3]];
            x = b->map[t+x];
            p += 4;
            n -= 4;
        }
    } else if (width == 3) {
        while (n >= 3) {
            unsigned t = d[0][p[0]] + d[1][p[1]] + d[2][p[2]];
            x = b->map[t+x];
            p += 3;
            n -= 3;
        }
    } else if (width == 2) {
        while (n >= 2) {
            unsigned t = d[0][p[0]] + d[1][p[1]];
            x = b->map[t+x];
            p += 2;
            n -= 2;
        }
    }
    while (n--) x = table[*p++][x];
    return x;
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    struct blocks b;
    uint8_t jobs[128];
    unsigned count = 0;
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        result[i] = start[i];
        if (S == 1 || !n) continue;
        if (n >= 32 && settled(S, table, events[i], n, &result[i])) continue;
        jobs[count++] = (uint8_t)i;
        total += n;
    }
    if (!count) return;
    unsigned done[128] = {0};
    /* For a larger batch, a single constant row can justify a longer look back. */
    if (total >= 1024 && total >= (uint32_t)A*S) {
        uint8_t reset[256];
        unsigned any = 0;
        for (unsigned e = 0; e < A; ++e) {
            const uint8_t *r = table[e];
            reset[e] = r[0] == r[S-1] && !memcmp(r, r+1, S-1);
            any |= reset[e];
        }
        if (any) for (unsigned j = 0; j < count; ++j) {
            unsigned i = jobs[j], n = length[i], stop = n - n/8;
            while (n > stop && !reset[events[i][n-1]]) --n;
            if (n > stop) {
                result[i] = table[events[i][n-1]][0];
                done[i] = n;
                total -= n;
            }
        }
    }
    unsigned width = 0;
    if (total >= 1024 && total >= 32*S) {
        unsigned budget = total / 8;
        width = build(&b, S, A, table, budget < capacity ? budget : capacity);
    }

    /* When expansion does not fit, keep four independent chains in flight. */
    while (!width && count >= 4) {
        unsigned base = count - 4;
        unsigned i = jobs[base], j = jobs[base+1], k = jobs[base+2], l = jobs[base+3];
        unsigned n = length[i] - done[i];
        for (unsigned r = base + 1; r < count; ++r) {
            unsigned v = jobs[r];
            if (length[v] - done[v] < n) n = length[v] - done[v];
        }
        const uint8_t *p = events[i]+done[i], *q = events[j]+done[j];
        const uint8_t *u = events[k]+done[k], *v = events[l]+done[l];
        uint8_t x = result[i], y = result[j], z = result[k], w = result[l];
        for (unsigned t = 0; t < n; ++t) {
            x = table[p[t]][x];
            y = table[q[t]][y];
            z = table[u[t]][z];
            w = table[v[t]][w];
        }
        result[i] = x; result[j] = y; result[k] = z; result[l] = w;
        for (unsigned r = base; r < count; ) {
            unsigned h = jobs[r];
            done[h] += n;
            if (done[h] == length[h]) jobs[r] = jobs[--count];
            else ++r;
        }
    }
    for (unsigned j = 0; j < count; ++j) {
        unsigned i = jobs[j];
        result[i] = apply(&b, S, width, table, events[i]+done[i],
                          length[i]-done[i], result[i]);
    }
}
