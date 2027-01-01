For reduced divisors from two through five, group positions by remainder.
Along each group, both the index and the rounded quantity advance by
constant steps. One cubic power sum covers every repetition.

For larger divisors, separate the integral slope and intercept. Negating
the rounded quantity when necessary halves the next divisor. Start with
the highest residual step everywhere. Subtract each missing step over its
prefix of positions. Its quadratic cost difference sums to another cubic
in the step number and rounded prefix length.

The recursion uses logarithmic depth. Exact integer coefficients can grow,
and setup may dominate very short jobs.
