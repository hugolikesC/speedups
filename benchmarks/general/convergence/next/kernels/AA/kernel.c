#include <stdint.h>
#include <string.h>

enum { UNKNOWN, OTHER, ORDERED, RESET };
static uint8_t classify(const uint8_t *r, unsigned n)
{
    if (r[0] == r[n - 1])
        return memcmp(r, r + 1, n - 1) == 0 ? RESET : OTHER;
    int rising = r[0] < r[n - 1];
    for (unsigned i = 1; i < n; ++i)
        if (rising ? r[i] < r[i - 1] : r[i] > r[i - 1]) return OTHER;
    return ORDERED;
}

/* Try successively longer suffixes. A negative result means "replay". */
static int probe(unsigned states, const uint8_t *const table[],
                 const uint8_t *events, unsigned n, uint8_t kind[])
{
    uint8_t path[1024];
    unsigned limit = n / 32, budget = n / 4;
    if (limit < 4) limit = 4;
    if (limit > 1024) limit = 1024;

    for (unsigned d = 4; ; ) {
        const uint8_t *tail = events + (n - d);
        unsigned x = 0, y = states - 1;
        for (unsigned j = 0; j < d; ++j) {
            const uint8_t *row = table[tail[j]];
            x = row[x];
            y = row[y];
            path[j] = (uint8_t)x;
        }
        if (x == y) {
            if (states == 2) return (int)x;

            /* Constant rows forget the prefix. Monotone rows in either
               direction preserve the endpoint bound under composition. */
            int ordered = 1;
            for (unsigned j = d; j; ) {
                unsigned e = tail[--j];
                if (kind[e] == UNKNOWN) kind[e] = classify(table[e], states);
                if (kind[e] == RESET) return (int)x;
                if (kind[e] == OTHER) ordered = 0;
            }
            if (ordered) return (int)x;

            /* Write the new trajectory over the old one until they meet.
               A miss discards the entire trial, including those writes. */
            if (budget >= states - 2) {
                unsigned s;
                for (s = 1; s < states - 1; ++s) {
                    unsigned z = s, j = 0;
                    unsigned cap = d < budget ? d : budget;
                    for (; j < cap; ++j) {
                        z = table[tail[j]][z];
                        if (z == path[j]) break;
                        path[j] = (uint8_t)z;
                    }
                    if (j == cap) {
                        budget -= cap;
                        break;
                    }
                    budget -= j + 1;
                }
                if (s == states - 1) return (int)x;
            }
        }
        if (d == limit) return -1;
        d = 4 * d;
        if (d > limit / 2) d = limit;
    }
}

/* A pair row applies the first event, then the second. */
static unsigned pair_step(const uint8_t pairs[], const uint8_t *p,
                          unsigned x, unsigned S, unsigned A)
{
    return pairs[(p[0] * A + p[1]) * S + x];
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

    uint8_t kind[256] = {0}, queue[128];
    unsigned pos[128], count = 0;
    uint32_t volume = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        if (n >= 64) {
            int answer = probe(S, table, events[i], n, kind);
            if (answer >= 0) {
                result[i] = (uint8_t)answer;
                continue;
            }
        }
        unsigned x = start[i];
        if (n < 16) {
            for (unsigned j = 0; j < n; ++j)
                x = table[events[i][j]][x];
        } else {
            queue[count++] = (uint8_t)i;
            pos[i] = 0;
            volume += n;
        }
        result[i] = (uint8_t)x;
    }
    if (count == 0) return;

    /* Charge construction only to histories still requiring replay. */
    uint8_t pairs[16384];
    uint32_t cost = (uint32_t)S * A * A;
    int paired = cost <= sizeof pairs && 8 * cost <= volume;
    if (paired) {
        for (unsigned a = 0; a < A; ++a) {
            for (unsigned b = 0; b < A; ++b) {
                uint8_t *dst = pairs + (a * A + b) * S;
                for (unsigned s = 0; s < S; ++s)
                    dst[s] = table[b][table[a][s]];
            }
        }
    }

    /* Consume equal-length chunks, returning any unfinished lanes to the
       queue. The shortest lane finishes on every iteration. */
    while (count >= 4) {
        count -= 4;
        unsigned a = queue[count], b = queue[count + 1];
        unsigned c = queue[count + 2], d = queue[count + 3];
        unsigned n = length[a] - pos[a];
        if (length[b] - pos[b] < n) n = length[b] - pos[b];
        if (length[c] - pos[c] < n) n = length[c] - pos[c];
        if (length[d] - pos[d] < n) n = length[d] - pos[d];
        const uint8_t *p = events[a] + pos[a], *q = events[b] + pos[b];
        const uint8_t *r = events[c] + pos[c], *t = events[d] + pos[d];
        unsigned x = result[a], y = result[b], z = result[c], w = result[d];
        unsigned j = 0;
        if (paired) {
            for (; n - j >= 2; j += 2) {
                x = pair_step(pairs, p + j, x, S, A);
                y = pair_step(pairs, q + j, y, S, A);
                z = pair_step(pairs, r + j, z, S, A);
                w = pair_step(pairs, t + j, w, S, A);
            }
        }
        for (; j < n; ++j) {
            x = table[p[j]][x];
            y = table[q[j]][y];
            z = table[r[j]][z];
            w = table[t[j]][w];
        }
        result[a] = (uint8_t)x;
        result[b] = (uint8_t)y;
        result[c] = (uint8_t)z;
        result[d] = (uint8_t)w;
        if ((pos[a] += n) < length[a]) queue[count++] = (uint8_t)a;
        if ((pos[b] += n) < length[b]) queue[count++] = (uint8_t)b;
        if ((pos[c] += n) < length[c]) queue[count++] = (uint8_t)c;
        if ((pos[d] += n) < length[d]) queue[count++] = (uint8_t)d;
    }
    while (count >= 2) {
        count -= 2;
        unsigned a = queue[count], b = queue[count + 1];
        unsigned n = length[a] - pos[a];
        if (length[b] - pos[b] < n) n = length[b] - pos[b];
        const uint8_t *p = events[a] + pos[a], *q = events[b] + pos[b];
        unsigned x = result[a], y = result[b], j = 0;
        if (paired) {
            for (; n - j >= 2; j += 2) {
                x = pair_step(pairs, p + j, x, S, A);
                y = pair_step(pairs, q + j, y, S, A);
            }
        }
        for (; j < n; ++j) {
            x = table[p[j]][x];
            y = table[q[j]][y];
        }
        result[a] = (uint8_t)x;
        result[b] = (uint8_t)y;
        if ((pos[a] += n) < length[a]) queue[count++] = (uint8_t)a;
        if ((pos[b] += n) < length[b]) queue[count++] = (uint8_t)b;
    }
    if (count) {
        unsigned i = queue[0], x = result[i], j = pos[i];
        const uint8_t *p = events[i];
        if (paired) {
            for (; length[i] - j >= 2; j += 2)
                x = pair_step(pairs, p + j, x, S, A);
        }
        for (; j < length[i]; ++j) x = table[p[j]][x];
        result[i] = (uint8_t)x;
    }
}
