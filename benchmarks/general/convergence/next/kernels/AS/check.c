#include <stdint.h>
#include <stdio.h>

void kernel(unsigned, unsigned, const uint8_t *const [], unsigned,
            const uint8_t [], const uint8_t *const [], const unsigned [], uint8_t []);

enum { MAX_N = 65536, TOTAL = 262144 };
static uint8_t rows[256][257], pool[TOTAL + 1], init[128];
static const uint8_t *table[256], *events[128];
static unsigned length[128], cases, histories, transitions;
static const char *phase;

static void identity(unsigned s, unsigned a) {
    for (unsigned e = 0; e < a; ++e) {
        table[e] = rows[e] + 1;
        for (unsigned x = 0; x < s; ++x) rows[e][1 + x] = (uint8_t)x;
    }
}

static void constant(unsigned e, unsigned s, unsigned target) {
    for (unsigned x = 0; x < s; ++x) rows[e][1 + x] = (uint8_t)target;
}

static int compare(unsigned s, unsigned a, unsigned h, const uint8_t *start) {
    uint8_t expect[128], protected_result[130];
    unsigned total = 0;
    for (unsigned i = 0; i < h; ++i) {
        unsigned x = start[i];
        if (x >= s || length[i] > MAX_N || length[i] > TOTAL - total) return 0;
        total += length[i];
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned e = events[i][j];
            if (e >= a) return 0;
            x = table[e][x];
            if (x >= s) return 0;
        }
        expect[i] = (uint8_t)x;
    }
    for (unsigned i = 0; i < 130; ++i) protected_result[i] = 133;
    kernel(s, a, table, h, start, events, length, protected_result + 1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned wanted = i && i <= h ? expect[i - 1] : 133;
        if (protected_result[i] != wanted) {
            printf("Error %s case %u byte %u got %u expected %u\n", phase,
                   cases, i, (unsigned)protected_result[i], wanted);
            return 0;
        }
    }
    ++cases;
    histories += h;
    transitions += total;
    return 1;
}

static int boundaries(void) {
    phase = "empty and small";
    identity(2, 1);
    for (unsigned i = 0; i < 128; ++i) {
        events[i] = pool;
        length[i] = 0;
        init[i] = (uint8_t)(i % 2);
    }
    if (!compare(2, 1, 0, init) || !compare(2, 1, 128, init)) return 0;
    identity(1, 256);
    for (unsigned i = 0; i < 128; ++i) {
        init[i] = 0;
        length[i] = i;
    }
    if (!compare(1, 256, 128, init)) return 0;
    identity(256, 256);
    for (unsigned i = 0; i < 256; ++i) pool[i] = (uint8_t)i;
    for (unsigned i = 0; i < 128; ++i) {
        length[i] = 256;
        /* History, start vector and table may share the same bytes. */
        table[i] = table[255];
        events[i] = i % 2 ? table[255] : pool;
    }
    if (!compare(256, 256, 128, table[255])) return 0;
    for (unsigned i = 0; i < 256; ++i)
        rows[255][1 + i] = (uint8_t)(255 - i);
    if (!compare(256, 256, 128, table[255])) return 0;
    for (unsigned n = 254; n <= 257; ++n) {
        length[0] = n;
        if (!compare(256, 256, 1, table[255])) return 0;
    }
    return 1;
}

static int small_tables(void) {
    phase = "all three-state binary tables";
    identity(3, 2);
    for (unsigned i = 0; i < 768; ++i)
        pool[i] = (uint8_t)(((i * 13u + i / 7u) ^ (i / 4u)) & 1u);
    for (unsigned i = 0; i < 6; ++i) {
        init[i] = (uint8_t)(i % 3);
        events[i] = pool + (i / 3) * 257;
        length[i] = i < 3 ? 143 : 257;
    }
    for (unsigned config = 0; config < 729; ++config) {
        unsigned code = config;
        for (unsigned e = 0; e < 2; ++e)
            for (unsigned x = 0; x < 3; ++x) {
                rows[e][1 + x] = (uint8_t)(code % 3);
                code /= 3;
            }
        if (!compare(3, 2, 6, init)) return 0;
    }
    return 1;
}

static int sparse(void) {
    phase = "exit codes and window boundaries";
    const unsigned codes[] = {0, 2, 173, 255, 121};
    const unsigned pos[] = {63, 64, 127, 191, 192, 255, 256, 447, 448, 511,
                            2048, 8189, 16383, 16384, 32767, 49152, 65535};
    for (unsigned i = 0; i < 4; ++i) {
        init[i] = (uint8_t)(255 - i);
        events[i] = pool + 1 + i * MAX_N;
        length[i] = MAX_N;
    }
    for (unsigned k = 0; k <= 5; ++k) {
        identity(256, 256);
        for (unsigned c = 0; c < k; ++c)
            for (unsigned x = 0; x < 256; ++x)
                rows[codes[c]][1 + x] = (uint8_t)(x + c + 1);
        for (unsigned j = 0; j < TOTAL; ++j) pool[j + 1] = 37;
        for (unsigned j = 0; j < sizeof(pos) / sizeof(pos[0]); ++j)
            pool[1 + pos[j]] = (uint8_t)codes[j % 5];
        pool[1 + MAX_N + 65535] = (uint8_t)codes[k ? k - 1 : 0];
        for (unsigned j = 0; j < MAX_N; ++j)
            pool[1 + 2 * MAX_N + j] = (uint8_t)codes[j % 5];
        if (!compare(256, 256, 4, init)) return 0;
    }
    phase = "state-dependent exceptions";
    identity(256, 256);
    for (unsigned e = 0; e < 256; ++e)
        rows[e][1 + e] = (uint8_t)(e + 1);
    for (unsigned j = 0; j < TOTAL; ++j)
        pool[1 + j] = (uint8_t)(j / 257u + 255u);
    if (!compare(256, 256, 4, init)) return 0;
    /* Absorption and one reset at a high byte value. */
    rows[199][200] = 199;
    constant(255, 256, 176);
    if (!compare(256, 256, 4, init)) return 0;
    return 1;
}

static int cuts(void) {
    phase = "last reset";
    identity(17, 256);
    constant(255, 17, 10);
    constant(42, 17, 2);
    rows[42][1 + 10] = 4;  /* Endpoints agree but this is not a reset. */
    for (unsigned i = 0; i < 1025; ++i) pool[i] = 3;
    pool[0] = pool[255] = pool[768] = 255;
    pool[769] = 42;
    const unsigned lengths[] = {0, 1, 15, 16, 63, 64, 255, 256, 257, 511,
                                512, 513, 768, 769, 770, 1024, 1025};
    for (unsigned i = 0; i < 34; ++i) {
        init[i] = (uint8_t)(i % 17);
        events[i] = pool + (i / 17);
        length[i] = lengths[i % 17];
    }
    pool[1025] = 3;
    if (!compare(17, 256, 34, init)) return 0;
    constant(42, 17, 7);
    if (!compare(17, 256, 34, init)) return 0;

    phase = "dense interleaving and composition";
    identity(17, 9);
    for (unsigned e = 0; e < 9; ++e)
        for (unsigned x = 0; x < 17; ++x)
            rows[e][1 + x] = (uint8_t)((x + e + 1) % 17);
    for (unsigned i = 0; i < 4096; ++i) pool[i] = (uint8_t)(i % 9);
    for (unsigned i = 0; i < 128; ++i) {
        init[i] = (uint8_t)(i % 17);
        length[i] = (i * 257u) % 1901;
        events[i] = pool + 2048 - length[i];
    }
    if (!compare(17, 9, 128, init)) return 0;
    for (unsigned x = 0; x < 17; ++x) rows[0][x + 1] = (uint8_t)(x % 2);
    rows[1][1] = rows[1][2] = 16;
    pool[2046] = 0;
    pool[2047] = 1;
    if (!compare(17, 9, 128, init)) return 0;
    rows[0][9] = 5;
    return compare(17, 9, 128, init);
}

static int varied(void) {
    phase = "uneven histories";
    uint32_t v = 71;
    for (unsigned test = 0; test < 80; ++test) {
        unsigned s = 2 + (test * 97) % 255;
        unsigned a = 1 + (test * 53) % 256;
        unsigned h = 1 + (test * 83) % 128;
        identity(s, a);
        for (unsigned e = 0; e < a; ++e) {
            for (unsigned x = 0; x < s; ++x) {
                v = v * 1664525u + 1013904223u;
                if (test % 2 || (v >> 24) < 6)
                    rows[e][1 + x] = (uint8_t)((v >> 8) % s);
            }
        }
        if (test % 5 == 3) constant(a - 1, s, test % s);
        for (unsigned i = 0; i < 2048; ++i) {
            v = v * 1664525u + 1013904223u;
            pool[i] = (uint8_t)((v >> 11) % a);
        }
        for (unsigned i = 0; i < h; ++i) {
            v = v * 1664525u + 1013904223u;
            init[i] = (uint8_t)((v >> 16) % s);
            events[i] = pool + (v % 512);
            length[i] = (v >> 9) % 1025;
        }
        if (!compare(s, a, h, init)) return 0;
    }
    return 1;
}

int main(void) {
    if (!boundaries() || !small_tables() || !sparse() || !cuts() || !varied()) {
        printf("FAIL in %s\n", phase);
        return 1;
    }
    printf("PASS %u calls, %u histories, %u events\n", cases, histories, transitions);
    return 0;
}
