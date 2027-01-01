#include <stdint.h>
#include <string.h>

/* A composition of permutations cannot merge two distinct states. */
static int reversible(unsigned S, unsigned A, const uint8_t *const table[])
{
    uint16_t seen[256] = {0};
    for (unsigned a = 0; a < A; ++a) {
        for (unsigned i = 0; i < S; ++i) {
            unsigned y = table[a][i];
            if (seen[y] == a + 1)
                return 0;
            seen[y] = (uint16_t)(a + 1);
        }
    }
    return 1;
}

/* Four independent chains. Agreement is a proof only for the seeds supplied. */
static int meet(const uint8_t *const table[], const uint8_t *p, unsigned n,
                unsigned a, unsigned b, unsigned c, unsigned d)
{
    for (unsigned j = 0; j < n; ++j) {
        const uint8_t *f = table[p[j]];
        a = f[a];
        b = f[b];
        c = f[c];
        d = f[d];
    }
    return a == b && c == d && a == c ? (int)a : -1;
}

/* A constant prefix of a tested suffix is enough. The probe has already
   followed its one remaining state through the rest of the suffix. */
static int certify(unsigned S, const uint8_t *const table[], const uint8_t *p,
                   unsigned n, unsigned *fuel)
{
    int candidate = meet(table, p, n, 0, S / 3, 2 * S / 3, S - 1);
    if (candidate < 0 || S <= 4)
        return candidate;

    uint8_t live[256];
    uint16_t seen[256];
    memset(seen, 0, S * sizeof seen[0]);
    unsigned count = S;
    for (unsigned j = 0; j < n; ++j) {
        if (*fuel < count) {
            *fuel = 0;
            return -1;
        }
        *fuel -= count;
        const uint8_t *f = table[p[j]];
        unsigned next = 0;
        for (unsigned i = 0; i < count; ++i) {
            unsigned y = f[j ? live[i] : i];
            if (seen[y] != j + 1) {
                seen[y] = (uint16_t)(j + 1);
                live[next++] = (uint8_t)y;
            }
        }
        if (next == 1)
            return candidate;
        if (next <= 4)
            return meet(table, p + j + 1, n - j - 1, live[0], live[1],
                        live[next - 2], live[next - 1]);
        count = next;
    }
    return -1;
}

typedef struct {
    const uint8_t *p;
    unsigned n;
    uint8_t id, x;
} job;

/* Refill finished lanes at the shortest remaining length. */
static void finish(const uint8_t *const table[], job work[], unsigned count,
                   uint8_t result[])
{
    while (count >= 4) {
        job *q = work;
        unsigned n = q[0].n;
        for (unsigned i = 1; i < 4; ++i)
            if (q[i].n < n)
                n = q[i].n;
        const uint8_t *p = q[0].p, *r = q[1].p, *s = q[2].p, *t = q[3].p;
        unsigned a = q[0].x, b = q[1].x, c = q[2].x, d = q[3].x;
        for (unsigned j = 0; j < n; ++j) {
            a = table[p[j]][a];
            b = table[r[j]][b];
            c = table[s[j]][c];
            d = table[t[j]][d];
        }
        q[0].x = (uint8_t)a;
        q[1].x = (uint8_t)b;
        q[2].x = (uint8_t)c;
        q[3].x = (uint8_t)d;
        for (unsigned i = 4; i > 0; --i) {
            job *w = q + i - 1;
            w->n -= n;
            if (!w->n) {
                result[w->id] = w->x;
                *w = work[--count];
            } else {
                w->p += n;
            }
        }
    }
    for (unsigned i = 0; i < count; ++i) {
        unsigned x = work[i].x;
        for (unsigned j = 0; j < work[i].n; ++j)
            x = table[work[i].p[j]][x];
        result[work[i].id] = (uint8_t)x;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (S == 1) {
        memset(result, 0, H);
        return;
    }
    job work[128];
    unsigned count = 0, varying = 0, duplicates = 0, saved = 0;
    uint8_t kind[256] = {0}; /* unknown, varying, constant */
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i)
        total += length[i];
    int perm = total >= (uint32_t)16 * A * S && reversible(S, A, table);
    uint8_t copies[128], value = 0;
    const uint8_t *word = NULL;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        const uint8_t *p = events[i];
        uint8_t x = start[i];
        if (n < 8) {
            for (unsigned j = 0; j < n; ++j)
                x = table[p[j]][x];
            result[i] = x;
            continue;
        }
        if (saved && n >= saved && !memcmp(p + (n - saved), word, saved)) {
            result[i] = value;
            continue;
        }
        if (i && n == length[i - 1] && x == start[i - 1] &&
            !memcmp(p, events[i - 1], n)) {
            copies[duplicates++] = (uint8_t)i;
            continue;
        }
        if (!perm && n >= 32 && varying < A) {
            unsigned bound = n - n / 8;
            for (unsigned k = n; k > bound; ) {
                unsigned symbol = p[--k];
                if (!kind[symbol]) {
                    const uint8_t *f = table[symbol];
                    if (f[0] == f[S - 1] && f[0] == f[S / 2] &&
                        !memcmp(f, f + 1, S - 1))
                        kind[symbol] = 2;
                    else {
                        kind[symbol] = 1;
                        if (++varying == A)
                            break;
                    }
                }
                if (kind[symbol] == 2) {
                    x = table[symbol][0];
                    p += k + 1;
                    n -= k + 1;
                    break;
                }
            }
        }

        unsigned fuel = perm ? 0 : n / 4;
        for (unsigned d = 4; d <= n / 16 && fuel >= S; d *= 4) {
            int final = certify(S, table, p + (n - d), d, &fuel);
            if (final >= 0) {
                word = p + (n - d);
                saved = d;
                value = x = (uint8_t)final;
                n = 0;
                break;
            }
        }
        if (n)
            work[count++] = (job){p, n, (uint8_t)i, x};
        else
            result[i] = x;
    }
    finish(table, work, count, result);
    for (unsigned j = 0; j < duplicates; ++j) {
        unsigned i = copies[j];
        result[i] = result[i - 1];
    }
}
