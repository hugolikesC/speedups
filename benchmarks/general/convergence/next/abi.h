/* Included in each standalone translation unit after -Dkernel=... .
   A disagreement in the function type is a build error. */
#include <stdint.h>
void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);
