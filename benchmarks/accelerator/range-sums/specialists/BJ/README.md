# Summing print head spacing errors

For n calibration marks the generator uses position errors f(k) = ak + bk² in nanometres. The specialist reads n from the outer bound and both signed coefficients from the rate inside the squared miss. It assumes the inner loop visits every earlier mark exactly once.

Expanding all squared pair differences gives n times the sum of f² minus the square of the sum of f. Centering the index at (n − 1)/2 gives a linear coefficient t = a + b(n − 1). Odd centered powers sum to zero by symmetry. The second and fourth centered power sums are n(n² − 1)/12 and n(n² − 1)(3n² − 7)/240. Substitution gives

    n²(n² − 1) [15t² + b²(n² − 4)] / 180

The division is exact because this equals the integer pair sum. The implementation takes a fixed number of integer operations. Larger inputs increase operand widths. Checks use direct enumeration, finite differences and an independent count by separation.
