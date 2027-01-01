#include <stdint.h>

struct lane {
    const uint8_t *p;
    unsigned n, id;
};

/* The two extremal inputs have already agreed. Check whether that suffices.
   Order can reverse at any step. Classify each encountered row only once. */
static int certified(unsigned S, const uint8_t *const t[], const uint8_t *p,
                     unsigned k, uint8_t answer, uint8_t order[], unsigned *budget)
{
    unsigned j;
    for (j = 0; j < k; ++j) {
        unsigned e = p[j];
        if (!order[e]) {
            const uint8_t *r = t[e];
            unsigned i = 1;
            if (r[0] <= r[S - 1]) {
                while (i < S && r[i - 1] <= r[i]) ++i;
            } else {
                while (i < S && r[i - 1] >= r[i]) ++i;
            }
            order[e] = i == S ? 1 : 2;
        }
        if (order[e] == 2) break;
    }
    if (j == k) return 1;

    /* A nonmonotone row can fold both ends around a persistent interior. */
    if (*budget < S) return 0;
    uint8_t middle = (uint8_t)(S / 2);
    for (j = 0; j < k; ++j) middle = t[p[j]][middle];
    if (middle != answer) return 0;
    if (S <= 3) return 1;

    /* Prove agreement of all states. The image shrinks in place. */
    uint16_t seen[256];
    uint8_t image[256];
    for (unsigned i = 0; i < S; ++i) {
        seen[i] = 0;
        image[i] = (uint8_t)i;
    }
    unsigned rank = S;
    for (j = 0; j < k; ++j) {
        if (*budget < rank) return 0;
        *budget -= rank;
        const uint8_t *r = t[p[j]];
        unsigned next = 0;
        for (unsigned i = 0; i < rank; ++i) {
            uint8_t v = r[image[i]];
            if (seen[v] != j + 1) {
                seen[v] = (uint16_t)(j + 1);
                image[next++] = v;
            }
        }
        if (next == 1) return 1;
        rank = next;
    }
    return 0;
}

static uint8_t two(const uint8_t pairs[], unsigned S, unsigned A,
                   const uint8_t *p, uint8_t x)
{
    return pairs[(p[0] * A + p[1]) * S + x];
}

/* Stripe the unresolved histories. On a small alphabet with enough work
   left, fuse pairs of events to shorten each dependent chain. */
static void finish(unsigned S, unsigned A, const uint8_t *const t[],
                   struct lane q[], unsigned count, uint32_t volume, uint8_t out[])
{
    uint8_t pairs[8192];
    uint32_t cost = (uint32_t)S * A * A;
    int fuse = cost <= sizeof pairs && volume >= 12 * cost;
    if (fuse) {
        for (unsigned a = 0; a < A; ++a)
            for (unsigned b = 0; b < A; ++b) {
                uint8_t *r = pairs + (a * A + b) * S;
                for (unsigned i = 0; i < S; ++i) r[i] = t[b][t[a][i]];
            }
    }

    while (count >= 4) {
        struct lane *g = q + count - 4;
        unsigned n = g[0].n;
        for (unsigned i = 1; i < 4; ++i)
            if (g[i].n < n) n = g[i].n;
        const uint8_t *a = g[0].p, *b = g[1].p, *c = g[2].p, *d = g[3].p;
        uint8_t x = out[g[0].id], y = out[g[1].id];
        uint8_t z = out[g[2].id], w = out[g[3].id];
        unsigned j = 0;
        if (fuse) {
            for (; j + 1 < n; j += 2) {
                x = two(pairs, S, A, a + j, x);
                y = two(pairs, S, A, b + j, y);
                z = two(pairs, S, A, c + j, z);
                w = two(pairs, S, A, d + j, w);
            }
        }
        for (; j < n; ++j) {
            x = t[a[j]][x];
            y = t[b[j]][y];
            z = t[c[j]][z];
            w = t[d[j]][w];
        }
        out[g[0].id] = x;
        out[g[1].id] = y;
        out[g[2].id] = z;
        out[g[3].id] = w;
        count -= 4;
        for (unsigned i = 0; i < 4; ++i)
            if (g[i].n > n)
                q[count++] = (struct lane){g[i].p + n, g[i].n - n, g[i].id};
    }
    for (unsigned i = 0; i < count; ++i) {
        struct lane g = q[i];
        uint8_t x = out[g.id];
        unsigned j = 0;
        if (fuse)
            for (; j + 1 < g.n; j += 2) x = two(pairs, S, A, g.p + j, x);
        for (; j < g.n; ++j) x = t[g.p[j]][x];
        out[g.id] = x;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H) return;
    if (S == 1) {
        for (unsigned i = 0; i < H; ++i) result[i] = 0;
        return;
    }
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i) total += length[i];
    uint8_t reset[256], order[256] = {0};
    unsigned any = 0;
    if (total >= 4 * A && total >= 32) {
        for (unsigned e = 0; e < A; ++e) {
            const uint8_t *r = table[e];
            unsigned j = S - 1;
            while (j && r[0] == r[j]) --j;
            reset[e] = j == 0;
            any |= reset[e];
        }
    }
    struct lane pending[128];
    unsigned count = 0;
    uint32_t volume = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        const uint8_t *p = events[i];
        uint8_t x = start[i];
        if (any && n >= 16) {
            unsigned limit = n < 512 ? n / 4 : 128;
            for (unsigned d = 1; d <= limit; ++d) {
                unsigned e = p[n - d];
                if (reset[e]) {
                    x = table[e][0];
                    p += n - d + 1;
                    n = d - 1;
                    break;
                }
            }
        }
        /* Reject divergent tails with two witnesses. Equality alone
           never authorizes skipping the prefix. */
        unsigned budget = n / 2;
        for (unsigned k = 8; k <= n / 16; k *= 4) {
            const uint8_t *tail = p + (n - k);
            uint8_t lo = 0, hi = (uint8_t)(S - 1);
            for (unsigned j = 0; j < k; ++j) {
                const uint8_t *r = table[tail[j]];
                lo = r[lo];
                hi = r[hi];
            }
            if (lo == hi && certified(S, table, tail, k, lo, order, &budget)) {
                x = lo;
                n = 0;
                break;
            }
        }
        if (n < 16) {
            for (unsigned j = 0; j < n; ++j) x = table[p[j]][x];
        } else {
            pending[count++] = (struct lane){p, n, i};
            volume += n;
        }
        result[i] = x;
    }
    if (count) finish(S, A, table, pending, count, volume, result);
}
