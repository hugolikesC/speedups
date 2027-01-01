#include <stdint.h>
#include <string.h>

/* The remaining suffix is reset-free. Keep up to four ways out of a state. */
enum { LIMIT = 4, UNKNOWN = 255 };

typedef struct {
    uint8_t count[256];
    uint8_t code[256][LIMIT];
} Exits;

static unsigned exits(Exits *index, unsigned x, unsigned A,
                      const uint8_t *const table[], const uint8_t reset[]) {
    if (index->count[x] != UNKNOWN) return index->count[x];
    unsigned k = 0;
    for (unsigned a = 0; a < A; ++a) {
        if (!reset[a] && table[a][x] != x) {
            if (k == LIMIT) {
                ++k;  /* Dense. Never search a truncated list. */
                break;
            }
            index->code[x][k++] = (uint8_t)a;
        }
    }
    index->count[x] = (uint8_t)k;
    return k;
}

/* Limit read-ahead when another candidate may occur much earlier. */
static unsigned next_exit(const uint8_t *p, unsigned n,
                          const uint8_t codes[], unsigned k) {
    unsigned done = 0, window = k == 1 ? 16384 : 64;
    while (done < n) {
        unsigned size = n - done < window ? n - done : window;
        unsigned first = size;
        const uint8_t *block = p + done;
        for (unsigned j = 0; j < k && first; ++j) {
            const uint8_t *q = memchr(block, codes[j], first);
            if (q) first = (unsigned)(q - block);
        }
        done += first;
        if (first < size) break;
        if (window < 16384) window *= 2;
    }
    return done;
}

/* A bounded backward proof for a dense remainder. Return S on failure. */
static unsigned collapse(unsigned S, const uint8_t *const table[],
                         const uint8_t *p, unsigned n) {
    uint8_t work[2][256];
    unsigned budget = n / (8u * S);
    const uint8_t *tail = table[p[n - 1]];
    for (unsigned j = 1; j < budget; ++j) {
        const uint8_t *row = table[p[n - 1 - j]];
        uint8_t *next = work[j & 1];
        for (unsigned x = 0; x < S; ++x) next[x] = tail[row[x]];
        if (next[0] == next[S - 1] && !memcmp(next, next + 1, S - 1))
            return next[0];
        tail = next;
    }
    return S;
}

typedef struct {
    const uint8_t *p;
    unsigned n, id, state;
} Job;

static void finish(const uint8_t *const table[], Job jobs[], unsigned count,
                   uint8_t result[]) {
    while (count >= 4) {
        Job *r = jobs + (count - 4);
        unsigned n = r[0].n;
        for (unsigned j = 1; j < 4; ++j)
            if (r[j].n < n) n = r[j].n;
        unsigned x0 = r[0].state, x1 = r[1].state;
        unsigned x2 = r[2].state, x3 = r[3].state;
        for (unsigned j = 0; j < n; ++j) {
            x0 = table[r[0].p[j]][x0];
            x1 = table[r[1].p[j]][x1];
            x2 = table[r[2].p[j]][x2];
            x3 = table[r[3].p[j]][x3];
        }
        r[0].state = x0; r[1].state = x1;
        r[2].state = x2; r[3].state = x3;
        /* Compact in place. The write cursor never passes the reader. */
        count -= 4;
        for (unsigned j = 0; j < 4; ++j) {
            if (r[j].n == n) {
                result[r[j].id] = (uint8_t)r[j].state;
            } else {
                r[j].p += n;
                r[j].n -= n;
                jobs[count++] = r[j];
            }
        }
    }
    for (unsigned i = 0; i < count; ++i) {
        unsigned x = jobs[i].state;
        for (unsigned j = 0; j < jobs[i].n; ++j)
            x = table[jobs[i].p[j]][x];
        result[jobs[i].id] = (uint8_t)x;
    }
}

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]) {
    if (!H) return;
    if (S == 1) {
        memset(result, 0, H);
        return;
    }
    uint32_t total = 0;
    for (unsigned i = 0; i < H; ++i) total += length[i];
    if (total < 256 || total < 4u * A) {
        for (unsigned i = 0; i < H; ++i) {
            unsigned x = start[i];
            for (unsigned j = 0; j < length[i]; ++j)
                x = table[events[i][j]][x];
            result[i] = (uint8_t)x;
        }
        return;
    }

    uint8_t reset[256];
    unsigned resets = 0, single = 0;
    for (unsigned a = 0; a < A; ++a) {
        const uint8_t *row = table[a];
        reset[a] = row[0] == row[S - 1] && !memcmp(row, row + 1, S - 1);
        if (reset[a]) {
            ++resets;
            single = a;
        }
    }
    Exits index;
    memset(index.count, UNKNOWN, S);
    Job jobs[128];
    unsigned count = 0;
    for (unsigned i = 0; i < H; ++i) {
        const uint8_t *p = events[i];
        unsigned n = length[i], x = start[i];
        if (resets && n) {
            unsigned end = n;
            if (resets == 1) {
                while (end >= 256 && !memchr(p + (end - 256), (int)single, 256))
                    end -= 256;
            }
            while (end && !reset[p[end - 1]]) --end;
            if (end) {
                x = table[p[end - 1]][0];
                p += end;
                n -= end;
            }
        }

        unsigned short_gaps = 0;
        while (n >= 64) {
            unsigned k = exits(&index, x, A, table, reset);
            if (!k) {
                n = 0;
                break;
            }
            if (k > LIMIT || k == A - resets) break;
            unsigned skip = next_exit(p, n, index.code[x], k);
            if (skip == n) {
                n = 0;
                break;
            }
            x = table[p[skip]][x];
            p += skip + 1;
            n -= skip + 1;
            if (skip < 12u * k && ++short_gaps == 2) break;
        }
        if (S > 2 && n >= 32u * S) {
            unsigned same = collapse(S, table, p, n);
            if (same < S) {
                x = same;
                n = 0;
            }
        }
        if (n < 16) {
            for (unsigned j = 0; j < n; ++j) x = table[p[j]][x];
            result[i] = (uint8_t)x;
        } else {
            jobs[count++] = (Job){p, n, i, x};
        }
    }
    finish(table, jobs, count, result);
}
