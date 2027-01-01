#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t rows[256][256], storage[128][2049], longest[4][65536];
static const uint8_t *table[256], *events[128];
static unsigned length[128], calls, histories;
static uint8_t starts[128];

static int compare(unsigned S, unsigned A, unsigned H, const uint8_t *start)
{
    uint8_t expected[128], output[130];
    uint32_t total = 0;
    ++calls;
    histories += H;
    for (unsigned i = 0; i < 130; ++i) output[i] = 173;
    for (unsigned h = 0; h < H; ++h) {
        uint8_t x = start[h];
        total += length[h];
        if (x >= S || length[h] > 65536 || total > 262144) return 0;
        for (unsigned j = 0; j < length[h]; ++j) {
            unsigned a = events[h][j];
            if (a >= A) return 0;
            x = table[a][x];
            if (x >= S) return 0;
        }
        expected[h] = x;
        output[h + 1] = (uint8_t)(x ^ 255u);
    }
    kernel(S, A, table, H, start, events, length, output + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = i && i <= H ? expected[i - 1] : 173;
        if (output[i] != want) {
            printf("Failure at call %u S=%u A=%u H=%u buffer[%u]=%u expected %u\n",
                   calls, S, A, H, i, (unsigned)output[i], want);
            return 0;
        }
    }
    return 1;
}

static int binary(void)
{
    unsigned h = 0;
    for (unsigned n = 0; n <= 5; ++n) {
        for (unsigned word = 0; word < (1u << n); ++word) {
            uint8_t *p = storage[h] + (2049 - n);
            for (unsigned j = 0; j < n; ++j) p[j] = (word >> j) & 1;
            for (unsigned x = 0; x < 2; ++x) {
                starts[h] = (uint8_t)x;
                events[h] = n ? p : storage[h];
                length[h++] = n;
            }
        }
    }
    for (unsigned t = 0; t < 16; ++t) {
        for (unsigned a = 0; a < 2; ++a) {
            table[a] = rows[a] + 254;
            for (unsigned s = 0; s < 2; ++s)
                rows[a][254 + s] = (t >> (2 * a + s)) & 1;
        }
        if (!compare(2, 2, h, starts)) return 0;
    }
    return 1;
}

static int reset_positions(void)
{
    /* Every possible reset byte. The non-reset byte differs in its low bit. */
    for (unsigned r = 0; r < 256; ++r) {
        for (unsigned a = 0; a < 256; ++a) {
            table[a] = rows[a] + 249;
            for (unsigned s = 0; s < 7; ++s)
                rows[a][249 + s] = (uint8_t)(a == r ? 6 : (s + 1) % 7);
        }
        for (unsigned h = 0; h < 40; ++h) {
            unsigned n = 52 + h % 8;
            uint8_t *p = storage[h] + (2049 - n);
            for (unsigned j = 0; j < n; ++j) p[j] = (uint8_t)(r ^ 1u);
            if (h != 39) p[n - h - 1] = (uint8_t)r;
            if (h % 3 == 0) p[0] = (uint8_t)r;
            starts[h] = (uint8_t)(h % 7);
            events[h] = p;
            length[h] = n;
        }
        if (!compare(7, 256, 40, starts)) return 0;
    }
    return 1;
}

static int convergence(void)
{
    /* Identity, parity, merge of states 0 and 1, isolated state 255,
       rotation, and a row with a single exceptional interior entry. */
    for (unsigned a = 0; a < 6; ++a) table[a] = rows[a];
    for (unsigned x = 0; x < 256; ++x) {
        rows[0][x] = (uint8_t)x;
        rows[1][x] = (uint8_t)(x % 2);
        rows[2][x] = (uint8_t)(x < 2 ? 71 : x);
        rows[3][x] = (uint8_t)(x == 255 ? 255 : 0);
        rows[4][x] = (uint8_t)(x + 1);
        rows[5][x] = (uint8_t)(x == 93 ? 93 : 0);
    }
    for (unsigned h = 0; h < 128; ++h) {
        unsigned n = 1700 + h;
        uint8_t *p = storage[h] + (2049 - n);
        length[h] = n;
        events[h] = p;
        starts[h] = (uint8_t)h;
        for (unsigned j = 0; j < n; ++j) p[j] = 0;
        if (h % 4 == 0) {
            p[n - 128] = 1;
            p[n - 127] = 2;
            for (unsigned j = 0; j < h; ++j) p[n - 1 - j] = 4;
        } else if (h % 4 == 1) {
            p[n - 128] = 3;
            starts[h] = 255;
        } else if (h % 4 == 2) {
            p[n - 2] = 1;
            p[n - 1] = 2;
        } else {
            p[n - 1] = 5;
            starts[h] = 93;
        }
    }
    return compare(256, 6, 128, starts);
}

static uint32_t next_word(uint32_t v)
{
    return v * UINT32_C(1664525) + UINT32_C(1013904223);
}

static int varied(unsigned S, unsigned A, unsigned H, unsigned mode)
{
    static const unsigned sizes[] = {0, 1, 2, 7, 8, 9, 31, 32, 33, 63, 64, 65,
                                     127, 128, 129, 255, 256, 257, 511, 512, 513,
                                     1023, 1024, 1025, 2047, 2048};
    uint32_t v = 1009 * S + 79 * A + mode;
    for (unsigned a = 0; a < A; ++a) {
        uint8_t *row = rows[a] + (256 - S);
        table[a] = row;
        for (unsigned x = 0; x < S; ++x) {
            v = next_word(v);
            unsigned y = (v >> 12) % S;
            if (mode == 0) y = a % 2 ? (x + 1) % S : (S + a - x) % S;
            if (mode == 1 && a % 5 == 0) y = a % S;
            if (mode == 2) y = (a * 17) % S;
            row[x] = (uint8_t)y;
        }
    }
    for (unsigned h = 0; h < H; ++h) {
        unsigned n = sizes[h % (sizeof sizes / sizeof sizes[0])];
        uint8_t *p = storage[h] + (2049 - n);
        starts[h] = (uint8_t)((v >> 8) % S);
        length[h] = n;
        events[h] = n ? p : storage[h];
        for (unsigned j = 0; j < n; ++j) {
            v = next_word(v);
            p[j] = (uint8_t)((v >> 16) % A);
        }
    }
    return compare(S, A, H, starts);
}

static int large(unsigned S, unsigned A)
{
    for (unsigned a = 0; a < A; ++a) {
        uint8_t *p = rows[a] + (256 - S);
        table[a] = p;
        for (unsigned x = 0; x < S; ++x)
            p[x] = (uint8_t)((S + a - x) % S);
    }
    for (unsigned i = 0; i < 4; ++i) {
        starts[i] = (uint8_t)(S - 1 - i);
        length[i] = 65536;
        events[i] = longest[i];
        for (unsigned j = 0; j < 65536; ++j)
            longest[i][j] = (uint8_t)((j * 23 + j / 11 + i) % A);
    }
    return compare(S, A, 1, starts) && compare(S, A, 3, starts)
           && compare(S, A, 4, starts);
}

static int aliases(void)
{
    for (unsigned i = 0; i < 256; ++i) {
        rows[0][i] = (uint8_t)((i + 1) % 256);
        table[i] = rows[0];
    }
    for (unsigned h = 0; h < 128; ++h) {
        length[h] = 256 - h % 7;
        events[h] = rows[0] + h % 7;
    }
    return compare(256, 256, 128, rows[0]);
}

int main(void)
{
    if (!varied(1, 1, 0, 0) || !varied(256, 256, 1, 0)
        || !varied(1, 256, 128, 3) || !binary() || !reset_positions()
        || !convergence() || !aliases() || !large(31, 5) || !large(128, 16)
        || !large(129, 16) || !large(256, 1) || !large(256, 256))
        return 1;
    for (unsigned mode = 0; mode < 4; ++mode) {
        if (!varied(2, 2, 127, mode) || !varied(5, 3, 6, mode)
            || !varied(17, 3, 128, mode) || !varied(13, 8, 75, mode)
            || !varied(64, 17, 98, mode)
            || !varied(127, 43, 79, mode) || !varied(256, 256, 128, mode))
            return 1;
    }
    printf("PASS %u batches, %u histories and output guards\n", calls, histories);
    return 0;
}
