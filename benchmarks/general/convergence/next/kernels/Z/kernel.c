#include <stdint.h>
#include <string.h>

/* A lane holds the unprocessed suffix and the state just before it. */
typedef struct { const uint8_t *p; unsigned n, x, id; } Lane;

/* Test two states before paying to prove a suffix constant on ALL states. */
static int forced(const uint8_t *const t[], unsigned S, const uint8_t *p, unsigned n)
{
    unsigned d = n / (4u * S);
    if (d < 2) return -1;
    if (d > 64) d = 64;
    unsigned a = 0, b = S - 1;
    for (unsigned i = n - d; i < n && a != b; ++i) {
        const uint8_t *row = t[p[i]];
        a = row[a];
        b = row[b];
    }
    if (a != b) return -1;

    uint8_t buf[2][256];
    const uint8_t *f = t[p[n - 1]];
    for (unsigned j = 1; ; ++j) {
        if (f[0] == f[S - 1] && !memcmp(f, f + 1, S - 1)) return f[0];
        if (j == d) return -1;
        const uint8_t *row = t[p[n - 1 - j]];
        uint8_t *next = buf[j & 1u];
        for (unsigned x = 0; x < S; ++x) next[x] = f[row[x]];
        f = next;
    }
}

/* Double the word length at each stage. The penultimate table uses
   scratch, so the final table always lands in flat. */
static unsigned compile_rows(uint8_t flat[], unsigned S, unsigned A,
                             const uint8_t *const t[], uint32_t total)
{
    unsigned limit = (total / 6u > 32768u ? 32768u : total / 6u) / S;
    if (A > limit / A) {
        if (A > limit / 2) return 0;
        for (unsigned e = 0; e < A; ++e) memcpy(flat + S * e, t[e], S);
        return 1;
    }
    unsigned width = 2;
    if (A <= 16 && A * A <= limit / (A * A)) {
        unsigned four = A * A * A * A;
        width = four <= limit / four ? 8 : 4;
    }
    uint8_t scratch[3072];
    const uint8_t *half[128];
    unsigned rows = A;
    for (unsigned w = 2; ; w *= 2) {
        uint8_t *bank = (w * 2 == width) ? scratch : flat;
        for (unsigned i = 0; i < rows; ++i) {
            const uint8_t *left = t[i];
            for (unsigned j = 0; j < rows; ++j) {
                uint8_t *dst = bank + (i * rows + j) * S;
                const uint8_t *right = t[j];
                for (unsigned x = 0; x < S; ++x) dst[x] = right[left[x]];
            }
        }
        if (w == width) return width;
        rows *= rows;
        for (unsigned i = 0; i < rows; ++i) half[i] = bank + i * S;
        t = half;
    }
}

/* Explicit byte order, no alignment or extra readable bytes required.
   The multiplier either folds adjacent pairs or folds an entire quartet. */
static inline uint32_t fold(const uint8_t *p, uint32_t multiplier)
{
    uint32_t w = (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
                 ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
    return (uint32_t)((uintmax_t)w * multiplier);
}

static inline unsigned step(const uint8_t *p, unsigned x, unsigned k,
                            unsigned S, unsigned A, uint32_t m,
                            const uint8_t *const t[], const uint8_t flat[])
{
    if (k == 1) return flat ? flat[p[0] * S + x] : t[p[0]][x];
    unsigned index;
    if (k == 2) {
        index = p[0] * A + p[1];
    } else if (k == 4) {
        uint32_t pairs = fold(p, m);
        index = ((pairs >> 8) & 255u) * (A * A) + (pairs >> 24);
    } else {
        index = (fold(p, m) >> 24) * (A * A * A * A) + (fold(p + 4, m) >> 24);
    }
    return flat[index * S + x];
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H) return;
    if (S == 1) { memset(result, 0, H); return; }
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i) total += length[i];

    uint8_t reset[256];
    unsigned any = 0, bijective = S <= 32 && total >= (uint32_t)4 * A * S * S;
    if (total >= 4u * A) {
        for (unsigned i = 0; i < A; ++i) {
            const uint8_t *r = table[i];
            reset[i] = r[0] == r[S - 1] && !memcmp(r, r + 1, S - 1);
            any |= reset[i];
            if (bijective) {
                uint32_t image = 0;
                for (unsigned x = 0; x < S; ++x) image |= (uint32_t)1 << r[x];
                bijective = image == (UINT32_MAX >> (32 - S));
            }
        }
    }

    Lane lanes[128];
    unsigned count = 0;
    total = 0;
    for (unsigned i = 0; i < H; ++i) {
        const uint8_t *p = events[i];
        unsigned n = length[i], x = start[i];
        if (any) {
            unsigned bound = 8 + n / 8;
            if (bound > n) bound = n;
            unsigned j = 0;
            while (j < bound && !reset[p[n - 1 - j]]) ++j;
            if (j < bound) {
                x = table[p[n - 1 - j]][0];
                p += n - j;
                n = j;
            }
        }
        if (n < 16) {
            for (unsigned j = 0; j < n; ++j) x = table[p[j]][x];
            result[i] = (uint8_t)x;
            continue;
        }
        int fixed = bijective ? -1 : forced(table, S, p, n);
        if (fixed >= 0) {
            result[i] = (uint8_t)fixed;
            continue;
        }
        lanes[count++] = (Lane){p, n, x, i};
        total += n;
    }
    if (!count) return;

    uint8_t bank[32768];
    unsigned k = compile_rows(bank, S, A, table, total);
    const uint8_t *flat = k ? bank : NULL;
    if (!k) k = 1;
    uint32_t radix = (uint32_t)A << 8;
    uint32_t m = 1u + radix;
    if (k == 8) m = 1u + radix * (1u + radix * m);

    /* Run four independent dependency chains until the shortest finishes.
       Fill its slot from the back. At most three chains remain at the end. */
    while (count >= 4) {
        unsigned end = lanes[0].n;
        unsigned first = 0;
        for (unsigned i = 1; i < 4; ++i) {
            if (lanes[i].n < end) {
                end = lanes[i].n;
                first = i;
            }
        }
        end -= end % k;
        unsigned x = lanes[0].x, y = lanes[1].x, z = lanes[2].x, w = lanes[3].x;
        for (unsigned j = 0; j < end; j += k) {
            x = step(lanes[0].p + j, x, k, S, A, m, table, flat);
            y = step(lanes[1].p + j, y, k, S, A, m, table, flat);
            z = step(lanes[2].p + j, z, k, S, A, m, table, flat);
            w = step(lanes[3].p + j, w, k, S, A, m, table, flat);
        }
        lanes[0].x = x; lanes[1].x = y;
        lanes[2].x = z; lanes[3].x = w;
        for (unsigned i = 0; i < 4; ++i) {
            lanes[i].p += end;
            lanes[i].n -= end;
        }
        Lane done = lanes[first];
        for (unsigned j = 0; j < done.n; ++j) done.x = table[done.p[j]][done.x];
        result[done.id] = (uint8_t)done.x;
        lanes[first] = lanes[--count];
    }
    for (unsigned i = 0; i < count; ++i) {
        Lane l = lanes[i];
        unsigned j = 0;
        for (; l.n - j >= k; j += k)
            l.x = step(l.p + j, l.x, k, S, A, m, table, flat);
        for (; j < l.n; ++j) l.x = table[l.p[j]][l.x];
        result[l.id] = (uint8_t)l.x;
    }
}
