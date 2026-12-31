# Summing sparse monomials over dependent ranges

A range with stop one fixes its index at zero. Substituting that value into later bounds can expose another singleton or an empty range. The solver then collects equal monomials and eliminates indices from the inside out.

For exponent p, the exclusive power sum is a polynomial of degree p + 1. A constant stop needs one evaluation per distinct exponent. For a single scaled index, increasing the stop by one adds exactly the omitted endpoint. Other affine stops use Horner’s rule after grouping terms by power. Common denominators keep each intermediate polynomial integral. The final division is exact because the original sum is integral.

With k indices left, degree is at most 10 − k, giving at most 252 monomials. Four bits per exponent suffice. At most four dependent sums contribute denominator factors of at most 2520 each. Coefficients use arbitrary precision. Work depends on term counts and integer sizes. The fixed tables require the stated degree and dimension limits.
