# Summing nested ranges with integer power sums

The solver collects equal monomials. Each variable gets four bits of an integer key for its exponent. Multiplying monomials adds keys without carries because the total degree stays below sixteen.

For a power k, replace the inner loop by the polynomial that sums the kth powers below its stop. These formulas vanish at zero and their difference between consecutive stops is the new term. This proves the result for every nonnegative stop, including an empty loop. Substituting the affine bound raises total degree by at most one. Each elimination carries one common denominator, with exact integer division at the end.

The last two loops use power sums directly. With three loops and an independent axis, the solver assigns that exponent its own digit and handles it in the same pass. Equal lengths share a table.

Degree plus remaining depth never exceeds ten, so each polynomial has at most 252 distinct monomials. Arithmetic counts are independent of range lengths. Multiple dependencies can fill the polynomial, large integers cost more and setup can dominate tiny jobs.
