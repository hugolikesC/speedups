#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned checks, answers;

static int verify(unsigned S, unsigned A, const uint8_t *const table[],
                  unsigned H, const uint8_t start[], const uint8_t *const ev[],
                  const unsigned len[])
{
    uint8_t expected[128], out[130];
    uint32_t work = 0;
    ++checks;
    memset(out, 197, sizeof out);
    for (unsigned i = 0; i < H; ++i) {
        uint8_t x = start[i];
        work += len[i];
        if (x >= S || len[i] > 65536u || work > 262144u) return 0;
        for (unsigned j = 0; j < len[i]; ++j) {
            if (ev[i][j] >= A) return 0;
            x = table[ev[i][j]][x];
            if (x >= S) return 0;
        }
        expected[i] = x;
        out[i + 1] = (uint8_t)(255 - x);
    }
    kernel(S, A, table, H, start, ev, len, out + 1);
    for (unsigned i = 0; i < sizeof out; ++i) {
        unsigned want = (i && i <= H) ? expected[i - 1] : 197;
        if (out[i] != want) {
            printf("case %u S=%u A=%u H=%u buffer index=%u got=%u want=%u\n",
                   checks, S, A, H, i, (unsigned)out[i], want);
            return 0;
        }
    }
    answers += H;
    return 1;
}

/* Every pair of transitions on three states and every binary input of
   length zero to four from each start. */
static int exhaustive(void)
{
    uint8_t a[3], b[3], word[93][4], start[93];
    const uint8_t *table[] = {a, b}, *events[93];
    unsigned len[93], h = 0;
    for (unsigned n = 0; n <= 4; ++n)
        for (unsigned w = 0; w < (1u << n); ++w)
            for (unsigned x = 0; x < 3; ++x) {
                start[h] = (uint8_t)x;
                for (unsigned j = 0; j < n; ++j)
                    word[h][j] = (uint8_t)((w >> j) & 1u);
                events[h] = word[h];
                len[h++] = n;
            }
    for (unsigned code = 0; code < 729; ++code) {
        unsigned v = code;
        for (unsigned j = 0; j < 3; ++j) {
            a[j] = (uint8_t)(v % 3); v /= 3;
            b[j] = (uint8_t)(v % 3); v /= 3;
        }
        if (!verify(3, 2, table, h, start, events, len)) return 0;
    }
    return 1;
}

static int tails(void)
{
    const uint8_t a[] = {0, 1, 2, 0}, b[] = {0, 2, 0, 2};
    const uint8_t c[] = {2, 3, 2, 3}, d[] = {1, 1, 1, 1};
    const uint8_t *t[] = {a, b, c, d};
    uint8_t p[384] = {0}, q[385] = {0}, r[386] = {0};
    p[382] = 1; p[383] = 2; /* two nonconstant maps give a constant */
    r[385] = 3;
    const uint8_t *ev[] = {q, p, q, r, q, q + 1, p + 1, r + 322};
    const uint8_t states[] = {1, 0, 2, 3, 0, 3, 3, 3};
    const unsigned n[] = {385, 384, 385, 386, 385, 384, 383, 64};
    if (!verify(4, 4, t, 8, states, ev, n)) return 0;

    /* The two probe states can coincide before their final value changes. */
    const uint8_t reset[] = {0, 0}, flip[] = {1, 0};
    const uint8_t *two[] = {reset, flip};
    uint8_t sequence[80];
    memset(sequence, 1, sizeof sequence);
    sequence[72] = 0;
    const uint8_t *streams[] = {sequence, sequence + 1, sequence};
    const unsigned counts[] = {80, 79, 73};
    const uint8_t initial[] = {0, 1, 0};
    return verify(2, 2, two, 3, initial, streams, counts);
}

/* A long permutation history admits four-event setup. Present every word
   separately, so a neighboring block cannot erase a decoding error. */
static int packed(void)
{
    static const uint8_t zeros[55000] = {0};
    uint8_t transition[5][11], words[127][4], start[128];
    const uint8_t *t[5], *events[128];
    unsigned len[128];
    for (unsigned A = 2; A <= 5; ++A) {
        for (unsigned i = 0; i < A; ++i) {
            t[i] = transition[i];
            for (unsigned j = 0; j < 11; ++j)
                transition[i][j] = (uint8_t)((A * j + i) % 11);
        }
        unsigned total = A * A * A * A;
        events[0] = zeros;
        len[0] = 8 * total * 11;
        start[0] = 1;
        for (unsigned first = 0; first < total; first += 127) {
            unsigned h = 1;
            for (unsigned w = first; w < total && h <= 127; ++w) {
                unsigned code = w;
                for (unsigned j = 4; j > 0; --j) {
                    words[h - 1][j - 1] = (uint8_t)(code % A);
                    code /= A;
                }
                events[h] = words[h - 1];
                len[h] = 4;
                start[h++] = (uint8_t)(w % 11);
            }
            if (!verify(11, A, t, h, start, events, len)) return 0;
        }
    }
    return 1;
}

static int aliasing(void)
{
    const uint8_t a[] = {2, 0, 3, 1}, b[] = {0, 2, 1, 3};
    const uint8_t *refs[] = {a, b, b, a};
    const unsigned lengths[] = {4, 3, 0, 4};
    if (!verify(4, 4, refs, 0, a, refs, lengths)) return 0;
    if (!verify(4, 4, refs, 4, a, refs, lengths)) return 0;
    const uint8_t single[] = {0};
    const uint8_t *stream[] = {single};
    const unsigned length[] = {1};
    if (!verify(4, 4, refs, 1, single, stream, length)) return 0;
    const unsigned zero[] = {0, 0, 0, 0};
    return verify(4, 4, refs, 4, a, refs, zero);
}

/* Permutations keep histories unresolved during the suffix probe.
   The optional second family mixes many-to-one rows and long cycles. */
static int batch(unsigned S, unsigned A, unsigned H, unsigned n, int mixed)
{
    static uint8_t transitions[256][256], storage[262144];
    const uint8_t *t[256], *ev[128];
    unsigned len[128];
    uint8_t start[128];
    for (unsigned a = 0; a < A; ++a) {
        t[a] = transitions[a];
        for (unsigned x = 0; x < S; ++x) {
            unsigned y = (a & 1u) ? S - x - 1 : x;
            if (mixed && a % 3 == 0) y = y / 2;
            transitions[a][x] = (uint8_t)((y + a * 13 + 1) % S);
        }
    }
    uint32_t offset = 0;
    for (unsigned i = 0; i < H; ++i) {
        start[i] = (uint8_t)((i * 19 + S - 1) % S);
        len[i] = n ? n : (i % 7 < 4 ? i % 7 : (97 * i + 13) % 2027);
        ev[i] = storage + offset;
        if (offset + len[i] > sizeof storage) return 0;
        for (unsigned j = 0; j < len[i]; ++j) {
            unsigned symbol = j + (j >> 3) + (j >> 7) + i * 29;
            if (A == 4) symbol = (j >> (2 * (j % 4) + 2)) + i;
            storage[offset++] = (uint8_t)(symbol % A);
        }
    }
    return verify(S, A, t, H, start, ev, len);
}

int main(void)
{
    if (!aliasing() || !exhaustive() || !tails() || !packed()) return 1;
    const unsigned sizes[][4] = {
        {1, 256, 128, 0}, {256, 1, 1, 4351}, {256, 1, 1, 4352},
        {256, 1, 1, 65536}, {251, 1, 2, 65536}, {7, 2, 1, 111}, {7, 2, 1, 112},
        {7, 2, 1, 113}, {7, 2, 1, 895}, {7, 2, 1, 896}, {7, 2, 1, 897},
        {8, 5, 1, 39999}, {8, 5, 1, 40000}, {8, 5, 1, 40003},
        {13, 4, 2, 13313}, {13, 4, 3, 8877}, {17, 3, 128, 0},
        {16, 11, 128, 0}, {256, 256, 128, 0}, {256, 256, 4, 65536},
        {256, 16, 4, 65536}, {128, 4, 4, 65536}, {32, 8, 4, 65535}
    };
    for (unsigned i = 0; i < sizeof sizes / sizeof sizes[0]; ++i)
        if (!batch(sizes[i][0], sizes[i][1], sizes[i][2], sizes[i][3], 0))
            return 1;
    for (unsigned i = 2; i <= 12; ++i)
        if (!batch(i * i + 1, i, 13, 513 + i, 1)) return 1;
    printf("ok: %u batches and %u ordered results\n", checks, answers);
    return 0;
}
