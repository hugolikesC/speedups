/* Interleave literal spans; skip complete periods inside repeated events. */
#include <stdint.h>
#include <string.h>

typedef struct {
    const uint8_t *p;
    uint32_t left, span;
    unsigned id;
    uint8_t x;
} Work;

/* One most recently closed orbit. Positions can be stale, so validate
   both the bound and the corresponding state before using one. */
typedef struct {
    uint8_t pos[256], path[256];
    const uint8_t *row;
    unsigned size, loop;
} Orbit;

static uint8_t term(const Orbit *o, uint32_t k)
{
    if (k >= o->size) k = o->loop + (k - o->loop) % (o->size - o->loop);
    return o->path[k];
}

static uint8_t power(Orbit *o, const uint8_t f[], uint8_t x, uint32_t n)
{
    if (n < 32) {
        for (unsigned i = 0; i < n; ++i) x = f[x];
        return x;
    }
    unsigned at = o->pos[x];
    if (at < o->size && o->row == f && o->path[at] == x)
        return term(o, at + n);
    for (unsigned k = 0; k < n; ++k) {
        unsigned j = o->pos[x];
        if (j < k && o->path[j] == x) {
            o->row = f;
            o->size = k;
            o->loop = j;
            return term(o, n);
        }
        o->pos[x] = (uint8_t)k;
        o->path[k] = x;
        x = f[x];
    }
    o->size = 0;
    return x;
}

/* Consume leading runs. Probe sparsely elsewhere so ordinary spans
   remain long. A run missed by the probes is literal input. */
static uint32_t next_span(Work *w, const uint8_t *const t[], Orbit *o)
{
    uint32_t k = 0;
    while (k + 32 <= w->left) {
        const uint8_t *q = w->p + k;
        if (q[0] != q[31] || memcmp(q, q + 1, 31)) {
            k += 32;
            continue;
        }
        if (k) return k;
        const uint8_t e = *w->p;
        uint32_t n = 32;
        while (n + 8 <= w->left && !memcmp(w->p, w->p + n, 8)) n += 8;
        while (n < w->left && w->p[n] == e) ++n;
        w->x = power(o, t[e], w->x, n);
        w->p += n;
        w->left -= n;
    }
    return w->left;
}

/* Look for a late reset, then try to certify a short suffix by
   catching trajectories up to the path from state zero. */
static int tail(unsigned s, const uint8_t *const t[], uint8_t kind[],
                const uint8_t *p, uint32_t n, uint8_t *answer)
{
    unsigned back = n / 32;
    if (back > 32) back = 32;
    for (unsigned k = 1; k <= back; ++k) {
        uint8_t e = p[n - k];
        const uint8_t *f = t[e];
        if (!kind[e])
            kind[e] = 1 + (f[0] == f[s - 1] && !memcmp(f, f + 1, s - 1));
        if (kind[e] == 2) {
            uint8_t x = f[0];
            for (uint32_t j = n - k + 1; j < n; ++j) x = t[p[j]][x];
            *answer = x;
            return 1;
        }
    }
    if (n < 256 || n < 8 * s) return 0;
    uint8_t path[128], a = 0, b = (uint8_t)(s - 1);
    unsigned width = n / 32;
    if (width > 128) width = 128;
    p += n - width;
    for (unsigned j = 0; j < width; ++j) {
        const uint8_t *f = t[p[j]];
        path[j] = a = f[a];
        b = f[b];
    }
    if (a != b) return 0;
    unsigned budget = n / 4;
    for (unsigned y = 1; y + 1 < s; ++y) {
        uint8_t x = (uint8_t)y;
        unsigned j = 0;
        do {
            x = t[p[j]][x];
            if (x == path[j]) break;
            if (++j == width) return 0;
        } while (1);
        if (j + 1 > budget) return 0;
        budget -= j + 1;
    }
    *answer = a;
    return 1;
}

/* Keep the number of independent state chains fixed in each hot loop. */
static void advance(Work w[], unsigned lanes, uint32_t n,
                    const uint8_t *const t[])
{
    const uint8_t *p[6];
    uint8_t x[6];
    for (unsigned i = 0; i < lanes; ++i) {
        p[i] = w[i].p;
        x[i] = w[i].x;
    }
    if (lanes == 6) {
        for (uint32_t j = 0; j < n; ++j)
            for (unsigned i = 0; i < 6; ++i) x[i] = t[p[i][j]][x[i]];
    } else if (lanes == 4) {
        for (uint32_t j = 0; j < n; ++j)
            for (unsigned i = 0; i < 4; ++i) x[i] = t[p[i][j]][x[i]];
    } else if (lanes == 2) {
        for (uint32_t j = 0; j < n; ++j)
            for (unsigned i = 0; i < 2; ++i) x[i] = t[p[i][j]][x[i]];
    } else {
        for (uint32_t j = 0; j < n; ++j) x[0] = t[p[0][j]][x[0]];
    }
    for (unsigned i = 0; i < lanes; ++i) {
        w[i].x = x[i];
        w[i].p += n;
        w[i].left -= n;
        w[i].span -= n;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H) return;
    if (S == 1) { memset(result, 0, H); return; }
    Orbit orbit = {0};
    if (A == 1) {
        for (unsigned i = 0; i < H; ++i)
            result[i] = power(&orbit, table[0], start[i], length[i]);
        return;
    }
    Work queue[128];
    uint8_t kind[256];
    memset(kind, 0, A);
    unsigned count = 0;
    for (unsigned i = 0; i < H; ++i) {
        if (length[i] < 8) {
            uint8_t x = start[i];
            for (unsigned j = 0; j < length[i]; ++j) x = table[events[i][j]][x];
            result[i] = x;
            continue;
        }
        if (tail(S, table, kind, events[i], length[i], result + i)) continue;
        Work *w = &queue[count];
        *w = (Work){events[i], length[i], 0, i, start[i]};
        w->span = next_span(w, table, &orbit);
        if (w->span) ++count;
        else result[i] = w->x;
    }
    while (count) {
        unsigned lanes = count >= 6 ? 6 : count >= 4 ? 4 : count >= 2 ? 2 : 1;
        unsigned first = count - lanes;
        uint32_t n = queue[first].span;
        for (unsigned i = first + 1; i < count; ++i)
            if (queue[i].span < n) n = queue[i].span;
        advance(queue + first, lanes, n, table);
        /* Descending order ensures a moved lane was already processed. */
        for (unsigned i = count; i > first; ) {
            Work *w = &queue[--i];
            if (w->span) continue;
            w->span = next_span(w, table, &orbit);
            if (!w->span) {
                result[w->id] = w->x;
                queue[i] = queue[--count];
            }
        }
    }
}
