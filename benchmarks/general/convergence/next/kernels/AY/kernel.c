#include <stdint.h>
#include <string.h>

static uint8_t walk(const uint8_t *const t[], const uint8_t *p,
                    unsigned n, uint8_t x)
{
    for (unsigned j = 0; j < n; ++j)
        x = t[p[j]][x];
    return x;
}

/* Prove that the suffix has one possible exit, or return -1. */
static int forced(unsigned s, const uint8_t *const t[], const uint8_t *p,
                  unsigned n)
{
    unsigned k = n / 32;
    if (k > 64)
        k = 64;
    p += n - k;

    /* Two different exits disprove convergence. A constant row proves it. */
    uint8_t x = 0, y = (uint8_t)(s - 1);
    unsigned j = 0;
    while (j < k && x != y) {
        const uint8_t *row = t[p[j++]];
        x = row[x];
        y = row[y];
    }
    if (x != y)
        return -1;
    const uint8_t *row = t[p[j - 1]];
    uint8_t exit_state = walk(t, p + j, k - j, x);
    if (s == 2 || memcmp(row, row + 1, s - 1) == 0)
        return exit_state;

    /* Bit j records a verified continuation from just after event j.
       A new path can join it only at that same depth. */
    unsigned fuel = n / 4;
    if (s - 2 > fuel)
        return -1;
    uint64_t seen[256];
    memset(seen, 0, s * sizeof seen[0]);
    for (unsigned i = 1; i < s - 1; ++i) {
        x = (uint8_t)i;
        for (j = 0; j < k; ++j) {
            if (!fuel)
                return -1;
            --fuel;
            x = t[p[j]][x];
            uint64_t bit = (uint64_t)1 << j;
            if (seen[x] & bit)
                break;
            seen[x] |= bit;
        }
        if (j == k && x != exit_state)
            return -1;
    }
    return exit_state;
}

/* Sampling only selects a stride. Each skipped copy is verified separately. */
static unsigned stride(const uint8_t *p, unsigned n)
{
    if (!memcmp(p, p + 1, 16) || !memcmp(p + n - 17, p + n - 16, 16))
        return 1;
    p += (n - 32) / 2;
    for (unsigned d = 1; d <= 16; ++d)
        if (!memcmp(p, p + d, 16))
            return d;
    return 0;
}

static uint8_t periodic(const uint8_t *const t[], const uint8_t *p, unsigned n,
                        uint8_t x, unsigned d, unsigned singleton)
{
    uint8_t where[256] = {0}, path[256];
    while (n >= d + 8) {
        unsigned span = d;
        if (singleton) {
            span = n;
        } else {
            while (n - span >= 8 && !memcmp(p + (span - d), p + span, 8))
                span += 8;
        }
        unsigned copies = span / d;
        if (copies < 2) {
            x = walk(t, p, 8, x);
            span = 8;
        } else {
            span = copies * d;
            for (unsigned k = 0; k < copies; ++k) {
                /* Sparse inverse: reject stale positions from previous runs. */
                unsigned pos = where[x];
                if (pos < k && path[pos] == x) {
                    x = path[pos + (copies - k) % (k - pos)];
                    break;
                }
                /* A repeated state is inevitable before a 257th write. */
                where[x] = (uint8_t)k;
                path[k] = x;
                x = d == 1 ? t[*p][x] : walk(t, p, d, x);
            }
        }
        p += span;
        n -= span;
    }
    return walk(t, p, n, x);
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (S == 1) {
        memset(result, 0, H);
        return;
    }
    unsigned todo[128], done[128], count = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        const uint8_t *p = events[i];
        if (n < 24) {
            result[i] = walk(table, p, n, start[i]);
            continue;
        }
        if (A == 1) {
            result[i] = periodic(table, p, n, start[i], 1, 1);
            continue;
        }
        if (n >= 128) {
            int answer = forced(S, table, p, n);
            if (answer >= 0) {
                result[i] = (uint8_t)answer;
                continue;
            }
            unsigned d = stride(p, n);
            if (d) {
                result[i] = periodic(table, p, n, start[i], d, 0);
                continue;
            }
        }
        result[i] = start[i];
        todo[count++] = i;
        done[i] = 0;
    }

    /* Advance four independent histories to the next completion, then
       replace finished lanes. Write back in original history order. */
    while (count >= 4) {
        const uint8_t *p[4];
        uint8_t x[4];
        unsigned base = count - 4;
        unsigned take = length[todo[base]];
        for (unsigned j = 0; j < 4; ++j) {
            unsigned i = todo[base + j];
            unsigned remaining = length[i] - done[i];
            if (take > remaining)
                take = remaining;
            p[j] = events[i] + done[i];
            x[j] = result[i];
        }
        for (unsigned k = 0; k < take; ++k) {
            x[0] = table[p[0][k]][x[0]];
            x[1] = table[p[1][k]][x[1]];
            x[2] = table[p[2][k]][x[2]];
            x[3] = table[p[3][k]][x[3]];
        }
        count = base;
        for (unsigned j = 0; j < 4; ++j) {
            unsigned i = todo[base + j];
            done[i] += take;
            result[i] = x[j];
            if (done[i] < length[i])
                todo[count++] = i;
        }
    }
    while (count) {
        unsigned i = todo[--count];
        result[i] = walk(table, events[i] + done[i], length[i] - done[i],
                         result[i]);
    }
}
