# Summing sparse polynomials by source

Each monomial stores its field exponents in one integer. Seven bits per field suffice because a valid expression has at most 64 leaves. Adding these integers multiplies monomials without carries. Equal powers share a coefficient and zero coefficients disappear immediately. Outer product factors stay separate unless they depend on a common table, possibly through another factor.

For each table, the algorithm sums each distinct local monomial once. It multiplies fields from the same physical row before summing, preserving correlations and duplicate rows. A missing factor contributes the row count. Distributivity allows replacing each local monomial by that sum, then collecting the remaining powers. Independent components multiply after elimination.

The planner tries smaller products of row count and distinct moment count first. Cancellation can remove later scans. At most four columns of references are retained for one table at a time. Numerous distinct powers can require repeated scans and large integer products. Planning can dominate tiny inputs.
