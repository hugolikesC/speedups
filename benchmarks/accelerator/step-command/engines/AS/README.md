# Powering affine schedules with sparse rows

Advance takes integer fields, a repeating schedule and a tick count. Each row stores its offset separately and marks nonzero coefficients in a 16-bit mask. Two alternating matrices keep products separate from their inputs. Two state buffers preserve simultaneous reads.

For fewer than two periods the engine runs at most 31 literal steps. Otherwise it composes one period in schedule order. Squaring doubles the number of periods represented. Applying the powers selected by the binary count therefore advances exactly the complete periods. Literal steps finish the remainder. Independent resets and small translations can finish all remaining periods together because resets persist and displacements add.

A magnitude bound guards each machine multiply and addition. Cells promote individually to reusable arbitrary precision integers. A completed entry or state field above 4,096 bits causes a decline. Up to sixteen products and an offset need at most 8,197 temporary bits, allowing cancellation.

Dense composition takes cubic work in field count. Storage is quadratic. Squaring takes at most 49 rounds.
