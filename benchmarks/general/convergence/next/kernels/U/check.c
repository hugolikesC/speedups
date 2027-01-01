#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned cases;

static int verify(unsigned s, unsigned a, const uint8_t *const t[],
                  unsigned h, const uint8_t start[], const uint8_t *const p[],
                  const unsigned n[])
{
    uint8_t want[128], buffer[130];
    uint32_t sum = 0;
    ++cases;
    for (unsigned i = 0; i < 130; ++i) buffer[i] = 173;
    for (unsigned i = 0; i < h; ++i) {
        sum += n[i];
        if (n[i] > 65536 || sum > 262144 || start[i] >= s) return 0;
        uint8_t x = start[i];
        for (unsigned j = 0; j < n[i]; ++j) {
            if (p[i][j] >= a) return 0;
            x = t[p[i][j]][x];
            if (x >= s) return 0;
        }
        want[i] = x;
        buffer[i+1] = (uint8_t)(x ^ 255u);
    }
    kernel(s, a, t, h, start, p, n, buffer+1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned expected = i && i <= h ? want[i-1] : 173;
        if (expected != buffer[i]) {
            printf("Mismatch in job %u buffer index %u got %u expected %u\n",
                   cases, i, (unsigned)buffer[i], expected);
            return 0;
        }
    }
    return 1;
}

static int alias_cases(void)
{
    const uint8_t r[] = {3, 1, 0, 2}, q[] = {2, 1, 3, 1};
    const uint8_t *t[] = {r, q, r, q};
    const unsigned n[] = {4, 1, 3, 0};
    const uint8_t *p[] = {q, q+3, r+1, q};
    if (!verify(4, 4, t, 0, r, p, n)) return 0;
    if (!verify(4, 4, t, 4, r, t, n)) return 0;
    if (!verify(4, 4, t, 4, q, p, n)) return 0;
    const unsigned empty[4] = {0, 0, 0, 0};
    if (!verify(4, 4, t, 4, q, p, empty)) return 0;
    const uint8_t zero[] = {0};
    const uint8_t *u[] = {zero};
    const unsigned one[] = {1};
    return verify(1, 1, u, 1, zero, u, one);
}

/* Every pair of maps, every four-letter binary suffix and every start.
   A second batch puts the suffix behind a longer varying prefix. */
static int exhaustive(unsigned s)
{
    uint8_t rows[2][3], words[16][67], start[48];
    const uint8_t *t[] = {rows[0], rows[1]}, *p[48];
    unsigned n[48], count = 1;
    for (unsigned j = 0; j < 2*s; ++j) count *= s;
    for (unsigned w = 0; w < 16; ++w) {
        for (unsigned j = 0; j < 63; ++j)
            words[w][j] = (uint8_t)(((j + w) / 3) % 2);
        for (unsigned j = 0; j < 4; ++j)
            words[w][63+j] = (uint8_t)((w >> j) & 1u);
    }
    for (unsigned code = 0; code < count; ++code) {
        unsigned digits = code;
        for (unsigned e = 0; e < 2; ++e)
            for (unsigned x = 0; x < s; ++x) {
                rows[e][x] = (uint8_t)(digits % s);
                digits /= s;
            }
        for (unsigned offset = 0; offset <= 63; offset += 63) {
            for (unsigned i = 0; i < 16*s; ++i) {
                start[i] = (uint8_t)(i % s);
                p[i] = words[i/s] + offset;
                n[i] = 67 - offset;
            }
            if (!verify(s, 2, t, 16*s, start, p, n)) return 0;
        }
    }
    return 1;
}

static int boundaries(void)
{
    static uint8_t word[65536];
    const uint8_t *p[] = {word, word, word, word};
    const unsigned n[] = {65536, 65536, 65536, 65536};
    const uint8_t trap[] = {0, 1, 0};
    const uint8_t *t[] = {trap};
    const uint8_t starts[] = {0, 1, 2, 1};
    /* Endpoint equality hides a distinct interior fixed point. */
    if (!verify(3, 1, t, 4, starts, p, n)) return 0;
    const uint8_t ramp[] = {1, 2, 3, 4, 4};
    const unsigned tiny[] = {63, 64, 65, 66};
    t[0] = ramp;
    if (!verify(5, 1, t, 4, starts, p, tiny)) return 0;
    const uint8_t chain[] = {0, 2, 0, 1, 3, 4, 5, 6, 7, 8, 9};
    const unsigned cuts[] = {255, 256, 512, 1024};
    const uint8_t x[] = {10, 8, 9, 10};
    t[0] = chain;
    if (!verify(11, 1, t, 4, x, p, cuts)) return 0;
    uint8_t up[256];
    for (unsigned i = 0; i < 255; ++i) up[i] = (uint8_t)(i+1);
    up[255] = 255;
    t[0] = up;
    return verify(256, 1, t, 4, x, p, n);
}

static int batches(unsigned s, unsigned a, unsigned mode, unsigned h)
{
    static uint8_t storage[65537], text[262145];
    uint8_t start[128];
    unsigned length[128];
    const uint8_t *t[256], *p[128];
    for (unsigned e = 0; e < a; ++e) {
        uint8_t *row = storage + 1 + s*e;
        for (unsigned x = 0; x < s; ++x) {
            unsigned v = (x + e + 1) % s;
            if (mode == 1) v = (x*x + 17*e + 7*x) % s;
            if (mode == 2) v = e % 2 ? s-1-x : (x+1 < s ? x+1 : x);
            if (mode == 3) v = e == 0 ? s-1 : (x*x + e) % s;
            row[x] = (uint8_t)v;
        }
        t[e] = row;
    }
    const unsigned lengths[] = {0, 1, 2, 3, 5, 63, 64, 65, 127, 255, 256,
                                257, 511, 1023, 1024, 1025, 2049, 4096, 8191};
    uint32_t pos = 1;
    for (unsigned i = 0; i < h; ++i) {
        unsigned n = h == 4 ? 65536 : lengths[i % (sizeof lengths / sizeof *lengths)];
        if (pos + n > sizeof text) return 0;
        start[i] = (uint8_t)(s-1 - i % s);
        p[i] = text + pos;
        length[i] = n;
        for (unsigned j = 0; j < n; ++j)
            text[pos++] = (uint8_t)((j*41u + i*17u + j/7) % a);
    }
    return verify(s, a, t, h, start, p, length);
}

int main(void)
{
    if (!alias_cases() || !exhaustive(2) || !exhaustive(3) || !boundaries()
        || !batches(256, 256, 0, 4) || !batches(1, 256, 0, 128)
        || !batches(32, 16, 0, 128) || !batches(33, 16, 0, 128)
        || !batches(19, 17, 0, 128) || !batches(51, 5, 1, 128)
        || !batches(103, 8, 2, 128) || !batches(256, 7, 3, 128)) {
        printf("Failed through job %u\n", cases);
        return 1;
    }
    printf("PASS %u jobs including guarded outputs\n", cases);
    return 0;
}
