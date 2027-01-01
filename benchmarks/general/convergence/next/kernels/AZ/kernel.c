#include <stdint.h>
#include <string.h>

enum { UNKNOWN, CONSTANT, ORDERED, GENERAL };

struct machine {
    const uint8_t *const *row;
    unsigned states;
    uint8_t kind[256];
    unsigned stamp, seen[256];
};

static uint8_t classify(const uint8_t *r, unsigned s)
{
    if (r[0] == r[s - 1])
        return memcmp(r, r + 1, s - 1) == 0 ? CONSTANT : GENERAL;
    unsigned i = 1;
    if (r[0] < r[s - 1]) {
        while (i < s && r[i - 1] <= r[i]) ++i;
    } else {
        while (i < s && r[i - 1] >= r[i]) ++i;
    }
    return i == s ? ORDERED : GENERAL;
}

static uint8_t walk(const struct machine *m, const uint8_t *e,
                    unsigned i, unsigned n, uint8_t x)
{
    for (; i < n; ++i) x = m->row[e[i]][x];
    return x;
}

/* A positive return certifies that the final state depends only on
   that many trailing event bytes. A failed probe leaves out untouched. */
static unsigned probe(struct machine *m, const uint8_t *e, unsigned n,
                      unsigned begin, unsigned *budget, uint8_t *out)
{
    uint8_t x = 0, y = m->states - 1;
    unsigned meet = begin;
    for (; meet < n; ++meet) {
        const uint8_t *r = m->row[e[meet]];
        x = r[x];
        y = r[y];
        if (x == y) break;
    }
    if (meet == n) return 0;

    /* Search back for the latest reset, even after an accidental collision.
       Only rows through the meeting need a monotonicity check. */
    unsigned split = n;
    for (unsigned j = n; j > begin;) {
        unsigned a = e[--j];
        uint8_t kind = m->kind[a];
        if (kind == UNKNOWN) {
            const uint8_t *r = m->row[a];
            if (j > meet && r[0] != r[m->states - 1]) continue;
            m->kind[a] = kind = classify(r, m->states);
        }
        if (kind == CONSTANT) {
            *out = walk(m, e, j + 1, n, m->row[a][0]);
            return n - j;
        }
        if (j <= meet && kind == GENERAL) split = j;
    }
    if (split == n) {
        *out = walk(m, e, meet + 1, n, x);
        return n - begin;
    }

    /* Before split the two extremes enclose every possible state, even
       with order reversals. Carry that enclosing interval as a set. */
    x = walk(m, e, begin, split, 0);
    y = walk(m, e, begin, split, m->states - 1);
    unsigned low = x < y ? x : y;
    unsigned count = (x < y ? y : x) - low + 1;
    if (count > *budget) return 0;
    uint8_t live[256];
    if (!m->stamp) memset(m->seen, 0, m->states * sizeof *m->seen);
    for (unsigned i = 0; i < count; ++i) live[i] = low + i;
    for (unsigned j = split; j < n; ++j) {
        if (count > *budget) return 0;
        *budget -= count;
        /* At least two budget units per stamp, at most 32768 per call. */
        unsigned stamp = ++m->stamp;
        const uint8_t *r = m->row[e[j]];
        unsigned next = 0;
        for (unsigned i = 0; i < count; ++i) {
            unsigned z = r[live[i]];
            if (m->seen[z] != stamp) {
                m->seen[z] = stamp;
                live[next++] = z;
            }
        }
        if (next == 1) {
            *out = walk(m, e, j + 1, n, live[0]);
            return n - begin;
        }
        count = next;
    }
    return 0;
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
    struct machine m;
    m.row = table;
    m.states = S;
    m.stamp = 0;
    memset(m.kind, UNKNOWN, A);
    unsigned depth[256], pos[128];
    uint8_t owner[256], work[128];
    memset(owner, 0, A);
    unsigned left = 0;
    for (unsigned i = 0; i < H; ++i) {
        const uint8_t *e = events[i];
        unsigned n = length[i];
        if (n < 16) {
            result[i] = walk(&m, e, 0, n, start[i]);
            continue;
        }
        unsigned key = e[n - 1], k;
        if (owner[key] && (k = depth[key]) <= n) {
            unsigned prev = owner[key] - 1;
            if (!memcmp(e + (n - k), events[prev] + (length[prev] - k), k)) {
                result[i] = result[prev];
                continue;
            }
        }

        unsigned limit = n / 16, shift = 0, budget = n / 4;
        while ((limit >> shift) > 8) shift += 2;
        for (;;) {
            k = probe(&m, e, n, n - (limit >> shift), &budget, &result[i]);
            if (k) {
                depth[key] = k;
                owner[key] = i + 1;
                break;
            }
            if (!shift) {
                result[i] = start[i];
                pos[i] = 0;
                work[left++] = i;
                break;
            }
            shift -= 2;
        }
    }

    /* Drain unresolved histories in independent lanes. Each pass retires
       at least one history. Keep partial states in the output buffer. */
    while (left >= 4) {
        unsigned ids[4], run = length[work[left - 1]];
        for (unsigned j = 0; j < 4; ++j) {
            unsigned i = ids[j] = work[--left];
            unsigned remaining = length[i] - pos[i];
            if (remaining < run) run = remaining;
        }
        unsigned a = ids[0], b = ids[1], c = ids[2], d = ids[3];
        const uint8_t *p = events[a] + pos[a], *q = events[b] + pos[b];
        const uint8_t *r = events[c] + pos[c], *s = events[d] + pos[d];
        uint8_t x = result[a], y = result[b], z = result[c], t = result[d];
        for (unsigned j = 0; j < run; ++j) {
            x = table[p[j]][x];
            y = table[q[j]][y];
            z = table[r[j]][z];
            t = table[s[j]][t];
        }
        result[a] = x;
        result[b] = y;
        result[c] = z;
        result[d] = t;
        for (unsigned j = 0; j < 4; ++j) {
            unsigned i = ids[j];
            pos[i] += run;
            if (pos[i] < length[i]) work[left++] = i;
        }
    }
    while (left) {
        unsigned i = work[--left];
        result[i] = walk(&m, events[i], pos[i], length[i], result[i]);
    }
}
