#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t matrix[256][256], tape[262145], initial[128];
static const uint8_t *rows[256], *inputs[128];
static unsigned sizes[128];
static unsigned calls, histories, steps;

/* Compute each answer before the call, and check both ends of the output. */
static int compare(unsigned S, unsigned A, const uint8_t *const table[],
                   unsigned H, const uint8_t start[], const uint8_t *const events[],
                   const unsigned length[])
{
    uint8_t expected[128], storage[130];
    unsigned sum = 0;
    if (!A || !S || S > 256 || A > 256 || H > 128) return 0;
    for (unsigned a = 0; a < A; ++a)
        for (unsigned x = 0; x < S; ++x)
            if (table[a][x] >= S) return 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned x = start[i];
        sum += length[i];
        if (x >= S || length[i] > 65536 || sum > 262144) return 0;
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned symbol = events[i][j];
            if (symbol >= A) return 0;
            x = table[symbol][x];
        }
        expected[i] = (uint8_t)x;
    }
    for (unsigned i = 0; i < 130; ++i) storage[i] = 171;
    for (unsigned i = 0; i < H; ++i) storage[i + 1] = (uint8_t)(expected[i] ^ 1);
    kernel(S, A, table, H, start, events, length, storage + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = i && i <= H ? expected[i - 1] : 171;
        if (storage[i] != want) {
            printf("FAIL call %u S=%u A=%u H=%u buffer[%u]=%u expected %u\n",
                   calls, S, A, H, i, (unsigned)storage[i], want);
            return 0;
        }
    }
    ++calls;
    histories += H;
    steps += sum;
    return 1;
}

static int run(unsigned S, unsigned A, unsigned H)
{
    for (unsigned a = 0; a < A; ++a) rows[a] = matrix[a];
    return compare(S, A, rows, H, initial, inputs, sizes);
}

static int boundaries(void)
{
    /* The starts, rows and event strings share one exact-sized object.
       Even the two arrays of pointers alias. */
    const uint8_t data[7] = {1, 2, 0, 3, 1, 2, 0};
    const uint8_t *p[4] = {data, data + 1, data + 1, data + 3};
    const unsigned n[4] = {0, 1, 4, 4};
    if (!compare(4, 4, p, 0, data, p, n) ||
        !compare(4, 4, p, 4, data, p, n)) return 0;
    for (unsigned h = 0; h < 128; ++h) {
        inputs[h] = tape;
        initial[h] = 0;
        sizes[h] = 0;
    }
    if (!run(1, 1, 128) || !run(256, 256, 128)) return 0;
    for (unsigned h = 0; h < 4; ++h) sizes[h] = 65536;
    if (!run(1, 1, 4)) return 0;
    for (unsigned i = 0; i < 256; ++i) matrix[0][i] = (uint8_t)((i + 1) % 256);
    for (unsigned h = 0; h < 4; ++h) initial[h] = (uint8_t)(255 - h);
    return run(256, 1, 4);
}

static int exhaustive(void)
{
    unsigned h = 0, offset = 0;
    /* All binary words of lengths zero through five from both starts. */
    for (unsigned n = 0; n <= 5; ++n) {
        for (unsigned code = 0; code < (1u << n); ++code) {
            for (unsigned j = 0; j < n; ++j)
                tape[offset + j] = (uint8_t)((code >> j) & 1);
            for (unsigned x = 0; x < 2; ++x) {
                sizes[h] = n;
                initial[h] = (uint8_t)x;
                inputs[h++] = tape + offset;
            }
            offset += n;
        }
    }
    for (unsigned code = 0; code < 16; ++code) {
        for (unsigned i = 0; i < 4; ++i)
            matrix[i/2][i%2] = (uint8_t)((code >> i) & 1);
        if (!run(2, 2, h)) return 0;
    }

    /* Every pair of three-state maps on six longer, overlapping strings. */
    for (unsigned j = 0; j < 530; ++j) tape[j] = (uint8_t)((j % 7) < 3);
    for (unsigned i = 0; i < 6; ++i) {
        sizes[i] = (i < 3 ? 128 : 512) + i;
        initial[i] = (uint8_t)(i % 3);
        inputs[i] = tape + i;
    }
    for (unsigned code = 0; code < 729; ++code) {
        unsigned q = code;
        for (unsigned k = 0; k < 6; ++k, q /= 3)
            matrix[k/3][k%3] = (uint8_t)(q % 3);
        if (!run(3, 2, 6)) return 0;
    }
    return 1;
}

static int suffix_tests(void)
{
    for (unsigned i = 0; i < 16; ++i) {
        sizes[i] = 2048;
        initial[i] = (uint8_t)(17 * i);
        inputs[i] = tape + i;
    }
    for (unsigned j = 0; j < 2100; ++j) tape[j] = (uint8_t)(j % 2);
    for (unsigned i = 0; i < 256; ++i) {
        matrix[0][i] = (uint8_t)(i / 2);
        matrix[1][i] = (uint8_t)(255 - i);
    }
    if (!run(256, 2, 16)) return 0;     /* Both monotone directions. */
    for (unsigned j = 0; j < 2100; ++j) tape[j] = 0;
    matrix[0][4] = 0;
    if (!run(256, 2, 16)) return 0;     /* Unordered and synchronizing. */
    matrix[0][1] = 1;
    matrix[0][255] = 0;
    if (!run(256, 2, 16)) return 0;     /* Endpoints agree, interior differs. */
    for (unsigned i = 0; i < 16; ++i) {
        initial[i] = (uint8_t)(i % 2);
        sizes[i] = 1024;
    }
    if (!run(256, 2, 16)) return 0;     /* Insufficient verification budget. */
    for (unsigned i = 0; i < 256; ++i) {
        matrix[0][i] = (uint8_t)(i ? i - 1 : 0);
        matrix[1][i] = 255;
    }
    for (unsigned i = 0; i < 16; ++i) {
        uint8_t *p = tape + 1 + 521 * i;
        unsigned n = 505 + i, cap = (n + 7) / 8;
        sizes[i] = n;
        inputs[i] = p;
        initial[i] = (uint8_t)i;
        for (unsigned j = 0; j < n; ++j) p[j] = 0;
        if (i % 4 == 0) p[n-1] = 1;
        if (i % 4 == 1) p[n-cap] = 1;
        if (i % 4 == 2) p[n-cap-1] = 1;
    }
    return run(256, 2, 16);
}

static int packets(unsigned S, unsigned A)
{
    /* Permutations prevent a synchronizing suffix. Neighboring symbols
       include noncommuting rotations and reflections for S above two. */
    for (unsigned a = 0; a < A; ++a)
        for (unsigned x = 0; x < S; ++x)
            matrix[a][x] = (uint8_t)(((a % 2 ? S-1-x : x) + a + 1) % S);
    for (unsigned i = 0; i < 65536; ++i) {
        unsigned code = i;
        for (unsigned j = 4; j > 0; --j, code /= A)
            tape[4*i+j] = (uint8_t)(code % A);
    }
    for (unsigned i = 0; i < 128; ++i) {
        inputs[i] = tape + 1 + i * 2048;
        sizes[i] = 2048 - ((127 - i) % 5);
        initial[i] = (uint8_t)((i * 17 + 3) % S);
    }
    return run(S, A, 128);
}

static int varied(void)
{
    static const unsigned lens[] = {0,1,2,3,4,5,7,8,31,32,63,64,127,128,129,
        511,512,513,2047,2048,2049,8191,8192,8193,32767,32768,32769,65536};
    const unsigned H = sizeof(lens) / sizeof(lens[0]);
    uint32_t r = 17;
    for (unsigned t = 0; t < 24; ++t) {
        unsigned A = t == 0 ? 256 : 1 + (t * 71) % 256;
        unsigned S = t == 0 ? 256 : 2 + (t * 19) % 255;
        for (unsigned a = 0; a < A; ++a)
            for (unsigned x = 0; x < S; ++x) {
                r = r * 1664525u + 1013904223u;
                matrix[a][x] = (uint8_t)((r >> 8) % S);
            }
        for (unsigned j = 0; j < 65568; ++j) {
            r = r * 1664525u + 1013904223u;
            tape[j] = (uint8_t)((r >> 7) % A);
        }
        for (unsigned i = 0; i < H; ++i) {
            sizes[i] = lens[(i + t) % H];
            initial[i] = (uint8_t)((i * 31 + t) % S);
            inputs[i] = tape + i;
        }
        if (!run(S, A, H)) return 0;
    }
    return 1;
}

int main(void)
{
    if (!boundaries() || !exhaustive() || !suffix_tests() ||
        !packets(256, 2) || !packets(71, 3) || !packets(64, 4) ||
        !packets(3, 8) || !packets(2, 9) || !packets(4, 64) ||
        !packets(256, 256) || !varied()) {
        printf("Failed after %u calls\n", calls);
        return 1;
    }
    printf("PASS %u calls, %u histories, %u reference steps\n",
           calls, histories, steps);
    return 0;
}
