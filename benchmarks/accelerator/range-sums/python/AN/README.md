# Summing nested ranges with sparse integer polynomials

Eliminate the innermost index first. For power k, its sum below stop n is the polynomial S whose value at zero is zero and whose increment from n to n + 1 equals n to power k. These identities certify every entry in the short coefficient table. Nonnegative affine bounds keep every reachable stop in this domain, including empty ranges.

Store each monomial with four bits per exponent. Each elimination raises total degree by at most one, so packed exponents add without carrying. A constant stop uses integer power sums directly. With one varying coordinate, translate and scale each required power sum once. With several, collect coefficients by power of the stop and apply Horner’s rule. All terms share a denominator per level. The final division is exact because the original sum is integral.

Arithmetic operation counts depend on degree, expression size and loop depth. Larger stops increase integer sizes. Dense mixed terms cost more dictionary work, and direct loops can win on tiny domains.
