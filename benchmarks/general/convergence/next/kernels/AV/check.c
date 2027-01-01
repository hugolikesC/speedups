#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned batches;
static uint32_t histories, visits;

static int compare(unsigned S, unsigned A, const uint8_t *const t[],
                   unsigned H, const uint8_t start[], const uint8_t *const p[],
                   const unsigned len[])
{
    uint8_t expected[128], output[130];
    uint32_t total = 0;
    ++batches;
    for (unsigned i = 0; i < 130; ++i) output[i] = 165;
    for (unsigned i = 0; i < H; ++i) {
        uint8_t x = start[i];
        total += len[i];
        if (x >= S || len[i] > 65536 || total > 262144) return 0;
        for (unsigned j = 0; j < len[i]; ++j) {
            unsigned symbol = p[i][j];
            if (symbol >= A) return 0;
            x = t[symbol][x];
            if (x >= S) return 0;
        }
        expected[i] = x;
        output[1 + i] = (uint8_t)(255 - x);
    }
    kernel(S, A, t, H, start, p, len, output + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = (i && i <= H) ? expected[i - 1] : 165;
        if (output[i] != want) {
            printf("Batch %u, buffer index %u, expected %u, observed %u\n",
                   batches, i, want, (unsigned)output[i]);
            return 0;
        }
    }
    histories += H;
    visits += total;
    return 1;
}

static int small(void)
{
    uint8_t rows[2][3], words[96][4], start[96], longword[129];
    const uint8_t *t[2] = {rows[0], rows[1]}, *p[96];
    unsigned len[96], h = 0;
    for (unsigned x = 0; x < 3; ++x) {
        for (unsigned n = 0; n <= 4; ++n) {
            for (unsigned w = 0; w < (1u << n); ++w) {
                for (unsigned j = 0; j < n; ++j) words[h][j] = (w >> j) & 1;
                p[h] = words[h];
                start[h] = (uint8_t)x;
                len[h++] = n;
            }
        }
        p[h] = longword;
        start[h] = (uint8_t)x;
        len[h++] = 129;
    }
    for (unsigned i = 0; i < 129; ++i) longword[i] = (i * 7 % 13) & 1;
    /* Every pair of maps on three states, including all constant rows. */
    for (unsigned code = 0; code < 729; ++code) {
        unsigned rest = code;
        for (unsigned i = 0; i < 6; ++i) {
            rows[i / 3][i % 3] = rest % 3;
            rest /= 3;
        }
        if (!compare(3, 2, t, h, start, p, len)) return 0;
    }
    return 1;
}

static int focused(void)
{
    uint8_t a[] = {0, 2, 0, 2}, b[] = {1, 2, 1, 3};
    uint8_t c[] = {1, 2, 3, 0}, reset[] = {2, 2, 2, 2};
    const uint8_t *t[] = {a, b, c, reset};
    uint8_t words[16][545], start[16];
    const uint8_t *p[16];
    unsigned len[] = {0, 1, 15, 16, 17, 31, 32, 127, 128, 129, 255,
                      510, 511, 512, 513, 545};
    for (unsigned i = 0; i < 16; ++i) {
        start[i] = i % 4;
        p[i] = words[i] + 545 - len[i];
        if (!len[i]) p[i] = a;
        for (unsigned j = 0; j < 545; ++j) words[i][j] = 2;
        unsigned span = len[i] < 512 ? len[i] / 4 : 128;
        if (span) words[i][545 - span] = 3;
    }
    if (!compare(4, 4, t, 16, start, p, len)) return 0;
    for (unsigned i = 0; i < 16; ++i) {
        for (unsigned j = 0; j < 545; ++j) words[i][j] = 2;
        if (i % 4 == 0) words[i][544] = 3;
        if (i % 4 == 1) {
            unsigned span = len[i] < 512 ? len[i] / 4 : 128;
            words[i][544 - span] = 3;
        }
        if (i % 4 == 2) {
            words[i][543] = 0;
            words[i][544] = 1;
        }
    }
    if (!compare(4, 4, t, 16, start, p, len)) return 0;

    /* A decreasing map followed by a saturating run and another reversal. */
    uint8_t up[17], flip[17], path[512];
    const uint8_t *ordered[] = {up, flip};
    for (unsigned i = 0; i < 17; ++i) {
        up[i] = i == 16 ? 16 : i + 1;
        flip[i] = 16 - i;
    }
    for (unsigned j = 0; j < 512; ++j) path[j] = (j < 481 || j == 511);
    for (unsigned i = 0; i < 16; ++i) {
        p[i] = path;
        len[i] = 512;
        start[i] = i;
    }
    return compare(17, 2, ordered, 16, start, p, len);
}

static uint32_t next_word(uint32_t *state)
{
    *state = *state * UINT32_C(1664525) + UINT32_C(1013904223);
    return *state >> 8;
}

static int broad(void)
{
    static uint8_t rows[256][256], data[65536];
    const uint8_t *t[256], *p[128];
    uint8_t start[128];
    unsigned len[128];
    uint32_t seq = 1;
    for (unsigned a = 0; a < 256; ++a) t[a] = rows[a];
    for (unsigned i = 0; i < 128; ++i) {
        start[i] = 0;
        len[i] = 0;
        p[i] = data;
    }
    if (!compare(2, 1, t, 0, start, p, len)) return 0;
    if (!compare(2, 1, t, 128, start, p, len)) return 0;
    for (unsigned j = 0; j < 65536; ++j) data[j] = (uint8_t)next_word(&seq);
    for (unsigned i = 0; i < 4; ++i) len[i] = 65536;
    if (!compare(1, 256, t, 4, start, p, len)) return 0;
    for (unsigned a = 0; a < 256; ++a)
        for (unsigned x = 0; x < 256; ++x) rows[a][x] = (uint8_t)(a + x);
    for (unsigned i = 0; i < 4; ++i) start[i] = 85 * i;
    if (!compare(256, 256, t, 4, start, p, len)) return 0;

    /* Start bytes, event rows and transition rows can deliberately alias. */
    for (unsigned i = 0; i < 128; ++i) {
        p[i] = t[i % 7];
        len[i] = 256 - i;
    }
    if (!compare(256, 256, t, 128, t[0], p, len)) return 0;

    /* The two extreme states collapse, but every interior state survives.
       Include lengths that cannot afford even one full image pass. */
    for (unsigned j = 0; j < 65536; ++j) data[j] = 0;
    rows[0][255] = 0;
    for (unsigned i = 0; i < 5; ++i) {
        p[i] = data;
        start[i] = 254 - i;
        len[i] = 128u << (2 * i);
    }
    if (!compare(256, 1, t, 5, start, p, len)) return 0;
    /* Now the midpoint also agrees. Only the full image catches this. */
    rows[0][128] = 0;
    if (!compare(256, 1, t, 5, start, p, len)) return 0;

    /* The largest permitted pair cache, either side of its setup
       threshold, and one extra state making the cache too large. */
    for (unsigned j = 0; j < 24577; ++j) data[j] = (uint8_t)((j * 7 + 9) % 16);
    data[0] = data[1] = 15;
    for (unsigned i = 0; i < 7; ++i) {
        p[i] = data;
        start[i] = 31;
        len[i] = i < 4 ? 24500 + i : 98 + i;
    }
    for (unsigned s = 32; s <= 33; ++s) {
        for (unsigned a = 0; a < 16; ++a)
            for (unsigned x = 0; x < s; ++x) rows[a][x] = (x + a + 1) % s;
        for (unsigned total = 98303; total <= 98305; ++total) {
            len[0] = total - (24501 + 24502 + 24503 + 102 + 103 + 104);
            if (!compare(s, 16, t, 7, start, p, len)) return 0;
        }
    }

    /* Unequal lengths, overlapping unaligned streams, small and large
       alphabets, bijections, many-to-one transitions and fresh tables. */
    const unsigned sizes[] = {2, 3, 5, 8, 17, 32, 64, 129, 255, 256};
    const unsigned alphabets[] = {1, 2, 4, 8, 11, 16, 31, 127, 256};
    for (unsigned pass = 0; pass < 54; ++pass) {
        unsigned S = sizes[pass % 10], A = alphabets[pass % 9];
        unsigned H = 1 + next_word(&seq) % 64;
        for (unsigned a = 0; a < A; ++a) {
            for (unsigned x = 0; x < S; ++x) {
                unsigned v = pass % 4 ? next_word(&seq) : x + a + 1;
                rows[a][x] = (uint8_t)(v % S);
            }
        }
        for (unsigned j = 0; j < 4096; ++j) data[j] = next_word(&seq) % A;
        for (unsigned i = 0; i < H; ++i) {
            p[i] = data + next_word(&seq) % 2048;
            len[i] = next_word(&seq) % 2049;
            start[i] = next_word(&seq) % S;
        }
        if (!compare(S, A, t, H, start, p, len)) return 0;
    }
    return 1;
}

int main(void)
{
    if (!small() || !focused() || !broad()) {
        printf("FAILED batch %u\n", batches);
        return 1;
    }
    printf("PASS %u batches, %lu histories, %lu reference events\n",
           batches, (unsigned long)histories, (unsigned long)visits);
    return 0;
}
