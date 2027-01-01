#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

struct totals {
    unsigned long batches, histories, transitions;
};

static int compare(struct totals *t, unsigned s, unsigned a, const uint8_t *const rows[],
                   unsigned h, const uint8_t start[], const uint8_t *const words[],
                   const unsigned lengths[])
{
    uint8_t answer[130], want[128];
    unsigned long count = 0;
    if (!s || s > 256 || !a || a > 256 || h > 128) return 0;
    for (unsigned i = 0; i < h; ++i) {
        if (lengths[i] > 65536 || start[i] >= s) return 0;
        count += lengths[i];
        unsigned state = start[i];
        for (unsigned j = 0; j < lengths[i]; ++j) {
            unsigned event = words[i][j];
            if (event >= a) return 0;
            state = rows[event][state];
            if (state >= s) return 0;
        }
        want[i] = state;
    }
    if (count > 262144) return 0;
    memset(answer, 173, sizeof answer);
    kernel(s, a, rows, h, start, words, lengths, answer + 1);
    for (unsigned i = 0; i < sizeof answer; ++i) {
        unsigned expected = i && i <= h ? want[i - 1] : 173;
        if (answer[i] != expected) {
            printf("batch %lu output slot %u got %u expected %u\n",
                   t->batches, i, (unsigned)answer[i], expected);
            return 0;
        }
    }
    ++t->batches;
    t->histories += h;
    t->transitions += count;
    return 1;
}

static int exhaustive(struct totals *t)
{
    uint8_t data[3][3] = {{0}, {0}, {0, 1, 2}};
    const uint8_t *table[3] = {data[0], data[1], data[2]};
    uint8_t tails[16][64], start[48];
    const uint8_t *words[48];
    unsigned lengths[48];
    memset(tails, 2, sizeof tails);
    for (unsigned i = 0; i < 16; ++i) {
        for (unsigned j = 0; j < 4; ++j) tails[i][60 + j] = (i >> j) & 1u;
        for (unsigned x = 0; x < 3; ++x) {
            unsigned k = 3 * i + x;
            start[k] = x;
            words[k] = tails[i];
            lengths[k] = 64;
        }
    }
    /* Every pair of ternary transition functions, every four-event
       binary tail, and all inputs to the tail, using an identity prefix. */
    for (unsigned code = 0; code < 729; ++code) {
        unsigned v = code;
        for (unsigned i = 0; i < 6; ++i) {
            data[i / 3][i % 3] = v % 3;
            v /= 3;
        }
        if (!compare(t, 3, 3, table, 48, start, words, lengths)) return 0;
    }
    return 1;
}

static int mixtures(struct totals *t)
{
    const uint8_t identity[4] = {0, 1, 2, 3}, up[4] = {1, 2, 3, 3};
    const uint8_t reverse[4] = {3, 2, 1, 0}, irregular[4] = {0, 3, 1, 3};
    const uint8_t close[4] = {0, 0, 0, 3}, reset[4] = {2, 2, 2, 2};
    const uint8_t *rows[] = {identity, up, reverse, irregular, close, reset, up};
    const uint8_t endings[][4] = {
        {1,3,2,4}, {0,3,2,4}, {1,3,2,0}, {2,1,1,1},
        {3,2,5,6}, {1,1,1,0}, {4,4,1,3}, {3,0,3,4}
    };
    uint8_t data[128][64] = {{0}}, start[128];
    const uint8_t *words[128];
    unsigned lengths[128];
    for (unsigned i = 0; i < 128; ++i) {
        start[i] = i % 4;
        words[i] = data[i];
        lengths[i] = 64;
        memcpy(data[i] + 60, endings[(i / 4) % 8], 4);
    }
    if (!compare(t, 4, 7, rows, 128, start, words, lengths)) return 0;
    /* All input byte sources are allowed to overlap one another. */
    for (unsigned i = 0; i < 4; ++i) {
        words[i] = rows[i];
        lengths[i] = i;
    }
    if (!compare(t, 4, 7, rows, 4, identity, words, lengths)) return 0;
    return compare(t, 4, 7, rows, 0, identity, words, lengths);
}

static int boundaries(struct totals *t)
{
    static const uint8_t longest[65536] = {255, 1, 2, 3, [61440] = 1};
    const unsigned sizes[] = {0,1,2,14,15,16,17,31,32,33,63,64,65,127,128,143,144,
                              145,255,256,511,512,575,576,577,1023,1024,2047,2048};
    const uint8_t *rows[256], *words[128];
    uint8_t data[256][256], stream[2304], start[128];
    unsigned lengths[128];
    for (unsigned a = 0; a < 256; ++a) {
        rows[a] = data[a];
        for (unsigned i = 0; i < 256; ++i) data[a][i] = (i + a + 1) % 256;
    }
    for (unsigned j = 0; j < sizeof stream; ++j)
        stream[j] = (j * 73u + (j / 5) * 31u) % 256;
    for (unsigned i = 0; i < 128; ++i) {
        start[i] = 255 - i;
        words[i] = stream + (i * 67u % 256);
        lengths[i] = sizes[i % (sizeof sizes / sizeof sizes[0])];
    }
    if (!compare(t, 256, 256, rows, 128, start, words, lengths)) return 0;
    /* Non-power-of-two state counts, including truncated reversals, low
       rank irregular rows, occasional resets and distinct overlapping tails. */
    const unsigned domains[] = {5, 17, 31, 65, 127, 255};
    for (unsigned d = 0; d < sizeof domains / sizeof domains[0]; ++d) {
        unsigned s = domains[d];
        for (unsigned a = 0; a < 256; ++a) {
            for (unsigned x = 0; x < s; ++x) {
                unsigned z;
                if (a % 43 == 0) z = a % s;
                else if (a % 5 == 0) z = (3 * x + a) % 5;
                else if (a % 3 == 0) z = (s - 1 - x) / 2;
                else if (a % 2 == 0) z = (x + a) % s;
                else z = (x + a % s) / 2;
                data[a][x] = z;
            }
        }
        for (unsigned i = 0; i < 128; ++i) start[i] = (17 * i + 3) % s;
        if (!compare(t, s, 256, rows, 128, start, words, lengths)) return 0;
    }
    for (unsigned a = 0; a < 256; ++a)
        for (unsigned x = 0; x < 256; ++x) data[a][x] = (x + a + 1) % 256;
    for (unsigned i = 0; i < 4; ++i) {
        words[i] = longest;
        lengths[i] = 65536;
    }
    if (!compare(t, 256, 256, rows, 4, start, words, lengths)) return 0;
    /* Equal endpoints can hide many distinct interior outcomes. */
    data[0][0] = 0;
    data[0][255] = 0;
    for (unsigned i = 1; i < 255; ++i) data[0][i] = i;
    if (!compare(t, 256, 256, rows, 4, start, words, lengths)) return 0;
    for (unsigned i = 0; i < 256; ++i) data[0][i] = i < 255 ? i + 1 : 255;
    if (!compare(t, 256, 256, rows, 4, start, words, lengths)) return 0;
    memset(start, 0, sizeof start);
    for (unsigned i = 0; i < 256; ++i) rows[i] = start;
    if (!compare(t, 1, 256, rows, 4, start, words, lengths)) return 0;
    /* Distinct surviving values despite colliding endpoints, across
       thousands of marking rounds and repeated whole histories. */
    const uint8_t separate[3] = {0, 1, 0};
    for (unsigned i = 0; i < 256; ++i) rows[i] = separate;
    start[0] = start[3] = 1;
    if (!compare(t, 3, 256, rows, 4, start, words, lengths)) return 0;
    /* The sole late reset lies exactly at the largest probe's left edge.
       The second history is shorter than the proof, and the fourth differs
       from the certified suffix only at the first byte. */
    for (unsigned i = 0; i < 256; ++i) data[0][i] = (i + 1) % 256;
    memset(data[1], 213, 256);
    for (unsigned i = 0; i < 256; ++i) rows[i] = data[i];
    lengths[1] = 48;
    words[1] = longest + 65536 - 48;
    lengths[3] = 4096;
    words[3] = longest + 4;
    if (!compare(t, 256, 256, rows, 4, start, words, lengths)) return 0;
    const uint8_t toggle[2] = {1, 0};
    rows[0] = toggle;
    for (unsigned i = 0; i < 128; ++i) {
        words[i] = longest + 4;
        lengths[i] = i;
        start[i] = i % 2;
    }
    return compare(t, 2, 1, rows, 128, start, words, lengths);
}

int main(void)
{
    struct totals t = {0, 0, 0};
    if (!exhaustive(&t) || !mixtures(&t) || !boundaries(&t)) {
        puts("FAIL");
        return 1;
    }
    printf("PASS %lu batches, %lu histories, %lu reference transitions\n",
           t.batches, t.histories, t.transitions);
    return 0;
}
