#include <stdint.h>
#include <string.h>

typedef struct { const uint8_t *p; unsigned n, id; } Job;

/* Verify a cyclic coordinate system, then add offsets independently. */
static int rotations(unsigned S, unsigned A, const uint8_t *const t[],
                     const uint8_t reset[], Job jobs[], unsigned count,
                     uint8_t out[], uint8_t shift[]) {
    uint8_t order[256], base[256];
    unsigned index[256] = {0}, span[256];
    unsigned g, i;
    for (g = 0; g < A; ++g) {
        if (reset[g]) continue;
        for (i = 0; i < S && t[g][i] == i; ++i) {}
        if (i < S) break;
    }
    if (g == A) return 1;  /* Only identities remain. */

    /* Prefer natural phase order for numeric shifts with a nonunit stride. */
    unsigned expect = t[g][0], end = 0;
    for (i = 0; i < S && t[g][i] == expect; ++i) if (++expect == S) expect = 0;
    int natural = i == S;
    for (unsigned root = 0; root < S; ++root) {
        if (index[root]) continue;
        unsigned first = end, s = root;
        do {
            if (index[s]) return 0;
            base[s] = (uint8_t)first;
            order[end++] = (uint8_t)s;
            index[s] = end;  /* One based; zero means unvisited. */
            s = natural ? (s + 1 == S ? 0 : s + 1) : t[g][s];
        } while (s != root);
        span[first] = end - first;
        for (unsigned a = 0; a < A; ++a) {
            if (reset[a]) continue;
            unsigned j = index[t[a][root]];
            if (j <= first) return 0;
            /* Nontrivial cycles start at least two places apart. */
            if (end - first > 1) shift[(first / 2) * A + a] = (uint8_t)(j - 1 - first);
            for (unsigned k = first + 1; k < end; ++k) {
                if (j == end) j = first;
                if (t[a][order[k]] != order[j++]) return 0;
            }
        }
    }
    for (i = 0; i < count; ++i) {
        Job h = jobs[i];
        unsigned x = out[h.id], first = base[x];
        if (span[first] == 1) continue;
        const uint8_t *delta = shift + (first / 2) * A;
        uint32_t sum = index[x] - 1 - first;
        if (A == 1) sum += (uint32_t)h.n * delta[0];
        else for (unsigned j = 0; j < h.n; ++j) sum += delta[h.p[j]];
        out[h.id] = order[first + sum % span[first]];
    }
    return 1;
}

/* A cheap rejection probe, then an exact set image under a bounded suffix. */
static int suffix(unsigned S, const uint8_t *const t[], Job h, uint8_t out[]) {
    unsigned d = h.n / 32;
    if (d > 255) d = 255;
    const uint8_t *p = h.p + (h.n - d);
    unsigned a = 0, b = S - 1;
    for (unsigned i = 0; i < d && a != b; ++i) {
        const uint8_t *f = t[p[i]];
        a = f[a];
        b = f[b];
    }
    if (a != b) return 0;

    uint8_t seen[256] = {0}, live[256];
    unsigned size = S, budget = h.n / 8;
    for (unsigned x = 0; x < S; ++x) live[x] = (uint8_t)x;
    for (unsigned i = 0; i < d; ++i) {
        if (size > budget) return 0;
        budget -= size;
        const uint8_t *f = t[p[i]];
        unsigned next = 0;
        for (unsigned j = 0; j < size; ++j) {
            uint8_t y = f[live[j]];
            if (seen[y] != i + 1) {
                seen[y] = (uint8_t)(i + 1);
                live[next++] = y;
            }
        }
        size = next;
        if (size == 1) {
            uint8_t x = live[0];
            while (++i < d) x = t[p[i]][x];
            out[h.id] = x;
            return 1;
        }
    }
    return 0;
}

/* Compile small alphabets into rows for two or four successive events. */
static void blocks(unsigned S, unsigned A, const uint8_t *const t[], Job jobs[],
                   unsigned count, uint8_t out[], uint8_t map[], unsigned width) {
    unsigned power = A;
    for (unsigned a = 0; a < A; ++a) memcpy(map + a * S, t[a], S);
    for (unsigned k = 1; k < width; ++k) {
        /* Little-endian radix A. Digit zero overwrites its own input last. */
        for (unsigned a = A; a-- > 0;) {
            uint8_t *dst = map + a * power * S;
            for (unsigned i = 0; i < power * S; ++i) dst[i] = t[a][map[i]];
        }
        power *= A;
    }
    for (unsigned i = 0; i < count; ++i) {
        Job h = jobs[i];
        uint8_t x = out[h.id];
        const uint8_t *p = h.p;
        unsigned n = h.n;
        if (width == 4) {
            for (; n >= 4; n -= 4, p += 4) {
                unsigned lo = p[0] + A * p[1], hi = p[2] + A * p[3];
                x = map[(lo + A * A * hi) * S + x];
            }
        } else {
            for (; n >= 2; n -= 2, p += 2) x = map[(p[0] + A * p[1]) * S + x];
        }
        for (unsigned j = 0; j < n; ++j) x = t[p[j]][x];
        out[h.id] = x;
    }
}

/* Four independent dependency chains with refill at the shortest remainder. */
static void direct(const uint8_t *const t[], Job q[], unsigned count, uint8_t out[]) {
    while (count >= 4) {
        unsigned n = q[0].n;
        for (unsigned j = 1; j < 4; ++j) if (q[j].n < n) n = q[j].n;
        uint8_t a = out[q[0].id], b = out[q[1].id], c = out[q[2].id], d = out[q[3].id];
        for (unsigned i = 0; i < n; ++i) {
            a = t[q[0].p[i]][a];
            b = t[q[1].p[i]][b];
            c = t[q[2].p[i]][c];
            d = t[q[3].p[i]][d];
        }
        out[q[0].id] = a; out[q[1].id] = b;
        out[q[2].id] = c; out[q[3].id] = d;
        for (unsigned j = 4; j-- > 0;) {
            q[j].n -= n;
            q[j].p += n;
            if (!q[j].n) q[j] = q[--count];
        }
    }
    for (unsigned i = 0; i < count; ++i) {
        uint8_t x = out[q[i].id];
        for (unsigned j = 0; j < q[i].n; ++j) x = t[q[i].p[j]][x];
        out[q[i].id] = x;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]) {
    if (!H) return;
    memcpy(result, start, H);
    if (S == 1) return;
    Job jobs[128];
    uint8_t reset[256] = {0}, work[32768];
    unsigned count = 0;
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i) total += length[i];
    int cuts = 0;
    if (total >= 2u * (S + A)) {
        for (unsigned a = 0; a < A; ++a) {
            const uint8_t *row = table[a];
            reset[a] = (uint8_t)(row[0] == row[1] && !memcmp(row, row + 1, S - 1));
            cuts |= reset[a];
        }
    }
    total = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned j = length[i];
        if (cuts) {
            while (j && !reset[events[i][j - 1]]) --j;
            if (j) result[i] = table[events[i][j - 1]][0];
        } else j = 0;
        Job h = {events[i] + j, length[i] - j, i};
        if (h.n) jobs[count++] = h;
        total += h.n;
    }
    if (!count) return;
    if (total >= 4UL * S * A && rotations(S, A, table, reset, jobs, count, result, work)) return;
    for (unsigned i = count; i-- > 0;) {
        if (jobs[i].n >= 32 * S && suffix(S, table, jobs[i], result)) {
            total -= jobs[i].n;
            jobs[i] = jobs[--count];
        }
    }
    if (A <= 16 && total >= 8UL * S * A * A) {
        unsigned w = A <= 4 && total >= 12UL * S * A * A * A * A ? 4 : 2;
        blocks(S, A, table, jobs, count, result, work, w);
    } else direct(table, jobs, count, result);
}
