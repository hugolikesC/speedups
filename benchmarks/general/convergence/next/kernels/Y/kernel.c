#include <stdint.h>
#include <string.h>

/* Return the consumed length only when every possible entry state agrees.
   Failed probes leave the caller's state intact. */
static unsigned collapse(const uint8_t *const table[], const uint8_t *p,
                         unsigned n, unsigned states, int ordered,
                         unsigned *budget, uint8_t *known)
{
    if (!ordered && states > 4 && states > *budget) return 0;
    if (ordered || states > 4) {
        /* A disagreement is always conclusive. Agreement suffices for a
           composition of order-preserving or order-reversing functions. */
        uint8_t low = 0, high = (uint8_t)(states - 1);
        unsigned k = 0;
        while (low != high && k < n) {
            const uint8_t *row = table[p[k++]];
            low = row[low];
            high = row[high];
        }
        if (low != high) return 0;
        if (ordered) {
            *known = low;
            return k;
        }
    }

    uint8_t live[256];
    unsigned m = states, j = 0;
    for (unsigned i = 0; i < m; ++i) live[i] = (uint8_t)i;
    if (m > 4) {
        uint16_t seen[256];
        memset(seen, 0, states * sizeof(*seen));
        while (m > 4) {
            if (j == n || m > *budget) return 0;
            *budget -= m;
            const uint8_t *row = table[p[j++]];
            unsigned keep = 0;
            for (unsigned i = 0; i < m; ++i) {
                uint8_t y = row[live[i]];
                live[keep] = y;
                keep += seen[y] != j;
                seen[y] = (uint16_t)j;
            }
            m = keep;
        }
    }
    /* Finish in registers. Pad with duplicates of the first candidate. */
    uint8_t a = live[0], b = live[m - 1];
    uint8_t c = m > 2 ? live[1] : a, d = m > 3 ? live[2] : a;
    while (a != b || a != c || a != d) {
        if (j == n) return 0;
        const uint8_t *row = table[p[j++]];
        a = row[a]; b = row[b]; c = row[c]; d = row[d];
    }
    *known = a;
    return j;
}

struct lane {
    const uint8_t *p;
    unsigned left, id;
    uint8_t x;
};

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H) return;
    if (S == 1) {
        memset(result, 0, H);
        return;
    }
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i) total += length[i];
    uint8_t reset[256];
    int any = 0, ordered = 0;
    if (total >= 256 && (uint32_t)S * A <= 4 * total) {
        ordered = 1;
        for (unsigned e = 0; e < A; ++e) {
            const uint8_t *row = table[e];
            int up = row[0] <= row[S - 1];
            reset[e] = row[0] == row[S - 1] && !memcmp(row, row + 1, S - 1);
            any |= reset[e];
            if (!ordered || reset[e]) continue;
            for (unsigned k = 1; k < S; ++k) {
                if (up ? row[k] < row[k - 1] : row[k] > row[k - 1]) {
                    ordered = 0;
                    break;
                }
            }
        }
    }

    /* Residual lengths in bucket b start at 16 * 4^b. IDs are one-based. */
    uint8_t head[7] = {0}, link[128];
    unsigned rest[128], goal = ordered ? 16 : 2 * S + 8;
    unsigned missed = 0, skip = 0, failed_size = 0;
    for (unsigned i = 0; i < H; ++i) {
        const uint8_t *end = events[i] + length[i];
        unsigned n = length[i];
        uint8_t x = start[i];
        if (any && n >= 16) {
            unsigned limit = 12 + n / 4;
            for (unsigned j = 1; j <= limit; ++j) {
                uint8_t event = *(end - j);
                if (reset[event]) {
                    x = table[event][0];
                    n = j - 1;
                    break;
                }
            }
        }
        if (n >= 128) {
            if (skip && n <= failed_size) {
                --skip;
            } else {
                unsigned cap = n / 16, budget = n / 4;
                if (cap > 1024) cap = 1024;
                unsigned depth = goal < cap ? goal : cap;
                for (;;) {
                    unsigned used = collapse(table, end - depth, depth, S,
                                             ordered, &budget, &x);
                    if (used) {
                        n = depth - used;
                        goal = used < 4 ? 8 : 2 * used;
                        missed = skip = 0;
                        break;
                    }
                    if (depth == cap || (!ordered && S > 4 && budget < S)) {
                        if (missed < 7) ++missed;
                        skip = missed;
                        failed_size = n;
                        break;
                    }
                    depth = depth > cap / 4 ? cap : depth * 4;
                }
            }
        }
        if (n < 16) {
            for (const uint8_t *p = end - n; p != end; ++p)
                x = table[*p][x];
        } else {
            unsigned bucket = 0;
            for (unsigned z = n; z >= 64; z /= 4) ++bucket;
            link[i] = head[bucket];
            head[bucket] = (uint8_t)(i + 1);
            rest[i] = n;
        }
        result[i] = x;
    }

    struct lane q[4] = {0};
    unsigned active = 0, top = 7;
    while (top || active) {
        while (active < 4 && top) {
            if (!head[top - 1]) {
                --top;
                continue;
            }
            unsigned i = head[top - 1] - 1;
            head[top - 1] = link[i];
            q[active++] = (struct lane){events[i] + (length[i] - rest[i]),
                                        rest[i], i, result[i]};
        }
        if (!active) break;
        unsigned span = q[0].left;
        for (unsigned j = 1; j < active; ++j)
            if (q[j].left < span) span = q[j].left;

        /* Keep the full group loop free of refill and termination tests. */
        uint8_t a = q[0].x, b = q[1].x, c = q[2].x, d = q[3].x;
        if (active == 4) {
            for (unsigned j = 0; j < span; ++j) {
                a = table[q[0].p[j]][a];
                b = table[q[1].p[j]][b];
                c = table[q[2].p[j]][c];
                d = table[q[3].p[j]][d];
            }
        } else {
            for (unsigned j = 0; j < span; ++j) {
                a = table[q[0].p[j]][a];
                if (active > 1) b = table[q[1].p[j]][b];
                if (active > 2) c = table[q[2].p[j]][c];
            }
        }
        q[0].x = a; q[1].x = b; q[2].x = c; q[3].x = d;
        for (unsigned j = active; j != 0;) {
            --j;
            q[j].p += span;
            q[j].left -= span;
            if (!q[j].left) {
                result[q[j].id] = q[j].x;
                q[j] = q[--active];
            }
        }
    }
}
