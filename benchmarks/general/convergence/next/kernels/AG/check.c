#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t transitions[256][256], data[262144], initial[128];
static const uint8_t *rows[256], *streams[128];
static unsigned length[128];
static unsigned calls, histories, failed;
static uint32_t events;

static void compare(unsigned s, unsigned a, unsigned h, const uint8_t *start)
{
    uint8_t actual[130], expected[128];
    uint32_t total = 0;
    ++calls;
    for (unsigned c = 0; c < a; ++c)
        for (unsigned x = 0; x < s; ++x)
            if (rows[c][x] >= s)
                goto invalid;
    for (unsigned i = 0; i < 130; ++i)
        actual[i] = 197;
    for (unsigned i = 0; i < h; ++i) {
        unsigned x = start[i];
        total += length[i];
        if (total > 262144 || length[i] > 65536 || x >= s)
            goto invalid;
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned symbol = streams[i][j];
            if (symbol >= a)
                goto invalid;
            x = rows[symbol][x];
        }
        expected[i] = (uint8_t)x;
        actual[i + 1] = (uint8_t)(255 - x);
    }
    histories += h;
    events += total;
    kernel(s, a, rows, h, start, streams, length, actual + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = i && i <= h ? expected[i - 1] : 197;
        if (actual[i] != want) {
            printf("FAIL batch %u output slot %u expected %u got %u\n",
                   calls, i, want, (unsigned)actual[i]);
            ++failed;
            return;
        }
    }
    return;
invalid:
    printf("FAIL invalid test batch %u\n", calls);
    ++failed;
}

/* All two-letter transition tables over three states. Include every start. */
static void small_machines(void)
{
    uint8_t t[2][3], history[8][55];
    rows[0] = t[0];
    rows[1] = t[1];
    for (unsigned w = 0; w < 8; ++w) {
        unsigned n = 48 + w;
        for (unsigned j = 0; j < n; ++j)
            history[w][j] = (uint8_t)((w >> (j % 3)) & 1);
        for (unsigned x = 0; x < 3; ++x) {
            unsigned i = 3 * w + x;
            initial[i] = (uint8_t)x;
            streams[i] = history[w];
            length[i] = n;
        }
    }
    for (unsigned m = 0; m < 729; ++m) {
        unsigned code = m;
        for (unsigned j = 0; j < 6; ++j) {
            t[j / 3][j % 3] = (uint8_t)(code % 3);
            code /= 3;
        }
        compare(3, 2, 24, initial);
    }
}

static void permutations(unsigned s, unsigned a)
{
    for (unsigned c = 0; c < a; ++c) {
        rows[c] = transitions[c];
        for (unsigned x = 0; x < s; ++x)
            transitions[c][x] = (uint8_t)((x + 3 * c + 1) % s);
    }
}

static void ragged(unsigned s, unsigned a)
{
    const unsigned sizes[] = {0, 1, 2, 7, 8, 9, 31, 32, 47, 48, 49, 63,
                              127, 128, 129, 255, 256, 257, 509, 510, 995};
    permutations(s, a);
    unsigned k = 1;
    for (unsigned i = 0; i < 128; ++i) {
        initial[i] = (uint8_t)((23 * i + 7) % s);
        streams[i] = data + k;
        length[i] = sizes[(13 * i) % (sizeof sizes / sizeof sizes[0])];
        for (unsigned j = 0; j < length[i]; ++j)
            data[k++] = (uint8_t)((53 * i + 41 * j + j / 7) % a);
    }
    compare(s, a, 128, initial);
    compare(s, a, 3, initial);
    compare(s, a, 1, initial);
    compare(s, a, 0, initial);
}

static void short_words(void)
{
    /* Five right shifts erase the state. Move them through every seam. */
    permutations(32, 2);
    for (unsigned x = 0; x < 32; ++x)
        transitions[0][x] = (uint8_t)(x >> 1);
    for (unsigned i = 0; i < 64; ++i) {
        uint8_t *p = data + 1024 * i + 1;
        streams[i] = p;
        initial[i] = (uint8_t)(31 - i % 32);
        length[i] = 1024;
        for (unsigned j = 0; j < 1024; ++j)
            p[j] = 1;
        for (unsigned j = 0; j < 5; ++j)
            p[1023 - i - j] = 0;
    }
    compare(32, 2, 64, initial);
    /* Same keys, different machine. */
    permutations(32, 2);
    compare(32, 2, 64, initial);

    /* Constant output 255, then rotation by a multiple of 256. */
    permutations(256, 256);
    for (unsigned x = 0; x < 256; ++x) {
        transitions[0][x] = 255;
        transitions[1][x] = (uint8_t)x;
    }
    compare(256, 256, 64, initial);
}

static void deep_words(void)
{
    permutations(17, 1);
    transitions[0][16] = 16;
    for (unsigned i = 0; i < 65536; ++i)
        data[i] = 0;
    for (unsigned i = 0; i < 4; ++i) {
        initial[i] = (uint8_t)(i * 5);
        streams[i] = data;
        length[i] = 65536;
    }
    compare(17, 1, 4, initial);

    /* The two pilot states agree. State 15 disproves the reset. */
    for (unsigned x = 0; x < 17; ++x)
        transitions[0][x] = (uint8_t)(x == 15 ? 15 : 0);
    compare(17, 1, 4, initial);
}

static void shared_word(void)
{
    const uint8_t a[] = {0, 1, 0, 1};
    const uint8_t b[] = {2, 2, 0, 3};
    const uint8_t c[] = {1, 2, 3, 0};
    rows[0] = a;
    rows[1] = b;
    rows[2] = c;
    for (unsigned i = 0; i < 128; ++i) {
        uint8_t *p = data + i * 2048;
        streams[i] = p;
        length[i] = 2048;
        initial[i] = (uint8_t)(i % 4);
        for (unsigned j = 0; j < 2040; ++j)
            p[j] = (uint8_t)((i + j) % 3);
        for (unsigned j = 2040; j < 2046; ++j)
            p[j] = 2;
        p[2046] = 0;
        p[2047] = 1;
    }
    compare(4, 3, 128, initial);
    rows[0] = c;
    rows[1] = c;
    compare(4, 3, 128, initial);
}

static void limits(void)
{
    permutations(256, 256);
    for (unsigned i = 0; i < 4; ++i) {
        initial[i] = (uint8_t)(255 - i);
        streams[i] = data + 65536 * i;
        length[i] = 65536;
        for (unsigned j = 0; j < 65536; ++j)
            data[65536 * i + j] = (uint8_t)(j + i + j / 257);
    }
    compare(256, 256, 4, initial);

    /* Event streams, transition rows and starts share exactly one object. */
    uint8_t shared[256];
    for (unsigned i = 0; i < 256; ++i) {
        shared[i] = (uint8_t)(255 - i);
        rows[i] = shared;
    }
    for (unsigned i = 0; i < 128; ++i) {
        streams[i] = shared;
        length[i] = 256 - i;
    }
    compare(256, 256, 128, shared);
    for (unsigned i = 0; i < 128; ++i)
        length[i] = 0;
    compare(256, 256, 128, shared);
}

int main(void)
{
    small_machines();
    ragged(1, 1);
    ragged(2, 1);
    ragged(13, 3);
    ragged(127, 13);
    ragged(256, 256);
    short_words();
    deep_words();
    shared_word();
    limits();
    printf("%u batches, %u histories, %lu events, %u failures\n",
           calls, histories, (unsigned long)events, failed);
    return failed != 0;
}
