#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t rows[256][256], data[262144], initial[128];
static const uint8_t *table[256], *events[128];
static unsigned lengths[128], calls;

static int compare(const char *test, unsigned S, unsigned A, unsigned H,
                   const uint8_t start[], const uint8_t *const inputs[])
{
    uint8_t expected[128], out[130];
    uint32_t total = 0;
    ++calls;
    for (unsigned i = 0; i < 130; ++i)
        out[i] = 173;
    for (unsigned i = 0; i < H; ++i) {
        unsigned x = start[i];
        total += lengths[i];
        if (x >= S || lengths[i] > 65536 || total > 262144)
            return 0;
        for (unsigned j = 0; j < lengths[i]; ++j) {
            unsigned a = inputs[i][j];
            if (a >= A)
                return 0;
            x = table[a][x];
            if (x >= S)
                return 0;
        }
        expected[i] = (uint8_t)x;
        out[i + 1] = (uint8_t)(x ^ 255);
    }
    kernel(S, A, table, H, start, inputs, lengths, out + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = (i && i <= H) ? expected[i - 1] : 173;
        if (out[i] != want) {
            printf("%s, call %u, output buffer position %u, expected %u, got %u\n",
                   test, calls, i, want, (unsigned)out[i]);
            return 0;
        }
    }
    return 1;
}

static void setup(unsigned S, unsigned A)
{
    for (unsigned a = 0; a < A; ++a) {
        table[a] = rows[a];
        for (unsigned x = 0; x < S; ++x)
            rows[a][x] = (uint8_t)((x + a + 1) % S);
    }
    for (unsigned h = 0; h < 128; ++h) {
        events[h] = data;
        lengths[h] = 0;
        initial[h] = (uint8_t)(h % S);
    }
}

static int tiny(void)
{
    setup(256, 256);
    if (!compare("empty batch", 256, 256, 0, initial, events) ||
        !compare("empty histories", 256, 256, 128, initial, events))
        return 0;
    for (unsigned i = 0; i < 128; ++i)
        lengths[i] = 256 - i;
    if (!compare("shared input arrays", 256, 256, 128, table[3], table))
        return 0;
    setup(1, 256);
    lengths[126] = 65536;
    if (!compare("one state", 1, 256, 128, initial, events))
        return 0;

    /* All binary transition tables, starts and words through length four. */
    setup(2, 2);
    unsigned h = 0, offset = 0;
    for (unsigned n = 0; n <= 4; ++n) {
        for (unsigned w = 0; w < (1u << n); ++w) {
            for (unsigned j = 0; j < n; ++j)
                data[offset + j] = (uint8_t)((w >> j) & 1);
            for (unsigned x = 0; x < 2; ++x) {
                initial[h] = (uint8_t)x;
                lengths[h] = n;
                events[h++] = data + offset;
            }
            offset += n;
        }
    }
    for (unsigned f = 0; f < 16; ++f) {
        for (unsigned i = 0; i < 4; ++i)
            rows[i / 2][i % 2] = (uint8_t)((f >> i) & 1);
        if (!compare("binary exhaustive", 2, 2, h, initial, events))
            return 0;
    }
    return 1;
}

static int boundaries(void)
{
    /* Exercise the full dense bank and the last byte of the last input. */
    setup(128, 16);
    for (unsigned i = 0; i < 4; ++i) {
        lengths[i] = 65536;
        events[i] = data + i * 65536;
    }
    for (unsigned j = 0; j < 262144; ++j)
        data[j] = (uint8_t)((j ^ (j >> 5) ^ (j >> 16)) & 15);
    if (!compare("dense bank", 128, 16, 128, initial, events))
        return 0;

    /* 128 distinct pairs, then a new pair after all storage is committed. */
    setup(256, 256);
    for (unsigned i = 0; i < 4; ++i) {
        lengths[i] = 65536;
        events[i] = data + i * 65536;
        initial[i] = (uint8_t)(255 - i);
    }
    for (unsigned j = 0; j < 262144; j += 2) {
        data[j] = 255;
        data[j + 1] = (uint8_t)((j / 2) % 128);
    }
    if (!compare("sparse bank", 256, 256, 4, initial, events))
        return 0;
    data[131075] = 128;
    if (!compare("budget cutover", 256, 256, 4, initial, events))
        return 0;

    /* Few active symbols in a wide alphabet. These four low nibbles
       differ, so the sparse cache can retain every ordered pair. */
    setup(251, 256);
    const uint8_t letters[4] = {7, 38, 201, 255};
    for (unsigned a = 0; a < 4; ++a)
        for (unsigned x = 0; x < 251; ++x)
            rows[letters[a]][x] = (uint8_t)(((a + 2) * x + 7) % 251);
    for (unsigned j = 0; j < 4096; j += 2) {
        data[j] = letters[j / 8 % 4];
        data[j + 1] = letters[j / 2 % 4];
    }
    for (unsigned i = 0; i < 9; ++i) {
        lengths[i] = 3900 + i;
        events[i] = data + i;
    }
    if (!compare("sparse reuse", 251, 256, 9, initial, events))
        return 0;

    setup(53, 17);
    for (unsigned i = 0; i < 9; ++i) {
        lengths[i] = 701 + i;
        events[i] = data + 712 * i;
        for (unsigned j = 0; j < 712; ++j)
            data[712 * i + j] = 0;
    }
    /* (16,16) and (0,0) occupy the same slot but act differently. */
    data[712 * 5 + 44] = data[712 * 5 + 45] = 16;
    if (!compare("tag collision", 53, 17, 9, initial, events))
        return 0;

    setup(13, 3);
    for (unsigned x = 0; x < 13; ++x)
        rows[2][x] = 11;
    for (unsigned i = 0; i < 8; ++i) {
        lengths[i] = 1024;
        events[i] = data + 1024 * i;
        for (unsigned j = 0; j < 1024; ++j)
            data[1024 * i + j] = (uint8_t)(j & 1);
        const unsigned back[8] = {1, 2, 3, 127, 128, 129, 1024, 7};
        data[1024 * (i + 1) - back[i]] = 2;
    }
    if (!compare("reset boundary", 13, 3, 8, initial, events))
        return 0;
    for (unsigned i = 0; i < 8; ++i)
        data[1024 * i + 1023] = 2;
    return compare("all reduced", 13, 3, 8, initial, events);
}

static uint32_t draw(void)
{
    static uint32_t v = 7;
    v = v * 1664525u + 1013904223u;
    return v >> 8;
}

static int varied(void)
{
    const unsigned alphabet[] = {1, 2, 3, 5, 7, 12, 16, 17, 64, 256};
    for (unsigned t = 0; t < 80; ++t) {
        unsigned S = 2 + draw() % 255, A = alphabet[t % 10];
        unsigned H = 1 + draw() % 128, used = 0;
        setup(S, A);
        for (unsigned a = 0; a < A; ++a)
            for (unsigned x = 0; x < S; ++x)
                rows[a][x] = (uint8_t)(draw() % S);
        if (A > 1 && t % 3 == 0)
            table[A - 1] = table[0];
        for (unsigned i = 0; i < H; ++i) {
            initial[i] = (uint8_t)(draw() % S);
            lengths[i] = draw() % 257;
            events[i] = data + used;
            for (unsigned j = 0; j < lengths[i]; ++j)
                data[used++] = (uint8_t)(draw() % A);
            if (i && i % 7 == 0) {
                events[i] = events[i - 1];
                lengths[i] = lengths[i - 1];
            }
        }
        if (!compare("varied lengths", S, A, H, initial, events))
            return 0;
    }
    return 1;
}

int main(void)
{
    if (!tiny() || !boundaries() || !varied()) {
        printf("FAILED on case %u\n", calls);
        return 1;
    }
    printf("passed %u differential batches\n", calls);
    return 0;
}
