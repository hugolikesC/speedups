# Summing affine loops with falling factorials

The solver eliminates loops from the inside out. A fixed stop of zero empties the domain. A fixed stop of one sets that index to zero everywhere. At two, each positive power sums to one.

Stirling numbers expand powers into falling factorials. Summing the order j falling factorial up to an exclusive bound B gives the order j+1 falling factorial of B divided by j+1, by telescoping. Horner’s rule multiplies by B−j. When the offset equals j the constant term disappears.

Each elimination raises degree by at most one, keeping exponents within four bits. Before elimination the degree never exceeds nine. Stirling entries reach 7770. Each dependent loop needs a denominator of at most 2520. Table weights up to 7770×2520 and the combined denominator up to 2520⁴ fit signed 64 bits. Polynomial coefficients use arbitrary precision.

Work follows sparse term counts and integer sizes. Dense products can require every pair of terms, and setup can outweigh direct summation for small domains.
