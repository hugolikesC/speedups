#include <stdint.h>
#include <string.h>

typedef struct {
    const uint8_t *p;
    unsigned left, x, id;
} Lane;

/* Return 256 if the bounded search cannot certify an answer. */
static unsigned meet(unsigned S, const uint8_t *const table[],
                     const uint8_t *p, unsigned n, unsigned ordered)
{
    uint8_t path[256];
    unsigned credit = n / 8;
    if (!ordered && S - 2 > credit)
        return 256;

    for (unsigned k = 16; k <= 256 && k <= n / 16; k *= 4) {
        const uint8_t *suffix = p + (n - k);
        unsigned a = 0, b = S - 1;
        for (unsigned j = 0; j < k; ++j) {
            const uint8_t *t = table[suffix[j]];
            a = t[a];
            b = t[b];
            path[j] = (uint8_t)a;
        }
        if (a != b)
            continue;
        if (ordered)
            return a;

        /* A state that joins the saved trajectory stays on it forever. */
        unsigned s;
        for (s = 1; s < S - 1; ++s) {
            unsigned x = s, j = 0;
            do {
                x = table[suffix[j]][x];
                ++j;
            } while (x != path[j - 1] && j < k);
            if (j > credit)
                return 256;
            credit -= j;
            if (x != path[j - 1])
                break;
        }
        if (s == S - 1)
            return a;
    }
    return 256;
}

/* Advance to the next retirement. Each loop carries independent states. */
static void advance(Lane v[6], unsigned used, unsigned n,
                    const uint8_t *const table[])
{
    unsigned a = v[0].x;
    if (used == 1) {
        for (unsigned i = 0; i < n; ++i)
            a = table[v[0].p[i]][a];
        v[0].x = a;
        return;
    }
    if (used & 1)
        v[used] = v[0];  /* Safe spare lane for three or five histories. */
    unsigned b = v[1].x;
    if (used > 4) {
        unsigned c = v[2].x, d = v[3].x, e = v[4].x, f = v[5].x;
        for (unsigned i = 0; i < n; ++i) {
            a = table[v[0].p[i]][a];
            b = table[v[1].p[i]][b];
            c = table[v[2].p[i]][c];
            d = table[v[3].p[i]][d];
            e = table[v[4].p[i]][e];
            f = table[v[5].p[i]][f];
        }
        v[2].x = c; v[3].x = d; v[4].x = e; v[5].x = f;
    } else if (used > 2) {
        unsigned c = v[2].x, d = v[3].x;
        for (unsigned i = 0; i < n; ++i) {
            a = table[v[0].p[i]][a];
            b = table[v[1].p[i]][b];
            c = table[v[2].p[i]][c];
            d = table[v[3].p[i]][d];
        }
        v[2].x = c; v[3].x = d;
    } else {
        for (unsigned i = 0; i < n; ++i) {
            a = table[v[0].p[i]][a];
            b = table[v[1].p[i]][b];
        }
    }
    v[0].x = a; v[1].x = b;
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (S == 1 || !H) {
        memset(result, 0, H);
        return;
    }
    uint32_t total = 0;
    unsigned longest = 0;
    for (unsigned h = 0; h < H; ++h) {
        total += length[h];
        if (length[h] > longest)
            longest = length[h];
    }
    uint8_t reset[256];
    unsigned any = 0, ordered = 0;
    uint32_t cells = (uint32_t)S * A;
    if (longest >= 32 && total >= 8 * A && cells <= 4 * total) {
        ordered = longest >= 256 && cells <= total;
        for (unsigned e = 0; e < A; ++e) {
            const uint8_t *r = table[e];
            reset[e] = r[0] == r[S - 1] && !memcmp(r, r + 1, S - 1);
            any |= reset[e];
            if (!ordered || reset[e])
                continue;
            unsigned up = r[0] < r[S - 1];
            for (unsigned j = 1; j < S; ++j) {
                if (up ? r[j] < r[j - 1] : r[j] > r[j - 1]) {
                    ordered = 0;
                    break;
                }
            }
        }
    }

    /* Queue only the unresolved work, grouped by coarse length. */
    Lane jobs[128], v[6];
    unsigned next[128], head[12] = {0};
    for (unsigned h = 0; h < H; ++h) {
        const uint8_t *p = events[h];
        unsigned x = start[h], n = length[h];
        if (any) {
            unsigned limit = n / 8 < 256 ? n / 8 : 256;
            for (unsigned j = 0; j < limit; ++j) {
                unsigned e = p[n - 1 - j];
                if (reset[e]) {
                    x = table[e][0];
                    p += n - j;
                    n = j;
                    break;
                }
            }
        }
        if (n >= 256) {
            unsigned fixed = meet(S, table, p, n, ordered);
            if (fixed < 256) {
                result[h] = (uint8_t)fixed;
                continue;
            }
        }
        if (n < 32) {
            for (unsigned j = 0; j < n; ++j)
                x = table[p[j]][x];
            result[h] = (uint8_t)x;
            continue;
        }
        unsigned bin = 0;
        for (unsigned m = n; m >= 64; m /= 2) ++bin;
        jobs[h] = (Lane){p, n, x, h};
        next[h] = head[bin];
        head[bin] = h + 1;
    }
    unsigned used = 0, bin = 11;
    for (;;) {
        while (used < 6) {
            while (bin && !head[bin])
                --bin;
            if (!head[bin])
                break;
            unsigned h = head[bin] - 1;
            head[bin] = next[h];
            v[used++] = jobs[h];
        }
        if (!used)
            break;
        unsigned n = v[0].left;
        for (unsigned j = 1; j < used; ++j)
            if (v[j].left < n)
                n = v[j].left;
        advance(v, used, n, table);
        unsigned live = 0;
        for (unsigned j = 0; j < used; ++j) {
            if (v[j].left == n) {
                result[v[j].id] = (uint8_t)v[j].x;
            } else {
                v[j].p += n;
                v[j].left -= n;
                v[live++] = v[j];
            }
        }
        used = live;
    }
}
