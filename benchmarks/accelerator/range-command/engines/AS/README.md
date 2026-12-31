# Summing sparse polynomials over dependent ranges

Each term owns a big integer. Degree plus remaining loop count stays at most ten, so four bits per exponent suffice. Adding packed keys multiplies monomials. Singleton ranges fix their index at zero. An identically empty range ends the calculation.

Let Sₚ(b) sum the pth powers below b. Its forward difference is bᵖ. Differentiating shows that Sₚ′ differs from p times the preceding power sum by a constant. Both Sₚ(0) and Sₚ(1) vanish for positive p, fixing the remaining coefficients.

Summing a falling factorial of order k gives the next one divided by k + 1. A common multiple through order ten therefore clears denominators. Five scales multiply to at most 2520⁵, allowing one final exact division.

Horner substitution multiplies only by affine bounds. Work depends on term pairs, active bound coefficients and integer widths. Dense expansion can reach 252 monomials and outweigh literal iteration on tiny inputs.
