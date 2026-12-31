# Exact totals across changing rates

Spans of up to three indices use direct evaluation. This cutoff is a heuristic. On longer spans the solver sums additive terms separately. Only products need a common partition.

For integers, a strict test `p < 0` becomes `p + 1 <= 0`. Reversing signs and exchanging branches as needed gives a positive leading coefficient. For quadratics, completing the square gives `(2ax + b)² <= b² - 4ac`. A negative discriminant gives no solutions. Otherwise an integer square root determines the endpoints. Equality requires a perfect square and exact division. Linear and constant tests use simpler rules.

Merging at the next boundary of either factor makes polynomial multiplication valid throughout each piece. The power sums through degree eight vanish at zero and their successive differences recover the corresponding powers.

Each condition adds at most four cuts. With m nodes and g conditions, arithmetic takes O(m(g+1)) operations at fixed degree. Large integers and fragmented products can make short jobs expensive.
