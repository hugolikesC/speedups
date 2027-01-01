#include <stdint.h>
#include <string.h>

/* 0 unexamined, 1 general, 2 order preserving or reversing, 3 constant. */
static unsigned shape(const uint8_t r[], unsigned s) {
    if (r[0] == r[s - 1])
        return memcmp(r, r + 1, s - 1) == 0 ? 3 : 1;
    if (r[0] < r[s - 1]) {
        for (unsigned i = 1; i < s; ++i)
            if (r[i - 1] > r[i]) return 1;
    } else {
        for (unsigned i = 1; i < s; ++i)
            if (r[i - 1] < r[i]) return 1;
    }
    return 2;
}

/* Keep the exact set until at most eight trajectories remain. */
static int image(unsigned k, const uint8_t *const t[], const uint8_t *p,
                 unsigned n, unsigned *budget) {
    uint8_t live[256];
    for (unsigned i = 0; i < k; ++i) live[i] = (uint8_t)i;
    if (k > 8) {
        uint16_t seen[256] = {0};
        while (k > 8 && n) {
            if (*budget < k) return -1;
            *budget -= k;
            const uint8_t *r = t[*p++];
            unsigned out = 0;
            for (unsigned i = 0; i < k; ++i) {
                unsigned y = r[live[i]];
                live[out] = (uint8_t)y;
                out += seen[y] != n;
                seen[y] = (uint16_t)n;
            }
            k = out;
            --n;
        }
    }
    if (!n) return k == 1 ? live[0] : -1;
    for (unsigned i = k; i < 8; ++i) live[i] = live[0];
    unsigned a = live[0], b = live[1], c = live[2], d = live[3];
    if (k <= 4) {
        for (unsigned i = 0; i < n; ++i) {
            const uint8_t *r = t[p[i]];
            a = r[a]; b = r[b]; c = r[c]; d = r[d];
        }
    } else {
        unsigned e = live[4], f = live[5], g = live[6], h = live[7];
        for (unsigned i = 0; i < n; ++i) {
            const uint8_t *r = t[p[i]];
            a = r[a]; b = r[b]; c = r[c]; d = r[d];
            e = r[e]; f = r[f]; g = r[g]; h = r[h];
        }
        if (a != e || a != f || a != g || a != h) return -1;
    }
    return a == b && a == c && a == d ? (int)a : -1;
}

/* Probe geometrically longer suffixes, caching row facts for this call. */
static int suffix(unsigned s, const uint8_t *const t[], const uint8_t *end,
                  unsigned n, unsigned cap, uint8_t tags[], uint32_t *credit,
                  unsigned *proved) {
    unsigned limit = n / 16, scanned = 0, ordered = 1, budget = n / 4;
    if (limit > cap) limit = cap;
    unsigned span = limit;
    while (span > 24) span = (span + 3) / 4;
    for (;;) {
        while (scanned < span) {
            ++scanned;
            unsigned sym = *(end - scanned);
            if (!tags[sym]) {
                if (*credit < s) return -1;
                *credit -= s;
                tags[sym] = (uint8_t)shape(t[sym], s);
            }
            if (tags[sym] == 3) {
                *proved = scanned;
                unsigned x = t[sym][0];
                for (unsigned j = scanned - 1; j; --j) x = t[*(end - j)][x];
                return (int)x;
            }
            if (tags[sym] == 1) ordered = 0;
        }
        *proved = span;
        const uint8_t *p = end - span;
        unsigned x = 0, y = s - 1;
        if (ordered || s > 8) {
            for (unsigned i = 0; i < span; ++i) {
                const uint8_t *r = t[p[i]];
                x = r[x]; y = r[y];
            }
            if (x == y && ordered) return (int)x;
        }
        if ((s <= 8 && !ordered) || x == y) {
            if (s > 8 && budget < s) return -1;
            int answer = image(s, t, p, span, &budget);
            if (answer >= 0) return answer;
        }
        if (span == limit) return -1;
        span = span * 4 > limit ? limit : span * 4;
    }
}

typedef struct {
    const uint8_t *p;
    unsigned left, id, x;
} lane;

/* The shortest occupied lane sets a safe common bound for the inner loop. */
static void advance(const uint8_t *const t[], lane v[], unsigned k, unsigned m) {
    unsigned a = v[0].x;
    if (k == 1) {
        for (unsigned j = 0; j < m; ++j) a = t[v[0].p[j]][a];
        v[0].x = a;
        return;
    }
    for (unsigned i = k; i < (k <= 4 ? 4u : 8u); ++i) v[i] = v[0];
    unsigned b = v[1].x, c = v[2].x, d = v[3].x;
    if (k <= 4) {
        for (unsigned j = 0; j < m; ++j) {
            a = t[v[0].p[j]][a]; b = t[v[1].p[j]][b];
            c = t[v[2].p[j]][c]; d = t[v[3].p[j]][d];
        }
    } else {
        unsigned e = v[4].x, f = v[5].x, g = v[6].x, h = v[7].x;
        for (unsigned j = 0; j < m; ++j) {
            a = t[v[0].p[j]][a]; b = t[v[1].p[j]][b];
            c = t[v[2].p[j]][c]; d = t[v[3].p[j]][d];
            e = t[v[4].p[j]][e]; f = t[v[5].p[j]][f];
            g = t[v[6].p[j]][g]; h = t[v[7].p[j]][h];
        }
        v[4].x = e; v[5].x = f; v[6].x = g; v[7].x = h;
    }
    v[0].x = a; v[1].x = b; v[2].x = c; v[3].x = d;
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]) {
    if (!H) return;
    if (S == 1) { memset(result, 0, H); return; }
    uint8_t tags[256], cached = 0;
    memset(tags, 0, A);
    const uint8_t *tail = NULL;
    unsigned saved = 0;
    uint32_t credit = 0;
    lane v[8];
    unsigned next = 0, k = 0, misses = 0;
    while (k || next < H) {
        while (k < 8 && next < H) {
            unsigned i = next++, n = length[i];
            if (!n) {
                result[i] = start[i];
                continue;
            }
            if (n >= 128) {
                /* A proved byte suffix is independent of its entering state. */
                const uint8_t *end = events[i] + n;
                if (saved && saved <= n && !memcmp(end - saved, tail, saved)) {
                    result[i] = cached;
                    continue;
                }
                /* After two misses keep checking the immediate tail and
                   periodically try a deeper proof again. */
                unsigned cap = misses < 2 || misses % 8 == 0 ? 1024 : 8;
                credit += n / 2;
                unsigned proved;
                int x = suffix(S, table, end, n, cap, tags, &credit, &proved);
                if (x >= 0) {
                    misses = 0;
                    saved = proved;
                    tail = end - saved;
                    result[i] = cached = (uint8_t)x;
                    continue;
                }
                ++misses;
            }
            v[k++] = (lane){events[i], n, i, start[i]};
        }
        if (!k) break;
        unsigned m = v[0].left;
        for (unsigned i = 1; i < k; ++i)
            if (v[i].left < m) m = v[i].left;
        advance(table, v, k, m);
        unsigned kept = 0;
        for (unsigned i = 0; i < k; ++i) {
            if (v[i].left == m) result[v[i].id] = (uint8_t)v[i].x;
            else {
                v[i].p += m;
                v[i].left -= m;
                v[kept++] = v[i];
            }
        }
        k = kept;
    }
}
