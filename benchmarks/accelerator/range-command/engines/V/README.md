# Eliminating nested sums with Horner substitution

The solver expands the expression into a sparse polynomial. Four bits per exponent suffice because each eliminated loop raises the total degree by at most one, up to ten.

For each inner index, replace its powers with sums over the exclusive stop. Each tabulated sum starts at zero and its consecutive difference equals the original power. Collect coefficients by stop power under a common denominator. Horner’s rule then multiplies only by the affine stop. The outermost accumulator is a single integer.

Nonnegative multipliers make all index maxima attainable together. Stop i is at most 10¹⁵ times 9ⁱ, which fits in signed 64 bits through i = 4. The combined denominator never exceeds 2520⁵. Polynomial coefficients use arbitrary precision throughout.

Each Horner step takes O(Md) expected map operations for M active monomials and d loops. Dense expression products can require O(M²) coefficient multiplications. Large coefficients increase arithmetic costs.
