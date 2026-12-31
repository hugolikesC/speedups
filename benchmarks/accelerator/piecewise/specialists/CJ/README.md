# Counting corrected trays without visiting each crate

The quadratic factors as (x − L)(x − R), where L and R are the first and last deep crates. Its discriminant equals (R − L)². One integer square root recovers the gap and hence both endpoints.

The correction changes at index C. The generated percentages guarantee L ≤ C ≤ R + 1. The lower bound follows from L ≤ floor(0.30(n − 1)) ≤ floor(0.42n + 0.5) ≤ C. For n ≥ 2, C is at most 0.58n + 0.5, which cannot exceed 0.70(n − 1) + 1. A single crate allows C of zero or one.

Count all trays at the late rate, then adjust the first C crates, including C − L deep crates. Subtract one sample per distinct endpoint. Empty shipments return zero. Independent checks find boundaries by binary search and isolate both sample positions.
