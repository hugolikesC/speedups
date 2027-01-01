#include <stdint.h>
#include <string.h>

/* A successful probe proves the answer for every state at the cut.
   Failed probes spend at most n/6 trial transitions after the reset test. */
static int tail(unsigned s, const uint8_t *const t[], const uint8_t *p, unsigned n)
{
    if (n < 24) return -1;
    for (unsigned j = n; j > n - 4; ) {
        const uint8_t *r = t[p[--j]];
        if (r[0] == r[s-1] && r[0] == r[s/2] && !memcmp(r, r+1, s-1)) {
            uint8_t x = r[0];
            while (++j < n) x = t[p[j]][x];
            return x;
        }
    }
    uint8_t path[256];
    unsigned left = n / 6;
    for (unsigned m = 4; m <= 256 && left >= 2*m + s-2; m *= 4) {
        const uint8_t *q = p + (n-m);
        uint8_t x = 0, y = (uint8_t)(s-1);
        for (unsigned j = 0; j < m; ++j) {
            const uint8_t *r = t[q[j]];
            path[j] = x = r[x];
            y = r[y];
        }
        left -= 2*m;
        if (x != y) continue;
        unsigned a = 1;
        for (; a < s-1; ++a) {
            y = (uint8_t)a;
            unsigned j = 0;
            do {
                if (!left) return -1;
                --left;
                y = t[q[j]][y];
                if (y == path[j]) break;
            } while (++j < m);
            if (j == m) break;
        }
        if (a == s-1) return x;
    }
    return -1;
}

/* Compile power-of-two words by composing two shorter rows. A full
   level must fit in one quarter of the remaining event count. */
static unsigned compile(unsigned s, unsigned a, const uint8_t *const t[],
                        uint32_t total, unsigned pitch, uint8_t pool[],
                        const uint8_t **last)
{
    const uint8_t *half[256];
    const uint8_t *const *rows = t;
    unsigned width = 1, count = a, limit = total / (4*pitch);
    while (count <= limit/count && (width < 4 || (width == 4 && a <= 2))) {
        uint8_t *level = pool;
        for (unsigned i = 0; i < count; ++i) {
            for (unsigned j = 0; j < count; ++j) {
                const uint8_t *first = rows[i], *second = rows[j];
                for (unsigned x = 0; x < s; ++x) pool[x] = second[first[x]];
                pool += pitch;
            }
        }
        *last = level;
        width *= 2;
        count *= count;
        if (count > 256) break;
        for (unsigned i = 0; i < count; ++i) half[i] = level + i*pitch;
        rows = half;
    }
    return width;
}

struct work {
    const uint8_t *p;
    unsigned n, id;
    uint8_t x;
};

struct plan {
    const uint8_t *const *t;
    const uint8_t *words;
    unsigned pitch, a;
};

static inline uint8_t step(const struct plan *b, unsigned w, const uint8_t *p, uint8_t x)
{
    if (w == 1) return b->t[*p][x];
    unsigned k;
    if (w == 8) {
        /* Eight binary digits, first one most significant. The product
           gathers bits 0,8,...,56 into the high byte. */
        uint64_t v = (uint64_t)p[0]       | (uint64_t)p[1] << 8
                   | (uint64_t)p[2] << 16 | (uint64_t)p[3] << 24
                   | (uint64_t)p[4] << 32 | (uint64_t)p[5] << 40
                   | (uint64_t)p[6] << 48 | (uint64_t)p[7] << 56;
        k = (unsigned)((v * UINT64_C(0x8040201008040201)) >> 56);
    } else {
        unsigned a = b->a;
        k = p[0]*a + p[1];
        if (w == 4) k = k*(a*a) + (p[2]*a + p[3]);
    }
    return b->words[k*b->pitch + x];
}

/* Compile-time word sizes in the strip loops. All four chains are independent. */
static inline void strip(struct work jobs[], const struct plan *b, unsigned w, unsigned len)
{
    const uint8_t *p = jobs[0].p, *q = jobs[1].p, *r = jobs[2].p, *s = jobs[3].p;
    uint8_t x = jobs[0].x, y = jobs[1].x, z = jobs[2].x, u = jobs[3].x;
    for (unsigned j = 0; j < len; j += w) {
        x = step(b, w, p+j, x);
        y = step(b, w, q+j, y);
        z = step(b, w, r+j, z);
        u = step(b, w, s+j, u);
    }
    jobs[0].x = x; jobs[1].x = y; jobs[2].x = z; jobs[3].x = u;
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H) return;
    if (S == 1) {
        memset(result, 0, H);
        return;
    }
    struct work jobs[128];
    unsigned num = 0;
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned n = length[i];
        if (n < 8) {
            uint8_t v = start[i];
            for (unsigned j = 0; j < n; ++j) v = table[events[i][j]][v];
            result[i] = v;
            continue;
        }
        int x = A == 1 ? -1 : tail(S, table, events[i], n);
        if (x >= 0) result[i] = (uint8_t)x;
        else {
            jobs[num++] = (struct work){events[i], n, i, start[i]};
            total += n;
        }
    }
    if (!num) return;
    uint8_t pool[70656];
    if (A == 1 && total >= 16*S) {
        /* One word per length. Repeated squaring covers bits 0 through 16. */
        const uint8_t *power = table[0];
        for (unsigned bit = 0; bit <= 16; ++bit) {
            for (unsigned i = 0; i < num; ++i)
                if (((uint32_t)jobs[i].n >> bit) & 1u) jobs[i].x = power[jobs[i].x];
            if (bit == 16) break;
            uint8_t *next = pool + bit*S;
            for (unsigned x = 0; x < S; ++x) next[x] = power[power[x]];
            power = next;
        }
        for (unsigned i = 0; i < num; ++i) result[jobs[i].id] = jobs[i].x;
        return;
    }
    struct plan b = {table, NULL, 1, A};
    while (b.pitch < S) b.pitch *= 2;
    unsigned w = compile(S, A, table, total, b.pitch, pool, &b.words);
    /* Short prefixes leave whole words for the rolling four-lane loop. */
    for (unsigned i = 0; i < num; ++i) {
        struct work *j = &jobs[i];
        while (j->n & (w-1)) {
            j->x = table[*j->p++][j->x];
            --j->n;
        }
    }
    while (num >= 4) {
        unsigned len = jobs[0].n;
        for (unsigned i = 1; i < 4; ++i)
            if (jobs[i].n < len) len = jobs[i].n;
        if (w == 1) strip(jobs, &b, 1, len);
        else if (w == 2) strip(jobs, &b, 2, len);
        else if (w == 4) strip(jobs, &b, 4, len);
        else strip(jobs, &b, 8, len);
        for (unsigned i = 4; i-- > 0;) {
            jobs[i].p += len;
            jobs[i].n -= len;
            if (!jobs[i].n) {
                result[jobs[i].id] = jobs[i].x;
                jobs[i] = jobs[--num];
            }
        }
    }
    for (unsigned i = 0; i < num; ++i) {
        uint8_t x = jobs[i].x;
        for (unsigned j = 0; j < jobs[i].n; j += w)
            x = step(&b, w, jobs[i].p+j, x);
        result[jobs[i].id] = x;
    }
}
