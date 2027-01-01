#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t rows[256][257];
static const uint8_t *table[256];
static uint8_t stream[262145], start[128];
static const uint8_t *events[128];
static unsigned length[128], trials, failures;

static void compare(unsigned s, unsigned a, const uint8_t *const t[],
                    unsigned h, const uint8_t x[], const uint8_t *const p[],
                    const unsigned n[])
{
    uint8_t want[130], got[130];
    memset(want, 0xa5, sizeof want);
    memset(got, 0xa5, sizeof got);
    for (unsigned i = 0; i < h; ++i) {
        uint8_t state = x[i];
        for (unsigned j = 0; j < n[i]; ++j) state = t[p[i][j]][state];
        want[i+1] = state;
        got[i+1] = (uint8_t)(state ^ 255u);
    }
    kernel(s, a, t, h, x, p, n, got+1);
    ++trials;
    if (memcmp(want, got, sizeof got)) {
        ++failures;
        for (unsigned i = 0; i < sizeof got; ++i) {
            if (want[i] == got[i]) continue;
            printf("case %u S=%u A=%u H=%u output offset %d expected %u got %u\n",
                   trials, s, a, h, (int)i-1, (unsigned)want[i], (unsigned)got[i]);
            break;
        }
    }
}

static void run(unsigned s, unsigned a, unsigned h)
{
    for (unsigned j = 0; j < a; ++j) table[j] = rows[j]+1;
    compare(s, a, table, h, start, events, length);
}

static void small(void)
{
    const uint8_t r[] = {0}, symbols[] = {0};
    const uint8_t *const t[] = {r};
    const uint8_t *const p[] = {symbols};
    const unsigned n[] = {1};
    compare(1, 1, t, 0, r, p, n);
    compare(1, 1, t, 1, r, p, n);
    const uint8_t left[] = {0, 1, 1, 1}, right[] = {0, 0, 2, 3};
    const uint8_t reverse[] = {3, 2, 1, 0};
    const uint8_t *const example[] = {left, right, reverse};
    const uint8_t word[128] = {[113] = 1, [127] = 2};
    const unsigned size[] = {128};
    const uint8_t *const words[] = {word};
    compare(4, 3, example, 1, reverse, words, size);
    const uint8_t *const closed[] = {reverse};
    const uint8_t all_reverse[129] = {0};
    const uint8_t *const repeated[] = {all_reverse};
    const unsigned odd[] = {129};
    compare(4, 1, closed, 1, reverse, repeated, odd);
    run(4, 1, 0);
    for (unsigned i = 0; i < 128; ++i) {
        events[i] = stream;
        start[i] = (uint8_t)(i % 3);
        length[i] = 0;
    }
    run(3, 1, 128);

    /* Every pair of three-state maps. Try short words, repeated and
       overlapping input ranges, both pilot boundaries and partial lanes. */
    const unsigned sizes[] = {0, 1, 3, 31, 32, 95, 96, 97, 333};
    for (unsigned i = 0; i < 400; ++i)
        stream[i] = (uint8_t)((i % 5 == 0) != (i % 7 == 0));
    for (unsigned i = 0; i < 9; ++i) {
        length[i] = sizes[i];
        events[i] = stream + i % 4;
    }
    for (unsigned encoding = 0; encoding < 729; ++encoding) {
        unsigned bits = encoding;
        for (unsigned j = 0; j < 6; ++j) {
            rows[j/3][1+j%3] = (uint8_t)(bits % 3);
            bits /= 3;
        }
        run(3, 2, 9);
    }
    /* Distinct endpoints can agree while an interior state stays apart.
       Only some histories contain the second map that merges all images. */
    const uint8_t f[] = {0, 1, 2, 1, 0}, g[] = {1, 1, 1, 3, 4};
    memcpy(rows[0]+1, f, sizeof f);
    memcpy(rows[1]+1, g, sizeof g);
    memset(stream, 0, 1024);
    stream[449] = 1;
    for (unsigned i = 0; i < 9; ++i) {
        length[i] = 512;
        events[i] = stream + (i % 2) * 512;
        start[i] = (uint8_t)(i % 5);
    }
    for (unsigned h = 1; h <= 9; ++h) run(5, 2, h);
}

static void limits(void)
{
    /* Four maximum-length histories fill the event budget. */
    for (unsigned i = 0; i < 4; ++i) {
        start[i] = (uint8_t)(255-i);
        length[i] = 65536;
        events[i] = stream + 1 + i * 65536;
    }
    for (unsigned e = 0; e < 256; ++e)
        for (unsigned j = 0; j < 256; ++j)
            rows[e][j+1] = (uint8_t)(j + e + 1);
    for (unsigned i = 1; i <= 262144; ++i) stream[i] = (uint8_t)(i / 3);
    run(256, 256, 4);

    /* One table row is also the starts array. Every event stream is a row. */
    for (unsigned i = 0; i < 128; ++i) length[i] = 256;
    compare(256, 256, table, 128, table[0], table, length);

    /* More than 255 distinct image-set rounds before merging. */
    for (unsigned j = 0; j < 256; ++j) {
        rows[0][j+1] = (uint8_t)(j % 3);
        rows[1][j+1] = (uint8_t)(j < 3 ? 2 : j);
    }
    memset(stream, 0, sizeof stream);
    for (unsigned i = 0; i < 4; ++i) {
        length[i] = 65536;
        stream[1 + i*65536 + 57344 + 600 + i] = 1;
    }
    run(256, 2, 4);

    /* Increasing and decreasing rows, saturation, and a constant symbol
       just outside, on and inside the tail search boundary. */
    for (unsigned j = 0; j < 256; ++j) {
        rows[0][j+1] = (uint8_t)(j == 255 ? 255 : j+1);
        rows[1][j+1] = (uint8_t)(255-j);
        rows[2][j+1] = 17;
    }
    run(256, 2, 4);
    stream[1 + 57343] = 2;
    stream[1 + 65536 + 57344] = 2;
    stream[1 + 2*65536 + 65535] = 2;
    run(256, 3, 4);
    for (unsigned i = 0; i < 128; ++i) {
        length[i] = 2048;
        events[i] = stream + 1 + i*2048;
        start[i] = (uint8_t)i;
        if (i % 3 == 0) stream[(i+1)*2048] = 2;
    }
    run(256, 3, 128);
}

static uint32_t next_value(void)
{
    static uint32_t value = 1;
    value = value * UINT32_C(1664525) + UINT32_C(1013904223);
    return value >> 8;
}

static void mixed(void)
{
    for (unsigned trial = 0; trial < 96; ++trial) {
        unsigned s = 2 + next_value() % 255;
        unsigned a = 1 + next_value() % 64;
        unsigned h = 1 + next_value() % 128;
        for (unsigned e = 0; e < a; ++e) {
            unsigned range = trial % 3 ? s : 1 + next_value() % s;
            for (unsigned j = 0; j < s; ++j)
                rows[e][j+1] = (uint8_t)(next_value() % range);
        }
        unsigned used = 1;
        for (unsigned i = 0; i < h; ++i) {
            start[i] = (uint8_t)(next_value() % s);
            events[i] = stream + used;
            length[i] = next_value() % 1025;
            for (unsigned j = 0; j < length[i]; ++j)
                stream[used++] = (uint8_t)(next_value() % a);
        }
        run(s, a, h);
    }
}

int main(void)
{
    small();
    limits();
    mixed();
    printf("%u batches, %u failures\n", trials, failures);
    return failures != 0;
}
