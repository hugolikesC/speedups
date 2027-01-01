#include <stdint.h>
#include <stddef.h>
#include <string.h>

typedef struct {
    const uint8_t *p;
    unsigned left, id;
    uint8_t x;
} Job;

enum { UNKNOWN, ORDERED, CONSTANT, GENERAL };

/* Both directions of monotonicity preserve the endpoint test. */
static uint8_t classify(const uint8_t *r, unsigned s)
{
    if (r[0] == r[s-1])
        return memcmp(r, r+1, s-1) == 0 ? CONSTANT : GENERAL;
    if (r[0] < r[s-1]) {
        for (unsigned i = 1; i < s; ++i)
            if (r[i-1] > r[i]) return GENERAL;
    } else {
        for (unsigned i = 1; i < s; ++i)
            if (r[i-1] < r[i]) return GENERAL;
    }
    return ORDERED;
}

/* A failed endpoint certificate needs the actual reachable set.
   Each pass writes at most as many entries as it has already read. */
static int image(unsigned s, const uint8_t *const t[], Job *job,
                 unsigned w, unsigned *credit)
{
    uint16_t seen[256];
    uint8_t active[256];
    memset(seen, 0, s * sizeof seen[0]);
    unsigned count = s;
    const uint8_t *p = job->p + (job->left - w);
    for (unsigned k = 0; k < w; ++k) {
        if (count > *credit) { *credit = 0; return 0; }
        *credit -= count;
        const uint8_t *row = t[p[k]];
        unsigned out = 0;
        for (unsigned i = 0; i < count; ++i) {
            uint8_t y = row[k == 0 ? i : active[i]];
            if (seen[y] != k+1) {
                seen[y] = (uint16_t)(k+1);
                active[out++] = y;
            }
        }
        if (out == 1) {
            job->x = active[0];
            job->p = p + k + 1;
            job->left = w - k - 1;
            return 1;
        }
        count = out;
    }
    return 0;
}

/* Two distinct outputs disprove convergence. Equal outputs require proof. */
static int shorten(unsigned s, const uint8_t *const t[], Job *job,
                   uint8_t kind[], uint32_t *setup, unsigned credit)
{
    for (unsigned w = 4; w <= credit / 2; w *= 4) {
        credit -= 2*w;
        const uint8_t *p = job->p + (job->left - w);
        uint8_t a = 0, b = (uint8_t)(s-1);
        unsigned k = 0;
        do {
            const uint8_t *r = t[p[k++]];
            a = r[a];
            b = r[b];
        } while (a != b && k < w);
        if (a != b) continue;

        unsigned j = s == 2 ? 0 : k;
        while (j) {
            unsigned e = p[j-1];
            if (kind[e] == UNKNOWN && *setup >= s) {
                *setup -= s;
                kind[e] = classify(t[e], s);
            }
            if (kind[e] == CONSTANT) { j = 0; break; }
            if (kind[e] != ORDERED) break;
            --j;
        }
        if (!j) {
            job->x = a;
            job->p = p + k;
            job->left = w - k;
            return 1;
        }
        if (credit >= s && image(s, t, job, w, &credit)) return 1;
    }
    return 0;
}

/* A small alphabet can encode an ordered pair in one byte. */
static uint8_t step(const uint8_t *const t[], const uint8_t *p,
                    uint8_t x, unsigned stride)
{
    unsigned key = stride == 1 ? p[0] : (p[0] << 4) | p[1];
    return t[key][x];
}

/* Refill each finished lane from the queue. Save states by original ID. */
static void finish(Job q[], unsigned m, const uint8_t *const t[],
                   unsigned stride, uint8_t result[])
{
    while (m >= 2) {
        unsigned lanes = m >= 4 ? 4 : m;
        Job *v = q + (m-lanes);
        unsigned n = v[0].left;
        uint8_t x[4];
        for (unsigned j = 0; j < lanes; ++j) {
            x[j] = v[j].x;
            if (v[j].left < n) n = v[j].left;
        }
        for (unsigned k = 0; k < n; k += stride) {
            x[0] = step(t, v[0].p + k, x[0], stride);
            x[1] = step(t, v[1].p + k, x[1], stride);
            if (lanes >= 3) x[2] = step(t, v[2].p + k, x[2], stride);
            if (lanes == 4) x[3] = step(t, v[3].p + k, x[3], stride);
        }
        for (unsigned j = lanes; j-- > 0;) {
            if (v[j].left == n) {
                result[v[j].id] = x[j];
                v[j] = q[--m];
            } else {
                v[j].x = x[j];
                v[j].p += n;
                v[j].left -= n;
            }
        }
    }
    while (m) {
        Job j = q[--m];
        for (unsigned k = 0; k < j.left; k += stride)
            j.x = step(t, j.p + k, j.x, stride);
        result[j.id] = j.x;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[])
{
    if (!H) return;
    if (S == 1) { memset(result, 0, H); return; }
    uint8_t kind[256] = {0};
    Job q[128];
    uint32_t total = 0, work = 0;
    for (unsigned i = 0; i < H; ++i) total += length[i];
    uint32_t setup = total / 4;
    unsigned m = 0, failures = 0;
    for (unsigned i = 0; i < H; ++i) {
        Job j = {events[i], length[i], i, start[i]};
        if (j.left >= 32) {
            unsigned credit = j.left / (failures < 3 ? 4 : 32);
            if (credit < 8) credit = 8;
            if (shorten(S, table, &j, kind, &setup, credit)) failures = 0;
            else ++failures;
        }
        if (j.left > 4) {
            work += j.left;
            q[m++] = j;
        } else {
            for (unsigned k = 0; k < j.left; ++k) j.x = table[j.p[k]][j.x];
            result[i] = j.x;
        }
    }

    uint8_t storage[16384];
    uint32_t entries = (uint32_t)A * A * S;
    if (A <= 16 && entries <= sizeof storage && entries <= work / 8) {
        const uint8_t *pairs[256];
        uint8_t *dst = storage;
        for (unsigned a = 0; a < A; ++a) {
            for (unsigned b = 0; b < A; ++b) {
                pairs[(a << 4) | b] = dst;
                for (unsigned x = 0; x < S; ++x)
                    *dst++ = table[b][table[a][x]];
            }
        }
        for (unsigned i = 0; i < m; ++i) {
            if (q[i].left & 1u) {
                q[i].x = table[*q[i].p++][q[i].x];
                --q[i].left;
            }
        }
        finish(q, m, pairs, 2, result);
    } else {
        finish(q, m, table, 1, result);
    }
}
