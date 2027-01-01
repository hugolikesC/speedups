#include <stdint.h>
#include <string.h>

/* A failed probe can only decline a shortcut. The backward composition
   has to agree on every state before we discard the prefix. */
static int constant_tail(unsigned states, const uint8_t *const table[],
                         const uint8_t *p, uint32_t n)
{
    uint32_t depth = n / (4u * states);
    if (depth < 2 || states == 2)
        return -1;
    if (depth > 128)
        depth = 128;
    unsigned x = 0, y = states - 1;
    for (uint32_t j = n - depth; j < n && x != y; ++j) {
        const uint8_t *row = table[p[j]];
        x = row[x];
        y = row[y];
    }
    if (x != y)
        return -1;

    uint8_t image[2][256];
    const uint8_t *map = table[p[n - 1]];
    for (uint32_t k = 2; k <= depth; ++k) {
        const uint8_t *row = table[p[n - k]];
        uint8_t *next = image[k & 1u];
        for (unsigned s = 0; s < states; ++s)
            next[s] = map[row[s]];
        if (next[0] == next[states - 1] &&
            memcmp(next, next + 1, states - 1) == 0)
            return next[0];
        map = next;
    }
    return -1;
}

struct piece {
    const uint8_t *p;
    uint32_t count;
    unsigned id;
};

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
    uint32_t eligible = 0;
    for (unsigned i = 0; i < H; ++i)
        if (length[i] > 8)
            eligible += length[i];

    uint8_t reset[256];
    unsigned any = 0;
    if (eligible >= 4u * A) {
        for (unsigned a = 0; a < A; ++a) {
            const uint8_t *r = table[a];
            reset[a] = r[0] == r[S - 1] && memcmp(r, r + 1, S - 1) == 0;
            any |= reset[a];
        }
    }

    uint32_t left[128], longest = 0, total = 0;
    for (unsigned i = 0; i < H; ++i) {
        const uint8_t *p = events[i];
        uint32_t n = length[i];
        uint8_t state = start[i];
        if (any && n > 8) {
            for (uint32_t j = n; j > n / 2; --j) {
                if (reset[p[j - 1]]) {
                    state = table[p[j - 1]][0];
                    p += j;
                    n -= j;
                    break;
                }
            }
        }
        if (n <= 8) {
            for (uint32_t j = 0; j < n; ++j)
                state = table[p[j]][state];
            n = 0;
        } else {
            int known = constant_tail(S, table, p, n);
            if (known >= 0) {
                state = (uint8_t)known;
                n = 0;
            }
        }
        result[i] = state;
        left[i] = n;
        total += n;
        if (n > longest)
            longest = n;
    }
    if (!total)
        return;

    /* McNaughton wrap-around. If a history crosses a lane boundary,
       put its prefix at time zero in the next lane, its suffix late
       in this lane. The history length never exceeds the horizon. */
    uint32_t horizon = (total + 3u) / 4u;
    if (horizon < longest)
        horizon = longest;
    struct piece blocks[128 + 3], *next = blocks;
    struct piece *lane[4] = {blocks};
    unsigned live = 1;
    uint32_t used = 0;
    for (unsigned i = 0; i < H; ++i) {
        uint32_t n = left[i];
        if (!n)
            continue;
        const uint8_t *p = events[i] + (length[i] - n);
        uint32_t room = horizon - used;
        if (n > room) {
            n -= room;
            if (room)
                *next++ = (struct piece){p + n, room, i};
            lane[live++] = next;
            used = 0;
        }
        *next++ = (struct piece){p, n, i};
        used += n;
    }

    /* Stop at the next boundary in any lane. Store all outgoing states
       before loading the next set of simultaneous slices. */
    while (total) {
        const uint8_t *p[4];
        uint8_t x[4];
        uint32_t span = lane[0]->count;
        for (unsigned i = 0; i < live; ++i) {
            p[i] = lane[i]->p;
            x[i] = result[lane[i]->id];
            if (lane[i]->count < span)
                span = lane[i]->count;
        }
        if (live == 4) {
            for (uint32_t j = 0; j < span; ++j) {
                x[0] = table[p[0][j]][x[0]];
                x[1] = table[p[1][j]][x[1]];
                x[2] = table[p[2][j]][x[2]];
                x[3] = table[p[3][j]][x[3]];
            }
        } else if (live == 3) {
            for (uint32_t j = 0; j < span; ++j) {
                x[0] = table[p[0][j]][x[0]];
                x[1] = table[p[1][j]][x[1]];
                x[2] = table[p[2][j]][x[2]];
            }
        } else if (live == 2) {
            for (uint32_t j = 0; j < span; ++j) {
                x[0] = table[p[0][j]][x[0]];
                x[1] = table[p[1][j]][x[1]];
            }
        } else {
            for (uint32_t j = 0; j < span; ++j)
                x[0] = table[p[0][j]][x[0]];
        }
        total -= span * live;
        for (unsigned i = 0; i < live; ++i) {
            struct piece *q = lane[i];
            result[q->id] = x[i];
            q->count -= span;
            if (q->count)
                q->p += span;
            else
                ++lane[i];
        }
        /* Only the final lane can end before the common horizon. */
        if (lane[live - 1] == next)
            --live;
    }
}
