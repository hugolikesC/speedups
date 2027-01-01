#include <stdint.h>
#include <string.h>

static int constant(const uint8_t *m, unsigned s)
{
    return m[0] == m[s - 1] && memcmp(m, m + 1, s - 1) == 0;
}

/* A suffix of span bytes has map base. Square it only after confirming
   that the preceding bytes are another copy. Keep the powers for leftovers. */
static unsigned fold(unsigned s, const uint8_t *p, unsigned n, unsigned span,
                     const uint8_t *base, uint8_t *out)
{
    uint8_t storage[16][256];
    const uint8_t *power[17];
    unsigned level = 0;
    power[0] = base;
    while (span <= n - span && !memcmp(p + (n - span - span), p + (n - span), span)) {
        const uint8_t *m = power[level];
        uint8_t *square = storage[level];
        for (unsigned x = 0; x < s; ++x) square[x] = m[m[x]];
        power[++level] = square;
        span += span;
        if (constant(square, s)) {
            memcpy(out, square, s);
            return 0;
        }
    }

    unsigned cut = n - span;
    memcpy(out, power[level], s);
    while (level) {
        const uint8_t *m = power[--level];
        span /= 2;
        if (cut >= span && !memcmp(p + (cut - span), p + (n - span), span)) {
            /* Both maps are powers of base, so their order can be exchanged. */
            for (unsigned x = 0; x < s; ++x) out[x] = m[out[x]];
            cut -= span;
        }
    }
    return constant(out, s) ? 0 : cut;
}

/* Return the length still to evaluate. On a reduction, out maps its final
   state to the original answer. Zero can also mean a constant suffix map. */
static unsigned reduce(unsigned s, const uint8_t *const t[], const uint8_t *p,
                       unsigned n, uint8_t *out)
{
    unsigned block = 0;
    if (n >= 16 * s) {
        const uint8_t *end = p + n;
        for (unsigned d = 1; d <= 8; ++d) {
            if (end[-1] == *(end - d - 1) && !memcmp(end - 32, end - 32 - d, 32)) {
                block = d;
                break;
            }
        }
    }

    unsigned w = block;
    if (!w) {
        /* Disagreement rules out a constant suffix without building its map. */
        w = n / (2 * s);
        if (w > 48) w = 48;
        if (w < 2) return n;
        unsigned a = 0, b = s - 1;
        for (unsigned j = n - w; j < n && a != b; ++j) {
            const uint8_t *row = t[p[j]];
            a = row[a];
            b = row[b];
        }
        if (a != b) return n;
    }

    uint8_t scratch[2][256];
    const uint8_t *m = t[p[n - 1]];
    for (unsigned i = 1; ; ++i) {
        if (constant(m, s)) {
            memcpy(out, m, s);
            return 0;
        }
        if (i == w) break;
        const uint8_t *row = t[p[n - 1 - i]];
        uint8_t *next = scratch[i & 1];
        for (unsigned x = 0; x < s; ++x) next[x] = m[row[x]];
        m = next;
    }
    if (block) return fold(s, p, n, block, m, out);
    memcpy(out, m, s);
    return n - w;
}

struct job {
    const uint8_t *p, *tail;
    unsigned n, id;
    uint8_t x;
};

static uint8_t finish(const struct job *q)
{
    return q->tail ? q->tail[q->x] : q->x;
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
    uint32_t volume = 0;
    for (unsigned i = 0; i < H; ++i) volume += length[i];
    uint8_t reset[256];
    int any = 0;
    if (volume >= (uint32_t)A * S) {
        for (unsigned a = 0; a < A; ++a) {
            reset[a] = (uint8_t)constant(table[a], S);
            any |= reset[a];
        }
    }

    uint8_t maps[128][256];
    struct job queue[128];
    unsigned count = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        const uint8_t *p = events[i];
        uint8_t x = start[i];
        const uint8_t *tail = NULL;
        /* A compressed tail may expose a reset far from the original end. */
        if (n >= 96 && !(any && (reset[p[n - 1]] || reset[p[n - 2]]))) {
            unsigned left = reduce(S, table, p, n, maps[i]);
            if (!left) {
                result[i] = maps[i][x];
                continue;
            }
            if (left < n) tail = maps[i];
            n = left;
        }
        if (any && n >= 16) {
            unsigned stop = n - (8 + n / 8);
            for (unsigned j = n; j > stop; --j) {
                unsigned a = p[j - 1];
                if (reset[a]) {
                    x = table[a][0];
                    p += j;
                    n -= j;
                    break;
                }
            }
        }
        if (n < 16) {
            for (unsigned j = 0; j < n; ++j) x = table[p[j]][x];
            result[i] = tail ? tail[x] : x;
            continue;
        }
        queue[count++] = (struct job){p, tail, n, i, x};
    }

    /* Interleave four independent prefixes until a lane runs out. */
    while (count >= 4) {
        struct job *q = queue + (count - 4);
        unsigned run = q[0].n;
        for (unsigned k = 1; k < 4; ++k) if (q[k].n < run) run = q[k].n;
        uint8_t a = q[0].x, b = q[1].x, c = q[2].x, d = q[3].x;
        for (unsigned j = 0; j < run; ++j) {
            a = table[q[0].p[j]][a];
            b = table[q[1].p[j]][b];
            c = table[q[2].p[j]][c];
            d = table[q[3].p[j]][d];
        }
        q[0].x = a;
        q[1].x = b;
        q[2].x = c;
        q[3].x = d;
        for (unsigned k = 4; k; --k) {
            struct job *z = q + (k - 1);
            z->p += run;
            z->n -= run;
            if (!z->n) {
                result[z->id] = finish(z);
                *z = queue[--count];
            }
        }
    }
    while (count) {
        struct job q = queue[--count];
        for (unsigned j = 0; j < q.n; ++j) q.x = table[q.p[j]][q.x];
        result[q.id] = finish(&q);
    }
}
