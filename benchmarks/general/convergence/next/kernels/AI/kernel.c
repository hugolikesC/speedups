#include <stdint.h>
#include <string.h>

typedef struct {
    const uint8_t *p;
    unsigned n, x, out;
} History;

static void compose(uint8_t *dst, unsigned states,
                    const uint8_t *first, const uint8_t *second)
{
    for (unsigned x = 0; x < states; ++x)
        dst[x] = second[first[x]];
}

/* Direct-mapped memo for sparse alphabets. A full key is mandatory.
   On a conflict leave the current pair and all remaining input intact. */
static void sparse(unsigned S, const uint8_t *const table[], unsigned count,
                   History jobs[], uint8_t bank[], unsigned budget)
{
    /* 0 = empty, 1 = seen once, otherwise bank offset plus two. */
    struct slot { uint16_t key, code; } cache[4096] = {{0, 0}};
    unsigned used = 0;
    for (unsigned i = 0; i < count; ++i) {
        History *job = &jobs[i];
        const uint8_t *p = job->p;
        unsigned left = job->n, x = job->x;
        while (left >= 2) {
            unsigned a = p[0], b = p[1], key = a * 256u + b;
            struct slot *slot = &cache[(a * 257u ^ b) & 4095u];
            if (!slot->code) {
                if (budget < S)
                    break;
                budget -= S;
                slot->key = (uint16_t)key;
                slot->code = 1;
                x = table[b][table[a][x]];
            } else {
                if (slot->key != key)
                    break;
                if (slot->code == 1) {
                    compose(bank + used, S, table[a], table[b]);
                    slot->code = (uint16_t)(used + 2);
                    used += S;
                }
                x = bank[slot->code - 2u + x];
            }
            p += 2;
            left -= 2;
        }
        job->p = p;
        job->n = left;
        job->x = x;
        if (left >= 2)
            return;
    }
}

static inline unsigned code(const uint8_t *p, unsigned step)
{
    return step == 1 ? p[0] : 16u * p[0] + p[1];
}

/* Advance four independent chains to their next completion, then
   refill the vacated lanes from the end of the active array. */
static void replay(unsigned step, const uint8_t *const rows[],
                   unsigned count, History jobs[], uint8_t result[])
{
    while (count >= 4) {
        unsigned n = jobs[0].n;
        for (unsigned k = 1; k < 4; ++k)
            if (jobs[k].n < n)
                n = jobs[k].n;
        unsigned a = jobs[0].x, b = jobs[1].x, c = jobs[2].x, d = jobs[3].x;
        for (unsigned j = 0; j < n; j += step) {
            a = rows[code(jobs[0].p + j, step)][a];
            b = rows[code(jobs[1].p + j, step)][b];
            c = rows[code(jobs[2].p + j, step)][c];
            d = rows[code(jobs[3].p + j, step)][d];
        }
        jobs[0].x = a;
        jobs[1].x = b;
        jobs[2].x = c;
        jobs[3].x = d;
        for (unsigned k = 4; k != 0;) {
            --k;
            if (jobs[k].n == n) {
                result[jobs[k].out] = (uint8_t)jobs[k].x;
                --count;
                if (k != count)
                    jobs[k] = jobs[count];
            } else {
                jobs[k].p += n;
                jobs[k].n -= n;
            }
        }
    }
    for (unsigned i = 0; i < count; ++i) {
        unsigned x = jobs[i].x;
        for (unsigned j = 0; j < jobs[i].n; j += step)
            x = rows[code(jobs[i].p + j, step)][x];
        result[jobs[i].out] = (uint8_t)x;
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
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i)
        total += length[i];

    /* A constant action discards its entire prefix. Limit the search
       on histories where such an action may be rare. */
    uint8_t reset[256];
    unsigned any = 0;
    if (total >= 1024 && total >= (uint32_t)S * A) {
        for (unsigned a = 0; a < A; ++a) {
            reset[a] = memcmp(table[a], table[a] + 1, S - 1) == 0;
            any |= reset[a];
        }
    }

    History jobs[128];
    unsigned count = 0;
    for (unsigned i = 0; i < H; ++i) {
        const uint8_t *p = events[i];
        unsigned n = length[i], x = start[i];
        if (any) {
            for (unsigned k = 0; k < ((uint32_t)n + 7u) / 8u; ++k) {
                unsigned j = n - 1 - k;
                if (reset[p[j]]) {
                    x = table[p[j]][0];
                    total -= j + 1;
                    p += j + 1;
                    n -= j + 1;
                    break;
                }
            }
        }
        if (n)
            jobs[count++] = (History){p, n, x, i};
        else
            result[i] = (uint8_t)x;
    }

    /* At most one composed state entry per eight remaining events. */
    uint8_t bank[32768];
    unsigned budget = total / 8;
    if (A <= 16 && (uint32_t)A * A * S <= budget) {
        const uint8_t *pairs[256];
        unsigned used = 0;
        for (unsigned a = 0; a < A; ++a) {
            for (unsigned b = 0; b < A; ++b) {
                compose(bank + used, S, table[a], table[b]);
                pairs[16 * a + b] = bank + used;
                used += S;
            }
        }
        for (unsigned i = 0; i < count; ++i) {
            History *job = &jobs[i];
            if (job->n & 1u) {
                job->x = table[*job->p++][job->x];
                --job->n;
            }
        }
        replay(2, pairs, count, jobs, result);
    } else {
        if (total >= 4096 && budget >= 4 * S)
            sparse(S, table, count, jobs, bank, budget);
        replay(1, table, count, jobs, result);
    }
}
