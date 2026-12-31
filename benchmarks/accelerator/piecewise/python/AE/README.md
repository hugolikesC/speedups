# Summing only the active branches

Addition, subtraction and constant scaling distribute over a sum. The solver handles these directly. Products of varying expressions need their factors aligned. Each child supplies its next polynomial and exclusive endpoint on demand. Advancing every child at the earliest endpoint covers the interval exactly once.

Integer strict tests become inclusive by shifting the constant. After sign normalization, completing the square reduces a quadratic inequality to bounding an integer square. Integer square root gives exact endpoints. Equality additionally requires a perfect square and exact division. Only selected branches produce polynomials.

Affine pieces use a slope and intercept. Higher degrees use nine values of the selected polynomial extended to indices zero through eight. These determine every allowed polynomial. Forward differences give coefficients of the binomial basis, whose sums follow from Pascal’s identity.

For N nodes and R intervals cut by all test boundaries, work takes O(NR) arithmetic operations and O(N) live integers. Large integers cost more. Many short pieces can make generator and interpolation overhead substantial.
