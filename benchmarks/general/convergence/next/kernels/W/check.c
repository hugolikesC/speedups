#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned calls, failed;

static void compare(unsigned S, unsigned A, const uint8_t *const table[],
                    unsigned H, const uint8_t start[],
                    const uint8_t *const events[], const unsigned length[])
{
    uint8_t expect[130], actual[130];
    uint32_t total = 0;
    memset(expect, 0xa5, sizeof expect);
    memset(actual, 0xa5, sizeof actual);
    ++calls;
    for (unsigned i = 0; i < H; ++i) {
        total += length[i];
        if (length[i] > 65536u || total > 262144u || start[i] >= S) {
            puts("invalid test parameters");
            ++failed;
            return;
        }
        uint8_t x = start[i];
        for (unsigned j = 0; j < length[i]; ++j) {
            uint8_t a = events[i][j];
            if (a >= A || table[a][x] >= S) {
                puts("invalid test event or state");
                ++failed;
                return;
            }
            x = table[a][x];
        }
        expect[i + 1] = x;
    }
    kernel(S, A, table, H, start, events, length, actual + 1);
    for (unsigned j = 0; j < sizeof actual; ++j) {
        if (actual[j] != expect[j]) {
            if (!failed)
                printf("case %u S=%u A=%u H=%u guard-inclusive index %u: %d != %d\n",
                       calls, S, A, H, j, actual[j], expect[j]);
            ++failed;
            return;
        }
    }
}

static void all_splits(void)
{
    static const uint8_t a[] = {1, 2, 3, 4, 0};
    static const uint8_t b[] = {1, 0, 2, 4, 3};
    static const unsigned sizes[] = {0, 8, 9, 12, 17, 31};
    const uint8_t *t[] = {a, b};
    uint8_t bytes[35], start[5] = {3, 0, 1, 2, 4};
    const uint8_t *p[5];
    unsigned len[5];
    for (unsigned j = 0; j < sizeof bytes; ++j)
        bytes[j] = (uint8_t)((j * j + 7 * j + 2) % 11 < 4);
    for (unsigned i = 0; i < 5; ++i)
        p[i] = bytes + i;
    /* Every five-history shape on these lengths. Adjacent streams overlap. */
    for (unsigned code = 0; code < 7776; ++code) {
        unsigned x = code;
        for (unsigned i = 0; i < 5; ++i) {
            len[i] = sizes[x % 6];
            x /= 6;
        }
        compare(5, 2, t, 5, start, p, len);
    }
}

static void certificates(void)
{
    static const uint8_t rotate[] = {1, 2, 3, 4, 5, 6, 0};
    static const uint8_t partial[] = {0, 1, 2, 3, 4, 5, 0};
    static const uint8_t pair[] = {1, 1, 1, 3, 3, 3, 1};
    static const uint8_t merge[] = {1, 2, 3, 2, 4, 5, 6};
    static const uint8_t reset[] = {4, 4, 4, 4, 4, 4, 4};
    const uint8_t *table[] = {rotate, partial, pair, merge, reset};
    uint8_t data[64][113] = {{0}}, starts[64];
    const uint8_t *streams[64];
    unsigned sizes[64];
    for (unsigned i = 0; i < 64; ++i) {
        sizes[i] = 113;
        streams[i] = data[i];
        starts[i] = (uint8_t)(i % 7);
        if (i < 56)
            data[i][112 - i] = 4;
        else if (i < 60)
            memset(data[i] + 109, 1, 4); /* endpoints merge, others don't */
        else {
            data[i][109] = 2;
            data[i][110] = 3;             /* exact nontrivial contraction */
        }
    }
    compare(7, 5, table, 64, starts, streams, sizes);
    data[0][112] = 0;
    data[0][55] = 4;
    data[1][111] = 0;
    data[1][56] = 4;
    compare(7, 5, table, 64, starts, streams, sizes);
}

static void boundaries(void)
{
    static uint8_t rows[256][257], data[4][65537];
    const uint8_t *table[256], *p[128];
    uint8_t start[128];
    unsigned len[128];
    for (unsigned a = 0; a < 256; ++a) {
        table[a] = rows[a] + 1;
        for (unsigned s = 0; s < 256; ++s)
            rows[a][s + 1] = (uint8_t)(s * (2u * a + 1u) + 13u * a + 1u);
    }
    for (unsigned i = 0; i < 128; ++i) {
        start[i] = (uint8_t)(255 - i);
        len[i] = 0;
        p[i] = table[(3 * i) % 256];
    }
    compare(256, 256, table, 0, start, p, len);
    compare(256, 256, table, 128, start, p, len);
    for (unsigned i = 0; i < 128; ++i)
        len[i] = i == 127 ? 22 : 9;
    /* 128 nonempty streams and three splits. The table, streams and
       starting states intentionally share storage. */
    compare(256, 256, table, 128, table[0], table, len);
    for (unsigned i = 0; i < 128; ++i)
        len[i] = 256;
    compare(256, 256, table, 128, table[255], table, len);

    for (unsigned i = 0; i < 4; ++i) {
        p[i] = data[i] + 1;
        for (uint32_t j = 1; j <= 65536u; ++j)
            data[i][j] = (uint8_t)(j * 29u + (j >> 7) + i);
        len[i] = 65536;
    }
    compare(256, 256, table, 4, start, p, len);
    p[1] = p[0];
    p[2] = p[0];
    len[1] = 53;
    len[3] = 16381;
    compare(256, 256, table, 4, start, p, len);

    /* Maximum-depth probe with an identity last, one case just short. */
    for (unsigned i = 0; i < 128; ++i) {
        rows[0][i + 1] = (uint8_t)(i ? i - 1 : 0);
        rows[1][i + 1] = (uint8_t)i;
    }
    for (unsigned i = 0; i < 2; ++i) {
        p[i] = data[i] + 1;
        memset(data[i] + 1, 1, 65536);
        memset(data[i] + 65536 - 127 + i, 0, 127 - i);
        start[i] = 127;
        len[i] = 65536;
    }
    compare(128, 2, table, 2, start, p, len);
}

static void varied(void)
{
    static const unsigned dim[] = {1, 2, 3, 6, 9, 16, 23, 64, 127, 255, 256};
    static uint8_t grid[256][256], data[128][257];
    const uint8_t *t[256], *streams[128];
    uint8_t starts[128];
    unsigned len[128];
    for (unsigned z = 0; z < 121; ++z) {
        unsigned S = dim[z % 11], A = dim[z / 11], H = 1 + (z * 43) % 128;
        for (unsigned a = 0; a < A; ++a) {
            t[a] = grid[a];
            for (unsigned s = 0; s < S; ++s) {
                uint32_t v = (uint32_t)s * (a + 1) + z + a * 7u;
                if ((z + a) % 5 == 0)
                    v = s * s + a;
                if (z % 3 == 0 && a == 0)
                    v = z;
                grid[a][s] = (uint8_t)(v % S);
            }
        }
        for (unsigned i = 0; i < H; ++i) {
            streams[i] = data[i];
            len[i] = (z + 3 * i * i + i) % 258;
            starts[i] = (uint8_t)((11 * i + 5 * z) % S);
            for (unsigned j = 0; j < len[i]; ++j)
                data[i][j] = (uint8_t)((j * 17 + i * 13 + z + j / 5) % A);
        }
        compare(S, A, t, H, starts, streams, len);
    }
}

int main(void)
{
    all_splits();
    certificates();
    boundaries();
    varied();
    printf("%u batches, %u failed\n", calls, failed);
    return failed != 0;
}
