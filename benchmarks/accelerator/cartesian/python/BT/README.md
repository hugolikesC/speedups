# Sum each table at its last use

Mark each expression node with the tables it references. Sum a table at the smallest subtree containing every use. Independent branches then multiply as scalars. Addition and subtraction repeat each side for every choice already summed on the opposite side. Unused tables contribute their sizes at the end.

Only references shared across branches need polynomial terms. Each exponent fits in one byte because a formula has at most 64 leaves. Adding packed exponents multiplies monomials without carries. Summing each distinct local product on the same physical row preserves correlations.

For nonlinear products on at least 64 rows, sample the first and last 16 projected rows. Exclude fields used only in linear sums. Count frequencies if at most half the sample is distinct and keep them if the full projection meets the same test. Otherwise stream the original rows. Misleading samples can waste a counting pass or miss repetition. Entangled formulas can still expand fully.
