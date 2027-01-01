#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned calls;
static uint32_t histories, symbols;

static int verify(unsigned s, unsigned a, const uint8_t *const table[],
                  unsigned h, const uint8_t start[], const uint8_t *const events[],
                  const unsigned length[])
{
    uint8_t want[128], out[130];
    uint32_t n = 0;
    ++calls;
    for (unsigned j = 0; j < 130; ++j) out[j] = 173;
    for (unsigned j = 0; j < h; ++j) {
        if (length[j] > 65536u || (n += length[j]) > 262144u || start[j] >= s) return 0;
        uint8_t x = start[j];
        for (unsigned i = 0; i < length[j]; ++i) {
            unsigned e = events[j][i];
            if (e >= a) return 0;
            x = table[e][x];
            if (x >= s) return 0;
        }
        want[j] = x;
    }
    kernel(s, a, table, h, start, events, length, out + 1);
    for (unsigned j = 0; j < 130; ++j) {
        unsigned expected = (j > 0 && j <= h) ? want[j-1] : 173;
        if (out[j] != expected) {
            printf("Mismatch on call %u at output buffer byte %u, got %u expected %u\n",
                   calls, j, (unsigned)out[j], expected);
            return 0;
        }
    }
    histories += h;
    symbols += n;
    return 1;
}

/* All two-state, two-symbol tables and all words through length six. */
static int tiny(void)
{
    uint8_t rows[2][2], words[128][6], start[128];
    const uint8_t *table[2] = {rows[0], rows[1]}, *streams[128];
    unsigned lengths[128];
    for (unsigned mask = 0; mask < 16; ++mask) {
        for (unsigned j = 0; j < 4; ++j)
            rows[j/2][j%2] = (uint8_t)((mask >> j) & 1u);
        for (unsigned len = 0; len <= 6; ++len) {
            unsigned n = 2u << len;
            for (unsigned i = 0; i < n; ++i) {
                lengths[i] = len;
                start[i] = (uint8_t)(i & 1u);
                streams[i] = words[i];
                for (unsigned j = 0; j < len; ++j)
                    words[i][j] = (uint8_t)((i >> (j+1)) & 1u);
            }
            if (!verify(2, 2, table, n, start, streams, lengths)) return 0;
        }
    }
    return 1;
}

static int tails(void)
{
    static const uint8_t rows[4][4] = {{1,3,1,3}, {2,1,0,1}, {0,1,2,3}, {3,3,3,3}};
    const uint8_t *table[4] = {rows[0], rows[1], rows[2], rows[3]};
    unsigned short_lengths[4] = {0, 1, 3, 4};
    if (!verify(4, 4, table, 0, rows[0], table, short_lengths)) return 0;
    if (!verify(4, 4, table, 4, rows[0], table, short_lengths)) return 0;
    uint8_t data[4][1024], start[8];
    const uint8_t *streams[8];
    unsigned length[8] = {31,32,33,1024,1024,1024,1023,1024};
    for (unsigned back = 0; back <= 18; ++back) {
        for (unsigned r = 0; r < 4; ++r) {
            for (unsigned j = 0; j < 1024; ++j) data[r][j] = 2;
            unsigned pos = 1023 - back;
            data[r][pos-1] = (uint8_t)(r & 1u);
            data[r][pos] = (uint8_t)(r == 2 ? 3 : 1 - (r & 1u));
            data[r][31] = (uint8_t)r;
        }
        for (unsigned j = 0; j < 8; ++j) {
            streams[j] = data[j%4];
            start[j] = (uint8_t)((j + j/4) % 4);
        }
        if (!verify(4, 4, table, 8, start, streams, length)) return 0;
    }
    return 1;
}

static int reset_edges(void)
{
    const uint8_t add[] = {1,2,3,4,5,6,0}, flip[] = {6,5,4,3,2,1,0};
    const uint8_t stop[] = {4,4,4,4,4,4,4};
    const uint8_t *table[] = {add, flip, stop}, *streams[8];
    const unsigned n[8] = {31, 31, 512, 512, 513, 513, 1024, 1024};
    const unsigned distance[8] = {1, 2, 64, 65, 63, 200, 128, 129};
    uint8_t data[8][1024], start[8];
    for (unsigned i = 0; i < 8; ++i) {
        start[i] = (uint8_t)(i % 7);
        streams[i] = data[i];
        for (unsigned j = 0; j < n[i]; ++j)
            data[i][j] = (uint8_t)((j % 5) == 0);
        data[i][n[i] - distance[i]] = 2;
    }
    if (!verify(7, 3, table, 8, start, streams, n)) return 0;
    /* Leave just short remainders, one with no further work. */
    for (unsigned i = 2; i < 8; ++i) data[i][n[i] - 24] = 2;
    return verify(7, 3, table, 8, start, streams, n);
}

/* Each row begins one byte into its storage. The last history in a full
   batch ends exactly at the end of the backing array. */
static int batch(unsigned s, unsigned a, unsigned classes, unsigned h,
                 const unsigned lengths[], unsigned mode)
{
    static uint8_t storage[256][257], data[262145];
    const uint8_t *table[256], *events[128];
    uint8_t start[128];
    for (unsigned i = 0; i < a; ++i) {
        unsigned c = i % classes;
        uint8_t *row = storage[i] + 1;
        for (unsigned x = 0; x < s; ++x) {
            unsigned t = (c & 1u) ? s - 1 - x : x;
            unsigned y = (t + 1 + c) % s;
            if (mode == 1) {
                /* Distinct permutations with identical first, middle and last bytes. */
                y = x == c+1 ? 20 : x == 20 ? c+1 : x;
            } else if (mode == 2) {
                y = ((uint32_t)(x+3)*(x+11)*(c+7) + 13u*c + x) % s;
            }
            row[x] = (uint8_t)y;
        }
        table[i] = i >= classes && i % 3 == 0 ? table[c] : row;
    }
    uint32_t offset = 1;
    for (unsigned i = 0; i < h; ++i) {
        if (offset + lengths[i] > sizeof(data)) return 0;
        start[i] = (uint8_t)((19*i + 3) % s);
        events[i] = data + offset;
        for (unsigned j = 0; j < lengths[i]; ++j) {
            uint32_t t = offset + j;
            unsigned code = (unsigned)((t*37u + (t >> 2) + (t >> 7)*13u) % a);
            data[t] = (uint8_t)code;
        }
        if (lengths[i]) data[offset + lengths[i] - 1] = (uint8_t)(a - 1);
        offset += lengths[i];
    }
    if (!verify(s, a, table, h, start, events, lengths)) return 0;
    /* Same event stream, distinct or repeated initial states. */
    for (unsigned i = 1; i < h; ++i)
        if (lengths[i] <= lengths[0]) events[i] = events[0];
    return verify(s, a, table, h, start, events, lengths);
}

static int suite(void)
{
    const unsigned full[4] = {65536, 65536, 65536, 65536};
    const unsigned mixed[12] = {65536, 65535, 32768, 8193, 4097, 2048, 1023,
                                257, 31, 3, 1, 0};
    const unsigned borders[12] = {0,1,2,3,4,5,8,15,32,255,256,443};
    unsigned uneven[128];
    for (unsigned i = 0; i < 128; ++i) uneven[i] = (i*17u + 3u) % 53u;
    if (!tiny() || !tails() || !reset_edges()) return 0;
    if (!batch(1, 256, 1, 4, full, 0) || !batch(251, 1, 1, 12, mixed, 0)) return 0;
    if (!batch(251, 256, 1, 12, mixed, 0)) return 0;
    /* At 64 states and 4 classes the four-event table fills 16 KiB.
       Other ratios select blocks of three or two and scalar remainders. */
    if (!batch(64, 256, 4, 2, full, 0) || !batch(64, 256, 4, 12, mixed, 0)) return 0;
    if (!batch(32, 256, 8, 12, mixed, 0) || !batch(256, 256, 8, 4, full, 0)) return 0;
    if (!batch(17, 7, 3, 128, uneven, 0) || !batch(8, 2, 2, 12, borders, 0)) return 0;
    if (!batch(256, 256, 8, 12, mixed, 1) || !batch(256, 256, 256, 4, full, 0)) return 0;
    if (!batch(23, 83, 79, 128, uneven, 0) || !batch(256, 256, 255, 1, full, 0)) return 0;
    for (unsigned i = 2; i < 24; ++i)
        if (!batch(2*i+1, 7*i, 1 + i%11, 128, uneven, 2)) return 0;
    return 1;
}

int main(void)
{
    if (!suite()) {
        printf("FAIL at call %u\n", calls);
        return 1;
    }
    printf("PASS %u calls, %lu histories, %lu events\n", calls,
           (unsigned long)histories, (unsigned long)symbols);
    return 0;
}
