# Jumping over alternating counter updates

For fewer than two periods Advance takes at most 31 literal steps. Otherwise it composes one period in execution order. A product adds the translation to the last column, including for a single state column. Separate buffers preserve simultaneous assignments. Unit coefficients need only addition or subtraction.

For at least 64 periods, the engine takes one or two periods to match the requested parity, then examines differences at a stride of two. This handles sign flips and swaps. Applying the linear part of one period twice to a difference vector and subtracting that vector gives the next difference. A zero vector proves all higher differences vanish, so the binomial sum is exact.

An unsuccessful probe leaves the starting state intact for binary powering. Both routes finish with the literal remaining steps. Squaring takes logarithmically many cubic matrix products. Completed entries and fields must fit 4096 bits. Temporary sums allow cancellation of up to 16 double-width products and one offset.
