#include <stdint.h>
#include <string.h>

/* Return the number of events through the last constant transition. */
static unsigned cut(const uint8_t *p, unsigned n, const uint8_t reset[],
                    unsigned single)
{
    if (single < 256) {
        const uint64_t ones = UINT64_C(0x0101010101010101);
        const uint64_t target = ones * single;
        while (n >= 8) {
            uint64_t v;
            memcpy(&v, p + (n - 8), 8);
            v ^= target;
            if ((v - ones) & ~v & (ones << 7)) break;
            n -= 8;
        }
    } else {
        while (n >= 4 && !(reset[p[n-1]] | reset[p[n-2]] |
                           reset[p[n-3]] | reset[p[n-4]]))
            n -= 4;
    }
    while (n && !reset[p[n-1]]) --n;
    return n;
}

/* At depth j, a previously visited post-state already leads to answer.
   Writes made during an unfinished walk cannot be read by that walk:
   it moves to a fresh depth on every transition. */
static int certify(unsigned S, const uint8_t *const table[], const uint8_t *p,
                   unsigned span, unsigned credit, uint8_t *marks, uint8_t tag)
{
    unsigned answer = 0;
    for (unsigned s = 0; s < S; ++s) {
        if (credit < span) return -1;
        uint8_t *layer = marks;
        unsigned x = s, j = 0;
        for (; j < span; ++j, layer += S) {
            x = table[p[j]][x];
            if (layer[x] == tag) break;
            layer[x] = tag;
        }
        if (j == span) {
            if (s) return -1;  /* An unseen terminal state disagrees. */
            answer = x;
            credit -= span;
        } else {
            credit -= j + 1;
        }
    }
    return (int)answer;
}

struct lane {
    const uint8_t *p;
    unsigned n, id, state;
};

static unsigned step(const uint8_t *map, const uint8_t *p, unsigned S,
                     unsigned A, unsigned width, unsigned x)
{
    unsigned code = p[0] * A + p[1];
    if (width == 4) code = code * (A * A) + p[2] * A + p[3];
    return map[code * S + x];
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
    uint32_t total = 0;
    for (unsigned h = 0; h < H; ++h) total += length[h];
    unsigned scan = total >= A + 4 * H ? A : 0;
    uint8_t reset[256];
    unsigned nr = 0, single = 256;
    for (unsigned a = 0; a < scan; ++a) {
        const uint8_t *r = table[a];
        reset[a] = r[0] == r[S-1] && !memcmp(r, r + 1, S - 1);
        if (reset[a]) {
            single = a;
            ++nr;
        }
    }
    if (nr != 1) single = 256;
    uint8_t scratch[32768];
    struct lane pending[128];
    unsigned span = 2 * S + 8;
    if (span > 128) span = 128;
    unsigned ready = 0, count = 0;
    total = 0;
    for (unsigned h = 0; h < H; ++h) {
        const uint8_t *p = events[h];
        unsigned n = length[h], x = start[h];
        if (n && nr) {
            unsigned k = nr == A ? n : cut(p, n, reset, single);
            if (k) {
                x = table[p[k-1]][0];
                p += k;
                n -= k;
            }
        }
        if (n >= 4 * span + 2 * S) {
            if (!ready) {
                memset(scratch, 0, span * S);
                ready = 1;
            }
            int y = certify(S, table, p + (n - span), span, n / 2,
                            scratch, (uint8_t)(h + 1));
            if (y >= 0) {
                result[h] = (uint8_t)y;
                continue;
            }
        }
        if (n < 32) {
            for (unsigned j = 0; j < n; ++j) x = table[p[j]][x];
            result[h] = (uint8_t)x;
        } else {
            pending[count++] = (struct lane){p, n, h, x};
            total += n;
        }
    }
    if (!count) return;

    /* Spend at most one map entry per four unresolved events. */
    uint32_t size = (uint32_t)A * A * S;
    uint32_t budget = total / 4;
    if (budget > sizeof scratch) budget = sizeof scratch;
    unsigned width = 0;
    const uint8_t *map = scratch;
    if (size <= budget) {
        width = 2;
        uint8_t *out = scratch;
        for (unsigned a = 0; a < A; ++a)
            for (unsigned b = 0; b < A; ++b)
                for (unsigned s = 0; s < S; ++s)
                    *out++ = table[b][table[a][s]];
        if (size <= budget / (A * A + 1)) {
            width = 4;
            map = out;
            for (unsigned a = 0; a < size; a += S)
                for (unsigned b = 0; b < size; b += S)
                    for (unsigned s = 0; s < S; ++s)
                        *out++ = scratch[b + scratch[a + s]];
        }
    }

    /* Finish at least one lane per round. Backfill exhausted lanes from
       the end, in reverse index order so the replacements wait one round. */
    while (count >= 4) {
        unsigned n = pending[0].n;
        for (unsigned i = 1; i < 4; ++i)
            if (pending[i].n < n) n = pending[i].n;
        unsigned x = pending[0].state, y = pending[1].state;
        unsigned z = pending[2].state, w = pending[3].state;
        const uint8_t *a = pending[0].p, *b = pending[1].p;
        const uint8_t *c = pending[2].p, *d = pending[3].p;
        unsigned j = 0;
        if (width) {
            for (; n - j >= width; j += width) {
                x = step(map, a+j, S, A, width, x);
                y = step(map, b+j, S, A, width, y);
                z = step(map, c+j, S, A, width, z);
                w = step(map, d+j, S, A, width, w);
            }
        }
        for (; j < n; ++j) {
            x = table[a[j]][x];
            y = table[b[j]][y];
            z = table[c[j]][z];
            w = table[d[j]][w];
        }
        unsigned states[4] = {x, y, z, w};
        for (unsigned i = 4; i;) {
            --i;
            pending[i].p += n;
            pending[i].n -= n;
            pending[i].state = states[i];
            if (!pending[i].n) {
                result[pending[i].id] = (uint8_t)states[i];
                pending[i] = pending[--count];
            }
        }
    }
    for (unsigned i = 0; i < count; ++i) {
        struct lane l = pending[i];
        unsigned j = 0, x = l.state;
        if (width)
            for (; l.n - j >= width; j += width)
                x = step(map, l.p+j, S, A, width, x);
        for (; j < l.n; ++j) x = table[l.p[j]][x];
        result[l.id] = (uint8_t)x;
    }
}
