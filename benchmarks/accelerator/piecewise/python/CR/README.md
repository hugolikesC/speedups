# Summing changing rates with packed polynomial coefficients

Normalize each test to equality or a nonpositive bound. Strict integer inequalities shift the constant by one. For upward quadratics, completing the square gives an interval using integer square root and division. Equality also requires a square discriminant and integral roots. Each test changes truth at most four times.

Build each branch once and merge visible pieces by endpoint. Represent each polynomial by its value at 2⁹⁶⁰. With L leaves, absolute coefficients sum to at most `(10^6)^L` by the sum and product rules. Even twice the bound for 48 leaves fits below 2⁹⁵⁹. Signed digits therefore recover adjacent differences exactly.

At each boundary sum the previous polynomial minus its successor over the preceding prefix. Adding the last polynomial’s full prefix completes the telescoping sum. Each prefix uses integer power sums through degree eight.

For m nodes and height h, bounded integer work takes O(mh) time and O(m) space. Deeply nested switches can repeatedly copy pieces. Large packed products can dominate short jobs.
