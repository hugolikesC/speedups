#include <stdint.h>
#include <string.h>

enum { limit = 16, dense = limit + 1 };

struct images {
    uint8_t count[256];
    uint8_t value[256][limit];
    uint16_t seen[256];
};

static int constant(struct images *m, unsigned c, const uint8_t *r, unsigned states)
{
    if (m->count[c])
        return m->count[c] == 1;
    if (r[0] != r[states - 1] || memcmp(r, r + 1, states - 1) != 0)
        return 0;
    m->count[c] = 1;
    m->value[c][0] = r[0];
    return 1;
}

/* Classify a symbol once. Its nonzero stamp is never used for another row. */
static unsigned collect(struct images *m, unsigned c, const uint8_t *row,
                        unsigned states)
{
    unsigned k = 0;
    for (unsigned i = 0; i < states; ++i) {
        uint8_t y = row[i];
        if (m->seen[y] == c + 1)
            continue;
        if (k == limit) {
            m->count[c] = dense;
            return i + 1;
        }
        m->seen[y] = (uint16_t)(c + 1);
        m->value[c][k++] = y;
    }
    /* A permutation cannot discard any incoming distinction. */
    m->count[c] = (uint8_t)(k == states ? dense : k);
    return states;
}

/* Return 0 for a proof, n for plain replay, or a shorter prefix length.
   With a shortened prefix, post maps its possible outputs to final states. */
static uint32_t reduce(struct images *m, unsigned states, const uint8_t *const t[],
                       const uint8_t *e, uint32_t n, uint8_t *post, uint8_t *out)
{
    if (n < 64)
        return n;
    unsigned last = e[n - 1];
    if (constant(m, last, t[last], states)) {
        *out = t[last][0];
        return 0;
    }

    uint32_t anchor = n, p = n - 1, spent = 0, budget = n / 8;
    while (p && spent + 4 <= budget) {
        spent += 4;
        unsigned c = e[--p];
        unsigned read = 0;
        if (!m->count[c] && !constant(m, c, t[c], states)) {
            if (states > n)
                break;
            read = collect(m, c, t[c], states);
        }
        unsigned k = m->count[c];
        uint32_t cost = (uint32_t)k * (anchor - p);
        if (k <= limit && (cost <= budget - spent || k == 1)) {
            /* The old map is valid only after applying the anchor row.
               Compute the entire new map before overwriting any entry. */
            uint8_t next[limit];
            unsigned different = 0;
            for (unsigned i = 0; i < k; ++i) {
                uint8_t x = m->value[c][i];
                for (uint32_t j = p + 1; j < anchor; ++j)
                    x = t[e[j]][x];
                if (anchor < n)
                    x = post[t[e[anchor]][x]];
                next[i] = x;
                different |= x ^ next[0];
            }
            if (!different) {
                *out = next[0];
                return 0;
            }
            for (unsigned i = 0; i < k; ++i)
                post[m->value[c][i]] = next[i];
            anchor = p;
            spent += cost;
        }
        /* Charge a cold row after its first opportunity to prove a reset. */
        spent += read;
    }
    return anchor == n ? n : anchor + 1;
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H)
        return;
    memcpy(result, start, H);
    if (S == 1)
        return;

    struct images m;
    uint8_t post[128][256], jobs[128];
    uint32_t pos[128] = {0}, stop[128];
    memset(m.count, 0, A);
    memset(m.seen, 0, S * sizeof m.seen[0]);
    unsigned count = 0;
    for (unsigned i = 0; i < H; ++i) {
        stop[i] = reduce(&m, S, table, events[i], length[i], post[i], &result[i]);
        if (stop[i])
            jobs[count++] = (uint8_t)i;
    }

    /* Interleave independent chains until a lane finishes, then refill it. */
    while (count >= 4) {
        unsigned a = jobs[0], b = jobs[1], c = jobs[2], d = jobs[3];
        uint32_t span = stop[a] - pos[a];
        for (unsigned j = 1; j < 4; ++j) {
            unsigned i = jobs[j];
            uint32_t left = stop[i] - pos[i];
            if (left < span)
                span = left;
        }
        const uint8_t *pa = events[a] + pos[a], *pb = events[b] + pos[b];
        const uint8_t *pc = events[c] + pos[c], *pd = events[d] + pos[d];
        uint8_t x = result[a], y = result[b], z = result[c], w = result[d];
        for (uint32_t j = 0; j < span; ++j) {
            x = table[pa[j]][x];
            y = table[pb[j]][y];
            z = table[pc[j]][z];
            w = table[pd[j]][w];
        }
        result[a] = x;
        result[b] = y;
        result[c] = z;
        result[d] = w;
        for (unsigned lane = 4; lane > 0; --lane) {
            unsigned i = jobs[lane - 1];
            pos[i] += span;
            if (pos[i] == stop[i])
                jobs[lane - 1] = jobs[--count];
        }
    }
    for (unsigned j = 0; j < count; ++j) {
        unsigned i = jobs[j];
        uint8_t x = result[i];
        for (uint32_t p = pos[i]; p < stop[i]; ++p)
            x = table[events[i][p]][x];
        result[i] = x;
    }
    for (unsigned i = 0; i < H; ++i)
        if (stop[i] && stop[i] < length[i])
            result[i] = post[i][result[i]];
}
