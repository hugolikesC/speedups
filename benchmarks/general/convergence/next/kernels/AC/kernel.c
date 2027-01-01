#include <stdint.h>
#include <string.h>

enum { UNSEEN, ORDERED, CONSTANT, OTHER };

struct order_info {
    uint8_t kind[256];
    unsigned unchecked;
};

/* A decreasing row exchanges the two extremes but preserves enclosure. */
static unsigned classify(const uint8_t *f, unsigned states)
{
    if (f[0] == f[states - 1])
        return memcmp(f, f + 1, states - 1) == 0 ? CONSTANT : OTHER;
    if (f[0] < f[states - 1]) {
        for (unsigned j = 1; j < states; ++j)
            if (f[j] < f[j - 1]) return OTHER;
    } else {
        for (unsigned j = 1; j < states; ++j)
            if (f[j] > f[j - 1]) return OTHER;
    }
    return ORDERED;
}

/* For an unordered suffix, propagate distinct reachable states until
   there is one, the suffix ends, or the extra work budget runs out. */
static int singleton(unsigned states, const uint8_t *const table[],
                     const uint8_t *p, unsigned m, unsigned *budget)
{
    if (*budget < states) return 0;
    uint16_t mark[256];
    uint8_t live[256];
    memset(mark, 0, states * sizeof mark[0]);
    for (unsigned j = 0; j < states; ++j) live[j] = (uint8_t)j;
    unsigned count = states;
    for (unsigned j = 0; j < m; ++j) {
        if (*budget < count) return 0;
        *budget -= count;
        const uint8_t *f = table[p[j]];
        unsigned used = 0;
        for (unsigned k = 0; k < count; ++k) {
            unsigned x = f[live[k]];
            if (mark[x] != j + 1) {
                mark[x] = (uint16_t)(j + 1);
                live[used++] = (uint8_t)x;
            }
        }
        if (used == 1) return 1;
        if (used == 2) {
            /* This pair exhausts the image, even without monotonicity. */
            unsigned a = live[0], b = live[1];
            while (++j < m && *budget >= 2) {
                *budget -= 2;
                f = table[p[j]];
                a = f[a];
                b = f[b];
                if (a == b) return 1;
            }
            return 0;
        }
        count = used;
    }
    return 0;
}

/* Probe first. Only equal endpoints justify paying for a proof. */
static int probe(unsigned states, const uint8_t *const table[],
                 const uint8_t *p, unsigned m, struct order_info *info,
                 unsigned *budget)
{
    unsigned a = 0, b = states - 1, meet = 0;
    while (meet < m && a != b) {
        const uint8_t *f = table[p[meet++]];
        a = f[a];
        b = f[b];
    }
    if (a != b) return -1;

    /* Only rows up to the first meeting need to preserve enclosure. */
    if (info->unchecked) {
        int unordered = 0;
        for (unsigned j = meet; j != 0; ) {
            unsigned e = p[--j];
            unsigned kind = info->kind[e];
            if (kind == UNSEEN) {
                kind = classify(table[e], states);
                info->kind[e] = (uint8_t)kind;
                if (kind != OTHER) --info->unchecked;
                if (!info->unchecked) break;
            }
            if (kind == CONSTANT) {
                unordered = 0;
                break;
            }
            if (kind == OTHER) unordered = 1;
        }
        if (unordered && !singleton(states, table, p, m, budget)) return -1;
    }
    for (unsigned j = meet; j < m; ++j) a = table[p[j]][a];
    return (int)a;
}

/* Advance four pending chains together. Refill finished lanes until
   fewer than four histories remain. */
static void finish(const uint8_t *const table[], unsigned count,
                   uint8_t pending[], const uint8_t *cursor[],
                   unsigned left[], uint8_t result[])
{
    while (count >= 4) {
        unsigned first = count - 4;
        unsigned a = pending[first], b = pending[first + 1];
        unsigned c = pending[first + 2], d = pending[first + 3];
        unsigned n = left[a] < left[b] ? left[a] : left[b];
        if (left[c] < n) n = left[c];
        if (left[d] < n) n = left[d];
        const uint8_t *pa = cursor[a], *pb = cursor[b];
        const uint8_t *pc = cursor[c], *pd = cursor[d];
        unsigned x = result[a], y = result[b], z = result[c], w = result[d];
        for (unsigned j = 0; j < n; ++j) {
            x = table[pa[j]][x];
            y = table[pb[j]][y];
            z = table[pc[j]][z];
            w = table[pd[j]][w];
        }
        result[a] = (uint8_t)x;
        result[b] = (uint8_t)y;
        result[c] = (uint8_t)z;
        result[d] = (uint8_t)w;
        for (unsigned slot = count; slot > first; ) {
            unsigned i = pending[--slot];
            cursor[i] += n;
            left[i] -= n;
            if (!left[i]) pending[slot] = pending[--count];
        }
    }
    while (count) {
        unsigned i = pending[--count], x = result[i];
        const uint8_t *p = cursor[i];
        for (unsigned j = 0; j < left[i]; ++j) x = table[p[j]][x];
        result[i] = (uint8_t)x;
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
    struct order_info info = {{0}, S == 2 ? 0 : A};
    uint16_t span[256] = {0};
    uint8_t source[256], pending[128];
    const uint8_t *cursor[128];
    unsigned left[128], count = 0, misses = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        const uint8_t *p = events[i];
        if (n >= 128) {
            unsigned last = p[n - 1], m = span[last];
            if (m && m <= n) {
                unsigned r = source[last];
                if (!memcmp(p + (n - m), events[r] + (length[r] - m), m)) {
                    result[i] = result[r];
                    misses = 0;
                    continue;
                }
            }
            /* Periodically retry long proofs even after repeated failures. */
            unsigned cap = (misses & 3) >= 2 ? 16 : n / 8;
            m = cap;
            while (m > 16) m /= 4;
            unsigned budget = n / 4;
            int answer = -1;
            for (; m <= cap; m *= 4) {
                answer = probe(S, table, p + (n - m), m, &info, &budget);
                if (answer >= 0) break;
            }
            if (answer >= 0) {
                result[i] = (uint8_t)answer;
                span[last] = (uint16_t)m;
                source[last] = (uint8_t)i;
                misses = 0;
                continue;
            }
            ++misses;
        }
        result[i] = start[i];
        if (n) {
            pending[count++] = (uint8_t)i;
            cursor[i] = p;
            left[i] = n;
        }
    }
    finish(table, count, pending, cursor, left, result);
}
