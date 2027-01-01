#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t transitions[256][256], arena[262146], initial[128];
static const uint8_t *rows[256], *streams[128];
static unsigned lengths[128], batches, histories, failures;
static unsigned long steps;

static void test(const char *name, unsigned S, unsigned A, unsigned H,
                 const uint8_t *const table[], const uint8_t start[],
                 const uint8_t *const events[], const unsigned length[])
{
    uint8_t expected[128], result[130];
    memset(result, 91, sizeof result);
    unsigned long total = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned state = start[i];
        total += length[i];
        if (length[i] > 65536 || total > 262144 || state >= S) {
            ++failures;
            printf("Bad input in %s\n", name);
            return;
        }
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned c = events[i][j];
            if (c >= A || table[c][state] >= S) {
                ++failures;
                printf("Bad transition in %s\n", name);
                return;
            }
            state = table[c][state];
        }
        expected[i] = (uint8_t)state;
        result[i + 1] = (uint8_t)(state ^ 255);
    }

    kernel(S, A, table, H, start, events, length, result + 1);
    ++batches;
    histories += H;
    steps += total;
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = i && i <= H ? expected[i - 1] : 91;
        if (result[i] != want) {
            ++failures;
            printf("%s batch %u output slot %u got %u expected %u\n",
                   name, batches, i, (unsigned)result[i], want);
            return;
        }
    }
}

static void exhaustive(void)
{
    /* All pairs of three-state maps, all four-event tails and starts. */
    for (unsigned i = 0; i < 48; ++i) {
        initial[i] = (uint8_t)(i % 3);
        streams[i] = arena + 64 * i;
        lengths[i] = 64;
        for (unsigned j = 0; j < 64; ++j)
            arena[64 * i + j] = (uint8_t)(j < 60 ? j % 2 : (i / 3 >> (j - 60)) & 1);
    }
    for (unsigned code = 0; code < 729; ++code) {
        unsigned v = code;
        for (unsigned i = 0; i < 6; ++i) {
            transitions[i / 3][i % 3] = (uint8_t)(v % 3);
            v /= 3;
        }
        test("exhaustive", 3, 2, 48, rows, initial, streams, lengths);
    }
}

static void certificates(void)
{
    const uint8_t hidden[] = {0, 0, 2, 0, 0};
    const uint8_t reset[] = {2, 2, 2, 2, 2};
    const uint8_t shift[] = {1, 2, 3, 4, 0};
    const uint8_t *table[] = {hidden, reset, shift};
    uint8_t a[256] = {0}, b[127] = {0}, c[126] = {0};
    a[251] = b[122] = 1;
    c[121] = 2;
    const uint8_t *p[] = {a, b, c, c, c, a + 1};
    const uint8_t start[] = {4, 0, 1, 4, 4, 3};
    const unsigned n[] = {256, 127, 126, 126, 126, 255};
    test("hidden state and shorter reset certificate", 5, 3, 6, table, start, p, n);

    memset(arena, 0, 65536);
    streams[0] = arena;
    lengths[0] = 65536;
    initial[0] = 2;
    test("false agreement through largest probe", 5, 1, 1, table, initial, streams, lengths);

    const uint8_t flip[] = {7, 6, 5, 4, 3, 2, 1, 0};
    const uint8_t up[] = {4, 5, 6, 7, 7, 7, 7, 7};
    const uint8_t fold[] = {0, 1, 0, 1, 0, 1, 0, 1};
    const uint8_t close[] = {6, 6, 2, 3, 4, 5, 0, 1};
    const uint8_t *mixed[] = {flip, up, fold, close};
    uint8_t exact[256] = {0};
    streams[0] = exact;
    lengths[0] = 256;
    exact[253] = exact[254] = 1;
    test("nonincreasing and nondecreasing", 8, 4, 1, mixed, initial, streams, lengths);
    exact[253] = 2;
    exact[254] = 3;
    test("nonordered exact image", 8, 4, 1, mixed, initial, streams, lengths);

    memset(transitions[0], 0, 256);
    transitions[0][254] = 254;
    lengths[0] = 64;
    initial[0] = 254;
    test("insufficient proof credit", 256, 1, 1, rows, initial, streams, lengths);
    memset(transitions[1], 254, 256);
    exact[251] = 1;
    exact[253] = exact[254] = 0;
    initial[0] = 0;
    lengths[0] = 256;
    test("reset after proof credit exhausted", 256, 2, 1, rows, initial, streams, lengths);
}

static void noncommuting(void)
{
    /* Rotation and reflection do not commute. Force pair fusion with
       uneven strides, three simultaneous lane exits and an odd last step. */
    for (unsigned x = 0; x < 16; ++x) {
        transitions[0][x] = (uint8_t)((x + 1) % 16);
        transitions[1][x] = (uint8_t)(15 - x);
    }
    const unsigned n[] = {321, 321, 497, 321, 735, 479, 179, 179, 179};
    for (unsigned i = 0; i < 9; ++i) {
        initial[i] = (uint8_t)i;
        streams[i] = arena + 800 * i;
        for (unsigned j = 0; j < n[i]; ++j)
            arena[800 * i + j] = (uint8_t)(((j + i) % 7) < 3);
    }
    streams[7] = streams[6];
    initial[8] = initial[7];
    memcpy(arena + 6400, streams[6], n[6]);
    test("noncommuting pairs, distinct and equal starts", 16, 2, 9, rows, initial, streams, n);
}

static void generated(unsigned S, unsigned A, unsigned H, int regular, int maximal)
{
    const unsigned special[] = {0, 1, 2, 3, 4, 15, 16, 17, 31, 63, 64, 65, 127, 128, 129, 257};
    for (unsigned a = 0; a < A; ++a)
        for (unsigned x = 0; x < S; ++x) {
            unsigned v = regular ? x + a + 1 : (x / (1 + a % 3) + a * 5 + 2) ^ (x % 7);
            transitions[a][x] = (uint8_t)(v % S);
        }
    unsigned pos = 1;
    for (unsigned i = 0; i < H; ++i) {
        initial[i] = (uint8_t)((i + 3) % S);
        streams[i] = arena + pos;
        unsigned n = maximal ? 65536 : i < 16 ? special[i] : 16 + (i * 73) % 1201;
        lengths[i] = n;
        for (unsigned j = 0; j < n; ++j)
            arena[pos++] = (uint8_t)(((j * 37u + i) ^ (j >> 2)) % A);
    }
    test(regular ? "rotations" : "mixed maps", S, A, H, rows, initial, streams, lengths);
}

int main(void)
{
    for (unsigned a = 0; a < 256; ++a) rows[a] = transitions[a];
    test("empty batch", 1, 1, 0, rows, initial, streams, lengths);
    uint8_t aliases[128];
    const uint8_t *same[128];
    for (unsigned i = 0; i < 128; ++i) {
        aliases[i] = (uint8_t)((i + 1) % 128);
        same[i] = aliases;
    }
    test("empty histories", 128, 128, 128, same, aliases, same, lengths);
    for (unsigned i = 0; i < 128; ++i) lengths[i] = i + 1;
    test("aliased inputs", 128, 128, 128, same, aliases, same, lengths);
    exhaustive();
    certificates();
    noncommuting();
    generated(1, 256, 128, 0, 0);
    generated(256, 256, 4, 1, 1);
    generated(63, 16, 4, 1, 1);
    generated(256, 1, 128, 1, 0);
    generated(33, 5, 128, 1, 0);
    generated(127, 17, 128, 1, 0);
    generated(16, 16, 128, 0, 0);
    generated(256, 256, 128, 0, 0);
    for (unsigned h = 1; h <= 23; ++h)
        generated(2 + h * 7, 1 + h, h, h % 2, 0);
    printf("%u batches, %u histories, %lu reference transitions, %u failures\n",
           batches, histories, steps, failures);
    return failures != 0;
}
