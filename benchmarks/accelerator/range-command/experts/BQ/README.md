# Summing model railway stopping distances

At notch u, each allowed delay pairs with its complement to u. The mean distance in millimetres is twice the scale times u(u + lag). Multiplying by the u + 1 delays gives a cubic increment.

The total equals the scale times n(n + 1)(n + 2)(3n + 4 lag + 1) divided by six. It vanishes at zero. Subtracting the expression at n − 1 recovers exactly the increment for notch n.

Cancel two and three among the consecutive factors first. For n through 10¹² each is below 2⁴⁰. With scale through four and lag through seven the remaining factor is below 2⁴⁴. Full-width multiplication and explicit carries therefore fit the result in three 64-bit words. Larger limits require a new bound.

Tests compare small trials directly and extrapolate large totals independently from five literal samples using finite differences.
