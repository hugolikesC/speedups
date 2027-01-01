#include <stdint.h>
#include <string.h>

enum { KNOWN = 1, ORDER = 2, AFFINE = 4, WIRES = 8, CONSTANT = 16 };

/* S >= 2. A row may belong to several composition-closed families. */
static uint8_t classify(unsigned S, const uint8_t r[])
{
    unsigned kinds = KNOWN | ORDER | AFFINE;
    int up = r[0] <= r[S - 1];
    int m = (int)r[1] - (int)r[0];
    if (m < 0) m += (int)S;
    for (unsigned x = 1; x < S; ++x) {
        int d = (int)r[x] - (int)r[x - 1];
        if (up ? d < 0 : d > 0) kinds &= ~(unsigned)ORDER;
        if (d != m && d != m - (int)S) kinds &= ~(unsigned)AFFINE;
        if (kinds == KNOWN) break;
    }
    if ((kinds & ORDER) && r[0] == r[S - 1]) return CONSTANT;

    /* On a full bit cube each output bit can copy or invert at most one
       input bit. A constant bit is also allowed. */
    if ((S & (S - 1)) == 0) {
        unsigned used = 0;
        for (unsigned bit = 1; bit < S; bit *= 2) {
            unsigned delta = r[bit] ^ r[0];
            if (used & delta) return (uint8_t)kinds;
            used |= delta;
            for (unsigned x = 1; x < bit; ++x)
                if ((unsigned)(r[x] ^ r[x + bit]) != delta) return (uint8_t)kinds;
        }
        kinds |= WIRES;
    }
    return (uint8_t)kinds;
}

/* A two-state collision is inconclusive outside a common family.
   In that case propagate the exact distinct image, subject to a work cap. */
static int prove(unsigned S, const uint8_t *const table[], uint8_t kinds[],
                 const uint8_t p[], unsigned n, unsigned *budget)
{
    unsigned common = ORDER | AFFINE | WIRES;
    for (unsigned j = 0; j < n; ++j) {
        unsigned e = p[j];
        if (!kinds[e]) kinds[e] = classify(S, table[e]);
        if (kinds[e] == CONSTANT) return 1;
        common &= kinds[e];
    }
    if (common) return 1;
    if (*budget < S) return 0;

    uint16_t seen[256];
    uint8_t image[256];
    memset(seen, 0, S * sizeof seen[0]);
    unsigned count = S;
    for (unsigned j = 0; j < n; ++j) {
        if (*budget < count) return 0;
        *budget -= count;
        const uint8_t *row = table[p[j]];
        unsigned next = 0;
        for (unsigned i = 0; i < count; ++i) {
            unsigned y = row[j ? image[i] : i];
            if (seen[y] != j + 1) {
                seen[y] = (uint16_t)(j + 1);
                image[next++] = (uint8_t)y;
            }
        }
        if (next == 1) return 1;
        count = next;
    }
    return 0;
}

/* A nonnegative result certifies a suffix independent of the entering state. */
static int suffix(unsigned S, const uint8_t *const table[], uint8_t kinds[],
                  const uint8_t p[], unsigned n)
{
    unsigned budget = n / 4;
    for (unsigned size = 8; size <= n / 8; size *= 4) {
        const uint8_t *tail = p + (n - size);
        unsigned x = 0, y = S - 1;
        for (unsigned j = 0; j < size; ++j) {
            const uint8_t *row = table[tail[j]];
            x = row[x];
            y = row[y];
        }
        if (x == y && prove(S, table, kinds, tail, size, &budget)) return (int)x;
    }
    return -1;
}

/* The slope-one affine case admits a state-independent reduction. */
static int rotations(unsigned S, unsigned A, const uint8_t *const table[],
                     uint8_t shift[])
{
    for (unsigned e = 0; e < A; ++e) {
        const uint8_t *r = table[e];
        unsigned v = r[0];
        shift[e] = r[0];
        if (r[S - 1] != (v ? v - 1 : S - 1)) return 0;
        for (unsigned x = 1; x < S; ++x) {
            if (++v == S) v = 0;
            if (r[x] != v) return 0;
        }
    }
    return 1;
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
    uint32_t work = 0;
    for (unsigned i = 0; i < H; ++i) work += length[i];
    uint8_t shift[256];
    if (work >= 256u + 2u * (uint32_t)A * S && rotations(S, A, table, shift)) {
        for (unsigned i = 0; i < H; ++i) {
            uint32_t sum = start[i];
            const uint8_t *p = events[i];
            for (unsigned j = 0; j < length[i]; ++j) sum += shift[p[j]];
            result[i] = (uint8_t)(sum % S);
        }
        return;
    }

    uint8_t kinds[256] = {0};
    unsigned waiting[128], at[128], count = 0;
    for (unsigned i = 0; i < H; ++i) {
        int answer = suffix(S, table, kinds, events[i], length[i]);
        if (answer >= 0) {
            result[i] = (uint8_t)answer;
        } else {
            result[i] = start[i];
            if (length[i]) {
                at[i] = 0;
                waiting[count++] = i;
            }
        }
    }

    /* Interleave unresolved chains up to the next completion, then refill. */
    while (count >= 4) {
        const uint8_t *p[4];
        uint8_t x[4];
        unsigned run = length[waiting[0]] - at[waiting[0]];
        for (unsigned k = 0; k < 4; ++k) {
            unsigned i = waiting[k];
            p[k] = events[i] + at[i];
            x[k] = result[i];
            if (length[i] - at[i] < run) run = length[i] - at[i];
        }
        for (unsigned j = 0; j < run; ++j) {
            x[0] = table[p[0][j]][x[0]];
            x[1] = table[p[1][j]][x[1]];
            x[2] = table[p[2][j]][x[2]];
            x[3] = table[p[3][j]][x[3]];
        }
        for (unsigned k = 4; k != 0; ) {
            unsigned i = waiting[--k];
            result[i] = x[k];
            at[i] += run;
            if (at[i] == length[i]) waiting[k] = waiting[--count];
        }
    }
    while (count) {
        unsigned i = waiting[--count];
        uint8_t x = result[i];
        for (unsigned j = at[i]; j < length[i]; ++j) x = table[events[i][j]][x];
        result[i] = x;
    }
}
