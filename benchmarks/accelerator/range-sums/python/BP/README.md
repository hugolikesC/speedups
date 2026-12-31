# Summing nested ranges with integer power sums

The solver expands the expression into monomials, combining identical products and removing cancellations. Four bits hold each exponent because the degree never exceeds ten. Leading unit stops fix their positions at zero.

For each exponent r through nine, the coefficient table gives a polynomial that vanishes at zero and whose forward difference is 2520 times the rth power. The checks verify every coefficient using the binomial theorem. Telescoping therefore gives the scaled sum for any nonnegative stop, including zero.

The solver eliminates positions from the inside out. A numeric stop uses factored power sums. For a dependent stop, Horner’s rule substitutes the affine expression using shifts of exponent keys. Each elimination raises total degree by at most one. The solver tracks the common scale and divides exactly. When the final two ranges form a triangle, it combines their sums directly and includes up to two extra endpoints.

Work depends on expression size, degree and dimension. Dense expansions require more dictionary operations, larger integers cost more, and direct loops can win on tiny inputs.
