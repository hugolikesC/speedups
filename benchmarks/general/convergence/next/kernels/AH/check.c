#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned, unsigned, const uint8_t *const [], unsigned,
            const uint8_t [], const uint8_t *const [], const unsigned [], uint8_t []);

static uint8_t maps[256][257], data[262145], starts[128];
static const uint8_t *table[256], *events[128];
static unsigned lengths[128], batches, histories, failures;
static uint32_t steps, seed = 31;

static unsigned draw(unsigned limit) {
    seed = (uint32_t)(seed * UINT32_C(1664525) + UINT32_C(1013904223));
    return (seed >> 8) % limit;
}

static void compare(const char *name, unsigned S, unsigned A, unsigned H,
                    const uint8_t *const t[], const uint8_t init[],
                    const uint8_t *const ev[], const unsigned len[]) {
    uint8_t expected[130], got[130];
    memset(got, 0x5a, sizeof got);
    memset(expected, 0x5a, sizeof expected);
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i) {
        uint8_t x = init[i];
        for (unsigned j = 0; j < len[i]; ++j) x = t[ev[i][j]][x];
        expected[i + 1] = x;
        total += len[i];
    }
    kernel(S, A, t, H, init, ev, len, got + 1);
    ++batches;
    histories += H;
    steps += total;
    for (unsigned i = 0; i < sizeof got; ++i) {
        if (got[i] != expected[i]) {
            printf("FAIL %s batch %u byte %u expected %u got %u\n",
                   name, batches, i, (unsigned)expected[i], (unsigned)got[i]);
            ++failures;
            return;
        }
    }
}

static void run(const char *name, unsigned S, unsigned A, unsigned H) {
    compare(name, S, A, H, table, starts, events, lengths);
}

/* Keep row and stream addresses deliberately unaligned. */
static void words(unsigned S, unsigned A, unsigned H, unsigned maxlen) {
    unsigned pos = 1;
    for (unsigned i = 0; i < H; ++i) {
        events[i] = data + pos;
        lengths[i] = maxlen > i ? maxlen - i : 0;
        starts[i] = (uint8_t)draw(S);
        for (unsigned j = 0; j < lengths[i]; ++j) data[pos++] = (uint8_t)draw(A);
    }
}

static void exhaustive(void) {
    for (unsigned S = 2; S <= 3; ++S) {
        unsigned H = 0, pos = 0, count = 1;
        for (unsigned w = 0; w <= 4; ++w) {
            for (unsigned code = 0; code < (1u << w); ++code) {
                for (unsigned s = 0; s < S; ++s) {
                    events[H] = data + pos;
                    lengths[H] = w;
                    starts[H++] = (uint8_t)s;
                    for (unsigned j = 0; j < w; ++j)
                        data[pos++] = (uint8_t)((code >> j) & 1);
                }
            }
        }
        for (unsigned j = 0; j < 2 * S; ++j) count *= S;
        for (unsigned code = 0; code < count; ++code) {
            unsigned value = code;
            for (unsigned a = 0; a < 2; ++a) {
                for (unsigned s = 0; s < S; ++s) {
                    maps[a][s + 1] = (uint8_t)(value % S);
                    value /= S;
                }
            }
            run("all-binary", S, 2, H);
        }
    }
}

static void cycles(void) {
    const uint8_t order[] = {0, 8, 3, 7, 2, 4, 1, 15, 6, 9, 11, 12, 5, 10, 13, 14, 16};
    const unsigned at[] = {0, 5, 9, 16, 17};
    for (unsigned b = 0; b < 4; ++b) {
        unsigned n = at[b + 1] - at[b];
        for (unsigned i = 0; i < n; ++i) {
            unsigned x = order[at[b] + i] + 1;
            maps[0][x] = order[at[b] + i];
            maps[1][x] = order[at[b] + (i + 1) % n];
            maps[2][x] = order[at[b] + (i + n - 1) % n];
            maps[3][x] = order[at[b] + (i + b + 2) % n];
            maps[4][x] = 12;
        }
    }
    words(17, 4, 17, 819);
    for (unsigned i = 0; i < 17; ++i) starts[i] = (uint8_t)i;
    run("independent-cycles", 17, 4, 17);
    data[1] = 4;
    data[819] = 4;
    data[823] = 4;
    run("cycles-after-reset", 17, 5, 17);
    maps[3][17] = 0;
    run("last-cycle-invalid", 17, 5, 17);
}

static void boundaries(void) {
    const uint8_t fixed[] = {0, 1, 2, 0, 1};
    const uint8_t a[] = {1, 2, 0}, b[] = {0, 2, 2};
    const uint8_t *const t[] = {a, b, a};
    const uint8_t *const e[] = {fixed, fixed + 5, fixed + 2};
    const unsigned l[] = {5, 0, 3}, r[] = {3, 3, 3};
    compare("exact-size", 3, 3, 3, t, b, e, l);
    compare("all-input-alias", 3, 3, 3, t, a, t, r);
    compare("empty", 3, 3, 0, t, a, t, r);
    words(1, 256, 128, 0);
    memset(maps, 0, sizeof maps);
    run("all-empty", 1, 256, 128);
    words(1, 256, 128, 153);
    run("one-state", 1, 256, 128);
    for (unsigned i = 0; i < 4; ++i) {
        starts[i] = (uint8_t)(255 - i);
        events[i] = data + 1 + 65536u * i;
        lengths[i] = 65536;
    }
    for (uint32_t i = 1; i <= 262144; ++i) data[i] = (uint8_t)draw(256);
    for (unsigned i = 1; i <= 65536; ++i) data[i] = 255;
    for (unsigned a1 = 0; a1 < 256; ++a1)
        for (unsigned s = 0; s < 256; ++s)
            maps[a1][s + 1] = (uint8_t)(s + a1);
    run("max-sizes", 256, 256, 4);
    maps[255][256] = 71;
    run("max-fallback", 256, 256, 4);
    /* Use the very last offset slot for the pair of states 254 and 255. */
    for (unsigned z = 0; z < 256; ++z)
        for (unsigned s = 0; s < 256; ++s)
            maps[z][s + 1] = (uint8_t)(s ^ (z == 0 || (s / 2 + z) % 3 != 1));
    run("all-two-cycles", 256, 256, 4);
    /* At the pair-map budget exactly, then one event below it. */
    for (unsigned z = 0; z < 16; ++z)
        for (unsigned s = 0; s < 128; ++s)
            maps[z][s + 1] = (uint8_t)((z ? (128 - s + z) : (s + 1)) % 128);
    for (uint32_t j = 1; j <= 262144; ++j) data[j] &= 15;
    for (unsigned i = 0; i < 4; ++i) starts[i] &= 127;
    run("pair-map-limit", 128, 16, 4);
    --lengths[3];
    run("pair-map-cutoff", 128, 16, 4);
    words(256, 1, 1, 65536);
    for (unsigned s = 0; s < 256; ++s) maps[0][s + 1] = (uint8_t)(s + 6);
    run("nonunit-rotation", 256, 1, 1);
    memset(maps[0] + 1, 255, 256);
    run("constant", 256, 1, 1);
}

static void fallbacks(void) {
    for (unsigned s = 0; s < 64; ++s) {
        maps[0][s + 1] = (uint8_t)(s / 2);
        maps[1][s + 1] = (uint8_t)(s == 63 ? 0 : s);
        maps[2][s + 1] = (uint8_t)((s + 1) % 64);
    }
    words(64, 3, 4, 8192);
    memset(data + 1 + 8192 - 255, 0, 6);
    memset(data + 1 + 8192, 1, 8191);
    starts[1] = 41;
    run("collapse-or-exhaust-budget", 64, 3, 4);
    words(8, 1, 1, 8192);
    for (unsigned s = 0; s < 8; ++s) maps[0][s + 1] = (uint8_t)(s == 7 ? 0 : s % 2);
    starts[0] = 1;
    run("sample-only-collision", 8, 1, 1);
    words(6, 4, 16, 1600);
    for (unsigned z = 0; z < 4; ++z)
        for (unsigned s = 0; s < 6; ++s)
            maps[z][s + 1] = (uint8_t)(((z % 2 ? 5 : 1) * s + z + 1) % 6);
    run("four-event-tails", 6, 4, 16);
    for (unsigned alph = 2; alph <= 17; ++alph) {
        words(9, alph, 12, 1712);
        for (unsigned z = 0; z < alph; ++z)
            for (unsigned s = 0; s < 9; ++s)
                maps[z][s + 1] = (uint8_t)(((z % 2 ? 2 : 1) * s + z + 1) % 9);
        run("noncommuting", 9, alph, 12);
    }
    for (unsigned k = 0; k < 30; ++k) {
        unsigned S = 2 + draw(255), A = 1 + draw(256), H = 1 + draw(128);
        for (unsigned z = 0; z < A; ++z)
            for (unsigned s = 0; s < S; ++s)
                maps[z][s + 1] = (uint8_t)draw(S);
        words(S, A, H, 227);
        for (unsigned i = 0; i < H; ++i) {
            lengths[i] = draw(lengths[i] + 1);
            if (i % 5 == 2) events[i] = events[0];
        }
        run("varied-refills", S, A, H);
    }
}

int main(void) {
    for (unsigned i = 0; i < 256; ++i) table[i] = maps[i] + 1;
    boundaries();
    exhaustive();
    cycles();
    fallbacks();
    printf("%u batches, %u histories, %lu steps, %u failures\n",
           batches, histories, (unsigned long)steps, failures);
    return failures != 0;
}
