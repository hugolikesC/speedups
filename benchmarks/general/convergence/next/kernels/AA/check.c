#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

/* Fixed test fixtures. Rows and several streams end exactly at a boundary. */
static uint8_t bank[256][257], tape[262144], initial[128];
static const uint8_t *rows[256], *streams[128];
static unsigned lengths[128], batches;
static uint32_t histories;

static int compare(unsigned S, unsigned A, const uint8_t *const table[],
                   unsigned H, const uint8_t starts[], const uint8_t *const input[])
{
    uint8_t want[128], guard[130];
    uint32_t total = 0;
    ++batches;
    histories += H;
    for (unsigned i = 0; i < 130; ++i) guard[i] = 193;
    for (unsigned i = 0; i < H; ++i) {
        unsigned x = starts[i];
        total += lengths[i];
        if (x >= S || lengths[i] > 65536 || total > 262144) {
            printf("invalid fixture in batch %u\n", batches);
            return 1;
        }
        for (unsigned j = 0; j < lengths[i]; ++j) {
            unsigned e = input[i][j];
            if (e >= A || table[e][x] >= S) {
                printf("invalid transition in batch %u\n", batches);
                return 1;
            }
            x = table[e][x];
        }
        want[i] = (uint8_t)x;
        guard[1 + i] = (uint8_t)(255 - x);
    }
    kernel(S, A, table, H, starts, input, lengths, guard + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned expected = i && i <= H ? want[i - 1] : 193;
        if (guard[i] != expected) {
            printf("batch %u S=%u A=%u H=%u buffer slot %u got %u expected %u\n",
                   batches, S, A, H, i, (unsigned)guard[i], expected);
            return 1;
        }
    }
    return 0;
}

static int run(unsigned S, unsigned A, unsigned H)
{
    return compare(S, A, rows, H, initial, streams);
}

static uint8_t *row(unsigned e, unsigned S)
{
    uint8_t *p = bank[e] + (257 - S);
    rows[e] = p;
    return p;
}

static void permutations(unsigned S, unsigned A)
{
    for (unsigned e = 0; e < A; ++e) {
        uint8_t *p = row(e, S);
        for (unsigned x = 0; x < S; ++x) {
            unsigned y = e % 2 ? S - 1 - x : x;
            p[x] = (uint8_t)((y + e + 1) % S);
        }
    }
}

/* Each pair of transition functions on two or three states, all length
   four binary suffixes and all input states. Identity prefix, shared bytes. */
static int exhaustive(unsigned S)
{
    unsigned maps = S == 2 ? 4 : 27;
    for (unsigned k = 0; k < 16; ++k) {
        uint8_t *p = tape + 65 * k;
        for (unsigned j = 0; j < 61; ++j) p[j] = 2;
        for (unsigned j = 0; j < 4; ++j) p[61 + j] = (uint8_t)((k >> j) & 1);
        for (unsigned s = 0; s < S; ++s) {
            unsigned i = k * S + s;
            streams[i] = p;
            lengths[i] = 65;
            initial[i] = (uint8_t)s;
        }
    }
    uint8_t *id = row(2, S);
    for (unsigned s = 0; s < S; ++s) id[s] = (uint8_t)s;
    for (unsigned k = 0; k < maps * maps; ++k) {
        unsigned code = k;
        for (unsigned e = 0; e < 2; ++e) {
            uint8_t *p = row(e, S);
            for (unsigned s = 0; s < S; ++s) {
                p[s] = (uint8_t)(code % S);
                code /= S;
            }
        }
        if (run(S, 3, S * 16)) return 1;
    }
    return 0;
}

static int suffixes(void)
{
    const unsigned sizes[] = {63, 64, 127, 128, 511, 512, 992, 1024, 4096};
    uint8_t *false_pair = row(0, 16), *reset = row(1, 16);
    uint8_t *contract = row(2, 16), *id = row(3, 16);
    for (unsigned i = 0; i < 16; ++i) {
        false_pair[i] = (uint8_t)(i == 15 ? 0 : i);
        reset[i] = 13;
        contract[i] = (uint8_t)(i / 2);
        id[i] = (uint8_t)i;
    }
    for (unsigned k = 0; k < sizeof sizes / sizeof sizes[0]; ++k) {
        unsigned n = sizes[k];
        for (unsigned i = 0; i < 64; ++i) {
            uint8_t *p = tape + i * n;
            for (unsigned j = 0; j < n; ++j) p[j] = 3;
            if (i < 16) p[n - 1] = 0; /* agreement at 0 and 15 is insufficient */
            else if (i < 32) {
                p[n - 5] = 1;
                p[n - 2] = 2;
            } else if (i < 48) {
                p[n - n / 32 - (i % 2)] = 1;
                p[n - 1] = 0;
            } else {
                for (unsigned j = 0; j < 4; ++j) p[n - 3 * j - 1] = 2;
            }
            streams[i] = p;
            lengths[i] = n;
            initial[i] = (uint8_t)(i % 16);
        }
        if (run(16, 4, 64)) return 1;
    }
    return 0;
}

static int certificates(void)
{
    static const uint8_t a[4] = {0, 2, 0, 2};
    static const uint8_t b[4] = {3, 1, 3, 2};
    rows[0] = a;
    rows[1] = b;
    for (unsigned i = 0; i < 64; ++i)
        tape[i] = (uint8_t)(i >= 60 && (i & 1));
    for (unsigned s = 0; s < 4; ++s) {
        streams[s] = tape;
        initial[s] = (uint8_t)s;
        lengths[s] = 64;
    }
    if (run(4, 2, 4)) return 1;

    /* The witnesses agree through increasing and decreasing rows, with
       too many states to certify by checking each trajectory. */
    uint8_t *reverse = row(0, 256), *shrink = row(1, 256);
    for (unsigned i = 0; i < 256; ++i) {
        reverse[i] = (uint8_t)(255 - i);
        shrink[i] = (uint8_t)(i / 16);
    }
    for (unsigned s = 0; s < 128; ++s) {
        streams[s] = tape;
        initial[s] = (uint8_t)(2 * s);
        lengths[s] = 64;
    }
    return run(256, 2, 128);
}

static int boundaries(void)
{
    static const unsigned sizes[] =
        {0, 1, 14, 15, 16, 17, 29, 63, 64, 65, 66, 255, 511, 1025, 2049, 4097};
    static const unsigned dims[][2] = {{1,256}, {256,256}, {64,16}, {65,16}, {256,8}};
    permutations(1, 1);
    if (run(1, 1, 0)) return 1;

    for (unsigned k = 0; k < sizeof dims / sizeof dims[0]; ++k) {
        unsigned S = dims[k][0], A = dims[k][1];
        permutations(S, A);
        for (unsigned j = 0; j < sizeof tape; ++j)
            tape[j] = (uint8_t)((j * 23u + j / 37u + 255u) % A);
        for (unsigned i = 0; i < 128; ++i) {
            lengths[i] = sizes[i % 16];
            streams[i] = lengths[i] ? tape + (sizeof tape - lengths[i]) : tape;
            initial[i] = (uint8_t)((255 - i) % S);
        }
        if (run(S, A, 128)) return 1;
        for (unsigned i = 0; i < 4; ++i) {
            lengths[i] = 65536;
            streams[i] = tape + 65536u * i;
        }
        if (run(S, A, 4) || run(S, A, 1)) return 1;
    }

    permutations(32, 4);
    for (unsigned i = 0; i < 4097; ++i) tape[i] = (uint8_t)((i + i / 11) % 4);
    for (unsigned total = 4095; total <= 4097; ++total) {
        for (unsigned H = 1; H <= 7; ++H) {
            for (unsigned i = 0; i < H; ++i) {
                streams[i] = tape;
                lengths[i] = total / H + (i < total % H);
                initial[i] = (uint8_t)i;
            }
            if (run(32, 4, H)) return 1;
        }
    }

    /* A single exceptional state survives both endpoint probes. */
    uint8_t *p = row(0, 256);
    for (unsigned x = 0; x < 256; ++x) p[x] = x == 143 ? 143 : 0;
    for (unsigned j = 0; j < 65536; ++j) tape[j] = 0;
    for (unsigned i = 0; i < 4; ++i) {
        initial[i] = 143;
        lengths[i] = 65536u >> (3 * i);
        streams[i] = tape;
    }
    if (run(256, 1, 4)) return 1;

    /* All pointer lists, starts and event bytes share the same row data. */
    permutations(128, 128);
    for (unsigned i = 0; i < 128; ++i) {
        if (i % 3 == 0) rows[i] = rows[0];
        lengths[i] = i + 1;
    }
    return compare(128, 128, rows, 128, rows[0], rows);
}

static int varied(void)
{
    uint32_t seq = 17;
    for (unsigned k = 0; k < 80; ++k) {
        unsigned S = 2 + k * 37 % 255, A = 1 + k * 13 % 37;
        unsigned H = 1 + k * 13 % 35;
        for (unsigned e = 0; e < A; ++e) {
            uint8_t *p = row(e, S);
            for (unsigned s = 0; s < S; ++s) {
                seq = seq * 1664525u + 1013904223u;
                p[s] = (uint8_t)((seq >> 12) % S);
            }
        }
        unsigned at = 0;
        for (unsigned i = 0; i < H; ++i) {
            initial[i] = (uint8_t)((i * 17 + k) % S);
            lengths[i] = (k * 139 + i * 719) % 3073;
            streams[i] = tape + at;
            for (unsigned j = 0; j < lengths[i]; ++j) {
                seq = seq * 1664525u + 1013904223u;
                tape[at++] = (uint8_t)((seq >> 12) % A);
            }
        }
        if (run(S, A, H)) return 1;
    }
    return 0;
}

int main(void)
{
    if (exhaustive(2) || exhaustive(3) || suffixes() || certificates() ||
        boundaries() || varied())
        return 1;
    printf("matched %u batches, %lu histories\n", batches, (unsigned long)histories);
    return 0;
}
