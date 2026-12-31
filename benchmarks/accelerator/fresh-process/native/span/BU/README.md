# Eight independent lanes for range statistics

Each request borrows its half-open slice and scans it once. For at least
16 values, groups of eight feed eight independent sets of minimum,
maximum and sum accumulators. Fixed lane counts give the compiler an
opportunity to use vector instructions. Short windows and leftover
values use a scalar loop.

Each lane covers distinct positions. Combining their extrema and adding
their sums therefore accounts for each full group exactly once. An
empty window keeps the initial largest and smallest signed 32-bit values
and a zero sum. Every addition widens the input first. Even 131072 values
of magnitude 2^31 give a sum of magnitude at most 2^48, so the wrapping
additions are exact.

Work scales with the request count plus the total window lengths.
The output vector follows request order. Scratch space is constant.
There is no index to build, but overlapping windows reread shared values.
