#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t storage[256][256], data[262144], starts[128];
static const uint8_t *rows[256], *streams[128];
static unsigned lens[128], calls, histories, transitions;

static int verify(unsigned s, unsigned a, unsigned h, const uint8_t initial[],
                  const uint8_t *const events[])
{
    uint8_t expected[128], buffer[130];
    unsigned total = 0;
    for (unsigned i = 0; i < h; ++i) {
        unsigned x = initial[i];
        total += lens[i];
        if (x >= s || lens[i] > 65536 || total > 262144) return 0;
        for (unsigned j = 0; j < lens[i]; ++j) {
            unsigned e = events[i][j];
            if (e >= a) return 0;
            x = rows[e][x];
            if (x >= s) return 0;
        }
        expected[i] = (uint8_t)x;
    }
    for (unsigned i = 0; i < 130; ++i) buffer[i] = 173;
    for (unsigned i = 0; i < h; ++i) buffer[i+1] = (uint8_t)(255-expected[i]);
    kernel(s, a, rows, h, initial, events, lens, buffer+1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned wanted = i > 0 && i <= h ? expected[i-1] : 173;
        if (buffer[i] != wanted) {
            printf("failure batch %u S %u A %u H %u buffer %u expected %u got %u\n",
                   calls, s, a, h, i, wanted, (unsigned)buffer[i]);
            return 0;
        }
    }
    ++calls;
    histories += h;
    transitions += total;
    return 1;
}

/* Some rows end exactly at an array boundary, others use odd offsets. */
static void permutations(unsigned s, unsigned a)
{
    for (unsigned e = 0; e < a; ++e) {
        uint8_t *dest = storage[e] + (256-s);
        rows[e] = dest;
        for (unsigned x = 0; x < s; ++x) {
            unsigned v = (e & 1) ? s-1-x : x;
            dest[x] = (uint8_t)((v + 5*e + 1) % s);
        }
    }
}

static int binary_maps(void)
{
    for (unsigned i = 0; i < 128; ++i) {
        starts[i] = (uint8_t)(i >> 6);
        lens[i] = 69;
        streams[i] = data + 69*i;
        for (unsigned j = 0; j < 69; ++j)
            data[69*i+j] = (uint8_t)((i >> (j%6)) & 1);
    }
    rows[0] = storage[0];
    rows[1] = storage[1];
    for (unsigned map = 0; map < 16; ++map) {
        for (unsigned bit = 0; bit < 4; ++bit)
            storage[bit/2][bit%2] = (uint8_t)((map >> bit) & 1);
        if (!verify(2, 2, 128, starts, streams)) return 0;
    }
    return 1;
}

static int large(unsigned s, unsigned a, unsigned h)
{
    permutations(s, a);
    for (unsigned j = 0; j < 262144; ++j) {
        unsigned v = (j/8 + 17*(j/111) + 71*(j/4093));
        data[j] = a == 2 ? (uint8_t)((v >> (j%8)) & 1)
                          : (uint8_t)((v + 31*j) % a);
    }
    for (unsigned i = 0; i < h; ++i) {
        starts[i] = (uint8_t)((i*41 + 9) % s);
        lens[i] = 262144 / h;
        streams[i] = data + i*lens[i];
    }
    return verify(s, a, h, starts, streams);
}

static int ragged(void)
{
    const unsigned sizes[] = {2, 3, 5, 15, 16, 17, 63, 129, 255, 256};
    const unsigned alphabets[] = {1, 2, 3, 4, 7, 17, 256};
    const unsigned lengths[] = {0, 1, 7, 8, 23, 24, 32, 17, 111, 2111,
                                734, 65, 3333, 1029, 8191, 12, 13, 97};
    uint32_t v = 1;
    for (unsigned i = 0; i < sizeof sizes / sizeof sizes[0]; ++i) {
        for (unsigned j = 0; j < sizeof alphabets / sizeof alphabets[0]; ++j) {
            unsigned s = sizes[i], a = alphabets[j];
            permutations(s, a);
            unsigned h = 14 + (i+j)%5;
            unsigned end = 262144;
            for (unsigned k = 0; k < h; ++k) {
                starts[k] = (uint8_t)((11*k + 3*j) % s);
                lens[k] = lengths[k];
                end -= lens[k];
                streams[k] = data + end;
                for (unsigned p = end; p < end + lens[k]; ++p) {
                    v = v * UINT32_C(1664525) + UINT32_C(1013904223);
                    data[p] = (uint8_t)((v >> 16) % a);
                }
            }
            if (!verify(s, a, h, starts, streams)) return 0;
            for (unsigned e = 0; e < a; ++e)
                for (unsigned u = 0; u < s; ++u) {
                    v = v * UINT32_C(1664525) + UINT32_C(1013904223);
                    storage[e][256-s+u] = (uint8_t)((v >> 16) % s);
                }
            if (!verify(s, a, h, starts, streams)) return 0;
        }
    }
    return 1;
}

static int probes(void)
{
    /* The two extremes agree. A hidden survivor prevents a valid shortcut. */
    rows[0] = rows[1] = storage[0];
    for (unsigned x = 0; x < 32; ++x) storage[0][x] = (uint8_t)(x == 30 ? x : 0);
    for (unsigned k = 0; k < 32; ++k) {
        lens[k] = 513;
        streams[k] = data;
        starts[k] = (uint8_t)k;
    }
    for (unsigned j = 0; j < 513; ++j) data[j] = (uint8_t)(j%2);
    if (!verify(32, 2, 32, starts, streams)) return 0;
    /* A nonconstant transition loses the initial state after five events. */
    rows[1] = storage[1];
    for (unsigned e = 0; e < 2; ++e)
        for (unsigned x = 0; x < 32; ++x)
            storage[e][x] = (uint8_t)((2*x + e) % 32);
    if (!verify(32, 2, 32, starts, streams)) return 0;
    for (unsigned k = 0; k < 32; ++k) lens[k] = 4096;
    for (unsigned j = 513; j < 4096; ++j) data[j] = (uint8_t)(j%2);
    if (!verify(32, 2, 32, starts, streams)) return 0;
    /* Resets with different suffix lengths among permutation-only streams. */
    permutations(32, 3);
    for (unsigned x = 0; x < 32; ++x) storage[2][224+x] = 19;
    for (unsigned k = 0; k < 32; ++k) {
        lens[k] = 4096;
        streams[k] = data + k*4096;
        for (unsigned j = 0; j < 4096; ++j) data[k*4096+j] = (uint8_t)(j%2);
        if (k%5) data[k*4096+4095-k] = 2;
    }
    return verify(32, 3, 32, starts, streams);
}

int main(void)
{
    permutations(1, 1);
    if (!verify(1, 1, 0, starts, streams)) return 1;
    for (unsigned k = 0; k < 128; ++k) streams[k] = data;
    if (!verify(1, 1, 128, starts, streams)) return 1;
    permutations(256, 256);
    if (!verify(256, 256, 128, starts, streams)) return 1;
    /* Row pointers, event pointers, initial states and event bytes can alias. */
    for (unsigned k = 0; k < 128; ++k) lens[k] = 256 - k;
    if (!verify(256, 256, 128, rows[7], rows)) return 1;
    if (!binary_maps() || !ragged() || !probes()) return 1;
    if (!large(256, 2, 4) || !large(256, 256, 128) ||
        !large(16, 8, 4) || !large(256, 16, 4) ||
        !large(255, 1, 4) || !large(1, 256, 4)) return 1;
    /* A single long chain and two short, unaligned partial aliases. */
    permutations(127, 2);
    lens[0] = 65536;
    streams[0] = data;
    starts[0] = 126;
    for (unsigned j = 0; j < 65536; ++j) data[j] = (uint8_t)((j%7) < 3);
    for (unsigned h = 1; h <= 3; ++h) {
        if (h > 1) {
            starts[h-1] = (uint8_t)h;
            lens[h-1] = 9+h;
            streams[h-1] = data + 2*h - 1;
        }
        if (!verify(127, 2, h, starts, streams)) return 1;
    }
    /* Every binary word gets the last eight positions of a long stream. */
    for (unsigned batch = 0; batch < 2; ++batch) {
        for (unsigned i = 0; i < 128; ++i) {
            unsigned word = 128*batch + i;
            streams[i] = data + i*1024;
            starts[i] = (uint8_t)(word % 127);
            lens[i] = 1024;
            for (unsigned j = 0; j < 1024; ++j)
                data[i*1024+j] = (uint8_t)(j < 1016 ? 0 : (word >> (1023-j)) & 1);
        }
        if (!verify(127, 2, 128, starts, streams)) return 1;
    }
    printf("PASS %u batches, %u histories, %u reference transitions\n",
           calls, histories, transitions);
    return 0;
}
