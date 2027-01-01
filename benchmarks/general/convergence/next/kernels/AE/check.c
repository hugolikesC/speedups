#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t rows[256][256], stream[65536], starts[128];
static const uint8_t *table[256], *events[128];
static unsigned lengths[128], calls, histories;
static uint32_t steps;

static unsigned draw(uint32_t *state, unsigned n)
{
    *state = 1664525u * *state + 1013904223u;
    return (unsigned)((*state >> 8) % n);
}

static int check(unsigned S, unsigned A, unsigned H, const uint8_t initial[])
{
    uint8_t out[130], expected[128];
    uint32_t work = 0;
    memset(out, 173, sizeof out);
    for (unsigned i = 0; i < H; ++i) {
        unsigned x = initial[i];
        for (unsigned j = 0; j < lengths[i]; ++j)
            x = table[events[i][j]][x];
        expected[i] = (uint8_t)x;
        work += lengths[i];
    }
    if (work > 262144u) {
        puts("Invalid generated batch");
        return 0;
    }
    kernel(S, A, table, H, initial, events, lengths, out + 1);
    for (unsigned i = 0; i < sizeof out; ++i) {
        unsigned want = i && i <= H ? expected[i - 1] : 173;
        if (out[i] != want) {
            printf("Failure in batch %u (S=%u A=%u H=%u) byte %u got %u expected %u\n",
                   calls, S, A, H, i, (unsigned)out[i], want);
            return 0;
        }
    }
    ++calls;
    histories += H;
    steps += work;
    return 1;
}

static void setup(unsigned S, unsigned A, unsigned H, unsigned n)
{
    for (unsigned e = 0; e < A; ++e) table[e] = rows[e];
    for (unsigned i = 0; i < H; ++i) {
        events[i] = stream;
        starts[i] = (uint8_t)(i % S);
        lengths[i] = n;
    }
}

static void decode(uint8_t r[], unsigned S, unsigned code)
{
    for (unsigned i = 0; i < S; ++i) {
        r[i] = (uint8_t)(code % S);
        code /= S;
    }
}

static int exhaustive(void)
{
    memset(stream, 0, sizeof stream);
    for (unsigned S = 2; S <= 4; ++S) {
        unsigned count = 1;
        for (unsigned i = 0; i < S; ++i) count *= S;
        setup(S, 1, S, 256);
        for (unsigned r = 0; r < count; ++r) {
            decode(rows[0], S, r);
            if (!check(S, 1, S, starts)) return 0;
        }
    }

    /* All two-map compositions, with identity elsewhere and all starts.
       This includes false endpoint collisions with a surviving interior. */
    setup(3, 3, 3, 64);
    stream[56] = 1;
    stream[57] = 2;
    for (unsigned i = 0; i < 3; ++i) rows[0][i] = (uint8_t)i;
    for (unsigned r = 0; r < 27; ++r) {
        decode(rows[1], 3, r);
        for (unsigned s = 0; s < 27; ++s) {
            decode(rows[2], 3, s);
            if (!check(3, 3, 3, starts)) return 0;
        }
    }
    return 1;
}

static int edges(void)
{
    /* Exact-size arrays, several shared pointers and one empty history. */
    static const uint8_t packed[] = {2, 0, 1, 2, 0, 1};
    static const uint8_t single[] = {2};
    table[0] = table[1] = packed + 3;
    table[2] = packed;
    events[0] = packed + 3;
    events[1] = single;
    events[2] = single;
    events[3] = packed + 1;
    lengths[0] = 3;
    lengths[1] = 1;
    lengths[2] = 0;
    lengths[3] = 5;
    if (!check(3, 3, 4, packed)) return 0;

    setup(1, 256, 128, 0);
    for (unsigned e = 0; e < 256; ++e) rows[e][0] = 0;
    memset(stream, 255, sizeof stream);
    if (!check(1, 256, 0, starts) || !check(1, 256, 128, starts)) return 0;
    lengths[127] = 65536u;
    if (!check(1, 256, 128, starts)) return 0;

    /* Maximum aggregate length, largest shift and a nearly identical
       table whose last row has a single wrong interior entry. */
    setup(256, 256, 4, 65536u);
    starts[3] = 255;
    for (unsigned e = 0; e < 256; ++e)
        for (unsigned s = 0; s < 256; ++s) rows[e][s] = (uint8_t)(s + e);
    if (!check(256, 256, 4, starts)) return 0;
    rows[255][137] = 137;
    if (!check(256, 256, 4, starts)) return 0;

    /* Congruence on one row plus order on another is insufficient.
       The two endpoints land on zero but state two lands on four. */
    setup(5, 3, 5, 64);
    memset(stream, 0, sizeof stream);
    stream[56] = 1;
    stream[57] = 2;
    for (unsigned x = 0; x < 5; ++x) {
        rows[0][x] = (uint8_t)x;
        rows[1][x] = (uint8_t)((x + 2) % 5);
        rows[2][x] = x > 2 ? 4 : 0;
    }
    if (!check(5, 3, 5, starts)) return 0;

    /* An almost constant map keeps an interior state distinct. The
       proof budget cannot even initialize its full image at length 64. */
    setup(256, 1, 6, 64);
    memset(rows[0], 0, 256);
    rows[0][93] = 93;
    starts[1] = 93;
    memset(stream, 0, sizeof stream);
    lengths[4] = 65536u;
    starts[4] = 93;
    return check(256, 1, 6, starts);
}

static int families(uint32_t *state)
{
    for (unsigned family = 0; family < 7; ++family) {
        unsigned S = family == 0 ? 251 : family == 1 ? 45 : 256;
        setup(S, 8, 16, 4096);
        for (unsigned e = 0; e < 8; ++e) {
            for (unsigned x = 0; x < S; ++x) {
                unsigned y;
                switch (family) {
                case 0: y = (x + 17 * e) % S; break;
                case 1: y = ((e & 1 ? 3 : 5) * x + 2 * e + 1) % S; break;
                case 2: y = e & 1 ? S - 1 - x : x / 2; break;
                case 3: y = (x ^ 85u) | (1u << e); break;
                case 4: y = x ? x - 1 : 0; break;
                case 5: y = e == 7 ? 43 : draw(state, S); break;
                default: y = (x * 3 + 1 + e) % S; break;
                }
                rows[e][x] = (uint8_t)y;
            }
        }
        for (unsigned i = 0; i < 4096; ++i)
            stream[i] = (uint8_t)(i < 4088 ? draw(state, 8) : i - 4088);
        if (!check(S, 8, 16, starts)) return 0;
    }
    return 1;
}

static int irregular(uint32_t *state)
{
    static const unsigned sizes[] = {0, 1, 2, 7, 8, 31, 63, 64, 65, 255, 256,
                                    257, 1023, 1024, 1025, 4095, 4096, 4097};
    for (unsigned trial = 0; trial < 112; ++trial) {
        unsigned S = 2 + draw(state, 255), A = 1 + draw(state, 256);
        unsigned H = trial == 0 ? 128 : 1 + draw(state, 24);
        setup(S, A, H, 0);
        for (unsigned e = 0; e < A; ++e) {
            for (unsigned x = 0; x < S; ++x)
                rows[e][x] = (uint8_t)draw(state, S);
            if (e && trial % 7 == 0) table[e] = rows[e / 2];
        }
        for (unsigned j = 0; j < 4608; ++j)
            stream[j] = (uint8_t)draw(state, A);
        for (unsigned i = 0; i < H; ++i) {
            events[i] = stream + draw(state, 512);
            starts[i] = (uint8_t)draw(state, S);
            lengths[i] = sizes[(i + trial) % (sizeof sizes / sizeof sizes[0])];
        }
        if (!check(S, A, H, starts)) return 0;
    }
    return 1;
}

int main(void)
{
    uint32_t state = 11;
    if (!edges() || !exhaustive() || !families(&state) || !irregular(&state)) return 1;
    printf("Verified %u batches, %u histories and %lu reference transitions\n",
           calls, histories, (unsigned long)steps);
    return 0;
}
