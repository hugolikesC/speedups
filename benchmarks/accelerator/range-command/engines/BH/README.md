# Summing dependent ranges with falling factorials

The solver substitutes zero for indices whose only possible value is zero. A fixed empty range ends the calculation immediately. Other expressions expand into sparse polynomials with arbitrary-precision integer coefficients.

For the innermost variable, Stirling numbers convert powers to falling factorials. The sum of the order k falling factorial up to an exclusive stop B equals the order k + 1 falling factorial of B divided by k + 1. This follows by telescoping successive differences. Nesting the factors B − k shares each affine multiplication across terms. A common denominator per loop postpones division until the final integer answer.

Each elimination adds at most one degree. Four bits hold each exponent, and conversion requires orders through nine. Stirling numbers stay below 8,000 and even 2,520⁵ fits signed 64-bit arithmetic.

Under these limits each polynomial holds at most 252 terms. Products can require quadratic work in that count. Degree bounds the number of summation stages even for huge stops. Larger numbers increase arithmetic costs.
