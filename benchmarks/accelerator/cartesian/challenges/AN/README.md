# Subtracting signed literals inside parentheses

Subtracting a negative literal adds its magnitude. Moving a subtraction across parentheses can reverse that effect. Over the same six row pairs, `x - (y - (-3))` totals −23 while `(x - y) - (-3)` totals 13. Both start with a combined `x - y` of −5. The last term changes each pair by three in opposite directions.

Other cases cover a folded constant with unused tables, correlated fields, exact cancellation of a square, a depth of 32 and a product expanding to 256 terms. Direct enumeration checks hand calculations and catches a deliberately incorrect sign rewrite in every case.
