# Summing a polynomial through dependent loop bounds

The solver removes loops from the inside out. For each exponent k, a
table gives 2520 times the sum of the first b nonnegative integers
raised to k. Each row starts at zero and its first difference equals
2520 times b raised to k. These identities also cover empty ranges.

For an affine stop, Horner’s rule combines all contributions to each
power before multiplying by the stop. Constant inner stops use numeric
power sums. The outermost sum needs one scalar accumulator. The final
division is exact because every original summand is integral.

Each elimination raises total degree by at most one. Four bits per
exponent suffice through degree ten. The shared divisor fits in 57 bits.
Coefficients use arbitrary precision.

Work depends on the number of monomials and their bit lengths. Dense
products can require every pair of terms. Small ranges can cost less
to enumerate directly.
