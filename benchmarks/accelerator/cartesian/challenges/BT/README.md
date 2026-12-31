# Repeated sources and constants

Two table positions contain the same three values, 0, 2 and 4. In `shared`, both factors read x from the first position. Across nine choices, the square of the difference between x and two contributes 24 and twice x contributes 36, giving 60. In `separate`, the second factor reads the other position. The centered product now sums to zero, leaving 36.

An optimizer must distinguish table positions even when they hold the same tuple. Repeated references to one position must use the same physical row. The remaining cases exercise correlated columns, repeated negative literals, cancellation and the expression size limits.
