/* Portable differential test for a trusted single kernel.
   Link against control.c or one kernel.c. Small allocations with no spare
   trailing storage improve detection of off-by-one reads under sanitizers. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static uint32_t seed = UINT32_C(1692653);
static unsigned sample(unsigned n) {
    seed ^= seed << 13;
    seed ^= seed >> 17;
    seed ^= seed << 5;
    return (unsigned)(seed % n);
}

static void *storage(size_t n) {
    void *p = malloc(n ? n : 1);
    if (!p) abort();
    return p;
}

static unsigned cases, answers;
static uint64_t total;

static void check(unsigned s, unsigned a, unsigned h, unsigned mode,
                  unsigned layout, int alias) {
    uint8_t *row_storage[256], *data_storage[128];
    const uint8_t **rows = storage(a * sizeof *rows);
    const uint8_t **events = storage(h * sizeof *events);
    uint8_t *initial = storage(h), *out = storage(h ? h + 1 : 2);
    unsigned *length = storage(h * sizeof *length);
    uint8_t want[128];
    unsigned varying = sample(129);
    unsigned budget = 262144;
    static const unsigned edge[] = {
        0, 1, 2, 3, 7, 8, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129,
        255, 256, 257, 511, 512, 1023, 1024, 1025, 4095, 4096, 65535, 65536
    };
    for (unsigned i = 0; i < a; ++i) {
        unsigned off = sample(16);
        row_storage[i] = storage(s + off);
        uint8_t *r = row_storage[i] + off;
        rows[i] = r;
        for (unsigned j = 0; j < s; ++j) {
            unsigned z;
            switch (mode) {
                case 0: z = sample(s); break;
                case 1: z = (j + i + 1) % s; break;
                case 2: z = i == a / 2 ? s - 1 : sample(s); break;
                case 3: z = (i & 1) ? j + (j + 1 < s) : j - (j > 0); break;
                case 4: z = (s - 1 - j) / (1 + (i % 2)); break;
                case 5: z = (j == 0 || j + 1 == s) ? 0 : j; break;
                case 6: z = i % s; break;
                case 7: z = (i % 4) ? j : sample(s); break;
                default: z = j == 0 ? 0 : j + 1 == s ? s - 1 : sample(s);
            }
            r[j] = (uint8_t)z;
        }
        if (alias && i && !(i % 5)) rows[i] = rows[i - 1];
    }
    for (unsigned i = 0; i < h; ++i) {
        unsigned n;
        switch (layout) {
            case 0: n = sample(129); break;
            case 1: n = varying; break;
            case 2: n = edge[(i + mode) % (sizeof edge / sizeof *edge)]; break;
            case 3: n = 65536; break;
            case 4: n = i % 7 ? 1 : 10003; break;
            case 5: n = i < 3 ? sample(3) : 0; break;
            case 6: n = 2048; break;
            default: n = 0;
        }
        if (n > budget) n = budget;
        unsigned off = sample(16);
        data_storage[i] = storage(off + (n ? n : 1));
        uint8_t *p = data_storage[i] + off;
        events[i] = p;
        for (unsigned j = 0; j < n; ++j) {
            unsigned e = (i % 6 == 0) ? (i + j / 37) % a : sample(a);
            if (mode == 2 && i % 4 == 1 && e == a / 2) e = (e + 1) % a;
            p[j] = (uint8_t)e;
        }
        if (alias && i && !(i % 3) && length[i - 1] <= budget) {
            n = length[i - 1];
            events[i] = events[i - 1];
        }
        if (alias && s <= a && i % 13 == 7 && s <= budget) {
            n = s;
            events[i] = rows[i % a];
        }
        budget -= n;
        length[i] = n;
        initial[i] = (uint8_t)(i % 3 == 0 ? s - 1 : sample(s));
        uint8_t x = initial[i];
        for (unsigned j = 0; j < n; ++j) x = rows[events[i][j]][x];
        want[i] = x;
        out[i + 1] = (uint8_t)~x;
        total += n;
    }
    out[0] = 117;
    if (h == 0) out[1] = 93;
    kernel(s, a, rows, h, initial, events, length, out + 1);
    if (out[0] != 117 || (!h && out[1] != 93) || memcmp(want, out + 1, h)) {
        fprintf(stderr, "Mismatch case %u states %u alphabet %u histories %u mode %u layout %u alias %d\n",
                cases, s, a, h, mode, layout, alias);
        for (unsigned i = 0; i < h; ++i)
            if (out[i + 1] != want[i])
                fprintf(stderr, "history %u length %u expected %u got %u\n",
                        i, length[i], (unsigned)want[i], (unsigned)out[i + 1]);
        exit(1);
    }
    for (unsigned i = 0; i < a; ++i) free(row_storage[i]);
    for (unsigned i = 0; i < h; ++i) free(data_storage[i]);
    free(rows);
    free(events);
    free(initial);
    free(out);
    free(length);
    cases++;
    answers += h;
}

int main(void) {
    for (unsigned k = 0; k < 256; ++k) {
        check(k + 1, (k * 149u % 256u) + 1, k % 129, k % 9, k % 2, k % 3 == 0);
        check((k % 11) + 1, (k % 5) + 1, k % 17, k % 9, 5, 1);
    }
    for (unsigned mode = 0; mode < 9; ++mode) {
        check(1, 1, 0, mode, 7, 0);
        check(1, 256, 128, mode, 7, 1);
        check(256, 256, 128, mode, 2, 1);
        check(256, 1, 4, mode, 3, 0);
        check(23, 9, 128, mode, 4, 0);
        check(7, 2, 128, mode, 6, 1);
        check(256, 256, 4, mode, 3, 0);
        check(3, 3, 128, mode, 6, 0);
    }
    for (unsigned i = 0; i < 256; ++i) {
        unsigned s = 1 + sample(33);
        unsigned a = 1 + sample(15);
        unsigned h = sample(129);
        unsigned m = sample(9);
        unsigned layout = sample(3);
        check(s, a, h, m, layout, 1);
    }
    printf("%u batches, %u histories, %llu transitions\n", cases, answers,
           (unsigned long long)total);
    return 0;
}
