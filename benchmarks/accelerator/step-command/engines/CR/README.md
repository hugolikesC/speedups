# Skipping repeated changes in affine schedules

Short runs use simultaneous updates. For longer runs the engine observes up to six whole periods. Let one period map x to Ax + b. Subtracting consecutive images cancels b, so A maps each displacement to the next. Equal displacement vectors prove a repeating sequence even when the state drifts. Multiplying the cycle displacement by the cycle count skips whole cycles. Equal consecutive second differences similarly justify a quadratic sum.

Otherwise the engine composes and squares the period map in alternating buffers, applying selected powers before the final partial period. For d fields and p steps per period, matrix work costs O(d³(p + log ticks)) with O(d²) storage.

Sixteen products plus an offset fit signed 64-bit arithmetic for magnitudes through 2²⁹. Larger values require explicit checks. If squaring fails, a power that fixes the current state also fixes every remaining multiple. A short retry can replay up to 256 steps. Other overflows require caller fallback even if the final fields fit.
