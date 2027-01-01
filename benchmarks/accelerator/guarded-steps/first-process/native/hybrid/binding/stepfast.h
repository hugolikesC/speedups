#ifndef STEPFAST_V1_H
#define STEPFAST_V1_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Valid for the duration of a call: source points to len ASCII bytes;
   output points to 21 writable, aligned int64_t values. Do not overlap
   the two buffers. A positive return is the number of state fields (1..16).
   Output indexes 16..20 then count interpreted, polynomial, cycle and native
   ticks, followed by proof attempts. A negative result leaves output alone. */
int32_t stepfast_v1(const uint8_t *source, size_t len, int64_t seed, int64_t ticks,
                    int64_t output[21]);

#ifdef __cplusplus
}
#endif
#endif
