#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t matrix[256][256], bytes[262144], initial[128];
static const uint8_t *rows[256], *streams[128];
static unsigned sizes[128], batches, histories, failures;
static uint32_t steps;

static void compare(unsigned s, unsigned a, const uint8_t *const table[],
                    unsigned h, const uint8_t start[], const uint8_t *const events[],
                    const unsigned length[])
{
    uint8_t wanted[128], guarded[130];
    uint32_t n = 0;
    ++batches;
    histories += h;
    for (unsigned i = 0; i < h; ++i) {
        n += length[i];
        if (length[i] > 65536 || n > 262144 || start[i] >= s) {
            printf("Invalid check input in batch %u\n", batches);
            ++failures;
            return;
        }
        uint8_t state = start[i];
        for (unsigned j = 0; j < length[i]; ++j) {
            uint8_t symbol = events[i][j];
            if (symbol >= a || table[symbol][state] >= s) {
                printf("Invalid transition in batch %u\n", batches);
                ++failures;
                return;
            }
            state = table[symbol][state];
        }
        wanted[i] = state;
    }
    steps += n;
    for (unsigned i = 0; i < 130; ++i) guarded[i] = 173;
    for (unsigned i = 0; i < h; ++i) guarded[i + 1] = (uint8_t)(wanted[i] ^ 255);
    kernel(s, a, table, h, start, events, length, guarded + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned expected = i && i <= h ? wanted[i - 1] : 173;
        if (guarded[i] != expected) {
            if (failures < 8)
                printf("Mismatch in batch %u S=%u A=%u H=%u output+1=%u expected=%u got=%u\n",
                       batches, s, a, h, i, expected, (unsigned)guarded[i]);
            ++failures;
            break;
        }
    }
}

static void boundaries(void)
{
    /* All byte-valued inputs and the two pointer arrays may alias. */
    const uint8_t exact[] = {5, 4, 0, 7, 3, 3, 2, 1};
    const uint8_t *same[] = {exact, exact, exact, exact, exact, exact, exact, exact};
    const unsigned len[] = {0, 1, 2, 3, 4, 5, 7, 8};
    compare(8, 8, same, 0, exact, same, len);
    compare(8, 8, same, 8, exact, same, len);

    const uint8_t fold[] = {0, 2, 2, 0}, merge[] = {3, 0, 3, 1}, id[] = {0, 1, 2, 3};
    const uint8_t *example[] = {fold, merge, id};
    uint8_t word[128] = {0};
    word[121] = 1;
    for (unsigned i = 122; i < 128; ++i) word[i] = 2;
    const uint8_t *one[] = {word};
    const unsigned width[] = {128};
    compare(4, 3, example, 1, id, one, width);

    for (unsigned e = 0; e < 256; ++e) {
        rows[e] = matrix[e];
        for (unsigned x = 0; x < 256; ++x)
            matrix[e][x] = (uint8_t)(5 * x + e);
    }
    for (unsigned i = 0; i < 262144; ++i) bytes[i] = (uint8_t)(i + i / 17);
    for (unsigned i = 0; i < 128; ++i) {
        streams[i] = bytes + i * 2048;
        sizes[i] = 0;
        initial[i] = (uint8_t)(255 - i);
    }
    compare(256, 256, rows, 128, initial, streams, sizes);
    for (unsigned i = 0; i < 128; ++i) sizes[i] = 2048;
    compare(256, 256, rows, 128, initial, streams, sizes);
    for (unsigned i = 0; i < 4; ++i) {
        streams[i] = bytes + i * 65536;
        sizes[i] = 65536;
    }
    compare(256, 256, rows, 4, initial, streams, sizes);
    for (unsigned i = 0; i < 4; ++i) initial[i] = 0;
    for (unsigned e = 0; e < 256; ++e) matrix[e][0] = 0;
    compare(1, 256, rows, 4, initial, streams, sizes);
}

static void small_tables(void)
{
    /* Every ordered pair of maps from three states to three states. */
    const unsigned n[] = {0, 1, 15, 16, 17, 127, 128, 513};
    for (unsigned i = 0; i < 600; ++i) bytes[i] = (uint8_t)((i ^ (i / 7)) & 1);
    for (unsigned i = 0; i < 8; ++i) {
        initial[i] = (uint8_t)(i % 3);
        streams[i] = bytes + i;
    }
    for (unsigned code = 0; code < 729; ++code) {
        unsigned digits = code;
        for (unsigned e = 0; e < 2; ++e) {
            for (unsigned x = 0; x < 3; ++x) {
                matrix[e][x] = (uint8_t)(digits % 3);
                digits /= 3;
            }
        }
        compare(3, 2, rows, 8, initial, streams, n);
    }
}

static void proofs(void)
{
    const unsigned n[] = {0, 1, 15, 16, 17, 63, 64, 65, 127, 128, 129,
                           255, 256, 257, 1023, 1024, 1025, 4095, 4096,
                           4097, 16383, 16384, 16385, 65535, 65536};
    unsigned h = (unsigned)(sizeof(n) / sizeof(*n));
    for (unsigned i = 0; i < h; ++i) {
        streams[i] = bytes;
        initial[i] = (uint8_t)(1 + i % 3);
    }
    for (unsigned i = 0; i < 65536; ++i) bytes[i] = 0;
    /* Endpoints agree immediately, but interior states remain distinct. */
    for (unsigned s = 3; s <= 17; ++s) {
        for (unsigned x = 0; x < s; ++x) matrix[0][x] = (uint8_t)(x == s - 1 ? 0 : x);
        for (unsigned i = 0; i < h; ++i) initial[i] = (uint8_t)(1 + i % (s - 2));
        compare(s, 1, rows, h, initial, streams, n);
    }

    for (unsigned x = 0; x < 256; ++x) {
        matrix[0][x] = (uint8_t)(x < 255 ? x + 1 : 255);
        matrix[1][x] = (uint8_t)(255 - x);
    }
    for (unsigned i = 0; i < 65536; i += 811) bytes[i] = 1;
    compare(256, 2, rows, h, initial, streams, n);

    /* Neither symbol resets alone. Together they can retire a large set. */
    for (unsigned x = 0; x < 64; ++x) {
        matrix[0][x] = (uint8_t)(x % 7 + 1);
        matrix[1][x] = (uint8_t)(x >= 1 && x <= 7 ? 17 : 30);
    }
    for (unsigned i = 0; i < 65536; ++i) bytes[i] = (uint8_t)(i % 2);
    compare(64, 2, rows, h, initial, streams, n);

    /* Put a reset just inside, at, or beyond the reverse search cutoff. */
    for (unsigned x = 0; x < 64; ++x) {
        matrix[0][x] = (uint8_t)((x + 5) % 64);
        matrix[1][x] = 61;
    }
    for (unsigned i = 0; i < 128; ++i) {
        uint8_t *p = bytes + 1024 * i + 1;
        unsigned length = 16 + 7 * i;
        unsigned distance = 11 + length / 4 + i % 3;
        for (unsigned j = 0; j < length; ++j) p[j] = 0;
        if (distance <= length) p[length - distance] = 1;
        if (!(i % 7)) p[length - 1] = 1;
        streams[i] = p;
        sizes[i] = length;
        initial[i] = (uint8_t)(i % 64);
    }
    compare(64, 2, rows, 128, initial, streams, sizes);
}

static uint32_t next_value(uint32_t *v)
{
    *v = *v * UINT32_C(1664525) + UINT32_C(1013904223);
    return *v >> 8;
}

static void mixed(void)
{
    uint32_t v = 717;
    for (unsigned batch = 0; batch < 80; ++batch) {
        unsigned s = 2 + next_value(&v) % 255;
        unsigned a = 1 + next_value(&v) % 256;
        unsigned h = 1 + next_value(&v) % 128;
        for (unsigned e = 0; e < a; ++e) {
            unsigned image = s;
            if (batch % 3 == 1) image = 1 + next_value(&v) % s;
            if (batch % 3 == 2 && image > 4) image = 4;
            for (unsigned x = 0; x < s; ++x)
                matrix[e][x] = (uint8_t)(next_value(&v) % image);
        }
        unsigned offset = 0;
        for (unsigned i = 0; i < h; ++i) {
            initial[i] = (uint8_t)(next_value(&v) % s);
            sizes[i] = next_value(&v) % 2049;
            streams[i] = bytes + offset;
            for (unsigned j = 0; j < sizes[i]; ++j)
                bytes[offset++] = (uint8_t)(next_value(&v) % a);
        }
        compare(s, a, rows, h, initial, streams, sizes);
    }
}

int main(void)
{
    boundaries();
    small_tables();
    proofs();
    mixed();
    printf("batches %u histories %u reference steps %lu failures %u\n",
           batches, histories, (unsigned long)steps, failures);
    return failures != 0;
}
