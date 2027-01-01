#include <stdint.h>
#include <string.h>

typedef struct {
    const uint8_t *p;
    uint32_t n;
    unsigned id;
    uint8_t x;
} History;

/* A failed probe is inconclusive. Only a constant map certifies an answer. */
static int tail(unsigned S, const uint8_t *const t[], const uint8_t *p, uint32_t n)
{
    const uint8_t *f = t[p[n - 1]];
    if (f[0] == f[S - 1] && !memcmp(f, f + 1, S - 1))
        return f[0];

    uint32_t depth = n / (3u * S);
    if (depth < 2) return -1;
    if (depth > 6u * S) depth = 6u * S;
    unsigned a = 0, b = S - 1;
    for (uint32_t i = n - depth; i < n && a != b; ++i) {
        const uint8_t *row = t[p[i]];
        a = row[a];
        b = row[b];
    }
    if (a != b) return -1;

    uint8_t tmp[2][256];
    for (uint32_t j = 2; j <= depth; ++j) {
        uint8_t *g = tmp[j & 1u];
        const uint8_t *row = t[p[n - j]];
        for (unsigned x = 0; x < S; ++x)
            g[x] = f[row[x]];
        if (g[0] == g[S - 1] && !memcmp(g, g + 1, S - 1))
            return g[0];
        f = g;
    }
    return -1;
}

/* Rows for ordered pairs, optionally composed again into four-event rows. */
static unsigned build(unsigned S, unsigned A, const uint8_t *const t[],
                      uint32_t pairs_used, uint32_t fours_used, uint8_t *maps)
{
    uint32_t pairs = (uint32_t)A * A;
    uint32_t size = pairs * S;
    if (size > pairs_used / 2) return 1;
    int four = size <= (fours_used / 2) / pairs;
    uint8_t *pair = four ? maps + size * pairs : maps;
    for (unsigned i = 0; i < A; ++i) {
        for (unsigned j = 0; j < A; ++j) {
            uint8_t *out = pair + ((uint32_t)i * A + j) * S;
            for (unsigned x = 0; x < S; ++x)
                out[x] = t[j][t[i][x]];
        }
    }
    if (!four) return 2;
    for (uint32_t i = 0; i < pairs; ++i) {
        for (uint32_t j = 0; j < pairs; ++j) {
            uint8_t *out = maps + (i * pairs + j) * S;
            for (unsigned x = 0; x < S; ++x)
                out[x] = pair[j * S + pair[i * S + x]];
        }
    }
    return 4;
}

static inline uint8_t step(const uint8_t *p, uint8_t x, unsigned k,
                           unsigned S, unsigned A, const uint8_t *maps,
                           const uint8_t *const t[])
{
    if (k == 1) return t[p[0]][x];
    uint32_t code;
    if (k == 4 && A <= 4) {
        /* The four radix-A prefixes fit in four separate product bytes.
           Specify the byte order explicitly, without a wider pointer. */
        uint32_t digits = p[0] | ((uint32_t)p[1] << 8)
                        | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
        uint32_t factor = 1u | ((uint32_t)A << 8)
                        | ((uint32_t)(A * A) << 16) | ((uint32_t)(A * A * A) << 24);
        code = (uint32_t)((uint64_t)digits * factor) >> 24;
    } else {
        code = (uint32_t)p[0] * A + p[1];
        if (k == 4) code = code * (A * A) + p[2] * A + p[3];
    }
    return maps[code * S + x];
}

/* All nonempty unary histories share the same powers of the transition. */
static void unary(unsigned S, const uint8_t *row, History q[], unsigned count,
                  uint8_t *maps, uint8_t result[])
{
    memcpy(maps, row, S);
    for (unsigned j = 1; j <= 16; ++j) {
        const uint8_t *prev = maps + (j - 1) * S;
        for (unsigned x = 0; x < S; ++x)
            maps[j * S + x] = prev[prev[x]];
    }
    for (unsigned i = 0; i < count; ++i) {
        uint8_t x = q[i].x;
        for (uint32_t n = q[i].n, j = 0; n; n >>= 1, ++j)
            if (n & 1u) x = maps[j * S + x];
        result[q[i].id] = x;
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
    History q[128];
    uint32_t work = 0, pairs_used = 0, fours_used = 0;
    unsigned count = 0;
    for (unsigned i = 0; i < H; ++i) {
        uint32_t n = length[i];
        if (n < 4) {
            uint8_t x = start[i];
            for (uint32_t j = 0; j < n; ++j) x = table[events[i][j]][x];
            result[i] = x;
            continue;
        }
        if (A > 1 && n >= 64 && n >= S) {
            int answer = tail(S, table, events[i], n);
            if (answer >= 0) {
                result[i] = (uint8_t)answer;
                continue;
            }
        }
        q[count++] = (History){events[i], n, i, start[i]};
        work += n;
        pairs_used += n / 2;
        fours_used += n / 4;
    }
    if (!count) return;
    uint8_t maps[65536];
    if (A == 1 && work >= 17u * S) {
        unary(S, table[0], q, count, maps, result);
        return;
    }
    unsigned k = build(S, A, table, pairs_used, fours_used, maps);
    while (count) {
        unsigned lanes = count < 4 ? count : 4;
        History *v = q + (count - lanes);
        uint32_t span = v[0].n;
        for (unsigned j = 1; j < lanes; ++j)
            if (v[j].n < span) span = v[j].n;
        span -= span & (k - 1u);  /* Complete groups only, k is a power of two. */
        uint8_t a = v[0].x, b = 0, c = 0, d = 0;
        if (lanes >= 2) b = v[1].x;
        if (lanes >= 3) c = v[2].x;
        if (lanes == 4) d = v[3].x;
        if (lanes == 4 && k == 1) {
            for (uint32_t i = 0; i < span; ++i) {
                a = table[v[0].p[i]][a];
                b = table[v[1].p[i]][b];
                c = table[v[2].p[i]][c];
                d = table[v[3].p[i]][d];
            }
        } else if (lanes == 4) {
            for (uint32_t i = 0; i < span; i += k) {
                a = step(v[0].p + i, a, k, S, A, maps, table);
                b = step(v[1].p + i, b, k, S, A, maps, table);
                c = step(v[2].p + i, c, k, S, A, maps, table);
                d = step(v[3].p + i, d, k, S, A, maps, table);
            }
        } else {
            for (uint32_t i = 0; i < span; i += k) {
                a = step(v[0].p + i, a, k, S, A, maps, table);
                if (lanes >= 2) b = step(v[1].p + i, b, k, S, A, maps, table);
                if (lanes >= 3) c = step(v[2].p + i, c, k, S, A, maps, table);
            }
        }
        uint8_t state[4] = {a, b, c, d};
        count -= lanes;
        for (unsigned j = 0; j < lanes; ++j) {
            History h = v[j];
            h.x = state[j];
            h.p += span;
            h.n -= span;
            if (h.n >= k) q[count++] = h;
            else {
                for (uint32_t i = 0; i < h.n; ++i) h.x = table[h.p[i]][h.x];
                result[h.id] = h.x;
            }
        }
    }
}
