# Summing nested ranges by eliminating one position at a time

Expand the expression into integer coefficients indexed by exponent vectors. Four bits per exponent suffice because the total degree stays below sixteen. Adding two packed keys therefore multiplies their monomials.

For position j with stop L, replace each power j^k by its sum from zero through L minus one. The coefficient table covers powers zero through nine. Each polynomial vanishes at zero and its forward difference equals the requested power, as checked coefficient by coefficient. This proves the substitution for every nonnegative stop, including empty ranges.

Constant stops give scalar weights. For a stop x or x + 1, shift exponents and include the endpoint when needed. Other affine stops use Horner evaluation. A common integer denominator preserves exact coefficients until the final division.

Each elimination raises total degree by at most one. With m positions left there are at most C(10, m) distinct monomials, at most 252. Arithmetic counts depend on this bound. Large integers cost more, and expanding dense products can outweigh direct iteration on tiny domains.
