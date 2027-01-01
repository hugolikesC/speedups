#include <stdint.h>
#include <string.h>

typedef struct {
    const uint8_t *p;
    unsigned n, id;
    uint8_t x;
} Job;

/* Classify rows. If each preserves or reverses order, the two endpoints
   witness the entire range under any composition, even with mixed directions. */
static int classify(unsigned s, unsigned a, const uint8_t *const tab[],
                    uint8_t reset[], int *ordered)
{
    int any = 0, separated = 1;
    *ordered = 1;
    for (unsigned e = 0; e < a; ++e) {
        const uint8_t *r = tab[e];
        if (!((r[0] == 0 && r[s-1] == s-1) || (r[0] == s-1 && r[s-1] == 0)))
            separated = 0;
        reset[e] = r[0] == r[s-1] && !memcmp(r, r+1, s-1);
        if (reset[e]) {
            any = 1;
        } else if (*ordered) {
            int up = r[0] < r[s-1];
            for (unsigned j = 1; j < s; ++j) {
                if (up ? r[j] < r[j-1] : r[j] > r[j-1]) {
                    *ordered = 0;
                    break;
                }
            }
        }
    }
    /* Negative means every row permutes the two extremes. */
    return separated ? -1 : any;
}

/* Try a suffix without changing the job on failure. Charge one unit for
   each transition lookup and report the first successful proof depth. */
static unsigned shorten(Job *job, unsigned s, const uint8_t *const tab[],
                        int ordered, unsigned window)
{
    unsigned budget = job->n / 4;
    const uint8_t *p = job->p + (job->n - window);
    unsigned i = 0;
    uint8_t lo = 0, hi = (uint8_t)(s - 1);
    if (!ordered && s > 2) {
        if (s > budget) return 0;
        uint_least16_t seen[256] = {0};
        uint8_t live[256];
        unsigned count = s;
        for (unsigned j = 0; j < s; ++j) live[j] = (uint8_t)j;
        while (count > 2) {
            if (i == window || count > budget) return 0;
            budget -= count;
            const uint8_t *r = tab[p[i++]];
            unsigned used = 0;
            for (unsigned j = 0; j < count; ++j) {
                uint8_t y = r[live[j]];
                live[used] = y;
                used += seen[y] != i;
                seen[y] = (uint_least16_t)i;
            }
            count = used;
            /* Avoid spending the whole budget on permutation streams. */
            if (i == 4 && count == s) return 0;
        }
        lo = live[0];
        hi = live[count-1];
    }
    while (lo != hi) {
        if (i == window || budget < 2) return 0;
        budget -= 2;
        const uint8_t *r = tab[p[i++]];
        lo = r[lo];
        hi = r[hi];
    }
    job->x = lo;
    job->p = p + i;
    job->n = window - i;
    return i;
}

/* Run up to four independent chains to the next completion, then refill
   only the vacated lanes. */
static void finish(Job jobs[], unsigned m, const uint8_t *const tab[],
                   uint8_t result[])
{
    while (m >= 2) {
        unsigned k = m < 4 ? m : 4;
        unsigned run = jobs[0].n;
        for (unsigned j = 1; j < k; ++j)
            if (jobs[j].n < run) run = jobs[j].n;
        const uint8_t *a = jobs[0].p, *b = jobs[1].p;
        uint8_t x = jobs[0].x, y = jobs[1].x;
        if (k == 4) {
            const uint8_t *c = jobs[2].p, *d = jobs[3].p;
            uint8_t z = jobs[2].x, w = jobs[3].x;
            for (unsigned j = 0; j < run; ++j) {
                x = tab[a[j]][x];
                y = tab[b[j]][y];
                z = tab[c[j]][z];
                w = tab[d[j]][w];
            }
            jobs[2].x = z;
            jobs[3].x = w;
        } else if (k == 3) {
            const uint8_t *c = jobs[2].p;
            uint8_t z = jobs[2].x;
            for (unsigned j = 0; j < run; ++j) {
                x = tab[a[j]][x];
                y = tab[b[j]][y];
                z = tab[c[j]][z];
            }
            jobs[2].x = z;
        } else {
            for (unsigned j = 0; j < run; ++j) {
                x = tab[a[j]][x];
                y = tab[b[j]][y];
            }
        }
        jobs[0].x = x;
        jobs[1].x = y;
        while (k) {
            Job *v = &jobs[--k];
            v->p += run;
            v->n -= run;
            if (!v->n) {
                result[v->id] = v->x;
                *v = jobs[--m];
            }
        }
    }
    if (m) {
        uint8_t x = jobs[0].x;
        for (unsigned j = 0; j < jobs[0].n; ++j) x = tab[jobs[0].p[j]][x];
        result[jobs[0].id] = x;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (S == 1) {
        memset(result, 0, H);
        return;
    }
    Job jobs[128];
    unsigned m = 0, longest = 0;
    uint_least32_t total = 0;
    for (unsigned i = 0; i < H; ++i) {
        if (!length[i]) {
            result[i] = start[i];
            continue;
        }
        total += length[i];
        jobs[m++] = (Job){events[i], length[i], i, start[i]};
    }
    if (!m) return;
    uint8_t reset[256];
    int ordered = S == 2, mode = 0;
    if (total >= 128 && total >= (uint_least32_t)A * S / 2)
        mode = classify(S, A, table, reset, &ordered);
    if (mode > 0) {
        for (unsigned i = 0; i < m; ++i) {
            Job *v = &jobs[i];
            unsigned stop = v->n - v->n / 8;
            for (unsigned j = v->n; j > stop; --j) {
                uint8_t e = v->p[j-1];
                if (reset[e]) {
                    v->x = table[e][0];
                    v->p += j;
                    v->n -= j;
                    break;
                }
            }
        }
    }
    /* One pilot chooses a fixed horizon for the batch. Every actual cut
       needs its own proof. A failed pilot selects plain interleaving. */
    for (unsigned i = 1; i < m; ++i)
        if (jobs[i].n > jobs[longest].n) longest = i;
    Job *pilot = &jobs[longest];
    if (mode >= 0 && pilot->n >= 96) {
        unsigned depth = shorten(pilot, S, table, ordered, pilot->n / 8);
        if (depth) {
            for (unsigned i = 0; i < m; ++i) {
                unsigned window = jobs[i].n / 8;
                if (window > 3 * depth) window = 3 * depth;
                if (window >= 2 && jobs[i].n >= 32)
                    shorten(&jobs[i], S, table, ordered, window);
            }
        }
    }
    finish(jobs, m, table, result);
}
