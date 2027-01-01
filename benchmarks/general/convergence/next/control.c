/* Interleave four independent chains in input order, then finish the
   unmatched tails. No setup or guess about the transition structure. */
#include <stdint.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]) {
    (void)S;
    (void)A;
    unsigned i = 0;
    for (; i + 4 <= H; i += 4) {
        const uint8_t *a = events[i], *b = events[i + 1];
        const uint8_t *c = events[i + 2], *d = events[i + 3];
        uint8_t w = start[i], x = start[i + 1];
        uint8_t y = start[i + 2], z = start[i + 3];
        unsigned n = length[i];
        for (unsigned k = 1; k < 4; ++k)
            if (length[i + k] < n) n = length[i + k];
        for (unsigned j = 0; j < n; ++j) {
            w = table[a[j]][w];
            x = table[b[j]][x];
            y = table[c[j]][y];
            z = table[d[j]][z];
        }
        for (unsigned j = n; j < length[i]; ++j)     w = table[a[j]][w];
        for (unsigned j = n; j < length[i + 1]; ++j) x = table[b[j]][x];
        for (unsigned j = n; j < length[i + 2]; ++j) y = table[c[j]][y];
        for (unsigned j = n; j < length[i + 3]; ++j) z = table[d[j]][z];
        result[i] = w;
        result[i + 1] = x;
        result[i + 2] = y;
        result[i + 3] = z;
    }
    for (; i < H; ++i) {
        uint8_t x = start[i];
        for (unsigned j = 0; j < length[i]; ++j) x = table[events[i][j]][x];
        result[i] = x;
    }
}
