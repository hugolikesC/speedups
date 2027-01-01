#include <stdint.h>
#include <string.h>

static uint8_t walk(const uint8_t *const table[], const uint8_t *p,
                    unsigned n, uint8_t x)
{
    for (unsigned i = 0; i < n; ++i)
        x = table[p[i]][x];
    return x;
}

/* A collision of the two endpoints is a cheap filter. On unordered
   tables, certify it by propagating a deduplicated set of all states. */
static int suffix(unsigned S, const uint8_t *const table[], const uint8_t *p,
                  unsigned n, int ordered)
{
    unsigned budget = n / 4;
    for (unsigned w = 8; w <= n / 16; w *= 4) {
        const uint8_t *q = p + (n - w);
        unsigned x = 0, y = S - 1;
        for (unsigned j = 0; j < w; ++j) {
            const uint8_t *row = table[q[j]];
            x = row[x];
            y = row[y];
        }
        if (x != y) continue;
        if (ordered) return (int)x;

        uint8_t live[256];
        uint16_t stamp[256];
        if (budget < S) break;
        memset(stamp, 0, S * sizeof(stamp[0]));
        unsigned count = S;
        for (unsigned j = 0; j < w && count > 1; ++j) {
            if (budget < count) return -1;
            budget -= count;
            const uint8_t *row = table[q[j]];
            unsigned keep = 0;
            for (unsigned k = 0; k < count; ++k) {
                uint8_t z = row[j ? live[k] : k];
                if (stamp[z] != j + 1) {
                    stamp[z] = (uint16_t)(j + 1);
                    live[keep++] = z;
                }
            }
            count = keep;
        }
        if (count == 1) return (int)x;
    }
    return -1;
}

static void compose(unsigned S, unsigned A, const uint8_t *const table[],
                    uint8_t *out)
{
    for (unsigned a = 0; a < A; ++a)
        for (unsigned b = 0; b < A; ++b) {
            for (unsigned x = 0; x < S; ++x)
                out[x] = table[b][table[a][x]];
            out += S;
        }
}

/* Pack adjacent symbol pairs in parallel, then combine their indices.
   Explicit assembly keeps the representation independent of byte order. */
static unsigned code4(const uint8_t *p, uint32_t pair, uint32_t quad)
{
    uint32_t u = (uint32_t)p[0] | ((uint32_t)p[1] << 8)
               | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
    uint32_t v = (uint32_t)((uint64_t)u * pair);
    v = (v >> 8) & 0x00ff00ffu;
    return (uint32_t)((uint64_t)v * quad) >> 16;
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (S == 1) {
        memset(result, 0, H);
        return;
    }
    uint32_t total = 0, long_work = 0;
    for (unsigned i = 0; i < H; ++i) {
        total += length[i];
        if (length[i] >= 128) long_work += length[i];
    }

    uint8_t reset[256];
    int any = 0, ordered = 0, permutation = 0;
    if (total >= 2u * A + 64u) {
        uint16_t tag[256] = {0};
        ordered = permutation = (uint32_t)S * A <= long_work / 4;
        for (unsigned a = 0; a < A; ++a) {
            const uint8_t *r = table[a];
            reset[a] = r[0] == r[S - 1] && !memcmp(r, r + 1, S - 1);
            if (reset[a]) {
                any = 1;
                permutation = 0;
                continue;
            }
            int up = r[0] < r[S - 1];
            for (unsigned j = 1; ordered && j < S; ++j)
                ordered = up ? r[j] >= r[j - 1] : r[j] <= r[j - 1];
            for (unsigned j = 0; permutation && j < S; ++j) {
                permutation = tag[r[j]] != a + 1;
                tag[r[j]] = (uint16_t)(a + 1);
            }
        }
    }

    /* Keep only the unresolved histories for the forward pass. */
    unsigned pending[128], count = 0;
    uint32_t pairs_used = 0, quads_used = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        const uint8_t *p = events[i];
        if (!n) {
            result[i] = start[i];
            continue;
        }
        if (any) {
            unsigned j = n, limit = n - 1 - (n - 1) / 8;
            while (j > limit && !reset[p[j-1]]) --j;
            if (j > limit) {
                result[i] = walk(table, p + j, n - j, table[p[j-1]][0]);
                continue;
            }
        }
        if (!permutation && n >= 128 && (ordered || S <= n / 4)) {
            int x = suffix(S, table, p, n, ordered);
            if (x >= 0) {
                result[i] = (uint8_t)x;
                continue;
            }
        }
        pending[count++] = i;
        pairs_used += n / 2;
        quads_used += n / 4;
    }

    uint32_t bytes = (uint32_t)S * A * A;
    if (bytes <= 16384 && bytes <= pairs_used / 6) {
        uint8_t pairs[16384], quads[16384];
        compose(S, A, table, pairs);
        unsigned B = A * A;
        int four = B <= 256 && bytes * B <= 16384 && bytes * B <= quads_used / 3;
        if (four) {
            const uint8_t *rows[256];
            for (unsigned a = 0; a < B; ++a) rows[a] = pairs + a * S;
            compose(S, B, rows, quads);
        }
        for (unsigned k = 0; k < count; ++k) {
            unsigned i = pending[k], n = length[i];
            const uint8_t *p = events[i];
            uint8_t x = start[i];
            if (four) {
                while (n >= 4) {
                    unsigned a = code4(p, 1u + 256u * A, 1u + 65536u * B);
                    x = quads[a * S + x];
                    p += 4;
                    n -= 4;
                }
            }
            while (n >= 2) {
                x = pairs[(p[0] * A + p[1]) * S + x];
                p += 2;
                n -= 2;
            }
            result[i] = n ? table[*p][x] : x;
        }
        return;
    }

    unsigned k = 0;
    for (; k + 4 <= count; k += 4) {
        unsigned a = pending[k], b = pending[k+1], c = pending[k+2], d = pending[k+3];
        unsigned m = length[a];
        if (length[b] < m) m = length[b];
        if (length[c] < m) m = length[c];
        if (length[d] < m) m = length[d];
        uint8_t w = start[a], x = start[b], y = start[c], z = start[d];
        const uint8_t *u = events[a], *v = events[b], *r = events[c], *s = events[d];
        for (unsigned j = 0; j < m; ++j) {
            w = table[u[j]][w];
            x = table[v[j]][x];
            y = table[r[j]][y];
            z = table[s[j]][z];
        }
        result[a] = walk(table, u + m, length[a] - m, w);
        result[b] = walk(table, v + m, length[b] - m, x);
        result[c] = walk(table, r + m, length[c] - m, y);
        result[d] = walk(table, s + m, length[d] - m, z);
    }
    for (; k < count; ++k) {
        unsigned i = pending[k];
        result[i] = walk(table, events[i], length[i], start[i]);
    }
}
