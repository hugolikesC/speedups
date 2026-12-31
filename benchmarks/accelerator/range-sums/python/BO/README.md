# Summing one loop variable at a time

Nonnegative bound coefficients let all positions attain their maximum
together. An empty range on that path makes the entire sum zero. If a
position can only be zero, its value drops out of the expression. Its
range still matters because some prefixes may admit no iteration.

The solver collects like terms, discards zero coefficients and packs each
exponent into four bits. Summing a power of degree r gives a polynomial
of degree r + 1 in the stop. Substituting an affine stop therefore raises
total degree by at most one per loop. The degree limit of ten prevents
carries between packed exponents.

Constant stops use integer power sums. For dependent stops, coefficients
share a denominator of 2520. The checks verify the tables by their first
differences and values at zero. Small shifts of one position use direct
substitution. General stops use Horner's rule.

Arithmetic counts depend on expression size, depth and degree. Dense
products can create many terms, larger integers cost more, and setup can
outweigh a tiny loop.
