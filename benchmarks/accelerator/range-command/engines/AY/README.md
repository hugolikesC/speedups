# Eliminating loops with a ten-bit monomial index

The solver expands the expression once and eliminates loops from the inside out. For each power of the current index it substitutes the exact sum up to the exclusive stop. Horner’s rule needs only multiplication by that affine stop. Empty ranges contribute zero.

Each elimination raises degree by at most one while removing one variable. Degree plus dimension therefore stays within ten. Separator bits encode the exponents as gaps. Multiplication by a variable shifts a suffix of separators left. Visiting occupied addresses in descending order keeps each update from feeding itself.

Summing falling factorials introduces divisors from one through ten. Their least common multiple is 2520. Five accumulated scales fit in 57 bits. Polynomial coefficients use arbitrary precision throughout.

Products can require quadratic work in the number of input terms. Each substitution takes at most ten Horner steps. Each dimension admits at most 252 monomials. Dense expansions and large coefficients can still be expensive.
