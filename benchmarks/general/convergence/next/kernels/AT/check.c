#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t rows[256][256], data[262144], start[128];
static const uint8_t *table[256], *events[128];
static unsigned length[128], batches, histories;
static uint32_t visits;

static int verify(const char *test, unsigned s, unsigned a,
                  const uint8_t *const t[], unsigned h, const uint8_t initial[],
                  const uint8_t *const e[], const unsigned n[])
{
    uint8_t expected[128], guarded[130];
    uint32_t total = 0;
    for (unsigned j = 0; j < 130; ++j) guarded[j] = 213;
    for (unsigned i = 0; i < h; ++i) {
        unsigned x = initial[i];
        total += n[i];
        if (n[i] > 65536 || total > 262144 || x >= s) return 0;
        for (unsigned j = 0; j < n[i]; ++j) {
            unsigned symbol = e[i][j];
            if (symbol >= a) return 0;
            x = t[symbol][x];
            if (x >= s) return 0;
        }
        expected[i] = (uint8_t)x;
        guarded[1 + i] = (uint8_t)(x ^ 128u);
    }
    kernel(s, a, t, h, initial, e, n, guarded + 1);
    for (unsigned i = 0; i < h; ++i) {
        if (guarded[i + 1] != expected[i]) {
            printf("%s batch %u history %u length %u expected %u got %u\n",
                   test, batches, i, n[i], (unsigned)expected[i], (unsigned)guarded[i + 1]);
            return 0;
        }
    }
    for (unsigned i = 0; i < 130; ++i) {
        if ((i == 0 || i > h) && guarded[i] != 213) {
            printf("%s wrote outside the result at guard %u\n", test, i);
            return 0;
        }
    }
    ++batches;
    histories += h;
    visits += total;
    return 1;
}

static int batch(const char *test, unsigned s, unsigned a, unsigned h)
{
    return verify(test, s, a, table, h, start, events, length);
}

static int boundaries(void)
{
    const uint8_t zero[1] = {0};
    const uint8_t *one[1] = {zero};
    const unsigned empty[1] = {0};
    if (!verify("empty", 1, 1, one, 0, zero, one, empty)) return 0;
    if (!verify("one empty", 1, 1, one, 1, zero, one, empty)) return 0;
    for (unsigned i = 0; i < 128; ++i) {
        length[i] = i % 3;
        events[i] = data;
        start[i] = 0;
    }
    if (!batch("one state", 1, 1, 128)) return 0;
    /* Row storage, initial states and event bytes overlap. The pointer
       array itself serves as both the symbol table and the event array. */
    uint8_t shared[513];
    const uint8_t *p[16];
    for (unsigned i = 0; i < 513; ++i) shared[i] = (uint8_t)((i + i / 7) % 4);
    for (unsigned i = 0; i < 16; ++i) {
        p[i] = shared + i % 3;
        length[i] = i ? 513 - i % 3 : 0;
    }
    return verify("aliases", 4, 4, p, 16, shared + 1, p, length);
}

static int exhaustive(void)
{
    /* Every two-state binary table, start and word up through length five.
       Repeat with nonempty backgrounds on both sides of the probe cutoff. */
    for (unsigned code = 0; code < 16; ++code) {
        for (unsigned bit = 0; bit < 4; ++bit)
            rows[bit / 2][bit % 2] = (uint8_t)((code >> bit) & 1u);
        for (unsigned pass = 0; pass < 2; ++pass) {
            unsigned h = 0;
            for (unsigned n = 0; n <= 5; ++n) {
                for (unsigned word = 0; word < (1u << n); ++word) {
                    for (unsigned x = 0; x < 2; ++x) {
                        unsigned lead = pass ? 92 + h % 17 : 0;
                        uint8_t *p = data + h * 128;
                        for (unsigned j = 0; j < lead; ++j) p[j] = (j % 11 == 0);
                        for (unsigned j = 0; j < n; ++j) p[lead + j] = (word >> j) & 1u;
                        start[h] = (uint8_t)x;
                        events[h] = p;
                        length[h++] = lead + n;
                    }
                }
            }
            if (!batch("binary", 2, 2, h)) return 0;
        }
    }
    return 1;
}

static int periods(void)
{
    const unsigned copies[] = {1, 2, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33, 50, 51,
                               52, 63, 64, 65, 127, 128, 129, 233, 511};
    unsigned h = sizeof copies / sizeof copies[0];
    for (unsigned a = 0; a < 10; ++a)
        for (unsigned x = 0; x < 17; ++x)
            rows[a][x] = (uint8_t)(((a + 1) * x + 2 * a + 1) % 17);
    for (unsigned d = 1; d <= 9; ++d) {
        for (unsigned i = 0; i < h; ++i) {
            uint8_t *p = data + 5120 * i;
            unsigned offset = 277 + i;
            for (unsigned j = 0; j < offset; ++j) p[j] = 9;
            for (unsigned j = 0; j < copies[i] * d; ++j) p[offset + j] = j % d;
            events[i] = p;
            start[i] = i % 17;
            length[i] = offset + d * copies[i];
        }
        if (!batch("partial power", 17, 10, h)) return 0;
    }
    /* A 51-step collapse occurs between two powers of two. */
    for (unsigned x = 0; x < 52; ++x) {
        rows[0][x] = x ? x - 1 : 0;
        rows[1][x] = x;
    }
    for (unsigned i = 0; i < h; ++i) {
        uint8_t *p = data + i * 2048;
        for (unsigned j = 0; j < 1024; ++j) p[j] = 1;
        for (unsigned j = 0; j < copies[i]; ++j) p[1024 + j] = 0;
        events[i] = p;
        start[i] = 51;
        length[i] = 1024 + copies[i];
    }
    return batch("late collapse", 52, 2, h);
}

static int convergence(void)
{
    /* Endpoints agree but all middle states still depend on the prefix. */
    for (unsigned a = 0; a < 2; ++a)
        for (unsigned x = 0; x < 12; ++x)
            rows[a][x] = (x == 0 || x == 11) ? 0 : 1 + (x + a) % 10;
    for (unsigned i = 0; i < 128; ++i) {
        uint8_t *p = data + 1024 * i;
        unsigned n = i < 20 ? i : 96 + (i * 13) % 900;
        for (unsigned j = 0; j < n; ++j) p[j] = (j % 13 == 0);
        events[i] = p;
        length[i] = n;
        start[i] = i % 12;
    }
    if (!batch("false witness", 12, 2, 128)) return 0;
    for (unsigned x = 0; x < 12; ++x) {
        rows[0][x] = x & 1u;
        rows[1][x] = x < 2 ? 7 : 9;
        rows[2][x] = 11;
    }
    if (!batch("composite collapse", 12, 2, 128)) return 0;
    for (unsigned i = 0; i < 128; ++i) {
        unsigned n = length[i];
        if (n < 16) continue;
        unsigned age = i % 4 == 0 ? 0 : i % 4 == 1 ? 15 : n / 8 + 7 + i % 2;
        data[i * 1024 + n - 1 - age] = 2;
    }
    return batch("reset edges", 12, 3, 128);
}

static int maximum(void)
{
    for (unsigned a = 0; a < 256; ++a)
        for (unsigned x = 0; x < 256; ++x)
            rows[a][x] = (uint8_t)((x + 1 + 2 * a) & 255u);
    for (unsigned x = 0; x < 256; ++x) {
        rows[1][x] = 255 - x;
        rows[2][x] = x ? x - 1 : 0;
    }
    for (unsigned i = 0; i < 4; ++i) {
        length[i] = 65536;
        events[i] = data + i * 65536u;
        start[i] = 255 - i;
    }
    for (unsigned j = 0; j < 65536; ++j) {
        data[j] = 255;
        data[65536u + j] = j & 1u;
        data[131072u + j] = j < 63000 ? (uint8_t)j : 2;
        data[196608u + j] = (uint8_t)(j + j / 17);
    }
    return batch("maximal", 256, 256, 4);
}

static int exposed(void)
{
    /* Noncommuting permutations, with one constant row before a power.
       Vary the residual prefix length, including prefixes shorter than a lane. */
    for (unsigned x = 0; x < 23; ++x) {
        rows[0][x] = (x + 1) % 23;
        rows[1][x] = (x * 3) % 23;
        rows[2][x] = (9 + 5 * x) % 23;
        rows[3][x] = 17;
    }
    for (unsigned i = 0; i < 128; ++i) {
        uint8_t *p = data + i * 1024;
        unsigned prefix = i;
        for (unsigned j = 0; j < prefix; ++j) p[j] = j % 2;
        if (i && i % 3) p[i - 1] = 3;
        for (unsigned j = 0; j < 771; ++j) p[prefix + j] = j % 3;
        events[i] = p;
        length[i] = prefix + 771;
        start[i] = i % 23;
    }
    if (!batch("exposed reset", 23, 4, 128)) return 0;
    for (unsigned i = 0; i < 128; ++i) {
        uint8_t *p = data + i * 1024;
        unsigned n = 128 + 7 * i;
        for (unsigned j = 0; j < n; ++j) p[j] = j % 11 == 0;
        p[n - 1 - (n / 8 + 7 + i % 2)] = 3;
        length[i] = n;
    }
    return batch("bounded reset search", 23, 4, 128);
}

static int varied(void)
{
    const unsigned sizes[] = {2, 3, 7, 15, 32, 63, 128, 255, 256};
    const unsigned counts[] = {1, 3, 4, 5, 9, 28, 67, 128};
    uint32_t v = 437;
    for (unsigned r = 0; r < 36; ++r) {
        unsigned s = sizes[r % 9], a = 1 + (37 * r + 9) % 256, h = counts[r % 8];
        for (unsigned k = 0; k < a; ++k) {
            for (unsigned x = 0; x < s; ++x) {
                v = 1664525u * v + 1013904223u;
                rows[k][x] = (uint8_t)((v >> 8) % s);
            }
        }
        for (unsigned i = 0; i < h; ++i) {
            uint8_t *p = data + 2048 * i;
            v = 1664525u * v + 1013904223u;
            length[i] = (v >> 16) % 2049;
            start[i] = v % s;
            for (unsigned j = 0; j < length[i]; ++j) {
                v = 1664525u * v + 1013904223u;
                p[j] = (uint8_t)((v >> 16) % a);
            }
            events[i] = i % 7 == 6 ? events[i - 1] : p;
            if (i % 7 == 6) length[i] = length[i - 1];
        }
        if (!batch("varied", s, a, h)) return 0;
    }
    return 1;
}

int main(void)
{
    for (unsigned a = 0; a < 256; ++a) table[a] = rows[a];
    if (!boundaries() || !exhaustive() || !periods() || !convergence()
        || !maximum() || !exposed() || !varied()) return 1;
    printf("Passed %u batches, %u histories, %lu reference transitions\n",
           batches, histories, (unsigned long)visits);
    return 0;
}
