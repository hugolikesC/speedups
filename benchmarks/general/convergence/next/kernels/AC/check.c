#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

/* Offset both backing arrays by a byte. The largest cases use the last byte. */
static uint8_t rows[65537], data[262145], initial[128];
static const uint8_t *table[256], *events[128];
static unsigned length[128];
static unsigned long calls, histories, transitions;
static int failed;

static void verify(const char *label, unsigned s, unsigned a, unsigned h,
                   const uint8_t *start)
{
    if (failed) return;
    uint8_t expected[128], out[130];
    unsigned long total = 0;
    for (unsigned i = 0; i < h; ++i) {
        unsigned x = start[i];
        total += length[i];
        if (length[i] > 65536 || total > 262144 || x >= s) {
            printf("invalid test bounds in %s\n", label);
            failed = 1;
            return;
        }
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned event = events[i][j];
            if (event >= a || table[event][x] >= s) {
                printf("invalid test event in %s\n", label);
                failed = 1;
                return;
            }
            x = table[event][x];
        }
        expected[i] = (uint8_t)x;
    }
    for (unsigned i = 0; i < 130; ++i) out[i] = (uint8_t)(i + 71);
    kernel(s, a, table, h, start, events, length, out + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = i && i <= h ? expected[i - 1] : i + 71;
        if (out[i] != want) {
            printf("FAIL %s call %lu buffer index %u got %u expected %u\n",
                   label, calls, i, (unsigned)out[i], want);
            failed = 1;
            return;
        }
    }
    ++calls;
    histories += h;
    transitions += total;
}

static void tiny_tables(void)
{
    table[0] = rows + 1;
    table[1] = rows + 4;
    rows[1] = 0;
    for (unsigned i = 0; i < 128; ++i) {
        events[i] = data + 1;
        length[i] = i % 3 == 0 ? 0 : i + 1;
        initial[i] = 0;
    }
    verify("empty batch", 1, 1, 0, initial);
    verify("single state", 1, 1, 128, initial);
    verify("one empty", 1, 1, 1, initial);
    for (unsigned j = 0; j < 600; ++j)
        data[1 + j] = (uint8_t)((j % 5 == 2 || j % 7 == 0) ? 1 : 0);
    const unsigned lengths[] = {128,128,128,0,1,13,127,129,255,256,511,512};
    for (unsigned i = 0; i < 12; ++i) {
        length[i] = lengths[i];
        initial[i] = (uint8_t)(i % 3);
        events[i] = data + 1 + i / 3;
    }
    /* All pairs of three-state transition rows, including reversals,
       folds with equal endpoints, permutations and constant maps. */
    for (unsigned code = 0; code < 729; ++code) {
        unsigned v = code;
        for (unsigned j = 1; j <= 6; ++j) {
            rows[j] = (uint8_t)(v % 3);
            v /= 3;
        }
        verify("three-state pairs", 3, 2, 12, initial);
    }
}

static void focused(void)
{
    table[0] = rows + 1;
    table[1] = rows + 257;
    for (unsigned x = 0; x < 256; ++x) {
        rows[1 + x] = (uint8_t)(x == 255 ? 0 : x);
        rows[257 + x] = (uint8_t)x;
    }
    for (unsigned j = 1; j <= 8192; ++j) data[j] = 0;
    for (unsigned i = 0; i < 12; ++i) {
        initial[i] = (uint8_t)(1 + 17 * i);
        events[i] = data + 1;
        length[i] = 128u << (i % 7);
    }
    /* Endpoints both give zero but each interior state survives. */
    verify("false endpoint agreement", 256, 1, 12, initial);

    for (unsigned x = 0; x < 256; ++x) {
        rows[1 + x] = (uint8_t)(x < 255 ? x + 1 : 255);
        rows[257 + x] = (uint8_t)(x < 254 ? x + 2 : 255);
    }
    for (unsigned i = 0; i < 4; ++i) {
        events[i] = data + 1 + 65536u * i;
        initial[i] = (uint8_t)(i * 85);
        length[i] = 8192;
    }
    for (unsigned j = 0; j < 262144; ++j) data[j + 1] = (uint8_t)(j & 1u);
    verify("alternating saturation", 256, 2, 4, initial);
    for (unsigned x = 0; x < 256; ++x) rows[257 + x] = (uint8_t)(255 - x);
    for (unsigned j = 1; j <= 262144; ++j) data[j] = 0;
    for (unsigned i = 0; i < 4; ++i) length[i] = 65536;
    data[2 * 65536 - 1] = 1;
    data[3 * 65536 - 1] = 1;
    data[4 * 65536] = 1;
    verify("maximum lengths and colliding cache slots", 256, 2, 4, initial);

    for (unsigned x = 0; x < 4; ++x) {
        rows[1 + x] = (uint8_t)(x == 3 ? 0 : x);
        rows[257 + x] = (uint8_t)(x == 3 ? 3 : 2);
    }
    for (unsigned j = 1; j <= 128; ++j) data[j] = (uint8_t)((j - 1) % 2);
    for (unsigned i = 0; i < 4; ++i) {
        initial[i] = (uint8_t)i;
        length[i] = 128;
        events[i] = data + 1;
    }
    verify("unordered singleton image", 4, 2, 4, initial);
}

static uint32_t sequence = 1;
static unsigned sample(unsigned bound)
{
    sequence = sequence * 1664525u + 1013904223u;
    return (sequence >> 8) % bound;
}

static void mixed(void)
{
    const unsigned sizes[] = {2, 5, 8, 17, 31, 64, 127, 255, 256};
    const unsigned counts[] = {1, 2, 3, 4, 5, 11, 17, 63, 128};
    for (unsigned r = 0; r < 9; ++r) {
        unsigned s = sizes[r], h = counts[r];
        for (unsigned style = 0; style < 4; ++style) {
            unsigned a = style == 3 ? 256 : 13;
            for (unsigned e = 0; e < a; ++e) {
                uint8_t *f = rows + 1 + s * e;
                table[e] = f;
                for (unsigned x = 0; x < s; ++x) {
                    unsigned y;
                    if (style == 0) y = (x + e) % s;
                    else if (style == 1) y = ((e & 1) ? s - 1 - x : x) / 2 + s / 4;
                    else if (style == 2 && e % 7 == 0) y = e % s;
                    else y = sample(s);
                    f[x] = (uint8_t)y;
                }
            }
            unsigned offset = 1;
            for (unsigned i = 0; i < h; ++i) {
                length[i] = i % 11 == 5 ? 0 : sample(1665);
                initial[i] = (uint8_t)sample(s);
                events[i] = data + offset;
                for (unsigned j = 0; j < length[i]; ++j)
                    data[offset++] = (uint8_t)sample(a);
            }
            verify("varied lengths", s, a, h, initial);
        }
    }
    table[255] = table[0];
    for (unsigned i = 0; i < 128; ++i) {
        events[i] = table[i % 7] + 1;
        length[i] = 255;
    }
    verify("shared input storage", 256, 256, 128, table[0]);
}

int main(void)
{
    tiny_tables();
    focused();
    mixed();
    if (failed) return 1;
    printf("PASS %lu calls, %lu histories, %lu serial transitions\n",
           calls, histories, transitions);
    return 0;
}
