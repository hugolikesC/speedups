#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static unsigned draw(uint32_t *state, unsigned n)
{
    *state = (uint32_t)(*state * 1664525UL + 1013904223UL);
    return (*state >> 8) % n;
}

static int verify(unsigned number, unsigned S, unsigned A, const uint8_t *const t[],
                  unsigned H, const uint8_t start[], const uint8_t *const streams[],
                  const unsigned length[])
{
    uint8_t expected[128], storage[130];
    unsigned total = 0;
    for (unsigned i = 0; i < H; ++i) {
        unsigned x = start[i];
        total += length[i];
        if (x >= S || length[i] > 65536 || total > 262144)
            return 1;
        for (unsigned j = 0; j < length[i]; ++j) {
            unsigned event = streams[i][j];
            if (event >= A)
                return 1;
            x = t[event][x];
            if (x >= S)
                return 1;
        }
        expected[i] = (uint8_t)x;
    }
    memset(storage, 173, sizeof storage);
    kernel(S, A, t, H, start, streams, length, storage + 1);
    for (unsigned i = 0; i < sizeof storage; ++i) {
        unsigned want = (i && i <= H) ? expected[i - 1] : 173;
        if (storage[i] != want) {
            printf("case %u S %u A %u H %u byte %u got %u expected %u\n",
                   number, S, A, H, i, (unsigned)storage[i], want);
            return 1;
        }
    }
    return 0;
}

int main(void)
{
    unsigned cases = 0, length[128] = {0};
    uint8_t start[128] = {0}, one[1] = {0};
    const uint8_t *t[256] = {one}, *streams[128] = {one};
    if (verify(++cases, 1, 1, t, 0, start, streams, length))
        return 1;
    length[0] = 1;
    if (verify(++cases, 1, 1, t, 1, start, streams, length))
        return 1;

    /* All two-letter machines on three states and all four-letter tails.
       The prefix uses a separate identity letter, preserving every start. */
    uint8_t tiny[3][3] = {{0}, {0}, {0, 1, 2}}, words[16][128];
    for (unsigned j = 0; j < 3; ++j)
        t[j] = tiny[j];
    for (unsigned w = 0; w < 16; ++w) {
        memset(words[w], 2, 124);
        for (unsigned j = 0; j < 4; ++j)
            words[w][124 + j] = (w >> j) & 1;
        for (unsigned x = 0; x < 3; ++x) {
            unsigned h = 3 * w + x;
            start[h] = (uint8_t)x;
            length[h] = 128;
            streams[h] = words[w];
        }
    }
    for (unsigned code = 0; code < 729; ++code) {
        unsigned v = code;
        for (unsigned i = 0; i < 6; ++i) {
            tiny[i / 3][i % 3] = (uint8_t)(v % 3);
            v /= 3;
        }
        if (verify(++cases, 3, 3, t, 48, start, streams, length))
            return 1;
    }

    /* Endpoint agreement on a nonmonotone map is insufficient. The last
       two tails test a four-state image with and without full convergence. */
    const uint8_t rows[9][8] = {
        {0,1,2,3,4,5,6,7}, {1,2,3,4,5,6,7,7}, {7,6,5,4,3,2,1,0},
        {0,1,2,3,4,5,6,0}, {0,2,4,6,0,2,4,6}, {0,1,0,1,0,1,0,1},
        {6,6,6,6,6,6,6,6}, {0,1,0,2,0,3,4,5}, {0,0,1,2,3,4,5,6}
    };
    const uint8_t tails[8][8] = {
        {1,1,1,1,1,1,1,1}, {2,8,8,8,8,8,8,8}, {0,0,0,0,0,0,0,3},
        {6,1,2,1,0,8,1,3}, {3,1,1,1,1,1,1,1}, {0,0,0,0,0,0,0,6},
        {0,0,0,0,0,0,4,7}, {0,0,0,0,0,0,4,5}
    };
    uint8_t bank[8][256] = {{0}};
    for (unsigned j = 0; j < 9; ++j)
        t[j] = rows[j];
    for (unsigned i = 0; i < 8; ++i) {
        memcpy(bank[i] + 248, tails[i], 8);
        for (unsigned x = 0; x < 8; ++x) {
            unsigned h = i * 8 + x;
            length[h] = 256;
            start[h] = (uint8_t)x;
            streams[h] = bank[i];
        }
    }
    if (verify(++cases, 8, 9, t, 64, start, streams, length))
        return 1;

    /* Every pattern of ties among the first eight lanes, with replacements. */
    for (unsigned mask = 0; mask < 256; ++mask) {
        for (unsigned h = 0; h < 16; ++h) {
            length[h] = h < 8 ? 10 + h % 6 : 8 + ((mask >> (h - 8)) & 1);
            streams[h] = bank[h % 8] + 256 - length[h];
        }
        if (verify(++cases, 8, 9, t, 16, start, streams, length))
            return 1;
    }

    /* Full alphabet and state range. Share one stream at maximum length. */
    uint8_t shifts[512], data[65536], sample[2048];
    uint32_t seed = 1;
    for (unsigned x = 0; x < 512; ++x)
        shifts[x] = (uint8_t)x;
    for (unsigned e = 0; e < 256; ++e)
        t[e] = shifts + e;
    for (unsigned j = 0; j < sizeof data; ++j)
        data[j] = (uint8_t)draw(&seed, 256);
    for (unsigned h = 0; h < 128; ++h) {
        streams[h] = data;
        start[h] = (uint8_t)(255 - h);
        length[h] = h < 4 ? 65536 : 2048;
    }
    if (verify(++cases, 256, 256, t, 4, start, streams, length))
        return 1;
    for (unsigned h = 0; h < 128; ++h)
        length[h] = 2048;
    if (verify(++cases, 256, 256, t, 128, start, streams, length))
        return 1;
    for (unsigned h = 0; h < 128; ++h)
        length[h] = 0;
    if (verify(++cases, 256, 256, t, 128, start, streams, length))
        return 1;
    for (unsigned h = 0; h < 17; ++h)
        length[h] = 65536u >> h;
    if (verify(++cases, 256, 256, t, 17, start, streams, length))
        return 1;

    /* Identical pointer arrays, overlapping inputs, and a mutable caller
       changing table contents between separate calls. */
    for (unsigned h = 0; h < 128; ++h)
        length[h] = 256;
    if (verify(++cases, 256, 256, t, 128, shifts, t, length))
        return 1;
    memset(shifts + 255, 255, 256);
    if (verify(++cases, 256, 256, t, 128, shifts, t, length))
        return 1;

    /* Vary shapes, aliases, lengths around cutoffs and the active lane count. */
    const unsigned edges[] = {0,1,7,8,15,16,31,32,127,128,129,255,256,257,1024};
    for (unsigned k = 0; k < 160; ++k) {
        unsigned S = 1 + draw(&seed, 256), A = 1 + draw(&seed, 256);
        unsigned H = k % 128 + 1;
        for (unsigned e = 0; e < A; ++e) {
            uint8_t *row = data + 256 * e;
            for (unsigned x = 0; x < S; ++x)
                row[x] = (uint8_t)draw(&seed, S);
            if (k % 3 == 0 && e % 13 == 0)
                memset(row, row[0], S);
            t[e] = e && e % 11 == 0 ? row - 256 : row;
        }
        for (unsigned i = 0; i < 2048; ++i)
            sample[i] = (uint8_t)draw(&seed, A);
        for (unsigned h = 0; h < H; ++h) {
            start[h] = (uint8_t)draw(&seed, S);
            length[h] = h % 2 ? draw(&seed, 1025) :
                edges[(h + k) % (sizeof edges / sizeof edges[0])];
            streams[h] = sample + draw(&seed, 1025);
        }
        if (verify(++cases, S, A, t, H, start, streams, length))
            return 1;
    }
    printf("Passed %u differential batches\n", cases);
    return 0;
}
