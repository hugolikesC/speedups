#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned calls, histories;
static unsigned long transitions;

/* Only the storage in this test driver is shared by test cases. */
static uint8_t row[256][256], data[65536], initial[128];
static const uint8_t *table[256], *events[128];
static unsigned length[128];

static int verify(unsigned S, unsigned A, unsigned H, const uint8_t *start)
{
    uint8_t out[130], wanted[128];
    unsigned long batch = 0;
    for (unsigned i = 0; i < 130; ++i) out[i] = 165;
    for (unsigned a = 0; a < A; ++a)
        for (unsigned x = 0; x < S; ++x)
            if (table[a][x] >= S) return 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned x = start[i];
        batch += length[i];
        if (x >= S || length[i] > 65536 || batch > 262144) return 0;
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned a = events[i][j];
            if (a >= A) return 0;
            x = table[a][x];
        }
        wanted[i] = (uint8_t)x;
        out[i + 1] = (uint8_t)(255 - x);
    }
    kernel(S, A, table, H, start, events, length, out + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned expect = i && i <= H ? wanted[i - 1] : 165;
        if (out[i] != expect) {
            printf("Mismatch call %u S %u A %u H %u output offset %d, got %u expected %u\n",
                   calls, S, A, H, (int)i - 1, (unsigned)out[i], expect);
            return 0;
        }
    }
    ++calls;
    histories += H;
    transitions += batch;
    return 1;
}

/* Every pair of functions on three states, every four-symbol binary
   suffix, and every start. The preceding events preserve the start. */
static int exhaustive(void)
{
    uint8_t words[16][128];
    for (unsigned i = 0; i < 16; ++i) {
        for (unsigned j = 0; j < 124; ++j) words[i][j] = 2;
        for (unsigned j = 0; j < 4; ++j) words[i][124 + j] = (i >> j) & 1;
        for (unsigned s = 0; s < 3; ++s) {
            unsigned h = i * 3 + s;
            events[h] = words[i];
            initial[h] = (uint8_t)s;
            length[h] = 128;
        }
    }
    for (unsigned s = 0; s < 3; ++s) row[2][s] = (uint8_t)s;
    for (unsigned code = 0; code < 729; ++code) {
        unsigned digits = code;
        for (unsigned a = 0; a < 2; ++a)
            for (unsigned s = 0; s < 3; ++s) {
                row[a][s] = (uint8_t)(digits % 3);
                digits /= 3;
            }
        if (!verify(3, 3, 48, initial)) return 0;
    }
    return 1;
}

static int boundaries(void)
{
    static const unsigned cuts[] = {
        0, 1, 2, 7, 8, 9, 31, 32, 33, 127, 128, 129, 511, 512, 513,
        2047, 2048, 2049, 8191, 8192, 8193, 32767, 32768, 32769
    };
    static const uint8_t one[] = {0};
    table[0] = one;
    if (!verify(1, 1, 0, one)) return 0;
    events[0] = one;
    length[0] = 1;
    if (!verify(1, 1, 1, one)) return 0;
    for (unsigned h = 0; h < 128; ++h) {
        length[h] = 0;
        events[h] = one;
    }
    if (!verify(1, 1, 128, initial)) return 0;
    for (unsigned i = 0; i < 65536; ++i) data[i] = (uint8_t)(i * 37u + 17u);
    for (unsigned a = 0; a < 256; ++a) {
        table[a] = row[a];
        for (unsigned s = 0; s < 256; ++s) row[a][s] = (uint8_t)(a + s + 1);
    }
    /* Table, starts, and event data overlap. All rows are permutations. */
    table[0] = data;
    table[1] = table[0];
    for (unsigned h = 0; h < 128; ++h) {
        unsigned n = h < sizeof cuts / sizeof cuts[0] ? cuts[h] : (197 * h) % 1537;
        length[h] = n;
        events[h] = n ? data + (65536 - n) : one;
    }
    if (!verify(256, 256, 128, data)) return 0;
    for (unsigned h = 0; h < 4; ++h) {
        length[h] = 65536;
        events[h] = data;
    }
    if (!verify(256, 256, 4, data)) return 0;
    table[0] = row[0];
    table[1] = row[1];
    return 1;
}

static int misleading(void)
{
    /* Endpoints and midpoint agree, but a single interior state survives.
       Also test a total reset, and a delayed collapse in a long window. */
    for (unsigned i = 0; i < 65536; ++i) data[i] = 0;
    for (unsigned h = 0; h < 4; ++h) {
        initial[h] = (uint8_t)(h == 1 ? 73 : h * 85);
        events[h] = data;
        length[h] = 65536;
    }
    for (unsigned i = 0; i < 256; ++i) row[0][i] = (uint8_t)(i == 73 ? 73 : 0);
    if (!verify(256, 1, 4, initial)) return 0;
    /* Below, at and just above the cost of propagating the initial set.
       Some searches stop after only a partial proof and must restart. */
    static const unsigned lengths[] = {0, 127, 128, 511, 512, 513, 516, 2048};
    for (unsigned i = 0; i < 8; ++i) {
        initial[i] = 73;
        events[i] = data;
        length[i] = lengths[i];
    }
    if (!verify(256, 1, 8, initial)) return 0;
    for (unsigned i = 0; i < 4; ++i) {
        initial[i] = (uint8_t)(85 * i);
        length[i] = 65536;
    }
    for (unsigned i = 0; i < 256; ++i) row[0][i] = 255;
    if (!verify(256, 1, 4, initial)) return 0;
    for (unsigned i = 0; i < 256; ++i) row[0][i] = (uint8_t)(i ? i - 1 : 0);
    return verify(256, 1, 4, initial);
}

static int mixed(void)
{
    static const unsigned sizes[] = {2, 4, 7, 17, 33, 64, 129, 255, 256};
    for (unsigned z = 0; z < sizeof sizes / sizeof sizes[0]; ++z) {
        unsigned S = sizes[z];
        for (unsigned i = 0; i < S; ++i) {
            row[0][i] = (uint8_t)i;
            row[1][i] = (uint8_t)(S - 1 - i);
            row[2][i] = (uint8_t)(i / 2);
            row[3][i] = (uint8_t)((i * 61 + 1) % S);
            row[4][i] = (uint8_t)((i * i + 3) % S);
            row[5][i] = (uint8_t)(S - 1);
            row[6][i] = (uint8_t)(i % 2);
            row[7][i] = (uint8_t)(i < 2 ? 1 : 0);
        }
        for (unsigned h = 0; h < 32; ++h) {
            unsigned n = 2048 - (h % 7);
            uint8_t *p = data + h * 2048;
            events[h] = p;
            length[h] = n;
            initial[h] = (uint8_t)((13 * h + 1) % S);
            for (unsigned j = 0; j < n; ++j)
                p[j] = (uint8_t)((j * 29 + h * 11 + (j >> 2)) % 5);
            for (unsigned j = n - 32; j < n; ++j) p[j] = 0;
            switch (h % 6) {
            case 0: p[n-2] = 6; p[n-1] = 7; break;
            case 1: p[n-2] = 0; p[n-1] = 7; break;
            case 2: p[n-6] = 5; break;
            case 3:
                p[n-25] = 1;
                for (unsigned j = n-24; j < n-12; ++j) p[j] = 2;
                break;
            case 4: p[n-1] = 4; break;
            default: p[n-1] = 1; break;
            }
        }
        if (!verify(S, 8, 32, initial)) return 0;
    }
    return 1;
}

static int shared_word(void)
{
    static const uint8_t identity[4] = {0, 1, 2, 3};
    static const uint8_t first[4] = {0, 2, 0, 2};
    static const uint8_t second[4] = {1, 0, 1, 3};
    table[0] = identity;
    table[1] = first;
    table[2] = second;
    for (unsigned i = 0; i < 2048; ++i) data[i] = 0;
    data[2040] = 1;
    data[2041] = 2;
    for (unsigned h = 0; h < 128; ++h) {
        length[h] = 2048;
        initial[h] = (uint8_t)(h % 4);
        events[h] = data;
    }
    if (!verify(4, 3, 128, initial)) return 0;
    /* Same last event, different composition. A new call also sees the
       modified second row, despite the unchanged event bytes. */
    table[2] = identity;
    return verify(4, 3, 128, initial);
}

int main(void)
{
    for (unsigned a = 0; a < 256; ++a) table[a] = row[a];
    if (!boundaries() || !exhaustive() || !misleading() || !mixed() || !shared_word()) {
        printf("Failed after %u calls\n", calls);
        return 1;
    }
    printf("PASS %u calls, %u histories, %lu reference transitions\n",
           calls, histories, transitions);
    return 0;
}
