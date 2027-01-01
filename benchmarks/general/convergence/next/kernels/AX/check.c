#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t maps[256][256];
static const uint8_t *table[256], *events[128];
static uint8_t initial[128], stream[262145];
static unsigned length[128];
static uint32_t runs, histories, transitions;

/* Resolve independent histories in the specified order, with no shortcuts. */
static int verify(unsigned s, unsigned a, const uint8_t *const t[],
                  unsigned h, const uint8_t starts[], const uint8_t *const e[],
                  const unsigned sizes[])
{
    uint8_t expected[128], guarded[144];
    uint32_t total = 0;
    ++runs;
    for (unsigned j = 0; j < 144; ++j) guarded[j] = (uint8_t)(j + 83);
    for (unsigned i = 0; i < h; ++i) {
        uint8_t x = starts[i];
        if (x >= s || sizes[i] > 65536u) return 0;
        total += sizes[i];
        for (unsigned j = 0; j < sizes[i]; ++j) {
            unsigned symbol = e[i][j];
            if (symbol >= a) return 0;
            x = t[symbol][x];
            if (x >= s) return 0;
        }
        expected[i] = x;
    }
    if (total > 262144u) return 0;
    kernel(s, a, t, h, starts, e, sizes, guarded + 7);
    for (unsigned j = 0; j < 144; ++j) {
        uint8_t want = (j >= 7 && j < 7+h) ? expected[j-7] : (uint8_t)(j+83);
        if (guarded[j] != want) {
            printf("case %lu, S=%u A=%u H=%u, byte %u got %u expected %u\n",
                   (unsigned long)runs, s, a, h, j, (unsigned)guarded[j], (unsigned)want);
            return 0;
        }
    }
    histories += h;
    transitions += total;
    return 1;
}

static int tiny(void)
{
    /* Exact-size rows, with the same array serving as table and event list. */
    static const uint8_t r0[] = {0, 2, 1}, r1[] = {1, 1, 0}, r2[] = {2, 0, 1};
    static const uint8_t *const same[] = {r0, r1, r2};
    const unsigned sizes[] = {0, 3, 2};
    if (!verify(3, 3, same, 0, r1, same, sizes)) return 0;
    if (!verify(3, 3, same, 3, r1, same, sizes)) return 0;

    /* Every three-state, two-symbol machine. Every possible four-event
       ending for each start, preceded by a deterministic prefix. */
    for (unsigned i = 0; i < 48; ++i) {
        uint8_t *p = stream + i*69;
        length[i] = 65 + i%5;
        initial[i] = (uint8_t)(i/16);
        events[i] = p;
        for (unsigned k = 0; k < length[i]-4; ++k)
            p[k] = (uint8_t)((k ^ (k >> 2)) & 1u);
        for (unsigned k = 0; k < 4; ++k)
            p[length[i]-4+k] = (uint8_t)((i >> k) & 1u);
    }
    for (unsigned code = 0; code < 729; ++code) {
        unsigned z = code;
        for (unsigned b = 0; b < 2; ++b)
            for (unsigned j = 0; j < 3; ++j) {
                maps[b][j] = (uint8_t)(z % 3);
                z /= 3;
            }
        if (!verify(3, 2, table, 48, initial, events, length)) return 0;
    }
    return 1;
}

static int late_merge(void)
{
    /* A 1024-event window where the extreme witnesses meet immediately
       but the two live states 254 and 255 survive to the last event. */
    for (unsigned x = 0; x < 256; ++x) {
        maps[0][x] = (uint8_t)x;
        maps[1][x] = (x == 0 || x == 255) ? 255 : 254;
        maps[2][x] = (uint8_t)(x == 255 ? 254 : x);
    }
    for (unsigned i = 0; i < 65536; ++i) stream[i] = 0;
    stream[65536 - 1024] = 1;
    stream[65535] = 2;
    for (unsigned i = 0; i < 4; ++i) {
        length[i] = 65536;
        initial[i] = (uint8_t)(85 * i);
        events[i] = stream;
    }
    if (!verify(256, 3, table, 4, initial, events, length)) return 0;
    /* With no closing merge the same witness would be wrong. */
    stream[65535] = 0;
    return verify(256, 3, table, 4, initial, events, length);
}

static int focused(void)
{
    /* Equal extreme states need not cover the interior. */
    for (unsigned x = 0; x < 5; ++x) {
        maps[0][x] = (uint8_t)(x == 4 ? 0 : x);
        maps[1][x] = (uint8_t)(x < 4 ? 4 : 1);
        maps[2][x] = (uint8_t)(4-x);
        maps[3][x] = (uint8_t)(x ? x-1 : 0);
        maps[4][x] = 3;
    }
    for (unsigned i = 0; i < 128; ++i) {
        initial[i] = (uint8_t)(i%5);
        length[i] = 257;
        events[i] = stream + i;
    }
    for (unsigned i = 0; i < 384; ++i) stream[i] = 0;
    if (!verify(5, 5, table, 128, initial, events, length)) return 0;
    /* After 0 then 1, the reachable set is a singleton. A following
       permutation and a decrement must still be evaluated. */
    for (unsigned i = 0; i < 128; ++i) events[i] = stream;
    stream[254] = 1;
    stream[255] = 2;
    stream[256] = 3;
    if (!verify(5, 5, table, 128, initial, events, length)) return 0;
    /* A reversing row followed by several monotone rows. */
    for (unsigned i = 241; i < 257; ++i) stream[i] = 3;
    stream[241] = stream[255] = 2;
    if (!verify(5, 5, table, 128, initial, events, length)) return 0;
    stream[253] = 4;
    if (!verify(5, 5, table, 128, initial, events, length)) return 0;
    for (unsigned i = 0; i < 128; ++i) length[i] = 0;
    return verify(5, 5, table, 128, initial, events, length);
}

/* Vary pointer alignment and lengths while staying within the exact stream.
   Odd affine multipliers permute every power-of-two state domain. */
static int batch(unsigned s, unsigned a, unsigned h, unsigned mode)
{
    for (unsigned b = 0; b < a; ++b)
        for (unsigned x = 0; x < s; ++x)
            maps[b][x] = (uint8_t)(((2u*b + 1u)*x + 3u*b + 1u) % s);
    uint32_t pos = 1;
    for (unsigned i = 0; i < h; ++i) {
        initial[i] = (uint8_t)((i*37u + 11u) % s);
        unsigned n;
        if (mode == 0) n = 65536u;
        else if (mode == 1) n = 2047 + 2*(i&1u);
        else if (mode == 2) n = i < 8 ? i : 32 + (i*421u % 1024u);
        else n = i ? 1 : 65535u;
        if (pos + n > sizeof stream) return 0;
        length[i] = n;
        events[i] = stream + pos;
        for (unsigned k = 0; k < n; ++k) {
            uint32_t w = k*37u + i*29u + (k >> 3) + (k >> 7);
            stream[pos++] = (uint8_t)(w % a);
        }
    }
    return verify(s, a, table, h, initial, events, length);
}

int main(void)
{
    for (unsigned b = 0; b < 256; ++b) table[b] = maps[b];
    if (!tiny() || !focused() || !late_merge() ||
        !batch(1, 256, 128, 2) || !batch(2, 1, 1, 3) ||
        !batch(2, 2, 128, 2) || !batch(13, 7, 127, 2) ||
        !batch(64, 16, 128, 1) || !batch(256, 16, 128, 2) ||
        !batch(256, 256, 4, 0) || !batch(256, 17, 3, 3) ||
        !batch(255, 255, 2, 2)) {
        printf("failed after %lu calls\n", (unsigned long)runs);
        return 1;
    }
    printf("PASS %lu calls, %lu histories, %lu reference transitions\n",
           (unsigned long)runs, (unsigned long)histories, (unsigned long)transitions);
    return 0;
}
