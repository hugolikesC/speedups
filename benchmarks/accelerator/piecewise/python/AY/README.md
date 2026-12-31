# Summing polynomial costs with exact breakpoints

Each subtree becomes an integer, a coefficient tuple or a list of polynomials with exclusive endpoints. A dictionary local to one call lets equal subtrees share that representation. Arithmetic merges sorted intervals. Final additions and subtractions can sum their operands independently.

After normalizing the leading sign, completing the square turns a quadratic inequality into an integer square bounded by the discriminant. Strict comparisons lower that bound by one before the integer square root. Equality keeps only roots with exact integer division. A repeated root can therefore select a single position. Linear and constant tests have separate rules.

On each interval the selected polynomial is fixed. Each power sum vanishes at zero and its forward difference is the corresponding monomial. Subtracting endpoint sums therefore counts each position once.

With m nodes, height h and degree d, each guard contributes at most four cuts per ancestor. Merging costs O(mh(d+1)²) arithmetic operations. Large coefficients, many isolated roots and hashing unique fragments can make setup expensive for short ranges.
