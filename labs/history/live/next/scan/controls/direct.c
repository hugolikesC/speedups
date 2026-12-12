/* Straight C11 controls for the byte counters. No explicit SIMD. */
#include <stddef.h>
#include <stdint.h>

#ifdef _WIN32
# define SCAN_API __declspec(dllexport)
#else
# define SCAN_API
#endif

_Static_assert(sizeof(size_t) <= sizeof(uint64_t), "input length must fit in uint64_t");

SCAN_API int scan_uses_neon(void) {
    return 0;
}

SCAN_API void scan_lf_tab(const uint8_t *src, size_t n, uint64_t out[2]) {
    uint64_t lf = 0;
    uint64_t tab = 0;
#ifdef TWO_PASSES
    for (size_t i = 0; i < n; ++i) {
        lf += src[i] == 10;
    }
    for (size_t i = 0; i < n; ++i) {
        tab += src[i] == 9;
    }
#else
    for (size_t i = 0; i < n; ++i) {
        const uint8_t value = src[i];
        lf += value == 10;
        tab += value == 9;
    }
#endif
    out[0] = lf;
    out[1] = tab;
}
