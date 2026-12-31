# Sharing powers while summing out one table at a time

Separate the outer factors of a product. Expand each factor into monomials, combining equal terms. Seven bits per exponent suffice because a formula has at most 64 leaves. Adding packed exponents therefore multiplies monomials without carries.

Process tables mentioned by fewer factors first. For each table, multiply only factors that depend on it. Other factors can move outside its sum by distributivity. For example, summing a private column in each of eight independent binomials can avoid forming 256 terms. An absent table still contributes its row count.

Compute all required sums of column products in one pass per source. Within each row, reuse powers and common prefixes in scratch slots. Final products go directly into accumulators. Keeping each product on its original row preserves correlations.

A single requested product needs no scratch slots. Many unrelated products leave little to share, and the initial factor counts can mispredict which elimination order keeps intermediate polynomials small.
