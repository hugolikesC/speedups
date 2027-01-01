#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned calls;
static uint32_t histories, visits;

static int verify(const char *name, unsigned S, unsigned A, const uint8_t *const t[],
                  unsigned H, const uint8_t start[], const uint8_t *const e[],
                  const unsigned length[])
{
    uint8_t want[128], buf[130];
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i) {
        uint8_t x = start[i];
        if (x >= S || length[i] > 65536u)
            return 0;
        total += length[i];
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned c = e[i][j];
            if (c >= A)
                return 0;
            x = t[c][x];
            if (x >= S)
                return 0;
        }
        want[i] = x;
    }
    if (total > 262144u)
        return 0;

    for (unsigned i = 0; i < 130; ++i)
        buf[i] = (uint8_t)(i + 77);
    for (unsigned i = 0; i < H; ++i)
        buf[i + 1] = (uint8_t)(want[i] ^ 255u);
    kernel(S, A, t, H, start, e, length, buf + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned expected = i > 0 && i <= H ? want[i - 1] : i + 77;
        if (buf[i] != expected) {
            printf("FAIL %s batch %u S %u A %u H %u byte %u got %u expected %u\n",
                   name, calls, S, A, H, i, (unsigned)buf[i], expected);
            return 0;
        }
    }
    ++calls;
    histories += H;
    visits += total;
    return 1;
}

static int example(void)
{
    const uint8_t low[4] = {0, 1, 0, 1};
    const uint8_t high[4] = {0, 0, 2, 2};
    const uint8_t inc[4] = {1, 2, 3, 0};
    const uint8_t *t[] = {low, high, inc};
    uint8_t path[1024];
    for (unsigned i = 0; i < 1024; ++i)
        path[i] = 2;
    path[1021] = 0;
    path[1022] = 1;
    const uint8_t *e[] = {path, path, path, path};
    const unsigned n[] = {1024, 1024, 1024, 1024};
    uint8_t result[4];
    kernel(4, 3, t, 4, inc, e, n, result);
    for (unsigned i = 0; i < 4; ++i)
        if (result[i] != 1)
            return 0;
    if (!verify("partial resets", 4, 3, t, 4, inc, e, n))
        return 0;
    for (unsigned i = 0; i < 1024; ++i)
        path[i] = 0;
    return verify("persistent parity", 4, 3, t, 4, inc, e, n);
}

static int small_tables(void)
{
    uint8_t rows[2][3], paths[16][96], start[48];
    const uint8_t *t[] = {rows[0], rows[1]}, *e[48];
    unsigned n[48];
    for (unsigned i = 0; i < 16; ++i) {
        for (unsigned j = 0; j < 92; ++j)
            paths[i][j] = (uint8_t)(j % 2);
        for (unsigned j = 0; j < 4; ++j)
            paths[i][92 + j] = (uint8_t)((i >> j) & 1u);
        for (unsigned x = 0; x < 3; ++x) {
            unsigned h = 3 * i + x;
            start[h] = (uint8_t)x;
            e[h] = paths[i];
            n[h] = 96;
        }
    }
    /* Every three-state table with two events, all four-event tails and starts. */
    for (unsigned code = 0; code < 729; ++code) {
        unsigned q = code;
        for (unsigned i = 0; i < 6; ++i) {
            rows[i / 3][i % 3] = (uint8_t)(q % 3);
            q /= 3;
        }
        if (!verify("ternary", 3, 2, t, 48, start, e, n))
            return 0;
    }
    return 1;
}

static int boundaries(void)
{
    static uint8_t matrix[256][256], streams[4][65536];
    const uint8_t *t[256], *e[128];
    uint8_t start[128];
    unsigned n[128];
    for (unsigned c = 0; c < 256; ++c) {
        t[c] = matrix[c];
        for (unsigned x = 0; x < 256; ++x)
            matrix[c][x] = (uint8_t)(x + c);
    }
    for (unsigned x = 0; x < 256; ++x) {
        matrix[255][x] = (uint8_t)(x % 16);
        matrix[254][x] = (uint8_t)(x - x % 16);
        matrix[253][x] = (uint8_t)(x % 17);
        matrix[252][x] = 173;
        matrix[251][x] = (uint8_t)(x == 127 ? 9 : 10);
        matrix[250][x] = (uint8_t)((x + 1) % 16);
    }
    for (unsigned i = 0; i < 128; ++i) {
        e[i] = t[i] + (i % 3);
        start[i] = (uint8_t)(255 - i);
        n[i] = 0;
    }
    if (!verify("empty batch", 256, 256, t, 0, start, e, n) ||
        !verify("empty histories", 256, 256, t, 128, start, e, n))
        return 0;
    t[12] = t[11];
    for (unsigned i = 0; i < 128; ++i)
        n[i] = 256 - i % 3;
    if (!verify("shared input storage", 256, 256, t, 128, t[0], e, n))
        return 0;

    for (unsigned i = 0; i < 4; ++i) {
        e[i] = streams[i];
        n[i] = 65536;
        for (unsigned j = 0; j < n[i]; ++j)
            streams[i][j] = (uint8_t)(1 + (i + j) % 249);
    }
    /* Two projections separated by permutations, a constant, a persistent
       narrow orbit, and a dense row followed by an almost constant row. */
    streams[0][65524] = 255;
    for (unsigned j = 65525; j < 65534; ++j)
        streams[0][j] = 16;
    streams[0][65534] = 254;
    streams[0][65535] = 1;
    streams[1][65535] = 252;
    for (unsigned j = 65000; j < 65536; ++j)
        streams[2][j] = 250;
    streams[3][65534] = 253;
    streams[3][65535] = 251;
    if (!verify("maximum total", 256, 256, t, 4, start, e, n))
        return 0;
    for (unsigned i = 0; i < 128; ++i) {
        n[i] = i < 4 ? 0 : 512 + 11 * i;
        e[i] = streams[2] + (65536 - n[i] - (n[i] == 0));
    }
    if (!verify("sparse replay", 256, 256, t, 128, start, e, n))
        return 0;
    /* A constant in the middle, plus identity gaps to both sides. */
    for (unsigned j = 0; j < 65536; ++j)
        streams[0][j] = 0;
    streams[0][65531] = 252;
    n[0] = 65536;
    e[0] = streams[0];
    if (!verify("earlier constant", 256, 256, t, 1, start, e, n))
        return 0;
    /* Equal outputs at 0 and 255 are insufficient. An interior state differs. */
    streams[0][65531] = 0;
    streams[0][65535] = 251;
    for (unsigned i = 0; i < 3; ++i) {
        e[i] = streams[0] + 65024;
        n[i] = 512;
    }
    start[0] = 0;
    start[1] = 127;
    start[2] = 255;
    if (!verify("interior exception", 256, 256, t, 3, start, e, n))
        return 0;
    uint8_t zero = 0;
    const uint8_t *unit[] = {&zero};
    streams[0][65535] = 0;
    e[0] = streams[0];
    n[0] = 65536;
    return verify("singleton", 1, 1, unit, 1, &zero, e, n);
}

static uint32_t draw(uint32_t *v)
{
    *v = *v * UINT32_C(1664525) + UINT32_C(1013904223);
    return *v >> 8;
}

static int varied(void)
{
    static uint8_t rows[256][256], data[128][1537];
    const uint8_t *t[256], *e[128];
    uint8_t start[128];
    unsigned n[128];
    uint32_t v = 7;
    const unsigned sizes[] = {2, 4, 7, 15, 16, 17, 32, 63, 128, 255, 256};
    const unsigned jobs[] = {1, 2, 3, 4, 5, 8, 19, 47, 127, 128};
    const unsigned lengths[] = {0, 1, 2, 63, 64, 65, 127, 128, 129};
    for (unsigned round = 0; round < 88; ++round) {
        unsigned S = sizes[round % 11], A = 1 + draw(&v) % 256;
        unsigned H = jobs[round % 10];
        if (round % 17 == 0)
            A = 1;
        for (unsigned c = 0; c < A; ++c) {
            t[c] = rows[c];
            unsigned kind = (round + c) % 7;
            unsigned width = 1 + draw(&v) % 17;
            unsigned base = draw(&v) % S;
            for (unsigned x = 0; x < S; ++x) {
                unsigned y;
                if (kind == 0)
                    y = base + x;
                else if (kind == 1)
                    y = draw(&v);
                else if (kind == 2)
                    y = base + x % width;
                else
                    y = base + draw(&v) % width;
                rows[c][x] = (uint8_t)(y % S);
            }
        }
        for (unsigned i = 0; i < H; ++i) {
            start[i] = (uint8_t)(draw(&v) % S);
            n[i] = i < 9 && H > 9 ? lengths[i] : draw(&v) % 1537;
            for (unsigned j = 0; j < n[i]; ++j)
                data[i][j + 1] = (uint8_t)(draw(&v) % A);
            e[i] = data[i] + 1;
            if (i > 0 && i % 11 == 0) {
                e[i] = e[i - 1];
                n[i] = n[i - 1];
            }
        }
        if (!verify("mixed", S, A, t, H, start, e, n))
            return 0;
    }
    return 1;
}

int main(void)
{
    if (!example() || !small_tables() || !boundaries() || !varied()) {
        puts("FAILED");
        return 1;
    }
    printf("PASS %u differential batches, %lu histories, %lu reference updates\n",
           calls, (unsigned long)histories, (unsigned long)visits);
    return 0;
}
