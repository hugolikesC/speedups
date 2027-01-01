#include <stdint.h>
#include <string.h>

/* Keep closed sets of up to eight. A size of nine means too big. */
static uint8_t explore(uint8_t list[], unsigned q, unsigned A, const uint8_t *const table[])
{
    uint8_t seen[256] = {0};
    unsigned n = 1;
    list[0] = (uint8_t)q;
    seen[q] = 1;
    for (unsigned i = 0; i < n; ++i) {
        unsigned x = list[i];
        for (unsigned e = 0; e < A; ++e) {
            unsigned y = table[e][x];
            if (!seen[y]) {
                if (n == 8)
                    return 9;
                seen[y] = 1;
                list[n++] = (uint8_t)y;
            }
        }
    }
    return (uint8_t)n;
}

/* On a closed pair, each event either forces a state or permutes the pair.
   Accumulate swaps backwards, stopping at the last forcing event. */
static int pair_end(const uint8_t *const table[], const uint8_t *p, unsigned len,
                    unsigned q, unsigned other)
{
    unsigned parity = 0;
    while (len) {
        const uint8_t *row = table[p[--len]];
        unsigned y = row[q];
        parity ^= (y != q);
        if (y == row[other])
            break;
    }
    return parity ? (int)other : (int)q;
}

/* Map up to four representatives through a suffix. For n <= 4 the
   endpoints and the two interior samples together cover the domain. */
static int probe(const uint8_t *const table[], const uint8_t *p, unsigned len,
                 const uint8_t *set, unsigned n)
{
    unsigned a = set[0], b = set[n / 3], c = set[2 * n / 3], d = set[n - 1];
    for (unsigned j = 0; j < len; ++j) {
        const uint8_t *row = table[p[j]];
        a = row[a];
        b = row[b];
        c = row[c];
        d = row[d];
    }
    if (a == b && b == c && c == d)
        return (int)a;
    return -1;
}

/* Success requires a proof for every possible incoming state. The length
   is at most 192, so a nonzero byte can label each deduplication round. */
static int absorb(const uint8_t *const table[], const uint8_t *p, unsigned len,
                  const uint8_t *set, unsigned n, unsigned *budget, uint8_t reset[])
{
    int winner = probe(table, p, len, set, n > 4 && n <= 8 ? 4 : n);
    if (winner < 0 || n <= 4)
        return winner;
    if (n <= 8)
        return probe(table, p, len, set + n - 4, 4) == winner ? winner : -1;

    /* Here n is the full state count. A constant row proves agreement. */
    for (unsigned j = len; j; --j) {
        unsigned e = p[j - 1];
        if (!reset[e])
            reset[e] = 1 + (memcmp(table[e], table[e] + 1, n - 1) == 0);
        if (reset[e] == 2)
            return winner;
    }
    uint8_t frontier[256], stamp[256] = {0};
    for (unsigned j = 0; j < len; ++j) {
        if (n > *budget)
            return -1;
        *budget -= n;
        const uint8_t *row = table[p[j]];
        unsigned m = 0;
        for (unsigned i = 0; i < n; ++i) {
            unsigned y = row[set[i]];
            if (stamp[y] != j + 1) {
                stamp[y] = (uint8_t)(j + 1);
                frontier[m++] = (uint8_t)y;
            }
        }
        if (m == 1)
            return winner;
        set = frontier;
        n = m;
    }
    return -1;
}

typedef struct {
    const uint8_t *p;
    unsigned len, state, slot;
} Job;

/* Run unrelated unresolved histories together until the shortest ends. */
static void finish(const uint8_t *const table[], Job *restrict jobs, unsigned count,
                   uint8_t result[])
{
    while (count >= 4) {
        unsigned take = jobs[0].len;
        for (unsigned i = 1; i < 4; ++i)
            if (jobs[i].len < take)
                take = jobs[i].len;
        for (unsigned j = 0; j < take; ++j)
            for (unsigned i = 0; i < 4; ++i) {
                Job *lane = jobs + i;
                lane->state = table[lane->p[j]][lane->state];
            }
        for (unsigned i = 4; i;) {
            --i;
            jobs[i].len -= take;
            if (!jobs[i].len) {
                result[jobs[i].slot] = (uint8_t)jobs[i].state;
                jobs[i] = jobs[--count];
            } else {
                jobs[i].p += take;
            }
        }
    }
    for (unsigned i = 0; i < count; ++i) {
        unsigned x = jobs[i].state;
        for (unsigned j = 0; j < jobs[i].len; ++j)
            x = table[jobs[i].p[j]][x];
        result[jobs[i].slot] = (uint8_t)x;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H || S == 1) {
        memset(result, 0, H);
        return;
    }
    uint8_t all[256];
    for (unsigned i = 0; i < S; ++i)
        all[i] = (uint8_t)i;
    uint8_t cache[256][8], size[256] = {0};
    uint8_t reset[256] = {0};
    Job jobs[128];
    unsigned count = 0;
    for (unsigned i = 0; i < H; ++i) {
        const uint8_t *p = events[i];
        unsigned len = length[i], x = start[i];
        if (!len) {
            result[i] = (uint8_t)x;
            continue;
        }
        if (len >= 128) {
            unsigned budget = len / 2;
            int answer = S == 2 ? pair_end(table, p, len, x, x ^ 1u)
                                : absorb(table, p + (len - 8), 8, all, S, &budget, reset);
            if (answer < 0) {
                /* The prefix may enter a closed region that a test on the
                   whole machine cannot exploit. Keep it even on failure. */
                unsigned width = len / 16;
                for (unsigned j = 0; j < 8; ++j)
                    x = table[p[j]][x];
                p += 8;
                len -= 8;
                if (!size[x] && len >= 16 * A)
                    size[x] = explore(cache[x], x, A, table);
                if (width > 192)
                    width = 192;
                if (size[x] == 1)
                    answer = (int)x;
                else if (size[x] == 2)
                    answer = pair_end(table, p, len, x, cache[x][1]);
                else if (size[x] && size[x] <= 8) {
                    if (size[x] < S && width > 8)
                        answer = absorb(table, p + (len - 8), 8, cache[x], size[x], &budget, reset);
                    if (answer < 0)
                        answer = absorb(table, p + (len - width), width, cache[x], size[x], &budget, reset);
                } else if (width > 8)
                    answer = absorb(table, p + (len - width), width, all, S, &budget, reset);
            }
            if (answer >= 0) {
                result[i] = (uint8_t)answer;
                continue;
            }
        }
        jobs[count++] = (Job){p, len, x, i};
    }
    finish(table, jobs, count, result);
}
