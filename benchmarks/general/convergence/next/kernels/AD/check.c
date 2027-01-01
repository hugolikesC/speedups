#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned batches, histories;
static uint8_t row[256][256], tape[65536], short_tape[128][128];
static const uint8_t *table[256], *events[128];
static uint8_t start[128];
static unsigned length[128];

static int verify(unsigned S, unsigned A, unsigned H)
{
    uint8_t out[130], expected[130];
    unsigned long total = 0;
    for (unsigned i = 0; i < 130; ++i)
        out[i] = expected[i] = (uint8_t)(i + 42);
    for (unsigned i = 0; i < H; ++i) {
        unsigned x = start[i];
        if (x >= S || length[i] > 65536)
            return 0;
        total += length[i];
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned e = events[i][j];
            if (e >= A || table[e][x] >= S)
                return 0;
            x = table[e][x];
        }
        expected[i + 1] = (uint8_t)x;
        out[i + 1] = (uint8_t)(255 - x);
    }
    if (total > 262144)
        return 0;
    kernel(S, A, table, H, start, events, length, out + 1);
    for (unsigned i = 0; i < 130; ++i)
        if (out[i] != expected[i]) {
            printf("FAIL batch %u S %u A %u H %u output byte %u got %u expected %u\n",
                   batches, S, A, H, i, (unsigned)out[i], (unsigned)expected[i]);
            return 0;
        }
    ++batches;
    histories += H;
    return 1;
}

static int exhaustive(void)
{
    for (unsigned s = 2; s <= 3; ++s) {
        for (unsigned code = 0; code < (s == 2 ? 16u : 729u); ++code) {
            unsigned n = code;
            for (unsigned a = 0; a < 2; ++a) {
                table[a] = row[a] + 256 - s;
                for (unsigned x = 0; x < s; ++x) {
                    row[a][256 - s + x] = (uint8_t)(n % s);
                    n /= s;
                }
            }
            if (s == 2) {
                for (unsigned bits = 0; bits <= 6; ++bits) {
                    unsigned h = 2u << bits;
                    for (unsigned i = 0; i < h; ++i) {
                        start[i] = (uint8_t)(i & 1);
                        events[i] = short_tape[i];
                        length[i] = bits;
                        for (unsigned j = 0; j < 128; ++j)
                            short_tape[i][j] = bits ? (uint8_t)((i >> (1 + j % bits)) & 1) : 0;
                    }
                    if (!verify(2, 2, h))
                        return 0;
                    for (unsigned i = 0; i < h; ++i)
                        length[i] = 128;
                    if (!verify(2, 2, h))
                        return 0;
                }
            } else {
                for (unsigned i = 0; i < 3; ++i) {
                    length[i] = 259;
                    events[i] = tape;
                    start[i] = (uint8_t)i;
                }
                if (!verify(3, 2, 3))
                    return 0;
            }
        }
    }
    return 1;
}

static int classes(void)
{
    /* An initial move enters the high-numbered class. Other states remain
       separate. Event one forces a state in the class only. */
    for (unsigned e = 0; e < 3; ++e)
        table[e] = row[e];
    for (unsigned k = 1; k <= 10; ++k) {
        unsigned low = 256 - k;
        for (unsigned x = 0; x < 256; ++x) {
            row[0][x] = (uint8_t)(x == 0 || x == 255 ? low : x >= low ? x + 1 : x);
            row[1][x] = (uint8_t)(x >= low ? 255 : x);
            row[2][x] = (uint8_t)x;
        }
        for (unsigned i = 0; i < 10; ++i) {
            length[i] = 2000;
            events[i] = tape + i * 2000;
            start[i] = (uint8_t)(i == 0 ? 0 : low + i % k);
            for (unsigned j = 0; j < 2000; ++j)
                tape[i * 2000 + j] = (uint8_t)(j % 5 == 1 ? 2 : 0);
            if (i % 5)
                tape[i * 2000 + 2000 - (i % 5) * (i % 5) * (i % 5)] = 1;
        }
        if (!verify(256, 3, 10))
            return 0;
    }

    const uint8_t swap[] = {1, 2, 1, 3}, force[] = {2, 1, 1, 3};
    table[0] = swap;
    table[1] = force;
    for (unsigned i = 0; i < 4096; ++i)
        tape[i] = (uint8_t)(i == 4094);
    start[0] = 0;
    events[0] = tape;
    length[0] = 4096;
    return verify(4, 2, 1);
}

static int traps(void)
{
    static const unsigned lengths[] = {128, 143, 144, 511, 512, 1024, 3071, 3072, 4097};
    for (unsigned i = 0; i < 9; ++i) {
        length[i] = lengths[i];
        events[i] = tape + 65536 - length[i];
    }
    for (unsigned j = 0; j < 65536; ++j)
        tape[j] = 0;
    for (unsigned s = 5; s <= 256; s += (s < 10 ? 1 : 41)) {
        /* The first probe agrees although one unprobed state stays apart. */
        unsigned hidden = s <= 8 ? s - 1 : 1;
        for (unsigned i = 0; i < 9; ++i)
            start[i] = (uint8_t)hidden;
        for (unsigned x = 0; x < s; ++x) {
            row[0][x] = (uint8_t)(x == hidden ? hidden : 0);
            row[1][x] = (uint8_t)((x + 1) % s);
        }
        table[0] = row[0];
        table[1] = row[1];
        if (!verify(s, 2, 9))
            return 0;
    }
    for (unsigned x = 0; x < 256; ++x) {
        row[0][x] = (uint8_t)(x / 2);
        row[1][x] = (uint8_t)(x ^ 255u);
    }
    for (unsigned i = 0; i < 9; ++i)
        start[i] = 255;
    if (!verify(256, 2, 9))
        return 0;
    /* The same row addresses now have different meanings. */
    for (unsigned x = 0; x < 256; ++x)
        row[0][x] = 255;
    tape[65535] = 1;
    return verify(256, 2, 9);
}

static int batches_of_mixed_lengths(void)
{
    static const unsigned sizes[] = {1, 2, 3, 4, 5, 8, 9, 17, 63, 128, 255, 256};
    static const unsigned edges[] = {0, 1, 7, 8, 9, 126, 127, 128, 129, 255, 256, 257};
    uint32_t v = 13;
    for (unsigned k = 0; k < 24; ++k) {
        unsigned s = sizes[k % 12], a = sizes[(7 * k + 3) % 12];
        for (unsigned e = 0; e < a; ++e) {
            table[e] = row[e];
            for (unsigned x = 0; x < s; ++x) {
                v = (v * 139u + 37u) % 65521u;
                row[e][x] = (uint8_t)((k < 12 ? x + e + 1 : v) % s);
            }
        }
        for (unsigned i = 0; i < 8192; ++i) {
            v = (v * 139u + 37u) % 65521u;
            tape[i] = (uint8_t)(v % a);
        }
        for (unsigned i = 0; i < 128; ++i) {
            length[i] = i < 12 ? edges[i] : (i * 113u + k * 67u) % 1024;
            events[i] = tape + (i * 23u % 7000);
            start[i] = (uint8_t)((i * 7 + k) % s);
        }
        if (!verify(s, a, 128))
            return 0;
    }
    return 1;
}

static int extremes(void)
{
    for (unsigned x = 0; x < 256; ++x) {
        table[x] = row[x];
        for (unsigned y = 0; y < 256; ++y)
            row[x][y] = (uint8_t)(y + x + 1);
    }
    for (unsigned j = 0; j < 65536; ++j)
        tape[j] = (uint8_t)(j + j / 17);
    for (unsigned i = 0; i < 4; ++i) {
        events[i] = tape;
        length[i] = 65536;
        start[i] = (uint8_t)(i * 85);
    }
    if (!verify(256, 256, 4))
        return 0;
    /* Rows, start bytes, and history bytes can share storage. */
    for (unsigned x = 0; x < 256; ++x)
        table[x] = start;
    for (unsigned i = 0; i < 128; ++i) {
        events[i] = start;
        length[i] = 128;
        start[i] = (uint8_t)(127 - i);
    }
    if (!verify(128, 256, 128))
        return 0;
    table[0] = row[0];
    row[0][0] = 0;
    for (unsigned i = 0; i < 128; ++i) {
        start[i] = 0;
        length[i] = 0;
        events[i] = row[0];
    }
    return verify(1, 1, 128);
}

int main(void)
{
    table[0] = row[0];
    if (!verify(1, 1, 0))
        return 1;
    for (unsigned i = 0; i < 259; ++i)
        tape[i] = (uint8_t)((i / 3 + i / 7) & 1);
    if (!exhaustive() || !classes() || !traps() ||
        !batches_of_mixed_lengths() || !extremes())
        return 1;
    printf("PASS %u batches %u histories, output guards intact\n", batches, histories);
    return 0;
}
