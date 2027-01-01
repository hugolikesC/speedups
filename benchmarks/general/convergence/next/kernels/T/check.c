#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned tests, histories, transitions;
static uint8_t map[256][257], samples[128][2049], big[4][65537], initial[128];
static const uint8_t *rows[256], *input[128];
static unsigned size[128];

static int compare(unsigned S, unsigned A, unsigned H,
                   const uint8_t *const tab[], const uint8_t start[],
                   const uint8_t *const events[])
{
    uint8_t got[130], expected[128];
    unsigned total = 0;
    ++tests;
    for (unsigned j = 0; j < 130; ++j)
        got[j] = (uint8_t)(19 + j);
    for (unsigned i = 0; i < H; ++i) {
        if (size[i] > 65536 || start[i] >= S)
            return 0;
        total += size[i];
        unsigned state = start[i];
        for (unsigned j = 0; j < size[i]; ++j) {
            unsigned e = events[i][j];
            if (e >= A)
                return 0;
            state = tab[e][state];
            if (state >= S)
                return 0;
        }
        expected[i] = (uint8_t)state;
        got[i + 1] = (uint8_t)(state ^ 1);
    }
    if (total > 262144)
        return 0;
    kernel(S, A, tab, H, start, events, size, got + 1);
    for (unsigned j = 0; j < 130; ++j) {
        unsigned want = (j && j <= H) ? expected[j - 1] : 19 + j;
        if (got[j] != want) {
            printf("batch %u slot %u H=%u expected %u got %u\n",
                   tests, j, H, want, (unsigned)got[j]);
            return 0;
        }
    }
    transitions += total;
    histories += H;
    return 1;
}

static int run(unsigned S, unsigned A, unsigned H)
{
    return compare(S, A, H, rows, initial, input);
}

static int exhaustive(void)
{
    uint8_t tiny[2][2], words[128][128];
    rows[0] = tiny[0];
    rows[1] = tiny[1];
    for (unsigned i = 0; i < 128; ++i) {
        initial[i] = (uint8_t)(i >> 6);
        for (unsigned j = 0; j < 128; ++j)
            words[i][j] = (uint8_t)((i >> (j % 6)) & 1);
    }
    for (unsigned t = 0; t < 16; ++t) {
        for (unsigned j = 0; j < 4; ++j)
            tiny[j / 2][j % 2] = (uint8_t)((t >> j) & 1);
        for (unsigned pass = 0; pass < 2; ++pass) {
            for (unsigned i = 0; i < 128; ++i) {
                size[i] = pass ? 128 : 6;
                input[i] = words[i] + 128 - size[i];
            }
            if (!run(2, 2, 128))
                return 0;
        }
    }
    return 1;
}

static int stripes(void)
{
    const unsigned lengths[] = {
        0, 1, 7, 8, 9, 31, 32, 33, 34, 63, 64, 65, 66, 127, 128, 129,
        255, 256, 257, 511, 512, 513, 1023, 1024, 1025, 1535, 1536, 2048
    };
    const unsigned count = sizeof lengths / sizeof lengths[0];
    for (unsigned e = 0; e < 256; ++e) {
        rows[e] = map[e] + 1;
        for (unsigned s = 0; s < 256; ++s)
            map[e][1 + s] = (uint8_t)(5 * s + 17 * e + 1);
    }
    for (unsigned i = 0; i < 128; ++i) {
        initial[i] = (uint8_t)(255 - i);
        size[i] = 193;
        input[i] = samples[i] + 2049 - size[i];
        for (unsigned j = 0; j < 2049; ++j)
            samples[i][j] = (uint8_t)(i * 11 + j * 5 + j / 7);
    }
    for (unsigned h = 0; h <= 17; ++h)
        if (!run(256, 256, h))
            return 0;
    for (unsigned i = 0; i < 128; ++i) {
        size[i] = lengths[(i * 17) % count];
        input[i] = size[i] ? samples[i] + 2049 - size[i] : samples[i];
    }
    if (!run(256, 256, 128))
        return 0;
    for (unsigned i = 0; i < 128; ++i)
        size[i] = 256;
    /* Identical table and event pointer arrays. Starts overlap row zero. */
    if (!compare(256, 256, 128, rows, rows[0], rows))
        return 0;
    for (unsigned i = 0; i < 4; ++i) {
        size[i] = 65536;
        initial[i] = i == 3 ? 255 : 0;
        input[i] = big[i] + 1;
        for (unsigned j = 1; j <= 65536; ++j)
            big[i][j] = (uint8_t)(j + j / 5);
    }
    /* Equal copies, a collision in the tail key and a different start. */
    big[2][1] ^= 1;
    if (!run(256, 256, 4))
        return 0;
    input[2] = input[3] = input[0];
    if (!run(256, 256, 4))
        return 0;
    for (unsigned i = 0; i < 128; ++i) {
        size[i] = 2048;
        input[i] = samples[i] + 1;
    }
    return run(256, 256, 128);
}

static int endings(void)
{
    const uint8_t a[3] = {0, 1, 1}, b[3] = {2, 2, 0}, c[3] = {1, 2, 0};
    const uint8_t reset[3] = {1, 1, 1}, sticky[3] = {0, 0, 2};
    rows[0] = a;
    rows[1] = b;
    rows[2] = c;
    rows[3] = reset;
    for (unsigned i = 0; i < 128; ++i) {
        size[i] = 128 + i;
        initial[i] = (uint8_t)(i % 3);
        uint8_t *p = samples[i] + 2049 - size[i];
        input[i] = p;
        for (unsigned j = 0; j < size[i]; ++j)
            p[j] = 2;
        p[size[i] - 4] = 0;
        p[size[i] - 3] = i % 11 == 10 ? 2 : 1;
    }
    if (!run(3, 3, 128))
        return 0;
    for (unsigned i = 0; i < 128; ++i) {
        unsigned distance = size[i] / 8;
        const unsigned ends[] = {1, 2, 7, 8, 9, distance, distance + 1, size[i]};
        samples[i][2049 - ends[i % 8]] = 3;
    }
    if (!run(3, 4, 128))
        return 0;
    /* All histories share a synchronizing 48-byte ending. No single
       transition resets. All earlier prefixes and starts are immaterial. */
    for (unsigned i = 0; i < 128; ++i) {
        size[i] = 2048;
        uint8_t *p = samples[i] + 1;
        input[i] = p;
        for (unsigned j = 0; j < 2000; ++j)
            p[j] = (uint8_t)((j + i / (1 + j % 13)) % 3);
        p[2000] = 0;
        p[2001] = 1;
        for (unsigned j = 2002; j < 2048; ++j)
            p[j] = 2;
    }
    if (!run(3, 3, 128))
        return 0;
    /* Same final bytes and slot but a different symbol inside the proof. */
    samples[127][2003] = 0;
    if (!run(3, 3, 128))
        return 0;
    rows[0] = sticky;
    for (unsigned i = 0; i < 128; ++i) {
        for (unsigned j = 1; j < 2049; ++j)
            samples[i][j] = 0;
        size[i] = 2048;
        input[i] = samples[i] + 1;
        initial[i] = (uint8_t)(i % 3);
    }
    if (!run(3, 1, 128))
        return 0;
    rows[0] = reset;
    if (!run(3, 1, 128))
        return 0;
    rows[0] = map[0];
    map[0][0] = 0;
    for (unsigned i = 0; i < 128; ++i)
        initial[i] = 0;
    return run(1, 1, 128);
}

static int delayed(void)
{
    for (unsigned e = 0; e < 3; ++e) {
        rows[e] = map[e];
        for (unsigned s = 0; s < 64; ++s)
            map[e][s] = (uint8_t)(e == 0 ? s : e == 1 ? (s == 63 ? 63 : 0) : s % 63);
    }
    for (unsigned i = 0; i < 20; ++i) {
        size[i] = 1024;
        initial[i] = (uint8_t)(63 - i);
        uint8_t *p = samples[i] + 1;
        input[i] = p;
        for (unsigned j = 0; j < 1024; ++j)
            p[j] = 0;
        /* Agreement too late for the probe budget, or no agreement. */
        p[1022] = 1;
        p[1023] = (uint8_t)((i & 1) ? 2 : 0);
    }
    return run(64, 3, 20);
}

int main(void)
{
    if (!exhaustive() || !stripes() || !endings() || !delayed()) {
        printf("FAIL at batch %u\n", tests);
        return 1;
    }
    printf("PASS %u batches, %u histories, %u reference transitions\n",
           tests, histories, transitions);
    return 0;
}
