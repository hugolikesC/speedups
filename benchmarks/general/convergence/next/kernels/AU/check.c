#include <stdint.h>
#include <stdio.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);

static const uint8_t *table[256], *history[128];
static uint8_t start[128], maps[256][256], data[262144];
static unsigned length[128];
static unsigned long calls, histories, ticks, errors;

static void compare(const char *test, unsigned S, unsigned A, unsigned H)
{
    uint8_t expected[128], guarded[130];
    unsigned long n = 0;
    for (unsigned i = 0; i < 130; ++i) guarded[i] = 165;
    for (unsigned i = 0; i < H; ++i) {
        uint8_t x = start[i];
        n += length[i];
        for (unsigned j = 0; j < length[i]; ++j)
            x = table[history[i][j]][x];
        expected[i] = x;
        guarded[i+1] = (uint8_t)(255-x);
    }
    if (n > 262144) {
        printf("invalid test %s\n", test);
        ++errors;
        return;
    }
    ++calls;
    histories += H;
    ticks += n;
    kernel(S, A, table, H, start, history, length, guarded+1);
    for (unsigned i = 0; i < 130; ++i) {
        unsigned want = i && i <= H ? expected[i-1] : 165;
        if (guarded[i] != want) {
            if (errors++ < 6)
                printf("FAIL %s call %lu byte %u got %u expected %u\n",
                       test, calls, i, (unsigned)guarded[i], want);
        }
    }
}

static void exhaustive(void)
{
    uint8_t rows[2][3], words[16][128];
    table[0] = rows[0];
    table[1] = rows[1];
    /* Every two-state binary table and every word of length zero to five. */
    unsigned h = 0;
    for (unsigned n = 0; n <= 5; ++n) {
        for (unsigned v = 0; v < (1u << n); ++v) {
            for (unsigned i = 0; i < n; ++i)
                data[5*h+i] = (uint8_t)((v >> i) & 1u);
            for (unsigned s = 0; s < 2; ++s) {
                start[h] = (uint8_t)s;
                history[h] = data + 5*(h-s);
                length[h++] = n;
            }
        }
    }
    for (unsigned m = 0; m < 16; ++m) {
        for (unsigned j = 0; j < 4; ++j)
            rows[j/2][j%2] = (uint8_t)((m >> j) & 1u);
        compare("short", 2, 2, h);
    }

    /* Every three-state binary table, four-symbol tail and input state.
       The shared prefixes give the tail plenty of work to eliminate. */
    for (unsigned v = 0; v < 16; ++v) {
        for (unsigned j = 0; j < 124; ++j) words[v][j] = (uint8_t)(j % 2);
        for (unsigned j = 0; j < 4; ++j)
            words[v][124+j] = (uint8_t)((v >> j) & 1u);
        for (unsigned s = 0; s < 3; ++s) {
            history[3*v+s] = words[v];
            length[3*v+s] = 128;
            start[3*v+s] = (uint8_t)s;
        }
    }
    for (unsigned m = 0; m < 729; ++m) {
        unsigned code = m;
        for (unsigned j = 0; j < 6; ++j) {
            rows[j/3][j%3] = (uint8_t)(code % 3);
            code /= 3;
        }
        compare("tails", 3, 2, 48);
    }
}

static void witnesses(void)
{
    table[0] = maps[0];
    table[1] = maps[1];
    for (unsigned i = 0; i < 128; ++i) {
        start[i] = (uint8_t)(i % 16);
        length[i] = 128;
        history[i] = data;
    }
    for (unsigned j = 0; j < 128; ++j) data[j] = (uint8_t)(j < 120);
    for (unsigned j = 0; j < 16; ++j) {
        maps[0][j] = 0;
        maps[1][j] = (uint8_t)j;
    }
    maps[0][15] = 1;
    maps[0][1] = 2;
    maps[0][14] = 3;
    maps[0][7] = 7;
    compare("four agree, hidden fixed point", 16, 2, 128);
    maps[0][7] = 4;
    compare("all agree", 16, 2, 128);
    maps[0][7] = 7;
    compare("fresh call", 16, 2, 128);

    for (unsigned j = 0; j < 64; ++j) {
        maps[1][j] = (uint8_t)j;
        maps[0][j] = j < 4 ? 0 : (uint8_t)(j-1);
        length[j] = 320;
        start[j] = (uint8_t)j;
    }
    maps[0][63] = 1;
    maps[0][1] = 2;
    maps[0][62] = 3;
    for (unsigned j = 0; j < 320; ++j) data[j] = (uint8_t)(j < 310);
    compare("proof exceeds credit", 64, 2, 64);

    for (unsigned j = 0; j < 6; ++j) {
        maps[0][j] = (uint8_t)(j % 2);
        maps[1][j] = (uint8_t)(j < 2 ? 2 : j);
    }
    for (unsigned i = 0; i < 32; ++i) {
        history[i] = data + 1024*i;
        start[i] = (uint8_t)(i % 6);
        length[i] = 1024;
        for (unsigned j = 0; j < 1024; ++j) data[1024*i+j] = 1;
        data[1024*i+1022] = 0;
    }
    compare("two-symbol reset", 6, 2, 32);
    for (unsigned j = 0; j < 6; ++j) {
        maps[0][j] = 3;
        maps[1][j] = (uint8_t)j;
    }
    for (unsigned i = 0; i < 4096; ++i) data[i] = 1;
    data[4096-128] = 0;
    history[0] = history[1] = data;
    length[0] = 4096;
    length[1] = 64;
    compare("shorter than remembered tail", 6, 2, 2);
    data[4096-128] = 1;
    data[4096-900] = 0;
    compare("rare reset beyond probe bands", 6, 2, 2);
}

static void limits(void)
{
    for (unsigned a = 0; a < 256; ++a) {
        table[a] = maps[a];
        for (unsigned s = 0; s < 256; ++s) maps[a][s] = (uint8_t)(s + a + 1);
    }
    for (unsigned i = 0; i < 128; ++i) {
        length[i] = 0;
        start[i] = (uint8_t)(255-i);
        history[i] = table[i];
    }
    compare("empty batch", 256, 256, 0);
    compare("empty histories", 256, 256, 128);
    for (unsigned i = 0; i < 128; ++i) length[i] = 256;
    compare("tables also used as histories", 256, 256, 128);
    for (unsigned i = 0; i < 128; ++i) {
        length[i] = 128;
        history[i] = start;
    }
    compare("starts also used as histories", 256, 256, 128);

    for (unsigned i = 0; i < 4; ++i) {
        length[i] = 65536;
        history[i] = data + i*65536u;
    }
    for (unsigned j = 0; j < 262144; ++j) data[j] = (uint8_t)j;
    compare("maxima", 256, 256, 4);
    for (unsigned j = 0; j < 262144; ++j) data[j] = (uint8_t)(7 - j % 8);
    data[1] = 7;
    for (unsigned a = 0; a < 8; ++a)
        for (unsigned s = 0; s < 256; ++s) maps[a][s] = (uint8_t)(s + 7-a);
    compare("pair capacity", 256, 8, 4);
    compare("pair capacity exceeded", 256, 9, 4);
    for (unsigned i = 0; i < 65536; ++i) data[i] = 0;
    compare("one letter", 256, 1, 1);

    uint8_t zero = 0;
    for (unsigned a = 0; a < 256; ++a) table[a] = &zero;
    for (unsigned i = 0; i < 4; ++i) start[i] = 0;
    compare("singleton", 1, 256, 4);
}

static uint32_t draw(uint32_t *value)
{
    *value = *value * 1664525u + 1013904223u;
    return *value >> 8;
}

static void mixed(void)
{
    uint32_t stream = 1;
    static const unsigned sizes[] = {0, 1, 2, 3, 63, 64, 65, 127, 128, 511, 1024};
    for (unsigned test = 0; test < 64; ++test) {
        unsigned S = 2 + draw(&stream) % 255;
        unsigned A = 1 + draw(&stream) % 19;
        unsigned H = 1 + draw(&stream) % 128;
        for (unsigned a = 0; a < A; ++a) {
            table[a] = maps[a];
            for (unsigned s = 0; s < S; ++s) {
                unsigned x = draw(&stream) % S;
                if (test % 4 == 0) x = (s + a) % S;
                if (test % 4 == 1) x %= 1 + a % 5;
                if (test % 4 == 2 && !a) x = S-1;
                maps[a][s] = (uint8_t)x;
            }
        }
        unsigned offset = 1;
        for (unsigned i = 0; i < H; ++i) {
            start[i] = (uint8_t)(draw(&stream) % S);
            length[i] = i < 11 ? sizes[i] : draw(&stream) % 1025;
            history[i] = data + offset;
            for (unsigned j = 0; j < length[i]; ++j)
                data[offset++] = (uint8_t)(draw(&stream) % A);
        }
        compare("uneven histories", S, A, H);
    }
}

int main(void)
{
    exhaustive();
    witnesses();
    limits();
    mixed();
    printf("%lu calls, %lu histories, %lu transitions, %lu failures\n",
           calls, histories, ticks, errors);
    return errors != 0;
}
