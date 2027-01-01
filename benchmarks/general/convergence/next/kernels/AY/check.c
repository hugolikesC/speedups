#include <stdint.h>
#include <stdio.h>

void kernel(unsigned, unsigned, const uint8_t *const [], unsigned,
            const uint8_t [], const uint8_t *const [], const unsigned [], uint8_t []);

static uint8_t rows[256][256], tape[65536], initial[128];
static const uint8_t *transitions[256], *streams[128];
static unsigned sizes[128], batches, histories;
static uint32_t steps;

static int compare(unsigned s, unsigned a, const uint8_t *const t[], unsigned h,
                   const uint8_t start[], const uint8_t *const p[], const unsigned len[])
{
    uint8_t expected[128], out[130];
    uint32_t total = 0;
    for (unsigned i = 0; i < 130; ++i)
        out[i] = (uint8_t)(i + 41);
    for (unsigned i = 0; i < h; ++i) {
        if (len[i] > 65536 || start[i] >= s)
            return 0;
        total += len[i];
        uint8_t x = start[i];
        for (unsigned j = 0; j < len[i]; ++j) {
            unsigned op = p[i][j];
            if (op >= a || t[op][x] >= s)
                return 0;
            x = t[op][x];
        }
        expected[i] = x;
    }
    if (total > 262144)
        return 0;
    kernel(s, a, t, h, start, p, len, out + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = i && i <= h ? expected[i - 1] : (uint8_t)(i + 41);
        if (out[i] != want) {
            printf("Mismatch batch %u S=%u A=%u H=%u output offset %d got %u want %u\n",
                   batches, s, a, h, (int)i - 1, (unsigned)out[i], want);
            return 0;
        }
    }
    ++batches;
    histories += h;
    steps += total;
    return 1;
}

/* Every two-event transition table on up to three states, every start,
   every four-event suffix. At length 128 the suffix probe has depth four. */
static int exhaustive(void)
{
    uint8_t text[16][128];
    for (unsigned w = 0; w < 16; ++w) {
        for (unsigned j = 0; j < 124; ++j)
            text[w][j] = (uint8_t)((j % (w + 1)) & 1);
        for (unsigned j = 0; j < 4; ++j)
            text[w][124 + j] = (uint8_t)((w >> j) & 1);
    }
    for (unsigned s = 1; s <= 3; ++s) {
        unsigned maps = 1;
        for (unsigned j = 0; j < 2 * s; ++j)
            maps *= s;
        for (unsigned i = 0; i < 16 * s; ++i) {
            initial[i] = (uint8_t)(i % s);
            streams[i] = text[i / s];
            sizes[i] = 128;
        }
        for (unsigned code = 0; code < maps; ++code) {
            unsigned digits = code;
            for (unsigned j = 0; j < 2 * s; ++j) {
                rows[j / s][j % s] = (uint8_t)(digits % s);
                digits /= s;
            }
            if (!compare(s, 2, transitions, 16 * s, initial, streams, sizes))
                return 0;
        }
    }
    return 1;
}

static int focused(void)
{
    const uint8_t zero[] = {0};
    const uint8_t *one[] = {zero};
    const unsigned empty[] = {0};
    if (!compare(1, 1, one, 0, zero, one, empty) ||
        !compare(1, 1, one, 1, zero, one, empty) ||
        !compare(256, 256, transitions, 0, initial, streams, sizes))
        return 0;

    /* State 1 occurs on verified and unverified paths at different offsets.
       The two endpoint probes agree, yet entry state 2 exits at state 1. */
    const uint8_t f[] = {0, 1, 2, 0}, g[] = {0, 0, 1, 0}, id[] = {0, 1, 2, 3};
    const uint8_t *t[] = {f, g, id};
    uint8_t text[128];
    for (unsigned i = 0; i < 128; ++i)
        text[i] = 2;
    text[124] = 0;
    text[125] = 1;
    for (unsigned i = 0; i < 4; ++i) {
        streams[i] = text;
        sizes[i] = 128;
    }
    if (!compare(4, 3, t, 4, id, streams, sizes))
        return 0;

    /* Maximum event volume, full 256-state cycle, tails and empty histories. */
    for (unsigned i = 0; i < 128; ++i) {
        initial[i] = (uint8_t)(255 - i);
        streams[i] = tape;
        sizes[i] = i < 4 ? 65536 : 0;
    }
    for (unsigned j = 0; j < 65536; ++j)
        tape[j] = 0;
    for (unsigned x = 0; x < 256; ++x)
        rows[0][x] = (uint8_t)(x + 1);
    if (!compare(256, 1, transitions, 128, initial, streams, sizes))
        return 0;
    rows[0][255] = 229;
    sizes[1] = 65535;
    sizes[2] = 255;
    sizes[3] = 256;
    sizes[4] = 257;
    if (!compare(256, 1, transitions, 128, initial, streams, sizes))
        return 0;

    /* Exact periods, different rotations, off-grid interruptions and
       several distinct runs sharing the scratch inverse. */
    for (unsigned op = 0; op < 256; ++op)
        for (unsigned x = 0; x < 256; ++x)
            rows[op][x] = (uint8_t)(x + (op == 0 ? 1 : op == 255 ? 17 : 0));
    for (unsigned d = 1; d <= 16; ++d) {
        for (unsigned j = 0; j < 65536; ++j)
            tape[j] = (uint8_t)(j % d);
        streams[1] = tape + 1;
        if (!compare(256, 256, transitions, 5, initial, streams, sizes))
            return 0;
        for (unsigned j = 101; j < 3301; ++j)
            tape[j] = 255;
        tape[55] = tape[44114] = tape[65535] = 255;
        if (!compare(256, 256, transitions, 5, initial, streams, sizes))
            return 0;
    }

    /* A late reset, a merging row and a nonconstant early collision
       followed by many disjoint paths that exhaust the certificate budget. */
    for (unsigned x = 0; x < 256; ++x) {
        rows[0][x] = (uint8_t)(x == 255 ? 0 : x);
        rows[1][x] = (uint8_t)(x / 2);
        rows[2][x] = 247;
        rows[3][x] = (uint8_t)x;
    }
    for (unsigned j = 0; j < 1024; ++j)
        tape[j] = 3;
    tape[992] = 0;
    tape[1023] = 2;
    sizes[0] = 1024;
    if (!compare(256, 4, transitions, 1, initial, streams, sizes))
        return 0;
    tape[992] = 3;
    if (!compare(256, 4, transitions, 1, initial, streams, sizes))
        return 0;
    for (unsigned j = 992; j < 1024; ++j)
        tape[j] = 1;
    if (!compare(256, 4, transitions, 1, initial, streams, sizes))
        return 0;
    /* Exercise the last bit of the 64-level proof with ample fuel. */
    for (unsigned j = 0; j < 65536; ++j)
        tape[j] = j < 65472 ? 3 : 1;
    sizes[0] = 65536;
    if (!compare(256, 4, transitions, 1, initial, streams, sizes))
        return 0;

    /* The event pointer array is also the table. Starts alias a row. */
    for (unsigned i = 0; i < 128; ++i) {
        sizes[i] = i + 1;
        for (unsigned j = 0; j < 128; ++j)
            rows[i][j] = (uint8_t)((i + 3 * j) % 128);
    }
    return compare(128, 128, transitions, 128, rows[0], transitions, sizes);
}

static int boundaries(void)
{
    /* Aliased two-byte rows. Every stream ends at the end of the buffer. */
    const uint8_t stay[] = {0, 1}, toggle[] = {1, 0};
    const uint8_t *t[256];
    for (unsigned i = 0; i < 256; ++i)
        t[i] = i == 255 ? toggle : stay;
    uint8_t end[257];
    for (unsigned i = 0; i < 257; ++i)
        end[i] = (uint8_t)((i % 5 == 0 || i % 17 == 0) ? 255 : i % 19);
    for (unsigned i = 0; i < 128; ++i) {
        sizes[i] = 130 + i;
        streams[i] = end + (257 - sizes[i]);
        initial[i] = (uint8_t)(i % 2);
    }
    return compare(2, 256, t, 128, initial, streams, sizes);
}

static uint32_t draw(void)
{
    static uint32_t state = 73;
    state = (uint32_t)((uint64_t)state * 1664525u + 1013904223u);
    return state >> 8;
}

static int varied(void)
{
    const unsigned edges[] = {0, 1, 7, 8, 23, 24, 25, 63, 127, 128, 129,
                              255, 256, 257, 2047, 2048, 2049};
    for (unsigned round = 0; round < 64; ++round) {
        unsigned s = 2 + draw() % 255, a = 2 + draw() % 255;
        unsigned h = 1 + (round * 71) % 128;
        for (unsigned op = 0; op < a; ++op) {
            unsigned shift = draw() % s;
            for (unsigned x = 0; x < s; ++x)
                rows[op][x] = (uint8_t)(round % 3 ? draw() % s : (x + shift) % s);
        }
        for (unsigned j = 0; j < 4096; ++j)
            tape[j] = (uint8_t)(draw() % a);
        for (unsigned i = 0; i < h; ++i) {
            sizes[i] = i < sizeof edges / sizeof edges[0] ? edges[i] : draw() % 1024;
            initial[i] = (uint8_t)(draw() % s);
            streams[i] = tape + draw() % 2048;
        }
        if (!compare(s, a, transitions, h, initial, streams, sizes))
            return 0;
    }
    return 1;
}

int main(void)
{
    for (unsigned op = 0; op < 256; ++op)
        transitions[op] = rows[op];
    if (!exhaustive() || !focused() || !boundaries() || !varied()) {
        puts("FAILED");
        return 1;
    }
    printf("Passed %u batches, %u histories, %lu direct transitions.\n",
           batches, histories, (unsigned long)steps);
    return 0;
}
