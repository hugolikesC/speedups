#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t storage[256][257], tape[262145], starts[128];
static const uint8_t *rows[256], *streams[128];
static unsigned sizes[128], batches, histories, failures;
static uint32_t steps, sequence = 3;

static unsigned draw(unsigned bound)
{
    sequence = (uint32_t)((uintmax_t)sequence * 48271u % 2147483647u);
    return sequence % bound;
}

static void verify(unsigned S, unsigned A, unsigned H, const char *label)
{
    uint8_t output[130], expected[128];
    uint32_t n = 0;
    ++batches;
    for (unsigned i = 0; i < H; ++i) {
        unsigned x = starts[i];
        for (unsigned j = 0; j < sizes[i]; ++j)
            x = rows[streams[i][j]][x];
        expected[i] = (uint8_t)x;
        n += sizes[i];
    }
    if (n > 262144u) {
        printf("invalid fixture %s\n", label);
        ++failures;
        return;
    }
    histories += H;
    steps += n;
    for (unsigned i = 0; i < 130; ++i) output[i] = 173;
    for (unsigned i = 0; i < H; ++i) output[i + 1] = (uint8_t)(expected[i] ^ 255);
    kernel(S, A, rows, H, starts, streams, sizes, output + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = (i && i <= H) ? expected[i - 1] : 173;
        if (output[i] != want) {
            printf("%s batch %u states %u alphabet %u count %u slot %u expected %u got %u\n",
                   label, batches, S, A, H, i, want, (unsigned)output[i]);
            ++failures;
            return;
        }
    }
}

/* Bijections deny all suffix shortcuts and expose the order of symbols. */
static void permuted(unsigned S, unsigned A, unsigned H, unsigned length, unsigned ragged)
{
    for (unsigned e = 0; e < A; ++e) {
        uint8_t *r = storage[e] + 1;
        rows[e] = r;
        for (unsigned x = 0; x < S; ++x) r[x] = (uint8_t)x;
        for (unsigned j = S; j > 1; --j) {
            unsigned h = draw(j);
            uint8_t tmp = r[j - 1];
            r[j - 1] = r[h];
            r[h] = tmp;
        }
    }
    if (S >= 3 && A >= 2) {
        for (unsigned x = 0; x < S; ++x) {
            storage[0][1 + x] = (uint8_t)((x + 1) % S);
            storage[1][1 + x] = (uint8_t)(x < 2 ? 1 - x : x);
        }
    }
    unsigned used = 1;
    for (unsigned i = 0; i < H; ++i) {
        starts[i] = (uint8_t)draw(S);
        sizes[i] = ragged ? draw(length + 1) : length;
        streams[i] = tape + used;
        for (unsigned j = 0; j < sizes[i]; ++j)
            tape[used++] = (uint8_t)draw(A);
    }
    verify(S, A, H, ragged ? "ragged" : "permutation");
}

static void boundaries(void)
{
    permuted(1, 1, 0, 0, 0);
    permuted(1, 256, 128, 23, 0);
    permuted(256, 256, 128, 0, 0);
    permuted(256, 1, 1, 65536, 0);
    permuted(256, 256, 4, 65536, 0);
    permuted(128, 2, 4, 65536, 0);
    permuted(2, 128, 4, 65536, 0);
    permuted(3, 3, 2, 65535, 0);
    permuted(5, 7, 3, 32769, 0);
    permuted(29, 11, 5, 9875, 0);
    permuted(7, 2, 128, 2048, 1);
    permuted(6, 6, 127, 2048, 1);
    permuted(23, 13, 126, 2048, 1);
    permuted(254, 255, 125, 2048, 1);
    /* Either side of three row budgets for S=5 and A=2. */
    const unsigned lengths[] = {119,120,121,479,480,481,7679,7680,7681};
    for (unsigned i = 0; i < sizeof lengths / sizeof lengths[0]; ++i)
        permuted(5, 2, 1, lengths[i], 0);
    for (unsigned i = 0; i < 32; ++i)
        permuted(3 + i, 2 + i, i + 1, i, 0);
}

static void suffixes(void)
{
    for (unsigned e = 0; e < 3; ++e) rows[e] = storage[e] + 1;
    for (unsigned x = 0; x < 16; ++x) {
        storage[0][x + 1] = (uint8_t)(x >> 1);
        storage[1][x + 1] = (uint8_t)((x + 3) & 15);
        storage[2][x + 1] = 11;
    }
    for (unsigned i = 0; i < 32; ++i) {
        uint8_t *p = tape + 1 + i * 1024;
        starts[i] = (uint8_t)(i % 16);
        streams[i] = p;
        sizes[i] = 1024;
        for (unsigned j = 0; j < 1024; ++j) p[j] = 1;
        if (i < 16)
            for (unsigned j = 0; j < 4; ++j) p[1023 - i - j] = 0;
        else
            p[1023 - 10 * (i - 16)] = 2;
    }
    verify(16, 3, 32, "constant suffix and resets");

    /* The two probes agree, but internal states still disagree. */
    for (unsigned x = 0; x < 16; ++x) storage[0][x + 1] = (uint8_t)(x == 15 ? 0 : x);
    for (unsigned j = 0; j < 1024; ++j) tape[j + 1] = 0;
    for (unsigned i = 0; i < 32; ++i) streams[i] = tape + 1;
    verify(16, 2, 32, "false witness");
}

static void aliasing(void)
{
    static const uint8_t exact[] = {2, 1, 0};
    rows[0] = rows[1] = rows[2] = exact;
    for (unsigned i = 0; i < 4; ++i) {
        starts[i] = (uint8_t)(i % 3);
        streams[i] = exact;
        sizes[i] = i;
    }
    verify(3, 3, 4, "shared event and table");
    /* Every pointer below ends at the exact end of the same array. */
    for (unsigned j = 0; j < 1024; ++j) tape[262144 - j] = (uint8_t)draw(3);
    for (unsigned i = 0; i < 128; ++i) {
        sizes[i] = 1024 - i;
        streams[i] = tape + 262145 - sizes[i];
        starts[i] = (uint8_t)draw(3);
    }
    verify(3, 3, 128, "shared exact ends");
}

static void enumerate_small(void)
{
    /* Every pair of three-state transformations and every length-four
       ternary-state start/binary-word combination, repeated to length 20. */
    for (unsigned f = 0; f < 729; ++f) {
        unsigned code = f;
        for (unsigned e = 0; e < 2; ++e) {
            rows[e] = storage[e];
            for (unsigned x = 0; x < 3; ++x) {
                storage[e][x] = (uint8_t)(code % 3);
                code /= 3;
            }
        }
        for (unsigned i = 0; i < 48; ++i) {
            starts[i] = (uint8_t)(i / 16);
            sizes[i] = 20;
            streams[i] = tape + 20 * i;
            for (unsigned j = 0; j < 20; ++j)
                tape[20 * i + j] = (uint8_t)((i >> (j % 4)) & 1);
        }
        verify(3, 2, 48, "three-state enumeration");
    }
}

static void mixed_maps(void)
{
    for (unsigned k = 0; k < 48; ++k) {
        unsigned s = 2 + k, a = 1 + k % 9;
        for (unsigned e = 0; e < a; ++e) {
            rows[e] = storage[e] + 1;
            for (unsigned x = 0; x < s; ++x)
                storage[e][x + 1] = (uint8_t)draw(s);
        }
        for (unsigned i = 0; i < 13; ++i) {
            starts[i] = (uint8_t)draw(s);
            sizes[i] = draw(2049);
            uint8_t *p = tape + 2048 * i + 1;
            streams[i] = p;
            for (unsigned j = 0; j < sizes[i]; ++j) p[j] = (uint8_t)draw(a);
        }
        verify(s, a, 13, "mixed maps");
    }
}

int main(void)
{
    boundaries();
    suffixes();
    aliasing();
    enumerate_small();
    mixed_maps();
    printf("%u batches, %u histories, %lu events, %u failures\n",
           batches, histories, (unsigned long)steps, failures);
    return failures != 0;
}
