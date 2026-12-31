# Sharing power sums across nested ranges

Expand the expression into integer coefficients keyed by packed exponents. Four bits per exponent suffice. Each loop elimination raises total degree by at most one, so the degree stays below eleven. Adding keys multiplies monomials without carries. The lowest four bits select the innermost power.

For a constant stop, all terms share a vector of power sums built from triangular numbers and sums of squares. For a stop equal to an earlier position plus zero, one or two, substitute the corresponding polynomial directly. Its integer coefficients include a factor of 2520. Divide out all such factors once at the end.

The sum of power p starts at zero and increases by x raised to p when the stop advances from x to x plus one. These identities determine the polynomials and cover empty ranges. For other affine stops, collect like powers and use Horner's rule to apply the whole linear expression.

Work depends on expression size, degree and dimension. Dense products cost more, large integers cost more per operation and setup can outweigh a short loop.
