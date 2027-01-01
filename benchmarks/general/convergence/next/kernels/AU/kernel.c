#include <stdint.h>
#include <limits.h>
#include <string.h>

typedef struct {
    uint8_t width[256], sample[256][4];
    uint32_t mark[256], generation;
    unsigned possible;
} Images;

/* Keep at most four distinct outputs. Width five means incomplete. */
static unsigned describe(unsigned S, const uint8_t *row, uint8_t v[4])
{
    v[0] = v[1] = v[2] = v[3] = row[0];
    if (row[0] == row[S-1] && !memcmp(row, row+1, S-1)) return 1;
    unsigned k = 1;
    for (unsigned i = 1; i < S; ++i) {
        uint8_t y = row[(i & 1) ? S-1-i/2 : i/2];
        if (y == v[0] || y == v[1] || y == v[2] || y == v[3]) continue;
        if (k == 4) return 5;
        v[k++] = y;
    }
    return k;
}

/* Materialize the exact reachable set only after a successful probe. */
static int certify(Images *c, unsigned S, const uint8_t *const table[],
                   const uint8_t *p, unsigned n, unsigned *credit)
{
    uint8_t live[256];
    unsigned count = S;
    if (!c->generation) memset(c->mark, 0, S * sizeof c->mark[0]);
    for (unsigned i = 0; i < S; ++i) live[i] = (uint8_t)i;
    for (unsigned j = 0; j < n; ++j) {
        if (count > *credit) return 0;
        *credit -= count;
        const uint8_t *row = table[p[j]];
        uint32_t tag = ++c->generation;
        unsigned next = 0;
        for (unsigned i = 0; i < count; ++i) {
            uint8_t y = row[live[i]];
            if (c->mark[y] != tag) {
                c->mark[y] = tag;
                live[next++] = y;
            }
        }
        if (next == 1) return 1;
        count = next;
    }
    return 0;
}

/* Try one small image in each successively larger band of the tail. */
static unsigned suffix(Images *c, unsigned S, const uint8_t *const table[],
                       const uint8_t *p, unsigned n, uint8_t *out)
{
    unsigned limit = n / 32, credit = n / 4, scanned = 0;
    for (unsigned depth = 4; ; depth *= 4) {
        /* One last, wider pass for a rare reset if few symbols remain possible. */
        if (scanned == limit) {
            if (!c->possible || c->possible > limit) return 0;
            depth = n / 4;
        } else if (depth > limit) depth = limit;
        unsigned cut = n-depth, best = 6;
        while (scanned < depth) {
            unsigned pos = n - ++scanned;
            unsigned a = p[pos];
            if (!c->width[a]) {
                c->width[a] = (uint8_t)describe(S, table[a], c->sample[a]);
                c->possible -= c->width[a] != 1;
                if (!c->possible && depth > limit) return 0;
            }
            unsigned w = c->width[a];
            if (w == 1) {
                uint8_t x = c->sample[a][0];
                for (unsigned j = pos+1; j < n; ++j) x = table[p[j]][x];
                *out = x;
                return scanned;
            }
            if (w <= best) {
                best = w;
                cut = pos;
            }
        }
        if (depth > limit) return 0;
        if (best > 4 && credit < S) continue;
        const uint8_t *v = c->sample[p[cut]];
        uint8_t x = v[0], y = v[1], z = v[2], t = v[3];
        for (unsigned j = cut+1; j < n; ++j) {
            const uint8_t *r = table[p[j]];
            x = r[x]; y = r[y]; z = r[z]; t = r[t];
        }
        if (x != y || x != z || x != t) continue;
        if (best <= 4 || certify(c, S, table, p+cut, n-cut, &credit)) {
            *out = x;
            return n-cut;
        }
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H) return;
    if (S == 1) { memset(result, 0, H); return; }
    Images c;
    uint8_t owner[256], pending[128];
    int ready = 0;
    unsigned span[128], count = 0;
    uint32_t work = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        const uint8_t *p = events[i];
        if (!n) { result[i] = start[i]; continue; }
        if (n >= 64) {
            if (!ready) {
                memset(c.width, 0, A);
                memset(owner, 0, A);
                c.generation = 0;
                c.possible = A;
                ready = 1;
            }
            unsigned a = p[n-1];
            if (owner[a]) {
                unsigned h = owner[a]-1, d = span[h];
                if (n >= d && !memcmp(p+n-d, events[h]+length[h]-d, d)) {
                    result[i] = result[h];
                    continue;
                }
            }
            span[i] = suffix(&c, S, table, p, n, result+i);
            if (span[i]) {
                owner[a] = (uint8_t)(i+1);
                continue;
            }
        }
        pending[count++] = (uint8_t)i;
        work += n;
    }
    if (!count) return;

    /* For small tables amortize two-event composition on unresolved work. */
    uint8_t pair[16384];
    uint32_t cost = (uint32_t)A * A * S;
    int paired = cost <= sizeof pair && cost <= work / 12;
    if (paired) {
        unsigned k = 0;
        for (unsigned a = 0; a < A; ++a)
            for (unsigned b = 0; b < A; ++b)
                for (unsigned s = 0; s < S; ++s)
                    pair[k++] = table[b][table[a][s]];
    }

    /* Refill lanes whenever one history ends. Finish any partial group below. */
    unsigned id[4], left[4] = {0}, next = 0;
    const uint8_t *p[4];
    uint8_t x[4];
    for (;;) {
        unsigned take = UINT_MAX;
        for (unsigned k = 0; k < 4; ++k) {
            if (!left[k] && next < count) {
                id[k] = pending[next++];
                left[k] = length[id[k]];
                p[k] = events[id[k]];
                x[k] = start[id[k]];
            }
            if (left[k] < take) take = left[k];
        }
        if (!take) break;
        unsigned j = 0;
        if (paired) {
            for (; j+1 < take; j += 2)
                for (unsigned k = 0; k < 4; ++k)
                    x[k] = pair[(p[k][j]*A + p[k][j+1])*S + x[k]];
        }
        for (; j < take; ++j)
            for (unsigned k = 0; k < 4; ++k)
                x[k] = table[p[k][j]][x[k]];
        for (unsigned k = 0; k < 4; ++k) {
            p[k] += take;
            left[k] -= take;
            if (!left[k]) result[id[k]] = x[k];
        }
    }
    for (unsigned k = 0; k < 4; ++k) {
        if (!left[k]) continue;
        unsigned j = 0;
        uint8_t s = x[k];
        if (paired)
            for (; j+1 < left[k]; j += 2)
                s = pair[(p[k][j]*A + p[k][j+1])*S + s];
        for (; j < left[k]; ++j) s = table[p[k][j]][s];
        result[id[k]] = s;
    }
}
