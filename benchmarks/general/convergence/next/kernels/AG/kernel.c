#include <stdint.h>
#include <string.h>

/* A cache verdict is zero if absent, 1+x for a reset to x, or 257 on
   a verified disagreement. The entire eight-byte word is the key. */
static unsigned apply8(const uint8_t *const t[], const uint8_t *p, unsigned x)
{
    x = t[p[3]][t[p[2]][t[p[1]][t[p[0]][x]]]];
    return t[p[7]][t[p[6]][t[p[5]][t[p[4]][x]]]];
}

static unsigned classify(unsigned s, const uint8_t *const t[],
                         const uint8_t *p, unsigned *fuel)
{
    unsigned y = apply8(t, p, 0);
    if (apply8(t, p, s - 1) != y)
        return 257;

    /* A collision is only a filter. Limit the number of expensive checks. */
    *fuel = *fuel > s ? *fuel - s : 0;
    if (s > 8) {
        for (unsigned i = 8; i; --i) {
            const uint8_t *r = t[p[i - 1]];
            if (r[0] == r[s - 1] && !memcmp(r, r + 1, s - 1))
                return y + 1;
        }
    }
    for (unsigned x = 1; x < s - 1; ++x)
        if (apply8(t, p, x) != y)
            return 257;
    return y + 1;
}

static unsigned pair_step(const uint8_t *pairs, unsigned a, unsigned s,
                          const uint8_t *p, unsigned x)
{
    return pairs[(p[0] * a + p[1]) * s + x];
}

/* A longer reset need not contain a short one. Each path must meet the
   preceding verified path at the same step or the check fails. */
static unsigned longer(unsigned s, const uint8_t *const t[],
                       const uint8_t *p, unsigned span)
{
    uint8_t path[256];
    unsigned goal = 0;
    for (unsigned j = 0; j < span; ++j)
        path[j] = goal = t[p[j]][goal];
    for (unsigned x = s - 1; x; --x) {
        unsigned y = x, j = 0;
        for (; j < span; ++j) {
            y = t[p[j]][y];
            if (y == path[j])
                break;
            path[j] = (uint8_t)y;
        }
        if (j == span)
            return 257;
    }
    return goal;
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H)
        return;
    if (S == 1) {
        memset(result, 0, H);
        return;
    }

    uint64_t keys[128];
    uint16_t verdict[128] = {0};
    unsigned ids[128], left[128], pending = 0;
    uint32_t work = 0;
    for (unsigned i = 0; i < H; ++i) {
        const uint8_t *p = events[i];
        unsigned n = length[i], x = start[i];
        if (n >= 32) {
            const uint8_t *last = table[p[n - 1]];
            if (last[0] == last[S - 1] && !memcmp(last, last + 1, S - 1)) {
                result[i] = last[0];
                continue;
            }
        }
        if (n >= 48 && n >= S) {
            /* Four bytes of overlap cover every reset of length <= 5
               in the searched region, including words crossing a seam. */
            unsigned fuel = 1 + n / 128;
            for (unsigned end = n; fuel; end -= 4) {
                const uint8_t *w = p + end - 8;
                uint64_t key;
                memcpy(&key, w, sizeof key);
                uint64_t mixed = key * UINT64_C(11400714819323198485);
                unsigned k = (unsigned)(mixed >> 57);
                unsigned code = verdict[k];
                --fuel;
                if (!code || keys[k] != key) {
                    code = classify(S, table, w, &fuel);
                    keys[k] = key;
                    verdict[k] = (uint16_t)code;
                }
                if (code <= 256) {
                    x = code - 1;
                    for (unsigned j = end; j < n; ++j)
                        x = table[p[j]][x];
                    n = 0;
                    break;
                }
            }
        }
        unsigned span = n / (32 + 2 * S);
        if (span > 8 && S > 2) {
            if (span > 256) span = 256;
            unsigned goal = longer(S, table, p + (n - span), span);
            if (goal < S) {
                result[i] = (uint8_t)goal;
                continue;
            }
        }
        result[i] = (uint8_t)x;
        if (n) {
            ids[pending++] = i;
            left[i] = n;
            work += n;
        }
    }
    if (!pending)
        return;

    /* For unresolved histories only, fuse adjacent events if there is
       enough traffic to amortize a small table of two-event actions. */
    uint8_t pairs[16384];
    uint32_t entries = (uint32_t)A * A * S;
    unsigned fused = entries <= sizeof pairs && entries <= work / 8;
    if (fused) {
        unsigned k = 0;
        for (unsigned a = 0; a < A; ++a)
            for (unsigned b = 0; b < A; ++b)
                for (unsigned x = 0; x < S; ++x)
                    pairs[k++] = table[b][table[a][x]];
    }

    /* Keep four independent chains active, refilling finished lanes. */
    while (pending >= 4) {
        unsigned a = ids[0], b = ids[1], c = ids[2], d = ids[3];
        unsigned span = left[a];
        if (left[b] < span) span = left[b];
        if (left[c] < span) span = left[c];
        if (left[d] < span) span = left[d];
        const uint8_t *p = events[a] + (length[a] - left[a]);
        const uint8_t *q = events[b] + (length[b] - left[b]);
        const uint8_t *r = events[c] + (length[c] - left[c]);
        const uint8_t *t = events[d] + (length[d] - left[d]);
        unsigned x = result[a], y = result[b], z = result[c], u = result[d];
        unsigned j = 0;
        if (fused) {
            for (; span - j >= 2; j += 2) {
                x = pair_step(pairs, A, S, p + j, x);
                y = pair_step(pairs, A, S, q + j, y);
                z = pair_step(pairs, A, S, r + j, z);
                u = pair_step(pairs, A, S, t + j, u);
            }
        }
        for (; j < span; ++j) {
            x = table[p[j]][x];
            y = table[q[j]][y];
            z = table[r[j]][z];
            u = table[t[j]][u];
        }
        result[a] = (uint8_t)x;
        result[b] = (uint8_t)y;
        result[c] = (uint8_t)z;
        result[d] = (uint8_t)u;
        for (unsigned h = 4; h; --h) {
            unsigned i = ids[h - 1];
            left[i] -= span;
            if (!left[i])
                ids[h - 1] = ids[--pending];
        }
    }
    for (unsigned h = 0; h < pending; ++h) {
        unsigned i = ids[h], j = length[i] - left[i], x = result[i];
        if (fused)
            for (; length[i] - j >= 2; j += 2)
                x = pair_step(pairs, A, S, events[i] + j, x);
        for (; j < length[i]; ++j)
            x = table[events[i][j]][x];
        result[i] = (uint8_t)x;
    }
}
