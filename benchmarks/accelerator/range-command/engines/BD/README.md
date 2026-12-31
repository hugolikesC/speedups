# Sharing powers while summing dependent ranges

The solver expands each shared expression node once per call. A sparse
polynomial stores four bits per exponent. Summing one index increases
total degree by at most one, so the degree stays at most ten and adding
monomial keys cannot carry between fields.

Each power sum vanishes at zero and its forward difference is the
corresponding monomial. Telescoping therefore gives the exact exclusive
range sum. Equal fixed stops share powers and evaluated sums. For a
dependent stop, the solver collects coefficients by power of the stop
and substitutes its affine form using Horner's rule. Each multiplication
then needs only the nonzero terms of that form.

At most 252 monomials survive per polynomial. Expansion can multiply
two such sets pairwise. Coefficients use arbitrary precision, with at
most four common denominator factors of at most 2520 each. The final
division is exact. The degree and loop limits are essential.
