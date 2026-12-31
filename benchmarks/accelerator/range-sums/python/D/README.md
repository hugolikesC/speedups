# Summing nested ranges with sparse polynomials

`solve` collects equal monomials and eliminates indices from the inside out. Four bits per exponent suffice because total degree never exceeds ten. Multiplying terms adds their exponent codes without carries.

For each power p, a polynomial gives 2,520 times the sum of the pth powers below a stop. The checker proves each identity by verifying a zero constant and a forward difference of 2,520 times the pth power. Nonnegative affine bounds make these identities valid at every prefix, including empty ranges. Each elimination raises total degree by at most one. The solver tracks the common scale and divides exactly at the end.

Constant stops use numeric sums. A stop depending on one index shifts and scales a univariate polynomial. Several indices share one Horner evaluation of the affine form.

With k indices left, at most C(10, k) monomials remain. Arithmetic operation counts depend on expression size, degree and depth. Large integers increase the cost per operation. For tiny loops, constructing dictionaries can cost more than visiting the points.
