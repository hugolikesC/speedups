# Folding signed constants in affine assignments

These eight blocks test how signs interact with precedence, substitution and simultaneous updates. The first puts subtraction beside negative literals, including negative zero. The second combines nested subtraction with multiplication on both sides of a variable expression. In `foldedzero`, a multiplier reduces to zero and erases an input column before later lines reuse the result.

In `widecancel`, a small correction separates opposite products of magnitude 10²⁴. Both a constant and a variable coefficient undergo cancellation. The other blocks reach both coefficient limits, exchange similar names, thread values through twelve assignments and update ten targets together.

The checker walks the fixed syntax trees using integer arithmetic. After each line the zero input gives the offset and each basis response minus that offset gives one coefficient column. Those values determine the affine map. Another 24 signed vectors per block check mixed contributions.
