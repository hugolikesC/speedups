/* Small deterministic differential checks. Link with the separate kernel. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

void kernel(unsigned, unsigned, const uint8_t *const [], unsigned,
            const uint8_t [], const uint8_t *const [], const unsigned [],
            uint8_t []);

static uint8_t rows[256][256], data[262145], initial[128];
static const uint8_t *t[256], *p[128];
static unsigned len[128];
static uint32_t batches, histories, transitions;

static int agree(const char *label, unsigned s, unsigned a, unsigned h,
                 const uint8_t *start)
{
    uint8_t expected[128], output[144];
    uint32_t total = 0;
    for (unsigned i = 0; i < h; ++i) {
        if (len[i] > 65536 || start[i] >= s) return 0;
        total += len[i];
        uint8_t x = start[i];
        for (unsigned j = 0; j < len[i]; ++j) {
            unsigned e = p[i][j];
            if (e >= a) return 0;
            x = t[e][x];
            if (x >= s) return 0;
        }
        expected[i] = x;
    }
    if (total > 262144) return 0;
    memset(output, 0xa5, sizeof output);
    for (unsigned i = 0; i < h; ++i) output[8 + i] = (uint8_t)~expected[i];
    kernel(s, a, t, h, start, p, len, output + 8);
    for (unsigned i = 0; i < sizeof output; ++i) {
        unsigned value = i >= 8 && i < 8 + h ? expected[i - 8] : 0xa5;
        if (value != output[i]) {
            printf("%s batch %u slot %u got %u expected %u\n", label,
                   (unsigned)batches, i, (unsigned)output[i], value);
            return 0;
        }
    }
    ++batches;
    histories += h;
    transitions += total;
    return 1;
}

static int unary(void)
{
    static const unsigned lengths[] = {
        0,1,2,3,4,5,6,7,8,9,11,12,13,15,16,17,19,23,24,25,31,32,33,64,97,127
    };
    memset(data, 0, sizeof data);
    t[0] = rows[0];
    for (unsigned s = 1; s <= 4; ++s) {
        unsigned functions = 1;
        for (unsigned j = 0; j < s; ++j) functions *= s;
        for (unsigned code = 0; code < functions; ++code) {
            unsigned q = code, h = 0;
            for (unsigned j = 0; j < s; ++j) {
                rows[0][j] = (uint8_t)(q % s);
                q /= s;
                for (unsigned l = 0; l < sizeof lengths / sizeof lengths[0]; ++l) {
                    initial[h] = (uint8_t)j;
                    p[h] = data + 1;
                    len[h++] = lengths[l];
                }
            }
            if (!agree("unary", s, 1, h, initial)) return 0;
        }
    }
    return 1;
}

static int edges(void)
{
    static const uint8_t f[] = {2, 0, 1}, g[] = {1, 2, 0};
    static const uint8_t almost[] = {0, 1, 0}, reset[] = {2, 2, 2};
    static const unsigned sizes[] = {
        0,1,2,3,4,5,6,7,8,9,15,16,17,23,24,31,32,33,38,39,40,41,47,48,49,63,64,65,
        95,96,97,127,128,129,255,256,257,511,512,1023
    };
    uint8_t end[1024];
    t[0] = f; t[1] = g; t[2] = almost; t[3] = reset;
    for (unsigned pass = 0; pass < 4; ++pass) {
        for (unsigned j = 0; j < sizeof end; ++j)
            end[j] = (uint8_t)((j / (1 + (j / 53) % 41)) % 2);
        if (pass == 1) end[1023] = 2;
        if (pass == 2) end[1023] = 3;
        if (pass == 3) end[1016] = 3;
        for (unsigned i = 0; i < 128; ++i) {
            len[i] = sizes[i % (sizeof sizes / sizeof sizes[0])];
            p[i] = end + sizeof end - len[i];
            if (!len[i]) p[i] = end;
            initial[i] = (uint8_t)(i % 3);
        }
        for (unsigned h = 0; h <= 13; ++h)
            if (!agree("edge", 3, 4, h, initial)) return 0;
        if (!agree("end aligned", 3, 4, 128, initial)) return 0;
    }
    return 1;
}

static int certificates(void)
{
    for (unsigned i = 0; i < 256; ++i) {
        rows[0][i] = (uint8_t)(i ? (i < 60 ? i - 1 : 59) : 0);
        rows[1][i] = (uint8_t)(i / 2);
        rows[2][i] = (uint8_t)i;
    }
    rows[0][254] = 254;  /* Endpoints agree, one interior state never joins. */
    rows[0][255] = 0;
    t[0] = rows[0]; t[1] = rows[1]; t[2] = rows[2];
    memset(data, 0, 8192);
    memset(data + 8192, 1, 8192);
    for (unsigned i = 0; i < 12; ++i) {
        len[i] = (i % 3 == 0) ? 2048 : 8192;
        p[i] = data + (i % 2 ? 8192 : 0);
        initial[i] = i < 6 ? 254 : (uint8_t)(i * 17);
    }
    if (!agree("late dissent", 256, 3, 12, initial)) return 0;
    for (unsigned i = 0; i < 128; ++i) {
        len[i] = 512;
        p[i] = data;
        initial[i] = (uint8_t)(i % 3);
    }
    rows[0][0] = 0; rows[0][1] = 1; rows[0][2] = 0;
    if (!agree("endpoint trap", 3, 2, 128, initial)) return 0;
    rows[0][1] = 0;
    return agree("new table same pointers", 3, 2, 128, initial);
}

static int mixtures(void)
{
    uint32_t q = 17;
    for (unsigned pass = 0; pass < 18; ++pass) {
        unsigned s = 2 + (pass * 43) % 255, a = 2 + (pass * 73) % 255;
        for (unsigned e = 0; e < a; ++e) {
            t[e] = rows[e];
            for (unsigned x = 0; x < s; ++x) {
                q = q * 1664525u + 1013904223u;
                rows[e][x] = (uint8_t)((pass % 2 ? x + 3 * e + 1 : q >> 10) % s);
            }
        }
        unsigned at = 1;
        for (unsigned i = 0; i < 67; ++i) {
            initial[i] = (uint8_t)((31 * i + pass) % s);
            len[i] = (i * 79 + pass * 131) % 2609;
            p[i] = data + at;
            for (unsigned j = 0; j < len[i]; ) {
                q = q * 1664525u + 1013904223u;
                unsigned run = (pass % 3 && (q & 4)) ? 1 + (q >> 9) % 511 : 1;
                if (run > len[i] - j) run = len[i] - j;
                memset(data + at + j, (int)((q >> 16) % a), run);
                j += run;
            }
            at += len[i];
        }
        if (!agree("ragged", s, a, 67, initial)) return 0;
    }
    return 1;
}

static int run_boundaries(void)
{
    static const uint8_t cycle[] = {1, 2, 0};
    static const uint8_t flip[] = {0, 2, 1};
    static const unsigned runs[] = {31,32,33,39,40,41,63,64,65,127};
    uint8_t example[42] = {0};
    example[41] = 1;
    t[0] = cycle; t[1] = flip;
    p[0] = example; len[0] = 42; initial[0] = 0;
    if (!agree("example", 3, 2, 1, initial)) return 0;
    for (unsigned j = 0; j < sizeof runs / sizeof runs[0]; ++j) {
        for (unsigned i = 0; i < 128; ++i) {
            unsigned lead = i % 32, run = runs[j];
            uint8_t *buf = data + i * 256 + 1;
            unsigned n = lead + run + i / 32;
            for (unsigned k = 0; k < lead; ++k) buf[k] = (uint8_t)(k % 2);
            memset(buf + lead, 0, run);
            memset(buf + lead + run, 1, i / 32);
            if (i >= 96) buf[lead + 17] = 1;
            initial[i] = (uint8_t)(i % 3);
            len[i] = n;
            p[i] = buf;
        }
        if (!agree("sample alignment", 3, 2, 128, initial)) return 0;
    }
    return 1;
}

static int maxima(void)
{
    for (unsigned e = 0; e < 256; ++e) {
        t[e] = rows[e];
        for (unsigned j = 0; j < 256; ++j)
            rows[e][j] = (uint8_t)(e + j + 1);
    }
    for (unsigned i = 0; i < 4; ++i) {
        len[i] = 65536;
        initial[i] = (uint8_t)(255 - i);
        p[i] = data + 1 + i * 65536;
    }
    memset(data, 0, sizeof data);
    if (!agree("all 256 states in cycle", 256, 1, 4, initial)) return 0;
    rows[0][255] = 1;
    if (!agree("long cycle", 256, 1, 4, initial)) return 0;
    rows[0][255] = 255;
    initial[0] = 0;
    initial[1] = 255;
    if (!agree("long transient", 256, 1, 4, initial)) return 0;
    rows[0][255] = 1;
    memset(data + 1 + 65536, 255, 65536);
    for (unsigned i = 0; i < 65536; ++i) {
        data[1 + 131072 + i] = (uint8_t)(i / 123);
        data[1 + 196608 + i] = (uint8_t)(19 * i);
    }
    if (!agree("full length", 256, 256, 4, initial)) return 0;
    memset(data, 0, 512);
    rows[0][255] = 0;
    for (unsigned i = 0; i < 128; ++i) {
        len[i] = (i * 97) % 512;
        p[i] = data;
        initial[i] = (uint8_t)(i * 53);
    }
    if (!agree("unfinished and reused orbits", 256, 1, 128, initial)) return 0;
    t[1] = t[0];
    for (unsigned i = 0; i < 128; ++i) {
        len[i] = 256 - i;
        p[i] = t[i % 7] + i;
    }
    return agree("shared rows events and starts", 256, 256, 128, t[0]);
}

int main(void)
{
    if (!unary() || !edges() || !certificates() || !mixtures() ||
        !run_boundaries() || !maxima()) {
        puts("check failed");
        return 1;
    }
    printf("verified %u batches, %u histories, %u reference transitions\n",
           (unsigned)batches, (unsigned)histories, (unsigned)transitions);
    return 0;
}
