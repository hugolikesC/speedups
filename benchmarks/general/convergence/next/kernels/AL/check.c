#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t matrix[256][256], tape[262144], initial[128];
static const uint8_t *rows[256], *streams[128];
static unsigned sizes[128], batches;
static uint32_t histories, transitions;

static int compare(unsigned S, unsigned A, unsigned H, const uint8_t *start)
{
    uint8_t expected[128], guard[130];
    uint32_t count = 0;
    ++batches;
    for (unsigned h = 0; h < H; ++h) {
        unsigned x = start[h];
        count += sizes[h];
        for (unsigned j = 0; j < sizes[h]; ++j)
            x = rows[streams[h][j]][x];
        expected[h] = (uint8_t)x;
    }
    if (count > 262144) {
        puts("Test exceeds the event limit");
        return 0;
    }
    histories += H;
    transitions += count;
    for (unsigned j = 0; j < 130; ++j)
        guard[j] = (uint8_t)(j + 37);
    for (unsigned h = 0; h < H; ++h)
        guard[h + 1] = (uint8_t)(expected[h] ^ 255u);
    kernel(S, A, rows, H, start, streams, sizes, guard + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = (i && i <= H) ? expected[i - 1] : i + 37;
        if (guard[i] != want) {
            printf("Failure in batch %u, buffer index %u, got %u, wanted %u\n",
                   batches, i, (unsigned)guard[i], want);
            return 0;
        }
    }
    return 1;
}

/* Every binary transition table, initial state and word through length five. */
static int exhaustive(void)
{
    for (unsigned bits = 0; bits < 16; ++bits) {
        for (unsigned e = 0; e < 2; ++e)
            for (unsigned s = 0; s < 2; ++s)
                matrix[e][s] = (uint8_t)((bits >> (2 * e + s)) & 1);
        unsigned h = 0;
        for (unsigned n = 0; n <= 5; ++n) {
            for (unsigned word = 0; word < (1u << n); ++word) {
                uint8_t *p = tape + 5 * h;
                for (unsigned j = 0; j < n; ++j)
                    p[j] = (uint8_t)((word >> j) & 1);
                for (unsigned x = 0; x < 2; ++x) {
                    initial[h] = (uint8_t)x;
                    streams[h] = p;
                    sizes[h++] = n;
                }
            }
        }
        if (!compare(2, 2, h, initial))
            return 0;
    }
    return 1;
}

static int boundaries(void)
{
    /* The start array, two table rows and event strings overlap exactly. */
    static const uint8_t tiny[3] = {2, 1, 0};
    static const uint8_t other[3] = {1, 0, 2};
    rows[0] = rows[1] = tiny;
    rows[2] = other;
    for (unsigned h = 0; h < 3; ++h) {
        streams[h] = tiny + h;
        sizes[h] = 3 - h;
    }
    if (!compare(3, 3, 0, tiny) || !compare(3, 3, 3, tiny))
        return 0;
    for (unsigned e = 0; e < 256; ++e)
        rows[e] = matrix[e];

    for (unsigned h = 0; h < 128; ++h) {
        sizes[h] = 0;
        streams[h] = tape;
        initial[h] = (uint8_t)(255 - h);
    }
    if (!compare(256, 256, 128, initial))
        return 0;

    /* Full byte domain, no merging, exact maximum individual and total lengths. */
    for (unsigned e = 0; e < 256; ++e)
        for (unsigned s = 0; s < 256; ++s)
            matrix[e][s] = (uint8_t)(s + e);
    for (uint32_t j = 0; j < 262144; ++j)
        tape[j] = (uint8_t)(j / 7 + j);
    for (unsigned h = 0; h < 4; ++h) {
        streams[h] = tape + (uint32_t)h * 65536;
        sizes[h] = 65536;
    }
    if (!compare(256, 256, 4, initial))
        return 0;
    for (unsigned h = 0; h < 128; ++h) {
        sizes[h] = 2048;
        streams[h] = tape + (h % 3);
    }
    if (!compare(256, 256, 128, initial))
        return 0;
    for (unsigned e = 0; e < 256; ++e)
        matrix[e][0] = 0;
    for (unsigned h = 0; h < 128; ++h)
        initial[h] = 0;
    return compare(1, 256, 128, initial);
}

static int traps(void)
{
    /* Endpoints meet at zero but state 1 remains distinct. Symbol 1 lets
       state 1 join the path one step later. Neither row is constant. */
    matrix[0][0] = matrix[0][2] = matrix[1][0] = matrix[1][2] = 0;
    matrix[0][1] = 1;
    matrix[1][1] = 2;
    for (unsigned j = 0; j < 4096; ++j)
        tape[j] = 0;
    for (unsigned h = 0; h < 12; ++h) {
        streams[h] = tape;
        sizes[h] = 4096;
        initial[h] = (uint8_t)(h % 3);
    }
    if (!compare(3, 2, 12, initial))
        return 0;
    tape[4096 - 40] = 1;
    if (!compare(3, 2, 12, initial))
        return 0;

    /* The last event merges the endpoints and several interior starts
       only on the final step of a probe. State 6 survives a budget cutoff. */
    for (unsigned s = 0; s < 8; ++s) {
        matrix[0][s] = (uint8_t)s;
        matrix[1][s] = (uint8_t)(s == 6 ? 6 : 0);
        initial[s] = (uint8_t)s;
        sizes[s] = 256;
    }
    tape[255] = 1;
    if (!compare(8, 2, 8, initial))
        return 0;

    /* Increasing and decreasing maps, with a reset to a nonzero state. */
    for (unsigned s = 0; s < 17; ++s) {
        matrix[0][s] = (uint8_t)(16 - s);
        matrix[1][s] = (uint8_t)(s == 16 ? s : s + 1);
        matrix[2][s] = 9;
    }
    for (unsigned h = 0; h < 12; ++h) {
        uint8_t *p = tape + 4096 * h;
        streams[h] = p;
        sizes[h] = 4096;
        initial[h] = (uint8_t)h;
        for (unsigned j = 0; j < 4096; ++j)
            p[j] = 0;
        if (h < 5) {
            unsigned distance[] = {0, 1, 31, 255, 256};
            p[4095 - distance[h]] = 2;
        } else {
            for (unsigned j = 0; j < 16; ++j)
                p[4096 - (h - 4) * 25 + j] = 1;
        }
    }
    return compare(17, 3, 12, initial);
}

static uint32_t sequence = 5;

static unsigned draw(unsigned range)
{
    sequence = (sequence * 4051u + 73u) % 65521u;
    return (unsigned)(sequence % range);
}

static int mixed(void)
{
    const unsigned states[] = {2, 3, 5, 11, 41, 127, 255, 256};
    const unsigned alphabets[] = {1, 2, 6, 16, 73, 256};
    const unsigned lengths[] = {0, 1, 8, 31, 32, 33, 63, 64, 65, 255, 256,
                                257, 511, 512, 1023, 1024, 1025, 2048, 4095,
                                4096, 4097, 8193};
    for (unsigned test = 0; test < 72; ++test) {
        unsigned S = states[test % 8], A = alphabets[(test / 3) % 6];
        unsigned H = 1 + test % 23;
        for (unsigned e = 0; e < A; ++e) {
            unsigned shift = draw(S);
            for (unsigned s = 0; s < S; ++s) {
                unsigned x = (s + shift) % S;
                if (test % 3 == 1)
                    x = draw(S);
                if (test % 3 == 2 && e == A - 1)
                    x = shift;
                matrix[e][s] = (uint8_t)x;
            }
        }
        uint32_t offset = 0;
        for (unsigned h = 0; h < H; ++h) {
            initial[h] = (uint8_t)draw(S);
            sizes[h] = lengths[(h + test) % 22];
            streams[h] = tape + offset;
            for (unsigned j = 0; j < sizes[h]; ++j)
                tape[offset++] = (uint8_t)draw(A);
        }
        if (!compare(S, A, H, initial))
            return 0;
    }
    return 1;
}

int main(void)
{
    for (unsigned e = 0; e < 256; ++e)
        rows[e] = matrix[e];
    if (!exhaustive() || !boundaries() || !traps() || !mixed())
        return 1;
    printf("Passed %u batches, %lu histories, %lu reference updates\n",
           batches, (unsigned long)histories, (unsigned long)transitions);
    return 0;
}
