# Exact totals across quadratic rate changes

A comparison divides the current integer interval into runs with fixed branch choices. Reverse signs and exchange branches as needed. For a positive leading coefficient a, multiplying the polynomial by 4a gives (2ax + b)² minus the discriminant. An integer square root bounds the accepted interval. A strict inequality lowers the permitted square by one. Equality requires both a perfect square and exact division for each possible root. Linear rules use floor division.

The solver visits only reachable branches. It merges the ordered endpoints of two operands before combining their polynomial coefficients. Each resulting polynomial therefore agrees with the original cost on its run. Integer power sums through degree eight give the total by prefix subtraction.

Each comparison adds at most four boundaries. With m nodes and k distinct cuts, work takes O(m(k + 1)) arithmetic operations at this fixed degree. Fragmented conditions and short inputs can make the bookkeeping expensive.

Run `python3 -IBS -bb check.py` for literal and analytical comparisons.
