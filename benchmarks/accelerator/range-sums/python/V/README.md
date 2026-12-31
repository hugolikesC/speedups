# Sharing power sums across nested ranges

The solver eliminates positions from the inside out. Nonnegative slopes
make the prefix obtained by taking each largest available position an
attainable maximum. An empty range there rules out every complete point.
Positions whose maximum is zero can be replaced by zero in expressions,
while their ranges still determine multiplicity.

A dictionary combines like monomials. Four bits per exponent suffice
because each elimination raises total degree by at most one. For every
needed exponent e, the checker verifies that the numerator polynomial P
vanishes at zero and that P(t+1) minus P(t) equals D times t raised to e.
Summing this identity proves the exact power sum P(stop) divided by D.

Equal numeric stops share powers and sums within a call. For affine stops
the solver combines coefficients before Horner substitution and carries a
common denominator until the final exact division. Simple bounds use direct
exponent shifts.

Operation counts depend on formula size, degree and depth. Dense polynomial
products, large integers and setup for very short loops can be costly.
