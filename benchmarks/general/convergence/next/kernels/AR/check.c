#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint8_t transitions[256][256], tape[262144], initial[128];
static const uint8_t *table[256], *events[128];
static unsigned length[128];
static unsigned calls, histories;
static uint32_t steps, sequence = 17;

static unsigned draw(unsigned bound)
{
    sequence = sequence * 1664525u + 1013904223u;
    return (sequence >> 8) % bound;
}

static int check(const char *name, unsigned S, unsigned A, unsigned H,
                 const uint8_t start[])
{
    static uint8_t saved[256][256], logs[262144];
    const uint8_t *prior_rows[256], *prior_events[128];
    unsigned prior_n[128];
    uint8_t seeds[128], expected[128], guarded[130];
    uint32_t total = 0;
    for (unsigned j = 0; j < 130; ++j)
        guarded[j] = (uint8_t)(j + 113);
    for (unsigned a = 0; a < A; ++a) {
        prior_rows[a] = table[a];
        for (unsigned x = 0; x < S; ++x) {
            if (table[a][x] >= S)
                return 0;
            saved[a][x] = table[a][x];
        }
    }
    for (unsigned i = 0; i < H; ++i) {
        prior_events[i] = events[i];
        prior_n[i] = length[i];
        unsigned state = seeds[i] = start[i];
        if (state >= S || length[i] > 65536 || total + length[i] > 262144)
            return 0;
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned event = events[i][j];
            if (event >= A)
                return 0;
            logs[total++] = (uint8_t)event;
            state = table[event][state];
        }
        expected[i] = (uint8_t)state;
        guarded[i + 1] = (uint8_t)(255 - state);
    }

    kernel(S, A, table, H, start, events, length, guarded + 1);
    ++calls;
    histories += H;
    steps += total;
    for (unsigned i = 0; i < 130; ++i) {
        uint8_t want = (i && i <= H) ? expected[i - 1] : (uint8_t)(i + 113);
        if (guarded[i] != want) {
            fprintf(stderr, "%s call %u byte %u got %u expected %u\n",
                    name, calls, i, (unsigned)guarded[i], (unsigned)want);
            return 0;
        }
    }
    for (unsigned a = 0; a < A; ++a) {
        if (table[a] != prior_rows[a])
            return 0;
        for (unsigned x = 0; x < S; ++x)
            if (table[a][x] != saved[a][x])
                return 0;
    }
    total = 0;
    for (unsigned i = 0; i < H; ++i) {
        if (start[i] != seeds[i] || events[i] != prior_events[i] || length[i] != prior_n[i])
            return 0;
        for (unsigned j = 0; j < length[i]; ++j)
            if (events[i][j] != logs[total++])
                return 0;
    }
    return 1;
}

static void setup(unsigned S, unsigned A, unsigned H, unsigned n)
{
    for (unsigned a = 0; a < A; ++a) {
        table[a] = transitions[a];
        for (unsigned x = 0; x < S; ++x)
            transitions[a][x] = (uint8_t)((x + a) % S);
    }
    for (unsigned i = 0; i < H; ++i) {
        initial[i] = (uint8_t)(i % S);
        events[i] = tape + i * n;
        length[i] = n;
        for (unsigned j = 0; j < n; ++j)
            tape[i * n + j] = (uint8_t)draw(A);
    }
}

static int small(void)
{
    /* Every two-symbol table on three states. All four-event words and
       all starts, after common per-word prefixes of sixty events. */
    setup(3, 2, 48, 64);
    for (unsigned w = 0; w < 16; ++w) {
        for (unsigned j = 0; j < 4; ++j)
            tape[w * 192 + 60 + j] = (uint8_t)((w >> j) & 1);
        for (unsigned x = 0; x < 3; ++x)
            events[3 * w + x] = tape + w * 192;
    }
    for (unsigned code = 0; code < 729; ++code) {
        unsigned k = code;
        for (unsigned a = 0; a < 2; ++a)
            for (unsigned x = 0; x < 3; ++x) {
                transitions[a][x] = (uint8_t)(k % 3);
                k /= 3;
            }
        if (!check("three states", 3, 2, 48, initial))
            return 0;
    }
    return 1;
}

static int limits(void)
{
    setup(1, 1, 0, 0);
    if (!check("empty", 1, 1, 0, initial))
        return 0;
    setup(256, 256, 0, 0);
    if (!check("empty batch", 256, 256, 0, initial))
        return 0;
    setup(1, 256, 128, 11);
    if (!check("singleton", 1, 256, 128, initial))
        return 0;
    setup(2, 2, 3, 1024);
    if (!check("binary permutations", 2, 2, 3, initial))
        return 0;
    setup(4, 1, 4, 64);
    for (unsigned i = 0; i < 4; ++i)
        transitions[0][i] = (uint8_t)(i / 2);
    if (!check("four probes cover the domain", 4, 1, 4, initial))
        return 0;
    setup(256, 1, 128, 0);
    if (!check("empty histories", 256, 1, 128, initial))
        return 0;
    setup(256, 256, 4, 65536);
    tape[262143] = 255;
    if (!check("largest", 256, 256, 4, initial))
        return 0;
    for (unsigned x = 0; x < 256; ++x)
        transitions[255][x] = 255;
    if (!check("reset to 255", 256, 256, 4, initial))
        return 0;
    setup(256, 256, 128, 256);
    for (unsigned i = 0; i < 128; ++i) {
        events[i] = transitions[0];
        table[i] = transitions[0];
    }
    if (!check("input aliases", 256, 256, 128, transitions[0]))
        return 0;

    /* Deliberately offset, ending at exact array bounds. Only state 2
       survives the deceptive row. All four probes give the wrong answer. */
    uint8_t row[6] = {255, 0, 0, 2, 0, 0};
    uint8_t stream[257] = {0};
    setup(5, 1, 5, 256);
    table[0] = row + 1;
    for (unsigned i = 0; i < 5; ++i)
        events[i] = stream + 1;
    return check("hidden survivor", 5, 1, 5, initial);
}

static int proofs(void)
{
    setup(16, 3, 10, 256);
    for (unsigned x = 0; x < 16; ++x)
        transitions[2][x] = (uint8_t)(x / 2);
    for (unsigned i = 0; i < 10; ++i) {
        length[i] = i == 0 ? 64 : i == 1 ? 96 : 256;
        for (unsigned j = 0; j < length[i]; ++j)
            tape[i * 256 + j] = j + 4 >= length[i] ? 2 : 1;
    }
    tape[2559] = 1;
    if (!check("budget and reuse", 16, 3, 10, initial))
        return 0;

    /* A two-event collapse without a constant row, followed by rotations. */
    setup(32, 3, 8, 512);
    for (unsigned x = 0; x < 32; ++x) {
        transitions[0][x] = (uint8_t)(x % 8);
        transitions[2][x] = x < 8 ? 9 : 17;
    }
    for (unsigned i = 0; i < 8; ++i) {
        for (unsigned j = 0; j < 512; ++j)
            tape[i * 512 + j] = 1;
        tape[i * 512 + 508] = 0;
        tape[i * 512 + 509] = 2;
    }
    if (!check("constant prefix", 32, 3, 8, initial))
        return 0;

    /* Multiplicity tags must not wrap after 255 steps. */
    setup(8, 2, 1, 65536);
    for (unsigned x = 0; x < 8; ++x)
        transitions[1][x] = (uint8_t)(x ? x - 1 : 0);
    for (unsigned j = 0; j < 65536; ++j)
        tape[j] = (uint8_t)(j % 128 == 0);
    if (!check("long contraction", 8, 2, 1, initial))
        return 0;

    /* Nonzero hidden survivors, no collapse before the work limit. */
    setup(64, 1, 4, 1024);
    transitions[0][21] = transitions[0][42] = transitions[0][63] = 0;
    if (!check("false agreement", 64, 1, 4, initial))
        return 0;

    setup(29, 5, 128, 128);
    for (unsigned i = 1; i < 128; ++i) {
        initial[i] = initial[0];
        for (unsigned j = 0; j < 128; ++j)
            tape[128 * i + j] = tape[j];
        if (i % 2 == 0)
            events[i] = events[0];
    }
    if (!check("copy chain", 29, 5, 128, initial))
        return 0;
    tape[16383] = (uint8_t)((tape[127] + 1) % 5);
    return check("last byte differs", 29, 5, 128, initial);
}

static int mixed(void)
{
    for (unsigned trial = 0; trial < 96; ++trial) {
        unsigned S = 2 + draw(255), A = 1 + draw(256), H = 1 + draw(128);
        setup(S, A, H, 512);
        for (unsigned i = 0; i < H; ++i) {
            length[i] = draw(513);
            initial[i] = (uint8_t)draw(S);
            if (i && i % 6 == 0)
                events[i] = events[i - 1];
            if (i % 7 == 0)
                length[i] = i % 10;
        }
        for (unsigned a = 0; a < A; ++a) {
            unsigned mode = trial % 6;
            for (unsigned x = 0; x < S; ++x) {
                unsigned y = transitions[a][x];
                if (mode == 1)
                    y = draw(S);
                if (mode == 2)
                    y = draw(1 + a % S);
                if (mode == 3 && a % 8 == 0)
                    y = 0;
                if (mode == 4)
                    y = a % 2 ? x : x / 2;
                if (mode == 5)
                    y = x == S / 2 ? x : 1 % S;
                transitions[a][x] = (uint8_t)y;
            }
        }
        if (!check("ragged", S, A, H, initial))
            return 0;
    }
    return 1;
}

int main(void)
{
    if (!small() || !limits() || !proofs() || !mixed()) {
        fprintf(stderr, "failed near call %u\n", calls);
        return 1;
    }
    printf("Passed %u batches, %u histories, %lu reference transitions.\n",
           calls, histories, (unsigned long)steps);
    return 0;
}
