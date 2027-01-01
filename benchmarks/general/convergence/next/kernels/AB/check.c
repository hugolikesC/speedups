/* Deterministic checks against complete scalar execution. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned calls, histories;
static uint32_t steps;

static int check(unsigned S, unsigned A, const uint8_t *const rows[], unsigned H,
                 const uint8_t starts[], const uint8_t *const events[],
                 const unsigned lengths[]) {
    uint8_t out[130], want[130];
    uint32_t sum = 0;
    memset(want, 0xa7, sizeof want);
    memset(out, 0xa7, sizeof out);
    if (!S || S > 256 || !A || A > 256 || H > 128) return 0;
    for (unsigned a = 0; a < A; ++a)
        for (unsigned s = 0; s < S; ++s)
            if (rows[a][s] >= S) return 0;
    for (unsigned i = 0; i < H; ++i) {
        uint8_t x = starts[i];
        if (x >= S || lengths[i] > 65536) return 0;
        sum += lengths[i];
        if (sum > 262144) return 0;
        for (unsigned j = 0; j < lengths[i]; ++j) {
            unsigned a = events[i][j];
            if (a >= A) return 0;
            x = rows[a][x];
        }
        want[i + 1] = x;
        out[i + 1] = (uint8_t)(x ^ 255u);
    }
    kernel(S, A, rows, H, starts, events, lengths, out + 1);
    ++calls;
    histories += H;
    steps += sum;
    for (unsigned i = 0; i < sizeof out; ++i) {
        if (out[i] != want[i]) {
            fprintf(stderr, "call %u, guarded byte %u: expected %u, got %u\n",
                    calls, i, (unsigned)want[i], (unsigned)out[i]);
            return 0;
        }
    }
    return 1;
}

static int small(void) {
    uint8_t a[3], b[3];
    const uint8_t *rows[] = {a, b};
    uint8_t bits[128][7], x[128];
    const uint8_t *p[128];
    unsigned n[128];
    for (unsigned i = 0; i < 128; ++i) {
        x[i] = (uint8_t)(i % 2);
        n[i] = 7;
        p[i] = bits[i];
        for (unsigned j = 0; j < 7; ++j) bits[i][j] = (uint8_t)((i >> j) & 1);
    }
    for (unsigned code = 0; code < 16; ++code) {
        a[0] = code & 1;
        a[1] = (code >> 1) & 1;
        b[0] = (code >> 2) & 1;
        b[1] = (code >> 3) & 1;
        if (!check(2, 2, rows, 128, x, p, n)) return 0;
    }

    /* All pairs of maps on three states. Repeated pointers and uneven ends. */
    uint8_t word[269];
    for (unsigned i = 0; i < sizeof word; ++i)
        word[i] = (uint8_t)(((i * i + 3 * i) % 17) < 8);
    for (unsigned i = 0; i < 9; ++i) {
        x[i] = (uint8_t)(i % 3);
        n[i] = 269 - 65 * (i / 3);
        p[i] = word + sizeof word - n[i];
    }
    for (unsigned u = 0; u < 27; ++u) {
        a[0] = u % 3; a[1] = u / 3 % 3; a[2] = u / 9;
        for (unsigned v = 0; v < 27; ++v) {
            b[0] = v % 3; b[1] = v / 3 % 3; b[2] = v / 9;
            if (!check(3, 2, rows, 9, x, p, n)) return 0;
        }
    }
    return 1;
}

static int boundaries(void) {
    static uint8_t buf[65536], data[256][256];
    const uint8_t *rows[256], *p[128];
    uint8_t x[128];
    unsigned n[128];
    for (unsigned i = 0; i < 256; ++i) rows[i] = data[i];
    for (unsigned i = 0; i < 128; ++i) {
        x[i] = 0;
        n[i] = i < 4 ? 65536 : 0;
        p[i] = buf;
    }
    if (!check(1, 256, rows, 0, x, p, n)) return 0;
    if (!check(1, 256, rows, 128, x, p, n)) return 0;

    for (unsigned i = 0; i < sizeof buf; ++i) buf[i] = (uint8_t)(i * 79 + i / 9);
    for (unsigned i = 0; i < 256; ++i)
        for (unsigned j = 0; j < 256; ++j)
            data[i][j] = (uint8_t)(j + 13 * i + 1);
    x[0] = 255; x[1] = 1; x[2] = 11; x[3] = 254;
    if (!check(256, 256, rows, 0, x, p, n)) return 0;
    if (!check(256, 256, rows, 128, x, p, n)) return 0;

    /* The same pointer array supplies rows and streams. Starts overlap both. */
    for (unsigned i = 0; i < 128; ++i) n[i] = i % 3 ? 256 : i;
    if (!check(256, 256, rows, 128, data[0], rows, n)) return 0;

    /* No two distinct starts meet. Probe mixed lengths and partly full lanes. */
    const unsigned lengths[] = {0, 1, 2, 7, 17, 63, 127, 128, 129, 384, 400,
                                511, 1024, 1552, 4095, 6160, 16384, 19000};
    for (unsigned i = 0; i < 18; ++i) {
        n[i] = lengths[(i * 7) % 18];
        p[i] = buf + (65536 - n[i]);
        if (!n[i]) p[i] = buf;
        x[i] = (uint8_t)(i * 53);
        if (!check(256, 256, rows, i + 1, x, p, n)) return 0;
    }
    return 1;
}

static int tails(void) {
    static uint8_t word[8192];
    uint8_t data[5][256], x[24];
    const uint8_t *rows[5], *p[24];
    unsigned n[24];
    const unsigned sizes[] = {2, 4, 5, 8, 9, 16, 31, 64, 127, 255, 256};
    for (unsigned j = 0; j < 5; ++j) rows[j] = data[j];
    for (unsigned u = 0; u < sizeof sizes / sizeof sizes[0]; ++u) {
        unsigned s = sizes[u];
        for (unsigned j = 0; j < s; ++j) {
            data[0][j] = (uint8_t)(j == s - 1 ? 0 : j);
            data[1][j] = (uint8_t)(s - 1 - j);
            data[2][j] = (uint8_t)(j ? j - 1 : 0);
            data[3][j] = (uint8_t)(j == 3 ? 0 : j / 2);
            data[4][j] = (uint8_t)(s - 1);
        }
        for (unsigned i = 0; i < 24; ++i) {
            x[i] = (uint8_t)((i * 17 + 1) % s);
            n[i] = i < 4 ? 8192 : 128 + i * 41;
            p[i] = word + sizeof word - n[i];
        }
        /* Equal endpoints with surviving interior states defeat pair-only tests. */
        memset(word, 0, sizeof word);
        if (!check(s, 1, rows, 24, x, p, n)) return 0;
        /* Nonmonotone contraction, including ranks above and below eight. */
        memset(word, 3, sizeof word);
        if (!check(s, 5, rows, 24, x, p, n)) return 0;
        /* Order reversal, then a progressively saturating suffix. */
        for (unsigned i = 0; i < sizeof word; ++i) word[i] = i % 23 == 0 ? 1 : 2;
        if (!check(s, 5, rows, 24, x, p, n)) return 0;
        memset(word, 2, sizeof word);
        if (!check(s, 5, rows, 24, x, p, n)) return 0;
        /* A reset just inside the tail followed by several noncommuting rows. */
        word[8192 - 8] = 4;
        word[8192 - 5] = 1;
        word[8192 - 3] = 3;
        if (!check(s, 5, rows, 24, x, p, n)) return 0;
        word[8191] = 4;
        if (!check(s, 5, rows, 24, x, p, n)) return 0;
    }
    return 1;
}

static int reuse(void) {
    /* One reset in the penultimate position. Equal suffixes, then near misses
       on either of the two bytes. The starts and prior events can differ. */
    const uint8_t reset[] = {1, 1, 1}, next[] = {1, 2, 0}, stay[] = {0, 1, 2};
    const uint8_t *rules[] = {reset, next, stay};
    uint8_t a[255], b[128], c[128], d[128];
    memset(a, 1, sizeof a); memset(b, 2, sizeof b);
    memset(c, 2, sizeof c); memset(d, 2, sizeof d);
    a[253] = b[126] = d[126] = 0;
    b[127] = c[127] = 1;
    const uint8_t *p[] = {a, b, c, d, b, a};
    const uint8_t x[] = {0, 2, 0, 1, 1, 2};
    const unsigned n[] = {255, 128, 128, 128, 128, 255};
    if (!check(3, 3, rules, 6, x, p, n)) return 0;

    /* Nine distinct survivors until the very last event of the trial. */
    const uint8_t fold[] = {0,1,2,3,4,5,6,7,8,0};
    const uint8_t hit[]  = {1,1,1,1,1,1,1,1,1,2};
    const uint8_t *maps[] = {fold, hit};
    uint8_t u[1024] = {0}, v[1024] = {0};
    u[1023] = 1;
    const uint8_t *q[] = {u, v, u, v};
    const unsigned m[] = {1024, 1024, 1024, 1024};
    return check(10, 2, maps, 4, x, q, m);
}

int main(void) {
    if (!small() || !boundaries() || !tails() || !reuse()) {
        fputs("Differential check failed\n", stderr);
        return 1;
    }
    printf("PASS %u calls, %u histories, %lu scalar transitions\n",
           calls, histories, (unsigned long)steps);
    return 0;
}
