# Extreme factors and small remainders

The odd power case raises one million, negative one and negative one million to the 63rd power. The sum is exactly −1. Floating point can lose the middle term. Fixed-width arithmetic can overflow even when the final answer is small.

Other cases test the 64th power of the last field, correlated columns with zero sums, repeated rows, negative coefficients and cancellation between large products. The balance case expands to 256 terms. Each table's column differences sum to one, so the leading negative factor leaves −1 across 4,096 combinations. The checker compares direct enumeration with a separate identity for each case.
