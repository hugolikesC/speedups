#include <stdint.h>
#include <string.h>

static uint8_t walk(const uint8_t *const table[], const uint8_t *p,
                    unsigned n, uint8_t x)
{
    for (unsigned j = 0; j < n; ++j)
        x = table[p[j]][x];
    return x;
}

/* Keep the exact image of all S states. A destination already emitted at
   this step can be suppressed. The compacted prefix never overtakes i. */
static int image(unsigned S, const uint8_t *const table[], const uint8_t *p,
                 unsigned n, unsigned *fuel)
{
    uint8_t live[256];
    uint_least16_t mark[256] = {0};
    unsigned count = S;
    for (unsigned i = 0; i < S; ++i)
        live[i] = (uint8_t)i;
    for (unsigned j = 0; j < n; ++j) {
        if (count > *fuel) {
            *fuel = 0;
            return -1;
        }
        *fuel -= count;
        const uint8_t *row = table[p[j]];
        unsigned kept = 0;
        for (unsigned i = 0; i < count; ++i) {
            uint8_t y = row[live[i]];
            if (mark[y] != j + 1) {
                mark[y] = (uint_least16_t)(j + 1);
                live[kept++] = y;
            }
        }
        if (kept == 1)
            return walk(table, p + j + 1, n - j - 1, live[0]);
        count = kept;
    }
    return -1;
}

enum { UNKNOWN, RESET, ORDERED, GENERAL };

/* Endpoints can disprove a constant map. Agreement needs a proof. */
static int probe(unsigned S, const uint8_t *const table[], const uint8_t *p,
                 unsigned n, uint8_t shape[], unsigned *fuel)
{
    uint8_t x = 0, y = (uint8_t)(S - 1);
    unsigned j = 0;
    while (j < n && x != y) {
        const uint8_t *row = table[p[j++]];
        x = row[x];
        y = row[y];
    }
    if (x != y)
        return -1;

    /* A reset or a chain of monotone maps makes the endpoint test exact.
       Inspect the meeting row first, and classify each symbol only once. */
    for (unsigned k = S > 2 ? j : 0; k; --k) {
        unsigned a = p[k - 1];
        if (shape[a] == UNKNOWN) {
            const uint8_t *r = table[a];
            if (r[0] == r[S - 1]) {
                shape[a] = memcmp(r, r + 1, S - 1) == 0 ? RESET : GENERAL;
            } else {
                if (*fuel < S) {
                    *fuel = 0;
                    return -1;
                }
                unsigned i = 1;
                if (r[0] < r[S - 1]) {
                    while (i < S && r[i - 1] <= r[i]) ++i;
                } else {
                    while (i < S && r[i - 1] >= r[i]) ++i;
                }
                *fuel -= i;
                shape[a] = i == S ? ORDERED : GENERAL;
            }
        }
        if (shape[a] == RESET)
            break;
        if (shape[a] == GENERAL) {
            if (*fuel < S) {
                *fuel = 0;
                return -1;
            }
            /* A third starting state can cheaply refute a short suffix. */
            if (n < S) {
                uint8_t z = walk(table, p, j, (uint8_t)(S / 2));
                if (x != z && walk(table, p+j, n-j, x) != walk(table, p+j, n-j, z))
                    return -1;
            }
            return image(S, table, p, n, fuel);
        }
    }
    return walk(table, p + j, n - j, x);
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

    uint8_t shape[256], final[256];
    unsigned width[256], queue[128], pos[128];
    const uint8_t *suffix[256];
    memset(shape, UNKNOWN, A);
    memset(width, 0, A * sizeof *width);
    unsigned count = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        if (n >= 128) {
            const uint8_t *end = events[i] + n;
            unsigned a = end[-1], w = width[a], limit = n / 16;
            if (shape[a] == RESET) {
                result[i] = table[a][0];
                continue;
            }
            if (w && w <= limit && memcmp(end - w, suffix[a], w) == 0) {
                result[i] = final[a];
                continue;
            }
            int answer = -1;
            unsigned fuel = n / 2;
            for (w = 8; w <= limit && fuel; w *= 4) {
                answer = probe(S, table, end - w, w, shape, &fuel);
                if (answer >= 0)
                    break;
            }
            if (answer >= 0) {
                width[a] = w;
                suffix[a] = end - w;
                result[i] = final[a] = (uint8_t)answer;
                continue;
            }
        }
        result[i] = start[i];
        if (n) {
            pos[i] = 0;
            queue[count++] = i;
        }
    }

    /* Run unresolved histories four at a time. Refill when the shortest
       lane finishes, retaining all other positions and states. */
    while (count >= 4) {
        unsigned a = queue[0], b = queue[1], c = queue[2], d = queue[3];
        unsigned span = length[a] - pos[a];
        for (unsigned j = 1; j < 4; ++j) {
            unsigned h = queue[j], left = length[h] - pos[h];
            if (left < span) span = left;
        }
        const uint8_t *pa = events[a] + pos[a], *pb = events[b] + pos[b];
        const uint8_t *pc = events[c] + pos[c], *pd = events[d] + pos[d];
        uint8_t x = result[a], y = result[b], z = result[c], t = result[d];
        for (unsigned j = 0; j < span; ++j) {
            x = table[pa[j]][x];
            y = table[pb[j]][y];
            z = table[pc[j]][z];
            t = table[pd[j]][t];
        }
        result[a] = x; result[b] = y; result[c] = z; result[d] = t;
        for (unsigned j = 4; j; --j) {
            unsigned h = queue[j - 1];
            pos[h] += span;
            if (pos[h] == length[h])
                queue[j - 1] = queue[--count];
        }
    }
    for (unsigned j = 0; j < count; ++j) {
        unsigned i = queue[j];
        result[i] = walk(table, events[i] + pos[i], length[i] - pos[i], result[i]);
    }
}
